"""Strict aggregate-only authored resource draw receipt."""
import argparse,json,math,os,unittest
from pathlib import Path
FLAGS=("guardVerified","vulkan","cleanup","shaderFound","supported","propertyNames","constantBufferSupported","floatTextureSupported")
FIELDS={"mode":5,"draws":8,"finiteChannels":32,"matchedChannels":32,"vertexMatched":16,"fragmentMatched":16,"changedExpected":32,"changedObserved":32,"restoredChannels":32}
def need(b):
    if not b:raise ValueError("authored_resource_draw_contract")
def classify(r,run):
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True)
    need(r["phase"] in ("environment","import","draw","complete") and len(r["rows"])==6 and all(type(r[k]) is bool for k in FLAGS))
    need(all(type(r[k]) is int and 0<=r[k]<=128 for k in ("addedFiles","missingFiles","changedFiles")) and r["compileErrors"] in (0,1))
    rows=[]
    for i,q in enumerate(r["rows"]):
        need(q["mode"]==i and all(type(q[k]) is int and 0<=q[k]<=n for k,n in FIELDS.items()) and type(q["maxError"]) in (int,float) and math.isfinite(q["maxError"]) and 0<=q["maxError"]<=128)
        need(q["matchedChannels"]<=q["finiteChannels"]<=4*q["draws"] and q["vertexMatched"]+q["fragmentMatched"]==q["matchedChannels"] and q["changedObserved"]<=q["changedExpected"]<=4*q["draws"] and q["restoredChannels"]<=q["matchedChannels"])
        rows.append({k:q[k] for k in (*FIELDS,"maxError")})
    env=all(r[k] for k in FLAGS) and r["phase"]=="complete" and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles","compileErrors"))
    def passed(i):
        q=rows[i]
        return env and q["draws"]==8 and q["finiteChannels"]==q["matchedChannels"]==32 and q["vertexMatched"]==q["fragmentMatched"]==16 and q["maxError"]<=0.0005
    baseline=passed(0)
    arms=[baseline and passed(i) and rows[i]["changedExpected"]==rows[i]["changedObserved"]==32 for i in range(1,5)]
    restore=baseline and passed(5) and rows[5]["restoredChannels"]==32
    return dict(status="OBSERVED_AUTHORED_NAMED_RESOURCE_DRAW",phase=r["phase"],source_free=True,environment_verified=env,rows=rows,
        baseline_passed=baseline,texture_swap_passed=arms[0],constant_buffer_swap_passed=arms[1],combined_swap_passed=arms[2],sampler_filter_reversal_passed=arms[3],
        restoration_passed=restore,all_binding_arms_passed=all(arms) and restore,original_resource_binding_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def fixture(self):
        return dict(runId="fixture",unityVersion="2021.3.45f2",phase="complete",**{k:True for k in FLAGS},projectColorSpace=1,activeColorSpace=1,addedFiles=0,missingFiles=0,changedFiles=0,compileErrors=0,rows=[dict(mode=i,draws=8,finiteChannels=32,matchedChannels=32,vertexMatched=16,fragmentMatched=16,changedExpected=32 if 0<i<5 else 0,changedObserved=32 if 0<i<5 else 0,restoredChannels=32 if i==5 else 0,maxError=0) for i in range(6)])
    def test_all(self):self.assertTrue(classify(self.fixture(),"fixture")["all_binding_arms_passed"])
    def test_no_discrimination(self):
        r=self.fixture();r["rows"][2]["changedExpected"]=r["rows"][2]["changedObserved"]=0;self.assertFalse(classify(r,"fixture")["constant_buffer_swap_passed"])
    def test_restore(self):
        r=self.fixture();r["rows"][5]["restoredChannels"]=31;self.assertFalse(classify(r,"fixture")["restoration_passed"])
    def test_drift(self):
        r=self.fixture();r["changedFiles"]=1;self.assertFalse(classify(r,"fixture")["baseline_passed"])
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=classify(json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
    a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n");print("GT_AUTHORED_NAMED_RESOURCE_DRAW "+json.dumps(o,sort_keys=True))
    return 0 if o["environment_verified"] else 2
if __name__=="__main__":raise SystemExit(main())
