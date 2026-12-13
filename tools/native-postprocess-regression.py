import argparse
import json
import hashlib
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H, W = 144, 256
CASES = ('room 0', 'room 19', 'room 31', '0.5% brightness', 'zero HDR', 'red Inf x zero', 'red NaN x zero', '3D LUT room', '3D LUT dim', '3D LUT zero', '3D LUT red Inf x zero', 'local exposure room', 'local exposure dim', 'local exposure zero')
WEIGHTS = np.array([.2125, .7154, .0721], dtype=np.float64)


def load(path, n):
    a = np.fromfile(path, dtype='<f4')
    if a.size != n*H*W*4:
        raise ValueError(f'{path}: unexpected dimensions: {a.size}')
    return a.reshape(n, H, W, 4)


def reference(hdr):
    rgb = hdr[[0, 19, 31, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], ..., :3].astype(np.float64)
    rgb[3] *= .005
    rgb[4] = 0
    rgb[5:7, ..., 0] = 0
    rgb[8] *= .005
    rgb[9] = 0
    rgb[10, ..., 0] = 0
    rgb[12] *= .005
    rgb[13] = 0
    rgb[11:] *= (.18/(1e-8+rgb[11:] @ WEIGHTS))[..., None]
    rgb = np.maximum(rgb, 0)
    c = rgb/(1+rgb)
    srgb = np.where(c < .0031308, 12.92*c, 1.055*c**(1/2.4)-.055)
    first = np.clip(.06926407665014267*np.log2(rgb[7:]+.00310505204834044)+.592205286026001, .5/33, 1-.5/33)
    second = np.log2(.18*np.exp2(14*(first-.4183773100376129))+1e-7)/14+.5950866937637329
    srgb[7:] = np.clip(second, 0, 1)
    return np.concatenate((srgb, (srgb @ WEIGHTS)[..., None]), axis=-1)


def measure(a, ref):
    result = {}
    for k, label in enumerate(CASES):
        finite = np.isfinite(a[k]).all(axis=-1)
        delta = np.abs(a[k].astype(np.float64)-ref[k])
        result[label] = {
            'nonfinite_pixels': int((~finite).sum()),
            'max_abs_error': float(delta[finite].max()) if finite.any() else None,
            'mean_abs_error': float(delta[finite].mean()) if finite.any() else None,
            'black_fraction': float((finite & (a[k, ..., :3].max(axis=-1) < 1e-4)).mean()),
            'mean_luma': float(a[k, ..., 3][finite].mean()) if finite.any() else None,
        }
    return result


SCENES = ("indoor","outdoor-day","outdoor-night","phone-indoor-pattern","phone-outdoor-pattern","map-pattern")
FAULTS = (CASES[5], CASES[6], CASES[10])
FINITE = tuple(k for k in CASES if k not in FAULTS)

def pattern(name):
    y,x=np.mgrid[:H,:W]
    frame=np.full((H,W,4), .15 if name=="phone-indoor-pattern" else 2.,dtype=np.float32)
    frame[...,3]=1
    if name=="map-pattern":
        frame[...,:3]=(.07,.13,.22)
        streets=((x%32<4)|(y%24<4)|((x+2*y)%49<3))
        frame[streets,:3]=(.8,.9,.7)
        frame[(x-128)**2+(y-72)**2<10**2,:3]=(1.8,.45,.11)
    else:
        mask=(x>=97)&(x<159)&(y>=12)&(y<132)
        frame[mask,:3]=(.015,.015,.015)
        screen=(x>=102)&(x<154)&(y>=18)&(y<126)
        frame[screen,:3]=(.12,.32,.65)
        blocks=screen&((x//13+y//16)%2==0)
        frame[blocks,:3]=(.8,.5,.16)
        line=screen&(y>=25)&(y<31)
        frame[line,:3]=(1.4,1.4,1.4)
    return np.repeat(frame[None],32,axis=0)

def metrics(a,b,ref):
    ma,mb=measure(a,ref),measure(b,ref)
    rows={}
    for i,label in enumerate(CASES):
        af,bf=np.isfinite(a[i]).all(axis=-1),np.isfinite(b[i]).all(axis=-1)
        finite=af&bf
        delta=np.abs(a[i][finite].astype(np.float64)-b[i][finite])
        err=float(delta.max()) if delta.size else None
        tol=2e-4 if i<7 else 1e-3
        if label in FAULTS:
            status="REVIEW" if any(z["nonfinite_pixels"] or z["max_abs_error"] is None or z["max_abs_error"]>tol for z in (ma[label],mb[label])) else "PASS"
        else:
            status="FAIL" if any(z["nonfinite_pixels"] or z["max_abs_error"] is None or z["max_abs_error"]>tol for z in (ma[label],mb[label])) else "PASS"
        rows[label]={"baseline":ma[label],"candidate":mb[label],"max_ab_error":err,"changed_nonfinite_mask":int((af!=bf).sum()),"status":status}
    return rows

def sheet(path,ref,a,b):
    im=Image.new("RGB",(W*3,(H+24)*len(CASES)),"#17191e")
    draw=ImageDraw.Draw(im)
    for i,label in enumerate(CASES):
        for j,(n,arr) in enumerate((("CPU reference",ref),("v0.8.4",a),("development",b))):
            y=i*(H+24); x=j*W
            draw.text((x+4,y+4),f"{label} | {n}",fill="white")
            rgb=arr[i,...,:3]
            pixels=np.uint8(np.nan_to_num(np.clip(rgb,0,1))*255+.5)
            pixels[~np.isfinite(rgb).all(axis=-1)]=[255,0,255]
            im.paste(Image.fromarray(pixels),(x,y+24))
    im.save(path)

def run(args):
    args.out.mkdir(parents=True,exist_ok=False)
    sources={}
    for name,p in (("baseline",args.baseline),("candidate",args.candidate)):
        dest=args.out/(name+".dxil")
        subprocess.run([str(args.dxc),"-T","ps_6_6","-HV","2021","-E","main","-Fo",str(dest),str(p)],check=True,timeout=90)
        sources[name]={"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"dxil":dest}
    vs=args.out/"vs.dxil"
    subprocess.run([str(args.dxc),"-T","vs_6_6","-HV","2021","-E","main","-Fo",str(vs),str(args.vs)],check=True,timeout=90)
    results={}
    for scene in SCENES:
        if scene in SCENES[:3]:
            path=args.ambient/(scene+"-baseline.actual.bin")
            hdr=load(path,32)
        else:
            hdr=pattern(scene)
            path=args.out/(scene+".input.bin")
            hdr.astype("<f4").tofile(path)
        ref=reference(hdr)
        outputs={}
        for name,s in sources.items():
            dest=args.out/f"{scene}-{name}.bin"
            with (args.out/f"{scene}-{name}.log").open("w") as f:
                subprocess.run([str(args.exe.resolve()),"--postprocess",str(vs),str(s["dxil"]),str(path),str(dest)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=180)
            outputs[name]=load(dest,len(CASES))
        a,b=outputs["baseline"],outputs["candidate"]
        rows=metrics(a,b,ref)
        sheet(args.out/f"{scene}.png",ref,a,b)
        results[scene]={"input":"actual ambient fixture" if scene in SCENES[:3] else "synthetic UI-shaped HDR image",
                        "cases":rows}
        print(scene,{s:sum(r["status"]==s for r in rows.values()) for s in ("PASS","REVIEW","FAIL")},flush=True)
    totals={s:sum(r["status"]==s for scene in results.values() for r in scene["cases"].values()) for s in ("PASS","REVIEW","FAIL")}
    report={"mode":"production final postprocess shader / WARP","scope":"Synthetic inputs and actual offline ambient output; not game map or phone shaders",
            "source_sha256":{k:v["sha256"] for k,v in sources.items()},"scenes":results,"totals":totals}
    (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    if totals["FAIL"]:
        raise SystemExit(1)

def selftest():
    for name in SCENES[3:]:
        hdr=pattern(name)
        assert hdr.shape==(32,H,W,4) and np.isfinite(hdr).all()
        ref=reference(hdr)
        assert all(r["status"]=="PASS" for r in metrics(ref,ref,ref).values())
        bad=ref.copy()
        bad[0]=0
        assert metrics(ref,bad,ref)[CASES[0]]["status"]=="FAIL"
        bad=ref.copy()
        bad[5]=np.nan
        assert metrics(ref,bad,ref)[CASES[5]]["status"]=="REVIEW"
    print("postprocess report selftest passed")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for name in ("exe","dxc","vs","baseline","candidate","ambient","out"):
        p.add_argument("--"+name,type=Path)
    a=p.parse_args()
    if a.selftest:
        selftest()
    else:
        if any(getattr(a,n) is None for n in ("exe","dxc","vs","baseline","candidate","ambient","out")):
            p.error("all paths required for native run")
        run(a)
