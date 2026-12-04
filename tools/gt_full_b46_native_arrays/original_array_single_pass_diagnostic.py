"""Bounded safe evidence for missing private Unity result or preflight.

Never print compiler text, source identifiers, stack traces, private
paths or raw logs; report only fixed phase, compiler diagnostic IDs/counts.
"""
import argparse,json,os,re,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import original_array_single_pass_audit as original
PHASES=("entry","environment","queue","mesh","draw","complete")
def diagnostic(p,run,expected):
    counts=Counter();log_present=False
    for name in ("editor.log","editor-stdout.log"):
        f=p/name
        if not f.is_file():continue
        log_present=True
        if f.stat().st_size>128*1024*1024:return dict(private_log_present=True,private_log_oversize=True,compiler_error_counts={})
        with f.open(errors="replace") as fd:
            for line in fd:
                for code in re.findall(r"\berror\s+(CS[0-9]{4})\b",line):counts[code]+=1
    mark=p/"editor-output-private"
    return dict(private_log_present=log_present,private_log_oversize=False,editor_wrapper_entered=mark.is_file() and mark.stat().st_size<256 and mark.read_text().strip()==run,result_file_present=(p/expected).is_file(),compiler_error_counts=dict(sorted(counts.items())))
def preflight(p,run):
    d=diagnostic(p,run,"preflight-result.json");ok=False
    q=dict(status="INCONCLUSIVE_ORIGINAL_DRAW_PREFLIGHT",source_free=True,environment_verified=False,**d)
    if d["result_file_present"]:
        try:
            r=json.loads((p/"preflight-result.json").read_text())
            flags=("guardVerified","vulkan","queueExact","meshExact","drawExact","cleanup")
            need=r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"] in PHASES and all(type(r[k]) is bool for k in flags)
            need=need and all(type(r[k]) is int and 0<=r[k]<=lim for k,lim in (("frames",36),("sourceDrawCalls",18),("geometryViews",6),("colorViews",6)))
            if need:
                ok=all(r[k] for k in flags) and r["phase"]=="complete" and r["frames"]==36 and r["sourceDrawCalls"]==18 and r["geometryViews"]>0 and r["colorViews"]>0 and d["editor_wrapper_entered"] and not d["compiler_error_counts"]
                q.update(phase=r["phase"],flags={k:r[k] for k in flags},frames=r["frames"],source_draw_calls=r["sourceDrawCalls"],geometry_views=r["geometryViews"],color_views=r["colorViews"])
        except (ValueError,TypeError,KeyError,OSError):pass
    q.update(status="OBSERVED_ORIGINAL_DRAW_PREFLIGHT" if ok else q["status"],environment_verified=ok,original_payload_exported=False,production=False,device=False,XAPK=False)
    return q,ok
def actual(p,s,run):
    d=diagnostic(p,run,"gpu-result.json")
    try:
        if not d["result_file_present"]:raise ValueError("missing")
        o=original.classify(s,json.loads((p/"gpu-result.json").read_text()),run)
        o["private_editor_diagnostics"]=d
        return o,o["draw_observation_complete"]
    except (ValueError,KeyError,TypeError,OSError):
        return dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_SINGLE_PASS_DRAW_RESULT",environment_verified=False,draw_observation_complete=False,private_editor_diagnostics=d,original_payload_exported=False,production=False,device=False,XAPK=False),False
class Controls(unittest.TestCase):
    def test_missing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);q,ok=actual(p,{},"run");self.assertFalse(ok);self.assertFalse(q["private_editor_diagnostics"]["result_file_present"])
    def test_redaction(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/"editor.log").write_text("secret_file.cs(1): error CS0122: SECRET\nerror CS0122: SECRET\n")
            q=diagnostic(p,"run","gpu-result.json");self.assertEqual(q["compiler_error_counts"],{"CS0122":2});self.assertNotIn("SECRET",json.dumps(q))
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("preflight","actual"));a.add_argument("--private",type=Path,required=True);a.add_argument("--staging",type=Path);a.add_argument("--out",type=Path,required=True);p=a.parse_args()
    run=os.environ["GT_MIP_RUN_ID"]
    o,ok=preflight(p.private,run) if p.mode=="preflight" else actual(p.private,json.loads(p.staging.read_text()),run)
    p.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print(("GT_ORIGINAL_DRAW_PREFLIGHT " if p.mode=="preflight" else "GT_ORIGINAL_ARRAY_SINGLE_PASS_DRAW ")+json.dumps(o,sort_keys=True))
    return 0 if ok else 2
if __name__=="__main__":raise SystemExit(main())
