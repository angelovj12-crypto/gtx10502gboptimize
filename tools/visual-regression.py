import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LUMA = np.array([.2126, .7152, .0722], dtype=np.float32)
SCENES = ("indoor", "outdoor-day", "outdoor-night", "phone-indoor", "phone-outdoor")
GPU_SCENES = SCENES[:3]
LIMITS = {"rmse": .045, "black_delta": .025, "white_delta": .025,
          "bad_pixel_fraction": .035, "contrast_loss": .20}


def load_image(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.


def image_rgb(path, array):
    Image.fromarray(np.rint(np.clip(array, 0, 1)*255).astype(np.uint8)).save(path)


def rect(image, bounds):
    if len(bounds) != 4 or any(not np.isfinite(x) for x in bounds):
        raise ValueError("invalid ROI")
    x0, y0, x1, y1 = bounds
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise ValueError("ROI outside normalized image bounds")
    h, w = image.shape[:2]
    a, b, c, d = int(x0*w), int(y0*h), int(np.ceil(x1*w)), int(np.ceil(y1*h))
    if c-a < 8 or d-b < 8:
        raise ValueError("ROI must cover at least 8x8 pixels")
    return image[b:d, a:c]


def compare(reference, candidate, limits=LIMITS):
    if reference.shape != candidate.shape or reference.ndim != 3 or reference.shape[-1] != 3:
        raise ValueError("images must have identical HxWx3 shapes")
    if not (np.isfinite(reference).all() and np.isfinite(candidate).all()):
        raise ValueError("nonfinite image values")
    r, c = reference @ LUMA, candidate @ LUMA
    lit = r >= .12
    nonwhite = r < .85
    error = np.abs(candidate-reference)
    contrast = lambda x: float(np.quantile(x, .90)-np.quantile(x, .10))
    rr, cc = contrast(r), contrast(c)
    metrics = {
        "rmse": float(np.sqrt(np.mean(error**2))),
        "black_delta": float(np.mean(c[lit] < .025)) if lit.any() else 0.,
        "white_delta": float(np.mean(c[nonwhite] > .97)) if nonwhite.any() else 0.,
        "bad_pixel_fraction": float(np.mean(np.max(error, axis=2) > .12)),
        "contrast_loss": max(0., 1-cc/rr) if rr > .07 else 0.,
        "reference_luma": float(r.mean()), "candidate_luma": float(c.mean()),
        "p99_abs_error": float(np.quantile(error, .99)),
    }
    failed = [k for k, v in limits.items() if metrics[k] > v]
    return {"status": "FAIL" if failed else "PASS", "failed": failed, "metrics": metrics}


def compare_screen_halo(reference, candidate, bounds):
    if reference.shape != candidate.shape:
        raise ValueError("capture shape mismatch")
    h, w = reference.shape[:2]
    x0, y0, x1, y1 = bounds
    dx, dy = (x1 - x0) * .5, (y1 - y0) * .5
    yy, xx = np.mgrid[:h, :w]
    xx, yy = (xx + .5) / w, (yy + .5) / h
    outer = (xx >= x0-dx) & (xx < x1+dx) & (yy >= y0-dy) & (yy < y1+dy)
    inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    ring = outer & ~inside
    if not ring.any():
        raise ValueError("screen halo region is empty")
    r = (reference @ LUMA)[ring]
    c = (candidate @ LUMA)[ring]
    eligible = r < .85
    metrics = {
        "mean_positive_luma_error": float(np.maximum(c-r, 0).mean()),
        "brightened_fraction": float(np.mean(c-r > .15)),
        "new_clipped_fraction": float(np.mean(c[eligible] > .97)) if eligible.any() else 0.,
    }
    limits = {"mean_positive_luma_error": .045, "brightened_fraction": .05, "new_clipped_fraction": .025}
    failed = [k for k, v in limits.items() if metrics[k] > v]
    return {"status": "FAIL" if failed else "PASS", "failed": failed, "metrics": metrics}


def report_capture(manifest_path, out):
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent
    entries = data["scenes"]
    if len(entries) != len(SCENES) or set(entries) != set(SCENES):
        raise ValueError("capture requires exactly all five scenes")
    if data.get("frame_generation") != "off" or data.get("matched_settings") is not True:
        raise ValueError("same save, camera, time and graphics settings; frame generation off required")
    for field in ("reference_build", "candidate_build", "adapter", "driver"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise ValueError("missing capture metadata: "+field)
    result = {}
    out.mkdir(parents=True, exist_ok=False)
    for name, item in entries.items():
        rpath, cpath = (root / item[k] for k in ("reference", "candidate"))
        ref, cand = load_image(rpath), load_image(cpath)
        if ref.shape != cand.shape:
            raise ValueError("capture mismatch: "+name)
        regions = item["regions"]
        required = {"phone_screen"} if name.startswith("phone") else {"lit", "shadow", "material"}
        if not required <= set(regions):
            raise ValueError("missing required regions in "+name)
        checks = {k: compare(rect(ref, bounds), rect(cand, bounds)) for k, bounds in regions.items()}
        if name.startswith("phone"):
            checks["phone_bloom_halo"] = compare_screen_halo(ref, cand, regions["phone_screen"])
        image_rgb(out / (name+"-reference.png"), ref)
        image_rgb(out / (name+"-candidate.png"), cand)
        image_rgb(out / (name+"-difference.png"), np.abs(cand-ref)*4)
        result[name] = {"regions": checks,
                        "sha256": {k: hashlib.sha256(p.read_bytes()).hexdigest() for k,p in
                                   (("reference", rpath), ("candidate", cpath))},
                        "status": "FAIL" if any(x["status"] == "FAIL" for x in checks.values()) else "PASS"}
    return {"mode": "matched-capture", "metadata": {k:v for k,v in data.items() if k!="scenes"},
            "scenes":result, "status":"FAIL" if any(x["status"]=="FAIL" for x in result.values()) else "PASS"}


def tonemap(linear):
    v = np.maximum(linear, 0)
    return np.power(v/(1+v), 1/2.2)


def synthetic_scene(name):
    spec = importlib.util.spec_from_file_location("lighting_physics", ROOT / "tools/lighting-physics-fixture.py")
    physics = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(physics)
    which = "warm" if "indoor" in name else "night" if name == "outdoor-night" else "day"
    data = physics.primary(which, 0, (192, 108))
    direct = data[-1]
    bounce, _ = physics.ray_reference(data, 24, 217)
    image = tonemap(direct + bounce*.45)
    h,w = image.shape[:2]
    if name.startswith("phone"):
        x0,x1,y0,y1 = 72,120,17,92
        image[y0-3:y1+3,x0-3:x1+3] = .035
        y,x = np.mgrid[:y1-y0,:x1-x0]
        ui = np.zeros((y1-y0,x1-x0,3), np.float32)
        ui[:] = (.18,.36,.65)
        grid = ((x//12 + y//12)%2)==0
        ui[grid] = (.38,.64,.85)
        ui[4:10,4:-4] = (.90,.90,.90)
        ui[-10:-5,5:-5] = (.88,.76,.26)
        image[y0:y1,x0:x1] = ui
        regions = {"phone_screen":(x0/w,y0/h,x1/w,y1/h)}
    else:
        regions = {"lit":(.25,.15,.75,.60), "shadow":(.05,.25,.35,.8), "material":(.2,.55,.8,.96)}
    return image.astype(np.float32), regions


def selftest(out):
    out.mkdir(parents=True, exist_ok=False)
    scenes = {}
    for name in SCENES:
        image, rois = synthetic_scene(name)
        key = next(iter(rois))
        roi = rect(image, rois[key])
        assert compare(roi, roi)["status"] == "PASS"
        faults = {}
        for fault in ("black", "overexposure", "mosaic", "washed", "darkened"):
            if fault == "black": modified = np.zeros_like(roi)
            elif fault == "overexposure": modified = np.ones_like(roi)
            elif fault == "mosaic":
                modified = roi.copy()
                modified[(np.indices(roi.shape[:2])//4).sum(axis=0)%2==0] = .95
            elif fault == "washed": modified = np.clip(roi*.18+.45,0,1)
            else: modified = roi*.12
            result = compare(roi, modified)
            if result["status"] != "FAIL":
                raise AssertionError(f"undetected synthetic fault {name}/{fault}")
            faulty = image.copy()
            rect(faulty, rois[key])[:] = modified
            image_rgb(out / f"{name}-{fault}.png", faulty)
            faults[fault] = result
        if name.startswith("phone"):
            bounds = rois["phone_screen"]
            assert compare_screen_halo(image, image, bounds)["status"] == "PASS"
            halo = np.clip(image + .45, 0, 1)
            rect(halo, bounds)[:] = roi
            assert compare(roi, rect(halo, bounds))["status"] == "PASS"
            faults["bloom_outside_screen"] = compare_screen_halo(image, halo, bounds)
            assert faults["bloom_outside_screen"]["status"] == "FAIL"
            image_rgb(out / f"{name}-bloom-halo.png", halo)
        image_rgb(out / f"{name}-reference.png", image)
        scenes[name] = {"status":"PASS", "injected_faults":faults}
    manifest={"reference_build":"synthetic-reference","candidate_build":"synthetic-fault-injection",
              "adapter":"cpu","driver":"numpy","frame_generation":"off","matched_settings":True,"scenes":{}}
    for name in SCENES:
        _,regions=synthetic_scene(name)
        manifest["scenes"][name]={"reference":name+"-reference.png","candidate":name+"-reference.png","regions":regions}
    path=out/"capture-manifest.json"
    path.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    if report_capture(path,out/"capture-clean")["status"]!="PASS":
        raise AssertionError("identical capture rejected")
    for name in SCENES:
        manifest["scenes"][name]["candidate"]=name+"-black.png"
    path.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    if report_capture(path,out/"capture-fault")["status"]!="FAIL":
        raise AssertionError("faulty capture accepted")
    return {"mode":"detector-selftest", "status":"PASS", "production_shader_executed":False,
            "scenes":scenes, "capture_roundtrip":"PASS"}


def extract(path):
    source=path.read_text(encoding="utf-8")
    match=re.search(r'const SOURCE: &str = r#"(.*?)"#;',source,re.S)
    if not match:
        raise ValueError(f"cannot find production ambient HLSL in {path}")
    return match[1]


def read_gpu(path, w, h):
    expected = 32*h*w*4
    raw = np.fromfile(path, dtype="<f4")
    if raw.size != expected:
        raise ValueError(f"incomplete GPU readback {path}: {raw.size}/{expected}")
    raw = raw.reshape(32,h,w,4)
    if not np.isfinite(raw).all():
        raise ValueError("nonfinite GPU pixel")
    return raw


def gpu_report(args):
    args.out.mkdir(parents=True, exist_ok=False)
    env = {k:v for k,v in os.environ.items() if not k.startswith("LARP_FIXTURE_")}
    sources = {}
    for name, path in (("baseline", args.baseline), ("candidate", args.candidate)):
        p=args.out / (name+".hlsl")
        p.write_text(extract(path), encoding="utf-8")
        sources[name]=p.resolve()
    scenes = {}
    for scene in GPU_SCENES:
        env["LARP_FIXTURE_VISUAL_SCENE"] = scene
        results={}
        for name, source in sources.items():
            prefix=(args.out / f"{scene}-{name}").resolve()
            with prefix.with_suffix(".log").open("w",encoding="utf-8") as log:
                subprocess.run([str(args.exe.resolve()),"--frame",str(source),str(prefix),
                                str(args.width),str(args.height),args.adapter],cwd=ROOT,
                               env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
            actual=read_gpu(prefix.with_suffix(".actual.bin"),args.width,args.height)
            truth=read_gpu(prefix.with_suffix(".truth.bin"),args.width,args.height)
            contrast=truth[...,3]>.03
            if not contrast.any():
                raise ValueError("no reference reflection")
            ref_alpha=truth[...,3][contrast]
            actual_alpha=actual[...,3][contrast]
            results[name]={"rgb":tonemap(actual[...,:3]),"reflection_rmse":float(np.sqrt(np.mean((actual_alpha-ref_alpha)**2))),
                           "reflection_retention":float(actual_alpha.sum()/ref_alpha.sum())}
            for i in (0,12,19,31):
                image_rgb(args.out/f"{scene}-{name}-{i:02}.png",results[name]["rgb"][i])
                image_rgb(args.out/f"{scene}-{name}-truth-{i:02}.png",tonemap(truth[i,:,:,:3]))
        a,b=results["baseline"],results["candidate"]
        frame_checks=[compare(r,c) for r,c in zip(a["rgb"],b["rgb"])]
        regression=b["reflection_rmse"]>a["reflection_rmse"]+.02
        visual_changes=sum(x["status"]=="FAIL" for x in frame_checks)
        scenes[scene]={"status":"REVIEW" if visual_changes or regression else "PASS",
                       "changed_frames":visual_changes,"reflection_regression":regression,
                       "frame_checks":frame_checks,
                       "baseline":{k:v for k,v in a.items() if k!="rgb"},
                       "candidate":{k:v for k,v in b.items() if k!="rgb"}}
    return {"mode":"D3D12-production-ambient-fixture", "adapter":args.adapter,
            "source_sha256":{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in sources.items()},
            "phone_translation":"NOT_TESTED", "scenes":scenes,
            "status":"REVIEW" if any(s["status"]=="REVIEW" for s in scenes.values()) else "PASS"}


def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="mode",required=True)
    test=sub.add_parser("selftest");test.add_argument("--out",type=Path,required=True)
    capture=sub.add_parser("capture");capture.add_argument("manifest",type=Path);capture.add_argument("--out",type=Path,required=True)
    gpu=sub.add_parser("gpu")
    for key in ("exe","baseline","candidate","out"):
        gpu.add_argument("--"+key,type=Path,required=True)
    gpu.add_argument("--adapter",default="warp")
    gpu.add_argument("--width",type=int,default=192)
    gpu.add_argument("--height",type=int,default=108)
    args=parser.parse_args()
    if args.mode=="gpu" and (args.width<64 or args.height<36 or args.width>3840 or args.height>2160 or args.width%2 or args.height%2 or
                             not re.fullmatch(r"warp|hardware:[0-9]+",args.adapter)):
        parser.error("even dimensions and warp or hardware:<index> required")
    if args.mode=="selftest": report=selftest(args.out)
    elif args.mode=="capture": report=report_capture(args.manifest,args.out)
    else: report=gpu_report(args)
    (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"mode":report["mode"],"status":report["status"],"scenes":{k:v["status"] for k,v in report["scenes"].items()}}))
    return 1 if report["status"]=="FAIL" else 0


if __name__=="__main__":
    raise SystemExit(main())
