"""Validate only authored renderer aggregate; no game assets or pixel export."""
import copy
import json
import pathlib
import sys
import unittest

def need(x):
    if not x:
        raise ValueError("renderer_interpolation_gate")

def validate(r, run):
    need(r["runId"] == run and r["phase"] == "complete")
    for k in ("guardVerified","vulkan","linear","shaderImported","shaderNoError","clearVerified","settingsRestored"):
        need(r[k] is True)
    fs=r["frames"]
    need(len(fs)==30)
    geometry=None
    for i,f in enumerate(fs):
        arm,step,mode=i//6,(i%6)//2,i%2
        need((f["arm"],f["step"],f["mode"])==(arm,step,mode))
        for k in ("finite","cpuExact","propertyBlocksExact","configurationExact","forward"):
            need(f[k] is True)
        for k in ("left","right","invalid","outside","repeatDelta","restoreDelta","transportDelta","changed"):
            need(type(f[k]) is int)
        g=(f["left"],f["right"])
        need(all(224<=x<=528 for x in g))
        if geometry is None: geometry=g
        need(g==geometry)
        need(f["invalid"]==f["outside"]==f["repeatDelta"]==0)
        need(f["transportDelta"]==(0 if mode else -1))
        need(f["restoreDelta"]==(0 if step==2 else -1))
        need(f["changed"]==(sum(g) if step==1 else -1))
    return {"status":"ACTUAL_AUTHORED_RENDERER_INTERPOLATION_VULKAN_PASS","run_id":run,
            "arms":5,"frames":30,"cpu_oracle_frames":30,"cpu_gpu_equal_pairs":15,
            "changed_frames":10,"restored_frames":10,"repeat_frames":30,
            "pixels_per_receiver":list(geometry),"rgba_verified":True,
            "original_scene_binding_verified":False,"actual_sh_values_verified":False,
            "production":False,"device":False,"XAPK":False}

def fixture():
    r={k:True for k in ("guardVerified","vulkan","linear","shaderImported","shaderNoError","clearVerified","settingsRestored")}
    r.update(runId="fixture",phase="complete",frames=[])
    for i in range(30):
        step,mode=(i%6)//2,i%2
        f={k:True for k in ("finite","cpuExact","propertyBlocksExact","configurationExact","forward")}
        f.update(arm=i//6,step=step,mode=mode,left=361,right=361,invalid=0,outside=0,repeatDelta=0,
                 restoreDelta=0 if step==2 else -1,transportDelta=0 if mode else -1,changed=722 if step==1 else -1)
        r["frames"].append(f)
    return r

class Controls(unittest.TestCase):
    def test_good(self): self.assertEqual(validate(fixture(),"fixture")["frames"],30)
    def test_wrong_run(self):
        with self.assertRaises(ValueError): validate(fixture(),"other")
    def test_vulkan(self):
        r=fixture();r["vulkan"]=False
        with self.assertRaises(ValueError): validate(r,"fixture")
    def test_empty(self):
        r=fixture();r["frames"].pop()
        with self.assertRaises(ValueError): validate(r,"fixture")
    def test_mutations(self):
        for idx,k,v in ((0,"left",0),(1,"transportDelta",1),(2,"changed",0),(4,"restoreDelta",1),
                        (0,"invalid",1),(0,"outside",1),(0,"repeatDelta",1),(0,"cpuExact",False),
                        (0,"propertyBlocksExact",False),(0,"finite",False),(0,"mode",1),(5,"left",362)):
            with self.subTest(k=k):
                r=fixture();r["frames"][idx][k]=v
                with self.assertRaises(ValueError): validate(r,"fixture")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--selftest":
        unittest.main(argv=[sys.argv[0]])
    else:
        need(len(sys.argv)==4)
        source,run,out=sys.argv[1:]
        result=validate(json.loads(pathlib.Path(source).read_text()),run)
        pathlib.Path(out).write_text(json.dumps(result,sort_keys=True)+"\n")
        print("GT_RENDERER_INTERPOLATION_CANARY "+json.dumps(result,sort_keys=True))
