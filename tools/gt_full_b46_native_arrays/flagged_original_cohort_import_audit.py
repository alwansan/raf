"""Count-only validation for the remaining 127 original geometry import probes."""
import argparse,json,os,re,unittest
from pathlib import Path
from collections import Counter
STATES={"exact","import_missing","layout_mismatch","bytes_mismatch","input_changed","managed_exception","patch_rejected","not_reached"}
def classify(r,run,wrapper,child):
    o=dict(status="INCONCLUSIVE_FLAGGED_ORIGINAL_MESH_IMPORT",actual_observed=False,original_complete_mesh_import_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        rows=r["rows"]
        if type(rows) is not list or len(rows)>127 or [x["ordinal"] for x in rows]!=list(range(len(rows))) or any(type(x["flaggedChannels"]) is not int or not 1<=x["flaggedChannels"]<=14 or any(x[k] not in STATES for k in ("baseline","copy","flagged")) or (x["baseline"]!="exact" and (x["copy"]!="not_reached" or x["flagged"]!="not_reached")) or (x["copy"]!="exact" and x["flagged"]!="not_reached") for x in rows):
            return o,False
        ok=wrapper and child and r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["vulkan"] is True and r["complete"] is True and r["planUnchanged"] is True and r["phase"]=="complete" and len(rows)==127
        o.update(status="OBSERVED_FLAGGED_ORIGINAL_GEOMETRY_IMPORT" if ok else o["status"],actual_observed=bool(ok),remaining_cohort_meshes=len(rows),baseline_exact=sum(x["baseline"]=="exact" for x in rows),copy_exact=sum(x["copy"]=="exact" for x in rows),flagged_exact=sum(x["flagged"]=="exact" for x in rows),phase_counts={k:dict(Counter(x[k] for x in rows)) for k in ("baseline","copy","flagged")})
        o["all_reconstructed_original_geometry_imports_exact"]=bool(ok and o["flagged_exact"]==127)
        o.update(prior_representatives=3,cumulative_flagged_exact=3+o["flagged_exact"] if ok else None,full_cohort_reconstructed_geometry_import_exact=bool(ok and o["flagged_exact"]==127))
        return o,bool(ok)
    except (KeyError,ValueError,TypeError,AttributeError):return o,False
class Controls(unittest.TestCase):
    def sample(self):
        return dict(runId="r",unityVersion="2021.3.45f2",guardVerified=True,vulkan=True,complete=True,planUnchanged=True,phase="complete",rows=[dict(ordinal=i,flaggedChannels=1,baseline="exact",copy="exact",flagged="exact") for i in range(127)])
    def test_complete(self):
        o,ok=classify(self.sample(),"r",True,True);self.assertTrue(ok);self.assertTrue(o["all_reconstructed_original_geometry_imports_exact"]);self.assertEqual(o["cumulative_flagged_exact"],130);self.assertTrue(o["full_cohort_reconstructed_geometry_import_exact"])
    def test_reject_false_green(self):
        q=self.sample();q["rows"][0]["flagged"]="layout_mismatch";o,ok=classify(q,"r",True,True);self.assertTrue(ok);self.assertFalse(o["all_reconstructed_original_geometry_imports_exact"]);self.assertEqual(o["cumulative_flagged_exact"],129);self.assertFalse(o["full_cohort_reconstructed_geometry_import_exact"]);q["rows"][0]["baseline"]="layout_mismatch";self.assertFalse(classify(q,"r",True,True)[1])
        self.assertFalse(classify(self.sample(),"r",False,True)[1])
        q=self.sample();q["rows"].pop();self.assertFalse(classify(q,"r",True,True)[1]);q=self.sample();q["rows"][-1]=q["rows"][0];self.assertFalse(classify(q,"r",True,True)[1])
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--child",required=True);a=p.parse_args();run=os.environ["GT_MIP_RUN_ID"]
    try:r=json.loads((a.private/"original-flagged-result.json").read_text())
    except (OSError,ValueError):r={}
    try:wrapper=(a.private/"editor-output-private").read_text().strip()==run
    except OSError:wrapper=False
    o,ok=classify(r,run,wrapper,a.child=="success");codes=Counter()
    for name in ("editor.log","editor-stdout.log"):
        f=a.private/name
        if f.is_file() and f.stat().st_size<=64*1024*1024:codes.update(re.findall(r"\berror (CS[0-9]{4})\b",f.read_text(errors="replace")))
    if codes:o.update(actual_observed=False,status="INCONCLUSIVE_FLAGGED_ORIGINAL_MESH_IMPORT",all_reconstructed_original_geometry_imports_exact=False,full_cohort_reconstructed_geometry_import_exact=False,cumulative_flagged_exact=None);ok=False
    o.update(compiler_error_counts=dict(codes),wrapper_entered=wrapper,child_success=a.child=="success",result_present=bool(r))
    a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_ORIGINAL_COHORT_IMPORT "+json.dumps(o,sort_keys=True));return 0 if ok else 2
if __name__=="__main__":raise SystemExit(main())
