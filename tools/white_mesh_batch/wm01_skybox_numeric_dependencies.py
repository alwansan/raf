"""Static dependency census of exact source skybox numeric setter operands.

Reproduce all original setter sites and their typed operand classification,
then identify direct stores to exact fields and method result declarations.
Stack graphs are bounded to straight-line producers; no source code is
executed, no guessed runtime values, and no source identities exported.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_numeric_operands as prior
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric
need=numeric.need
API={"unresolved","math","color","vector_matrix","time","scene_engine_state","curve","random","other_unity","other_system","other_managed"}
EXPR={"budget","unresolved","numeric_literal","null","this","argument","local_unexpanded","static_field","instance_field","field_address","constructor","call","virtual_dispatch_unproved","unsupported","arithmetic","conversion","roots","bounded_stack_graph_complete"}|{"api_"+k for k in API}
FIXED={"complete","direct_field_setter_sites","method_result_setter_sites","method_result_identity_unproved","method_result_virtual_dispatch_unproved",
    "direct_fields_distinct","direct_fields_unique_definitions","direct_fields_with_observed_stores","direct_fields_total_store_sites","direct_fields_with_address_sites","field_address_sites",
    "writer_store_sites","writer_constructor_store_sites","writer_this_receiver_exact","distinct_writer_methods","distinct_writer_lifecycle_named_methods","distinct_writer_same_declaring_type_methods",
    "method_result_declarations_distinct","callee_declaration_not_found","callee_declaration_ambiguous","callee_declaration_exact","callee_no_managed_body","callee_managed_body",
    "callee_no_return_sites","callee_single_return_site","callee_multiple_return_sites"}
ALLOWED=FIXED|{"method_result_api_"+k for k in API}|{p+k for p in ("setter_expr_","writer_expr_","return_expr_") for k in EXPR}
def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47637966916.json").read_text());q=r["observation"]
    need(r["run_id"]==47637966916 and r["job_id"]==146045447551 and r["head_sha"]=="9c975ac01f558edffd40a77813148de7642e9c11" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SKYBOX_NUMERIC_FIELD_CANDIDATES" and q["distinct_direct_field_candidates"]==18 and q["distinct_fields_with_both_prefix_values"]==0 and q["full_script_layout_verified"] is False)
    return q
def parse_census(s):
    need(type(s) is str and 0<len(s)<=65536)
    q={}
    for line in s.splitlines():
        k,sep,v=line.partition("=")
        need(sep=="=" and k in ALLOWED and k not in q and re.fullmatch("[0-9]{1,9}",v));q[k]=int(v)
    need(q.get("complete")==1)
    def n(k):return q.get(k,0)
    need(n("direct_fields_unique_definitions")<=n("direct_fields_distinct")<=n("direct_field_setter_sites"))
    need(n("direct_fields_with_observed_stores")<=n("direct_fields_distinct") and n("direct_fields_with_address_sites")<=n("direct_fields_distinct"))
    need(n("direct_fields_total_store_sites")==n("writer_store_sites")==n("writer_expr_roots"))
    need(n("writer_this_receiver_exact")<=n("writer_store_sites") and n("writer_constructor_store_sites")<=n("writer_store_sites"))
    need(n("distinct_writer_lifecycle_named_methods")<=n("distinct_writer_methods")<=n("writer_store_sites") and n("distinct_writer_same_declaring_type_methods")<=n("distinct_writer_methods"))
    need(n("method_result_declarations_distinct")<=n("method_result_setter_sites") and n("method_result_virtual_dispatch_unproved")<=n("method_result_setter_sites"))
    need(sum(n("method_result_api_"+k) for k in API)==n("method_result_setter_sites"))
    need(n("callee_declaration_not_found")+n("callee_declaration_ambiguous")+n("callee_declaration_exact")==n("method_result_declarations_distinct"))
    need(n("callee_no_managed_body")+n("callee_managed_body")==n("callee_declaration_exact"))
    need(n("callee_no_return_sites")+n("callee_single_return_site")+n("callee_multiple_return_sites")==n("callee_managed_body"))
    need(n("return_expr_roots")>=n("callee_single_return_site")+2*n("callee_multiple_return_sites"))
    for p in ("setter_expr_","writer_expr_","return_expr_"):
        need(n(p+"bounded_stack_graph_complete")<=n(p+"roots"))
    return q
def run(a,o):
    old=history();details=[];private={};old_acquire=numeric.managed.acquire;old_parse=numeric.parse
    def acquire(manifest,root):
        paths,q=old_acquire(manifest,root);private["plan"]=root.parent/"events.tsv.deps.tsv";return paths,q
    def parse(raw,targets):
        numeric.parse=old_parse
        try:events,ds=prior.parse_details(raw,targets)
        finally:numeric.parse=parse
        details.extend(ds);private["census"]=parse_census(private["plan"].read_text());return events
    numeric.managed.acquire=acquire;numeric.parse=parse
    try:numeric.run(a,o)
    finally:numeric.managed.acquire=old_acquire;numeric.parse=old_parse
    need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_SETTERS" and o["numeric_groups"]==old["numeric_groups"])
    rows=[d for d in details if d["setter_kind"]=="global_numeric_or_other"]
    direct=[d for d in rows if d["kind"]=="direct_this_field"]
    method=[d for d in rows if d["kind"]=="method_result"]
    supported={prior.field_key(d) for d in direct if d["value_type"]==d["operand_type"] and d["value_type"] in prior.SUPPORTED}
    need(len(supported)==old["distinct_direct_field_candidates"])
    q=private["census"]
    need(q["setter_expr_roots"]==len(rows) and q["direct_field_setter_sites"]==len(direct) and q["method_result_setter_sites"]==len(method))
    need(q["direct_fields_distinct"]==len({(d["caller"],d["operand_name"],d["operand_type"]) for d in direct}))
    o["dependency_census"]=q
    o.update(status="OBSERVED_SKYBOX_NUMERIC_STATIC_DEPENDENCIES",phase="complete",actual_numeric_values_verified=False,original_managed_execution_verified=False,original_runtime_reachability_verified=False,full_script_layout_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_NUMERIC_DEPENDENCIES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_DEPENDENCIES" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_census_bounds(self):
        q={"complete":1,"direct_field_setter_sites":1,"direct_fields_distinct":1,"direct_fields_unique_definitions":1,"direct_fields_with_observed_stores":1,"direct_fields_total_store_sites":2,"writer_store_sites":2,"writer_expr_roots":2,"distinct_writer_methods":1}
        s="\n".join(k+"="+str(v) for k,v in q.items())
        self.assertEqual(parse_census(s),q)
        with self.assertRaises(ValueError):parse_census(s+"\nprivate_name=1")
        with self.assertRaises(ValueError):parse_census(s.replace("writer_store_sites=2","writer_store_sites=1"))
if __name__=="__main__":raise SystemExit(main())
