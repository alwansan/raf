"""Bounded safe aggregate of exact source property and authored array GPU probes."""
import argparse,json,math,os,unittest
from pathlib import Path
FLAGS=("guardVerified","vulkan","cleanup","qualityRestored","planScope","arraysSupported")
ROW_FLAGS=("propertyExact","initialBinding","swapBinding","restoreBinding","otherSlotsUnchanged","probeExact","complete")
FIELDS=dict(edge=27,draws=6,finiteChannels=24,matchedChannels=24,changedChannels=8,restoredChannels=8)
def need(ok):
    if not ok:raise ValueError("private_material_array_receipt")
def classify(s,r,run):
    need(s["status"]=="STAGED_PRIVATE_ORIGINAL_ARRAY_MATERIAL_DIAGNOSTIC" and s["source_unchanged"] is True and s["private_source_cleanup"] is True and s["source_material_count"]==24 and s["source_array_count"]==9 and s["source_edge_count"]==28 and s["private_wrapper_count"]==5)
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["phase"] in ("environment","import","draw","complete"))
    need(all(type(r[k]) is bool for k in FLAGS) and all(type(r[k]) is int and 0<=r[k]<=128 for k in ("addedFiles","missingFiles","changedFiles")))
    need(0<=r["shadersImported"]<=5 and 0<=r["probesImported"]<=s["private_probe_count"]<=28 and 0<=r["materialsBound"]<=24 and len(r["rows"])<=28)
    env=all(r[k] for k in FLAGS) and r["phase"]=="complete" and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles")) and r["shadersImported"]==5 and r["probesImported"]==s["private_probe_count"]
    rows=[]
    for i,q in enumerate(r["rows"]):
        need(q["edge"]==i and all(type(q[k]) is bool for k in ROW_FLAGS) and all(type(q[k]) is int and 0<=q[k]<=n for k,n in FIELDS.items()) and type(q["maxError"]) in (int,float) and math.isfinite(q["maxError"]) and 0<=q["maxError"]<=128)
        need(q["matchedChannels"]<=q["finiteChannels"]<=4*q["draws"] and q["changedChannels"]+q["restoredChannels"]<=q["matchedChannels"])
        rows.append({k:q[k] for k in (*FIELDS,*ROW_FLAGS,"maxError")})
    passed=lambda q:all(q[k] for k in ROW_FLAGS) and q["draws"]==6 and q["finiteChannels"]==q["matchedChannels"]==24 and q["changedChannels"]==q["restoredChannels"]==8 and q["maxError"]<=0.0005
    n=sum(passed(q) for q in rows)
    return dict(status="OBSERVED_ORIGINAL_ARRAY_MATERIAL_PROPERTY_GPU_PROBE",phase=r["phase"],environment_verified=env,source_scope={"shaders":5,"materials":24,"arrays":9,"edges":28},shaders_imported=r["shadersImported"],probes_imported=r["probesImported"],materials_bound=r["materialsBound"],exact_property_edges=sum(q["propertyExact"] for q in rows),passed_edges=n,draws=sum(q["draws"] for q in rows),matched_channels=sum(q["matchedChannels"] for q in rows),rows=rows,all_source_property_probe_edges_passed=env and r["materialsBound"]==24 and n==28,synthetic_array_texels_only=True,original_shader_math_drawn=False,original_texture_payload_exported=False,original_material_payload_exported=False,original_resource_binding_verified=False,original_runtime_keyword_selection_verified=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def fixture(self):
        s=dict(status="STAGED_PRIVATE_ORIGINAL_ARRAY_MATERIAL_DIAGNOSTIC",source_unchanged=True,private_source_cleanup=True,source_material_count=24,source_array_count=9,source_edge_count=28,private_wrapper_count=5,private_probe_count=3)
        r=dict(runId="test",unityVersion="2021.3.45f2",phase="complete",**{k:True for k in FLAGS},projectColorSpace=1,activeColorSpace=1,addedFiles=0,missingFiles=0,changedFiles=0,shadersImported=5,probesImported=3,materialsBound=24,rows=[dict(edge=i,draws=6,finiteChannels=24,matchedChannels=24,changedChannels=8,restoredChannels=8,maxError=0,**{k:True for k in ROW_FLAGS}) for i in range(28)])
        return s,r
    def test_all(self):
        s,r=self.fixture();self.assertTrue(classify(s,r,"test")["all_source_property_probe_edges_passed"])
    def test_bad_restore(self):
        s,r=self.fixture();r["rows"][2]["restoredChannels"]=7;self.assertFalse(classify(s,r,"test")["all_source_property_probe_edges_passed"])
    def test_bad_other_slot(self):
        s,r=self.fixture();r["rows"][2]["otherSlotsUnchanged"]=False;self.assertEqual(classify(s,r,"test")["passed_edges"],27)
def main():
    p=argparse.ArgumentParser()
    for k in ("private","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();o=classify(json.loads(a.staging.read_text()),json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
    a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print("GT_ORIGINAL_ARRAY_MATERIAL_PROPERTY_GPU "+json.dumps(o,sort_keys=True))
    return 0 if o["environment_verified"] else 2
if __name__=="__main__":raise SystemExit(main())
