"""Fail-closed classifier for the source-free Unity mesh flag matrix."""
import argparse,json,os,re,unittest
from collections import Counter
from pathlib import Path
STATES={"exact","import_missing","layout_mismatch","bytes_mismatch","input_changed","managed_exception"}
def classify(raw,run,wrapper,child):
    out=dict(status="INCONCLUSIVE_AUTHORED_FLAGGED_MESH_IMPORT",source_free=True,actual_observed=False,production=False,device=False,XAPK=False)
    try:
        rows=raw["rows"];keys=[(x["dimension"],x["flag"]) for x in rows]
        if (type(rows) is not list or len(rows)>60 or len(set(keys))!=len(keys) or any(type(d) is not int or type(f) is not int or not 1<=d<=4 or not 1<=f<=15 for d,f in keys) or any(x["status"] not in STATES for x in rows) or raw["runId"]!=run or type(raw["baselines"]) is not int or not 0<=raw["baselines"]<=4):
            return out,False
        counts=Counter(x["status"] for x in rows)
        per_dimension=[dict(dimension=d,counts=dict(Counter(x["status"] for x in rows if x["dimension"]==d))) for d in range(1,5)]
        ok=wrapper and child and raw["guardVerified"] is True and raw["vulkan"] is True and raw["unityVersion"]=="2021.3.45f2" and raw["complete"] is True and raw["phase"]=="complete" and raw["baselines"]==4 and set(keys)=={(d,f) for d in range(1,5) for f in range(1,16)}
        out.update(status="OBSERVED_AUTHORED_FLAGGED_MESH_IMPORT_MATRIX" if ok else out["status"],actual_observed=ok,baseline_count=raw["baselines"],classified_rows=len(rows),counts=dict(counts),by_dimension=per_dimension,all_authored_imports_exact=bool(ok and counts["exact"]==60),original_mesh_import_verified=False,original_flag_semantics_verified=False)
        return out,bool(ok)
    except (KeyError,ValueError,TypeError,AttributeError):return out,False
class Controls(unittest.TestCase):
    def sample(self):
        return dict(runId="r",unityVersion="2021.3.45f2",guardVerified=True,vulkan=True,complete=True,phase="complete",baselines=4,rows=[dict(dimension=d,flag=f,status="exact") for d in range(1,5) for f in range(1,16)])
    def test_complete_and_mismatch(self):
        q=self.sample();q["rows"][0]["status"]="layout_mismatch";r,ok=classify(q,"r",True,True);self.assertTrue(ok);self.assertFalse(r["all_authored_imports_exact"]);self.assertEqual(r["counts"]["exact"],59)
    def test_duplicate_or_missing(self):
        q=self.sample();q["rows"][-1]=q["rows"][0];self.assertFalse(classify(q,"r",True,True)[1]);q=self.sample();q["rows"].pop();self.assertFalse(classify(q,"r",True,True)[1])
    def test_guard_and_child(self):
        q=self.sample();self.assertFalse(classify(q,"r",False,True)[1]);self.assertFalse(classify(q,"r",True,False)[1]);self.assertFalse(classify(q,"wrong",True,True)[1])
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--child",required=True);a=p.parse_args()
    run=os.environ["GT_MIP_RUN_ID"]
    try:raw=json.loads((a.private/"flagged-result.json").read_text())
    except (ValueError,OSError):raw={}
    try:wrapper=(a.private/"editor-output-private").read_text().strip()==run
    except OSError:wrapper=False
    r,ok=classify(raw,run,wrapper,a.child=="success")
    codes=Counter()
    for filename in ("editor.log","editor-stdout.log"):
        f=a.private/filename
        if f.is_file() and f.stat().st_size<=64*1024*1024:
            codes.update(re.findall(r"\berror (CS[0-9]{4})\b",f.read_text(errors="replace")))
    r.update(wrapper_entered=wrapper,compiler_error_counts=dict(codes),child_success=a.child=="success",result_present=bool(raw))
    if codes:r.update(actual_observed=False,status="INCONCLUSIVE_AUTHORED_FLAGGED_MESH_IMPORT");ok=False
    a.out.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_MESH_IMPORT "+json.dumps(r,sort_keys=True));return 0 if ok else 2
if __name__=="__main__":raise SystemExit(main())
