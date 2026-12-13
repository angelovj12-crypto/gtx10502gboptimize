import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("visual_regression", Path(__file__).with_name("visual-regression.py"))
visual = importlib.util.module_from_spec(spec)
spec.loader.exec_module(visual)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def check_result(rd, result, name):
    if result != rd.ResultCode.Succeeded and getattr(result, "code", None) != rd.ResultCode.Succeeded:
        if not (hasattr(result,"OK") and result.OK()):
            raise RuntimeError(f"{name}: {result}")


def walk(actions):
    for action in actions:
        yield action
        yield from walk(action.children)


def get_action(controller, event):
    matches = [a for a in walk(controller.GetRootActions()) if a.eventId == event]
    if len(matches) != 1:
        raise ValueError(f"event {event} was not found uniquely")
    return matches[0]


def select_shader(rd, controller, event):
    action = get_action(controller,event)
    if not action.flags & rd.ActionFlags.Drawcall:
        raise ValueError("pixel-shader source event must be a draw call")
    controller.SetFrameEvent(event, True)
    state=controller.GetPipelineState()
    shader=state.GetShader(rd.ShaderStage.Pixel)
    reflection=state.GetShaderReflection(rd.ShaderStage.Pixel)
    if shader == rd.ResourceId.Null() or reflection is None:
        raise ValueError("no pixel shader bound")
    if reflection.encoding != rd.ShaderEncoding.DXIL:
        raise ValueError("the selected pixel shader is not DXIL")
    return shader, bytes(reflection.rawBytes), reflection.entryPoint


def capture_target(rd, controller, event, slot, path, mip=0, slice_index=0):
    action=get_action(controller,event)
    resource=action.outputs[slot]
    if resource == rd.ResourceId.Null():
        raise ValueError("selected output target is not bound")
    controller.SetFrameEvent(event, True)
    save=rd.TextureSave()
    save.resourceId=resource
    save.destType=rd.FileType.PNG
    save.mip=mip
    save.slice.sliceIndex=slice_index
    check_result(rd,controller.SaveTexture(save,str(path)),"SaveTexture")
    if not path.is_file():
        raise RuntimeError("GPU replay did not produce PNG")
    return visual.load_image(path)


def run_case(rd, controller, args):
    shader, original, entry=select_shader(rd,controller,args.event)
    expected=args.expected_shader_sha.lower()
    if sha(original)!=expected:
        raise ValueError(f"captured shader SHA-256 mismatch, got {sha(original)}")
    if rd.ShaderEncoding.DXIL not in controller.GetTargetShaderEncodings():
        raise RuntimeError("this replay backend cannot replace DXIL shaders")
    args.out.mkdir(parents=True,exist_ok=False)
    target_event=args.output_event if args.output_event is not None else args.event
    if target_event<args.event:
        raise ValueError("output event precedes shader draw")
    baseline=capture_target(rd,controller,target_event,args.slot,args.out/"reference.png",args.mip,args.slice)
    rr=visual.rect(baseline,args.roi)
    results={}
    for index,path in enumerate(args.variant):
        blob=path.read_bytes()
        if not blob.startswith(b"DXBC") or blob==original:
            raise ValueError("expected a different translated DXIL container: "+str(path))
        new,log=controller.BuildTargetShader(entry,rd.ShaderEncoding.DXIL,blob,rd.ShaderCompileFlags(),rd.ShaderStage.Pixel)
        if new==rd.ResourceId.Null():
            raise RuntimeError(f"BuildTargetShader {path}: {log}")
        name=f"variant-{index:02}"
        try:
            controller.ReplaceResource(shader,new)
            controller.ClearReplayCache()
            _,observed,_=select_shader(rd,controller,args.event)
            verified=sha(observed)==sha(blob)
            candidate=capture_target(rd,controller,target_event,args.slot,args.out/(name+".png"),args.mip,args.slice)
            cc=visual.rect(candidate,args.roi)
            compare=visual.compare(rr,cc)
            visual.image_rgb(args.out/(name+"-difference.png"),np.abs(candidate-baseline)*4)
            results[name]={"file":path.name,"shader_sha256":sha(blob),"reflection_sha256":sha(observed),
                           "replacement_verified":verified,"compiler_log":str(log),"comparison":compare,
                           "status":compare["status"] if verified else "REVIEW"}
        finally:
            controller.RemoveReplacement(shader)
            controller.ClearReplayCache()
            controller.FreeTargetResource(new)
        restored=capture_target(rd,controller,target_event,args.slot,args.out/(name+"-restored.png"),args.mip,args.slice)
        if not np.array_equal(baseline,restored):
            raise RuntimeError("unmodified capture is not deterministic after replacement; result invalid")
    status="FAIL" if any(v["status"]=="FAIL" for v in results.values()) else "REVIEW" if any(v["status"]=="REVIEW" for v in results.values()) else "PASS"
    return {"status":status,"mode":"private-DXIL-replay","capture_sha256":file_sha(args.capture),
            "source_event":args.event,"output_event":target_event,"target_slot":args.slot,
            "original_shader_sha256":sha(original),"entry":entry,"roi":args.roi,"variants":results,
            "caveat":"PASS means equal to the captured baseline in the selected region, not global rendering correctness"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("capture",type=Path)
    p.add_argument("--event",type=int,required=True)
    p.add_argument("--inspect",action="store_true")
    p.add_argument("--output-event",type=int)
    p.add_argument("--slot",type=int,choices=range(8),default=0)
    p.add_argument("--mip",type=int,default=0)
    p.add_argument("--slice",type=int,default=0)
    p.add_argument("--expected-shader-sha")
    p.add_argument("--variant",type=Path,nargs="+")
    p.add_argument("--roi",type=float,nargs=4,default=[0,0,1,1])
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    if not args.inspect and (not args.variant or not args.out or not args.expected_shader_sha):
        p.error("replay requires --expected-shader-sha, --variant and --out")
    import renderdoc as rd
    rd.InitialiseReplay(rd.GlobalEnvironment(),[])
    cap=rd.OpenCaptureFile()
    controller=None
    try:
        check_result(rd,cap.OpenFile(str(args.capture),"",None),"OpenFile")
        result,controller=cap.OpenCapture(rd.ReplayOptions(),None)
        check_result(rd,result,"OpenCapture")
        if args.inspect:
            shader,original,entry=select_shader(rd,controller,args.event)
            result={"event":args.event,"shader_resource":str(shader),"sha256":sha(original),"entry":entry,
                    "output_targets":[str(x) for x in get_action(controller,args.event).outputs]}
            print(json.dumps(result,indent=2))
            return 0
        report=run_case(rd,controller,args)
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        print(json.dumps(report,indent=2))
        return 1 if report["status"]=="FAIL" else 0
    finally:
        if controller is not None:
            controller.Shutdown()
        cap.Shutdown()
        rd.ShutdownReplay()


if __name__=="__main__":
    raise SystemExit(main())
