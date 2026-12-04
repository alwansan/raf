"""Safe count-only receipt for privately staged original BC3 GPU witness."""
import argparse,json,math,os,unittest
from pathlib import Path
FLAGS=("guardVerified","vulkan","computeSupported","planScope","cleanup","planUnchanged","serializationRestored")
ROW_FLAGS=("supported","identity","complete","inputUnchanged","assetRemoved")
MAX={"index":8,"depth":52,"mips":13,"plannedSamples":572*49,"uploadedExtents":572,"uploadedBytes":32*1024*1024,"reloadedExtents":572,"reloadedBytes":32*1024*1024,"samples":572*49,"finiteChannels":572*49*4,"matchedChannels":572*49*4,"rgbMismatches":572*49*3,"alphaMismatches":572*49,"coveredExtents":572,"passedExtents":572,"gammaDistinguishingSamples":572*49}
def need(b):
    if not b:raise ValueError("original_array_gpu_receipt_contract")
def classify(s,r,run):
    need(s["status"]=="STAGED_ORIGINAL_ARRAY_GPU_SOURCE" and s["source_unchanged"] is True and s["arrays"]==9 and s["layers"]==52 and s["extents"]==572 and s["raw_bytes"]==72702656 and 572<=s["samples"]<=572*49)
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["phase"] in ("environment","observations","complete"))
    need(all(type(r[k]) is bool for k in FLAGS) and all(type(r[k]) is int and 0<=r[k]<=128 for k in ("addedFiles","missingFiles","changedFiles")) and len(r["rows"])<=9)
    env=all(r[k] for k in FLAGS) and r["phase"]=="complete" and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles")) and len(r["rows"])==9
    rows=[]
    for i,q in enumerate(r["rows"]):
        need(q["index"]==i and q["format"] in (100,101) and q["loadedFormat"] in (0,100,101) and q["phase"] in ("not_entered","input","upload","persist","reload","dispatch","complete") and all(type(q[k]) is bool for k in ROW_FLAGS))
        need(all(type(q[k]) is int and 0<=q[k]<=n for k,n in MAX.items()) and type(q["maxError"]) in (int,float) and math.isfinite(q["maxError"]) and 0<=q["maxError"]<=1000)
        need(0<q["depth"]<=52 and 0<q["mips"]<=13 and q["samples"]<=q["plannedSamples"] and q["finiteChannels"]<=4*q["samples"] and q["matchedChannels"]<=q["finiteChannels"] and q["matchedChannels"]+q["rgbMismatches"]+q["alphaMismatches"]==4*q["samples"] and q["passedExtents"]<=q["coveredExtents"]<=q["depth"]*q["mips"] and q["gammaDistinguishingSamples"]<=q["samples"])
        rows.append({k:q[k] for k in (*MAX,*ROW_FLAGS,"format","loadedFormat","phase","maxError")})
    def total(k):return sum(q[k] for q in rows)
    if env:need(total("depth")==52 and sum(q["depth"]*q["mips"] for q in rows)==572 and total("plannedSamples")==s["samples"] and sum(q["format"]==100 for q in rows)==5)
    bytes_exact=env and all(all(q[k] for k in ROW_FLAGS) and q["loadedFormat"]==q["format"] and q["uploadedExtents"]==q["reloadedExtents"]==q["depth"]*q["mips"] and q["uploadedBytes"]==q["reloadedBytes"] for q in rows) and total("reloadedBytes")==total("uploadedBytes")==72702656
    parity=bytes_exact and all(q["samples"]==q["plannedSamples"] and q["matchedChannels"]==q["finiteChannels"]==4*q["samples"] and q["passedExtents"]==q["coveredExtents"]==q["depth"]*q["mips"] and q["maxError"]<=.006 for q in rows)
    return dict(status="OBSERVED_ORIGINAL_ARRAY_GPU_READBACK",phase=r["phase"],environment_verified=env,source_arrays=9,source_layers=52,source_extents=572,source_bytes=72702656,planned_samples=s["samples"],arrays_completed=sum(q["complete"] for q in rows),uploaded_extents=total("uploadedExtents"),uploaded_bytes=total("uploadedBytes"),reloaded_extents=total("reloadedExtents"),reloaded_bytes=total("reloadedBytes"),samples=total("samples"),matched_channels=total("matchedChannels"),rgb_mismatches=total("rgbMismatches"),alpha_mismatches=total("alphaMismatches"),covered_extents=total("coveredExtents"),passed_extents=total("passedExtents"),gamma_distinguishing_samples=total("gammaDistinguishingSamples"),max_error=max((q["maxError"] for q in rows),default=0),all_source_bytes_exact=bytes_exact,all_sampled_gpu_pixels_match=parity,rows=rows,original_payload_exported=False,original_material_runtime_verified=False,original_shader_math_drawn=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def fixture(self):
        # 52 layers, 11 mips each; fixture only validates classifier shape.
        ds=[6]*8+[4];sizes=[8000000]*8+[8702656]
        s=dict(status="STAGED_ORIGINAL_ARRAY_GPU_SOURCE",source_unchanged=True,arrays=9,layers=52,extents=572,raw_bytes=72702656,samples=572)
        rows=[]
        for i,(d,n) in enumerate(zip(ds,sizes)):
            e=d*11;rows.append(dict(index=i,format=100 if i<5 else 101,loadedFormat=100 if i<5 else 101,depth=d,mips=11,plannedSamples=e,uploadedExtents=e,reloadedExtents=e,uploadedBytes=n,reloadedBytes=n,samples=e,finiteChannels=4*e,matchedChannels=4*e,rgbMismatches=0,alphaMismatches=0,coveredExtents=e,passedExtents=e,gammaDistinguishingSamples=0,maxError=0,phase="complete",**{k:True for k in ROW_FLAGS}))
        r=dict(runId="test",unityVersion="2021.3.45f2",phase="complete",**{k:True for k in FLAGS},projectColorSpace=1,activeColorSpace=1,addedFiles=0,missingFiles=0,changedFiles=0,rows=rows)
        return s,r
    def test_pass(self):
        s,r=self.fixture();self.assertTrue(classify(s,r,"test")["all_sampled_gpu_pixels_match"])
    def test_pixel_drift(self):
        s,r=self.fixture();r["rows"][0]["matchedChannels"]-=1;r["rows"][0]["rgbMismatches"]=1;r["rows"][0]["passedExtents"]-=1;r["rows"][0]["maxError"]=.01
        q=classify(s,r,"test");self.assertTrue(q["all_source_bytes_exact"]);self.assertFalse(q["all_sampled_gpu_pixels_match"])
    def test_byte_drift(self):
        s,r=self.fixture();r["rows"][0]["reloadedBytes"]-=1
        self.assertFalse(classify(s,r,"test")["all_source_bytes_exact"])
def main():
    p=argparse.ArgumentParser()
    for k in ("private","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();o=classify(json.loads(a.staging.read_text()),json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
    a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n");print("GT_ORIGINAL_ARRAY_GPU_READBACK "+json.dumps(o,sort_keys=True))
    return 0 if o["environment_verified"] else 2
if __name__=="__main__":raise SystemExit(main())
