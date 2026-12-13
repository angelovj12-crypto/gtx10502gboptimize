import argparse
import importlib.util
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np

spec=importlib.util.spec_from_file_location("replay",Path(__file__).with_name("replay-visual-shader.py"))
replay=importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


class MockController:
    def __init__(self, candidate_output, verified=True, unstable=False):
        self.original=b"DXBCoriginal"
        self.candidate_output=candidate_output
        self.verified=verified
        self.unstable=unstable
        self.active=False
        self.replaced=False
        self.clears=0
        self.free=0

    def GetRootActions(self):
        return [SimpleNamespace(eventId=i,flags=1,children=[],outputs=[24]*8) for i in (1,2)]

    def SetFrameEvent(self,event,force):
        assert event in (1,2) and force

    def GetPipelineState(self):
        return self

    def GetShader(self,stage):
        return 2 if self.active and self.verified else 1

    def GetShaderReflection(self,stage):
        return SimpleNamespace(rawBytes=self.blob if self.active and self.verified else self.original,
                               entryPoint="main",encoding=5)

    def GetTargetShaderEncodings(self):
        return [5]

    def BuildTargetShader(self,entry,encoding,blob,flags,stage):
        assert (entry,encoding,stage)==("main",5,4)
        self.blob=blob
        return 2,""

    def ReplaceResource(self,original,new):
        assert (original,new)==(1,2)
        self.active=True
        self.replaced=True

    def RemoveReplacement(self,original):
        assert original==1 and self.active
        self.active=False

    def ClearReplayCache(self):
        self.clears+=1

    def FreeTargetResource(self,shader):
        assert shader==2 and not self.active
        self.free+=1

    def SaveTexture(self,save,path):
        assert save.resourceId==24 and save.destType==1
        image=np.ones((16,16,3),np.float32)*.5
        if self.active:
            image[:]=self.candidate_output
        elif self.unstable and self.replaced:
            image[:]=.6
        replay.visual.image_rgb(Path(path),image)
        return 0


rd=SimpleNamespace(ResultCode=SimpleNamespace(Succeeded=0),ShaderEncoding=SimpleNamespace(DXIL=5),
                   ShaderStage=SimpleNamespace(Pixel=4),ActionFlags=SimpleNamespace(Drawcall=1),
                   ResourceId=SimpleNamespace(Null=lambda:0),FileType=SimpleNamespace(PNG=1),
                   ShaderCompileFlags=lambda:None,TextureSave=lambda:SimpleNamespace(slice=SimpleNamespace()))


def run(candidate,verified,unstable,expected):
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        capture=p/"capture.rdc";capture.write_bytes(b"private-capture-placeholder")
        variant=p/"candidate.dxil";variant.write_bytes(b"DXBCcandidate")
        controller=MockController(candidate,verified,unstable)
        args=argparse.Namespace(event=1,output_event=2,slot=0,mip=0,slice=0,
                                expected_shader_sha=replay.sha(controller.original),out=p/"out",
                                roi=[0,0,1,1],variant=[variant],capture=capture)
        try:
            result=replay.run_case(rd,controller,args)
        except RuntimeError:
            if not unstable:
                raise
        else:
            assert not unstable
            assert result["status"]==expected
        assert controller.clears==2 and controller.free==1 and not controller.active


if __name__=="__main__":
    run(.5,True,False,"PASS")
    run(0,True,False,"FAIL")
    run(0,False,False,"REVIEW")
    run(.5,True,True,None)
    print("Replay control-flow tests passed (mock; RenderDoc not executed)")
