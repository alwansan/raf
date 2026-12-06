"""Calibrated static owner call paths and local/out-parameter provenance.
Neither declared lifecycle paths nor injected out declarations prove that
the original scene executes a method or provide the native result value.
"""
import argparse,contextlib,json,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_numeric_dependencies as prior
need=prior.need
FIXED={"owner_lifecycle_named_roots","owner_intra_type_declared_call_sites","owner_virtual_call_sites_unproved","owner_intra_type_admitted_call_sites",
    "owner_methods_with_declared_lifecycle_path","writer_methods_with_declared_lifecycle_path","setter_methods_with_declared_lifecycle_path",
    "writer_methods_lifecycle_roots","setter_methods_lifecycle_roots","numeric_setter_methods_distinct","writer_and_setter_methods_overlap",
    "writer_methods_called_from_owner","setter_methods_called_from_owner"}
LOCAL={"local_address_or_index_unproved","local_unique_store","local_exact_out_declaration","out_declaration_without_body","out_declaration_internal_call","out_virtual_dispatch_unproved"}|{"out_api_"+k for k in prior.API}
EXTENSIONS=FIXED|{p+k for p in ("setter_expr_","writer_expr_","return_expr_") for k in LOCAL}
BASE_PARSER=prior.parse_census
def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47638760455.json").read_text());o=r["observation"];q=o["dependency_census"]
    need(r["run_id"]==47638760455 and r["job_id"]==146048046060 and r["head_sha"]=="15273ea70f0355d807fc219649b4cc472aed96b5" and r["conclusion"]=="success")
    need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_DEPENDENCIES" and q["direct_fields_distinct"]==19 and q["writer_store_sites"]==71 and q["distinct_writer_methods"]==3 and q["callee_managed_body"]==7)
    need(q["setter_expr_roots"]==46 and q["setter_expr_bounded_stack_graph_complete"]==44 and q["writer_expr_bounded_stack_graph_complete"]==53 and q["return_expr_local_unexpanded"]==7)
    return o
def parse_census(s):
    old=prior.ALLOWED;prior.ALLOWED=old|EXTENSIONS
    try:q=BASE_PARSER(s)
    finally:prior.ALLOWED=old
    def n(k):return q.get(k,0)
    need(n("owner_intra_type_declared_call_sites")==n("owner_intra_type_admitted_call_sites")+n("owner_virtual_call_sites_unproved"))
    need(n("writer_methods_lifecycle_roots")<=n("writer_methods_with_declared_lifecycle_path")<=n("distinct_writer_methods"))
    need(n("setter_methods_lifecycle_roots")<=n("setter_methods_with_declared_lifecycle_path")<=n("numeric_setter_methods_distinct"))
    need(n("writer_and_setter_methods_overlap")<=min(n("distinct_writer_methods"),n("numeric_setter_methods_distinct")))
    need(n("owner_lifecycle_named_roots")<=n("owner_methods_with_declared_lifecycle_path"))
    need(n("writer_methods_called_from_owner")<=n("distinct_writer_methods") and n("setter_methods_called_from_owner")<=n("numeric_setter_methods_distinct"))
    for p in ("setter_expr_","writer_expr_","return_expr_"):
        need(sum(n(p+"out_api_"+k) for k in prior.API)==n(p+"local_exact_out_declaration"))
        need(n(p+"out_declaration_internal_call")<=n(p+"local_exact_out_declaration") and n(p+"out_declaration_without_body")<=n(p+"local_exact_out_declaration"))
    return q
def run(a,o):
    old=history();prev=prior.parse_census;prior.parse_census=parse_census
    try:prior.run(a,o)
    finally:prior.parse_census=prev
    need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_DEPENDENCIES" and o["numeric_groups"]==old["numeric_groups"])
    q=o["dependency_census"];baseline=old["dependency_census"]
    # Local expansion changes expression node counts, not setter/store/callee
    # identity or exact declaration counts.
    stable={k for k in prior.FIXED if not k.startswith(("setter_expr_","writer_expr_","return_expr_"))}|{"setter_expr_roots","writer_expr_roots","return_expr_roots"}|{"method_result_api_"+k for k in prior.API}
    need(all(q.get(k,0)==baseline.get(k,0) for k in stable))
    o["local_expansion_contrast"]={p:dict(prior_roots=baseline[p+"_expr_roots"],prior_complete=baseline.get(p+"_expr_bounded_stack_graph_complete",0),
        new_complete=q.get(p+"_expr_bounded_stack_graph_complete",0),exact_out_declaration=q.get(p+"_expr_local_exact_out_declaration",0),unique_store=q.get(p+"_expr_local_unique_store",0)) for p in ("setter","writer","return")}
    o.update(status="OBSERVED_SKYBOX_NUMERIC_STATIC_CALL_PATHS",phase="complete",actual_numeric_values_verified=False,original_runtime_reachability_verified=False,original_managed_execution_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_NUMERIC_CALL_PATHS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_CALL_PATHS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_path_bounds(self):
        q={"complete":1,"owner_lifecycle_named_roots":1,"owner_methods_with_declared_lifecycle_path":2,"owner_intra_type_declared_call_sites":1,"owner_intra_type_admitted_call_sites":1,"numeric_setter_methods_distinct":1,"setter_methods_with_declared_lifecycle_path":1,"setter_expr_roots":1,"setter_expr_local_exact_out_declaration":1,"setter_expr_out_api_other_managed":1}
        s="\n".join(k+"="+str(v) for k,v in q.items());self.assertEqual(parse_census(s),q)
        with self.assertRaises(ValueError):parse_census(s.replace("setter_methods_with_declared_lifecycle_path=1","setter_methods_with_declared_lifecycle_path=2"))
        with self.assertRaises(ValueError):parse_census(s.replace("setter_expr_out_api_other_managed=1","setter_expr_out_api_other_managed=0"))
if __name__=="__main__":raise SystemExit(main())
