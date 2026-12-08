"""Independent finite count schema for original-derived editor API path census.
No original binding/coverage inference, no handles or payloads.
"""
import argparse,json,re,unittest
from pathlib import Path
FIELDS="""BIND_DYN_COUNT BIND_FIRST_NONZERO BIND_GRAPHICS BIND_HAS_DYN BIND_MULTI_SET BIND_OTHER BIND_SETS BIND_SET_COUNT BUF_BIND BUF_BIND_NONZERO BUF_BIND_OK BUF_CREATE BUF_CREATE_OK BUF_DESTROY BUF_PNEXT BUF_STORAGE BUF_UNIFORM CAPTURED_DIRECT CAPTURED_INDEXED CMD_ALLOC CMD_ALLOC_COUNT CMD_ALLOC_OK CMD_ALLOC_PNEXT CMD_ALLOC_SECONDARY CMD_BEGIN CMD_BEGIN_OK CMD_END CMD_END_OK CMD_FREE CMD_FREE_COUNT CMD_POOL_RESET CMD_POOL_RESET_OK CMD_RESET CMD_RESET_OK COPY_ARRAY COPY_BUFFER COPY_PNEXT COPY_ROWS DEVICE_CREATED DEVICE_DESTROYED DEVICE_IDLE DEVICE_IDLE_OK DRAW_DIRECT DRAW_INDEXED DRAW_INDEXED_INDIRECT DRAW_INDIRECT DSL_ARRAY_BINDINGS DSL_BINDINGS DSL_CREATE DSL_CREATE_OK DSL_DESTROY DSL_DYNAMIC_STORAGE DSL_DYNAMIC_UBO DSL_FLAGS DSL_MULTI_BINDINGS DSL_OTHER DSL_PNEXT DSL_STORAGE DSL_UBO EXECUTE_SECONDARY EXECUTE_SECONDARY_COUNT FILL_BUFFER FLUSH FLUSH_OK FLUSH_RANGES INVALIDATE INVALIDATE_OK INVALIDATE_RANGES MAP MAP_FLAGS MAP_NONZERO MAP_OK MAP_WHOLE MEM_ALLOC MEM_ALLOC_OK MEM_ALLOC_PNEXT MEM_FREE OVERSIZE PIPE_BIND_GRAPHICS PIPE_BIND_OTHER PL_CREATE PL_CREATE_OK PL_DESTROY PL_MULTI_SET PL_PNEXT PL_PUSH_RANGE POOL_CREATE POOL_CREATE_OK POOL_DESTROY POOL_FLAGS POOL_PNEXT POOL_RESET POOL_RESET_OK PUSH_CONSTANTS QUERY_BIND_DESCRIPTOR_BUFFERS QUERY_BIND_MEMORY2 QUERY_BIND_MEMORY2_KHR QUERY_BIND_SETS2 QUERY_BIND_SETS2_KHR QUERY_COPY_BUFFER2 QUERY_COPY_BUFFER2_KHR QUERY_CREATE_TEMPLATE QUERY_CREATE_TEMPLATE_KHR QUERY_DRAW_INDEXED_INDIRECT_COUNT QUERY_DRAW_INDEXED_INDIRECT_COUNT_KHR QUERY_GET_DESCRIPTOR QUERY_MAP2 QUERY_MAP2_KHR QUERY_PUSH_DESCRIPTOR QUERY_PUSH_TEMPLATE QUERY_SET_DESCRIPTOR_BUFFER_OFFSETS QUERY_SUBMIT2 QUERY_SUBMIT2_KHR QUERY_UNMAP2 QUERY_UNMAP2_KHR QUERY_UPDATE_TEMPLATE QUERY_UPDATE_TEMPLATE_KHR QUEUE_IDLE QUEUE_IDLE_OK RESET_FENCES RESET_FENCES_OK SET_ALLOC SET_ALLOC_COUNT SET_ALLOC_MULTI SET_ALLOC_OK SET_ALLOC_PNEXT SET_FREE SET_FREE_COUNT SET_FREE_OK SUBMIT SUBMIT_BATCH SUBMIT_CMD_COUNT SUBMIT_FENCE SUBMIT_MULTI_BATCH SUBMIT_MULTI_CMD SUBMIT_OK SUBMIT_PNEXT SUBMIT_SEMAPHORES UNMAP UPDATE UPDATE_BUFFER WAIT_FENCES WAIT_FENCES_OK WRITE_ARRAY WRITE_DYNAMIC_STORAGE WRITE_DYNAMIC_UBO WRITE_NONZERO_ARRAY WRITE_OTHER WRITE_PNEXT WRITE_ROWS WRITE_STORAGE WRITE_UBO""".split()
PAIRS="""MEM_ALLOC BUF_CREATE BUF_BIND MAP FLUSH INVALIDATE DSL_CREATE POOL_CREATE POOL_RESET SET_ALLOC SET_FREE PL_CREATE CMD_ALLOC CMD_RESET CMD_POOL_RESET CMD_END SUBMIT QUEUE_IDLE DEVICE_IDLE WAIT_FENCES RESET_FENCES CMD_BEGIN""".split()

def need(ok,why):
    if not ok:raise ValueError(why)
def parse(raw):
    need(0<len(raw)<=16384 and raw.endswith("\n"),"census_extent")
    lines=raw.splitlines()
    need(lines[0]=="GT_SH_API_CENSUS_V1" and lines[-1]=="END 1" and len(lines)==len(FIELDS)+2,"census_boundary")
    q={}
    for line,expected in zip(lines[1:-1],FIELDS,strict=True):
        m=re.fullmatch(r"([A-Z0-9_]+) ([0-9]{1,10})",line)
        need(m is not None and m[1]==expected and int(m[2])<=2147483647,"census_schema")
        q[expected]=int(m[2])
    return q
def check(q):
    need(set(q)==set(FIELDS) and all(type(v) is int and 0<=v<=2147483647 for v in q.values()),"count_schema")
    need(q["DEVICE_CREATED"]==q["DEVICE_DESTROYED"]==1 and q["OVERSIZE"]==0,"device_or_extent")
    need(all(q[k+"_OK"]<=q[k] for k in PAIRS),"result_partition")
    need(q["DSL_BINDINGS"]==sum(q["DSL_"+k] for k in ("UBO","DYNAMIC_UBO","STORAGE","DYNAMIC_STORAGE","OTHER")),"layout_partition")
    need(q["WRITE_ROWS"]==sum(q["WRITE_"+k] for k in ("UBO","DYNAMIC_UBO","STORAGE","DYNAMIC_STORAGE","OTHER")),"write_partition")
    need(q["BIND_SETS"]==q["BIND_GRAPHICS"]+q["BIND_OTHER"],"bind_partition")
    need(q["CAPTURED_DIRECT"]==0 and q["CAPTURED_INDEXED"]==9 and q["DRAW_INDEXED"]>=9,"capture_population")
    need(q["DSL_CREATE_OK"]>0 and q["POOL_CREATE_OK"]>0 and q["SET_ALLOC_OK"]>0 and q["BIND_GRAPHICS"]>0 and q["SUBMIT_OK"]>0,"graphics_api_population")
    for x,y in (("DSL_ARRAY_BINDINGS","DSL_BINDINGS"),("WRITE_ARRAY","WRITE_ROWS"),("WRITE_NONZERO_ARRAY","WRITE_ROWS"),("COPY_ARRAY","COPY_ROWS"),("WRITE_PNEXT","WRITE_ROWS"),("COPY_PNEXT","COPY_ROWS"),("BIND_HAS_DYN","BIND_SETS"),("BIND_FIRST_NONZERO","BIND_SETS"),("BIND_MULTI_SET","BIND_SETS"),("MAP_WHOLE","MAP"),("MAP_NONZERO","MAP"),("MAP_FLAGS","MAP"),("SUBMIT_MULTI_CMD","SUBMIT_BATCH"),("SUBMIT_SEMAPHORES","SUBMIT_BATCH"),("SUBMIT_PNEXT","SUBMIT_BATCH"),("SUBMIT_FENCE","SUBMIT"),("SUBMIT_MULTI_BATCH","SUBMIT")):
        need(q[x]<=q[y],"subset_partition")
    need(q["BIND_DYN_COUNT"]>=q["BIND_HAS_DYN"],"dynamic_partition")
    # API query counts are not invocation counts, and zero observations are not absence proof.
    return dict(scope="original_derived_isolated_unity_editor_core_api_path_census",
        core_api_metrics={k:v for k,v in q.items() if not k.startswith("QUERY_")},
        extension_or_newer_api_lookup_metrics={k:v for k,v in q.items() if k.startswith("QUERY_")},
        metric_count=len(q),direct_indexed_capture_replayed=True,process_lifetime_aggregate_only=True,
        query_counts_are_invocation_counts=False,zero_counts_prove_absence=False,
        complete_api_coverage_verified=False,original_runtime_binding_verified=False,
        original_runtime_descriptor_values_verified=False,original_binary_module_identity_verified=False,
        original_identifiers_exported=False,original_payload_exported=False,mapped_memory_bytes_read=False,
        production=False,device=False,XAPK=False)
def synthetic():
    q={k:0 for k in FIELDS}
    for k in ("DEVICE_CREATED","DEVICE_DESTROYED","DSL_CREATE","DSL_CREATE_OK","POOL_CREATE","POOL_CREATE_OK","SET_ALLOC","SET_ALLOC_OK","BIND_SETS","BIND_GRAPHICS","SUBMIT","SUBMIT_OK"):q[k]=1
    q["DRAW_INDEXED"]=q["CAPTURED_INDEXED"]=9
    return q
def encode(q):return "GT_SH_API_CENSUS_V1\n"+"".join(f"{k} {q[k]}\n" for k in FIELDS)+"END 1\n"
class Controls(unittest.TestCase):
    def test_exact(self):self.assertEqual(check(parse(encode(synthetic())))["metric_count"],len(FIELDS))
    def test_truncated(self):
        with self.assertRaises(ValueError):parse(encode(synthetic()).replace("END 1\n",""))
    def test_duplicate(self):
        with self.assertRaises(ValueError):parse(encode(synthetic()).replace("BEGIN","BEGIN")+"END 1\n")
    def test_extra_identifier(self):
        with self.assertRaises(ValueError):parse(encode(synthetic()).replace("END 1\n","RAW_HANDLE 1\nEND 1\n"))
    def test_overflow(self):
        with self.assertRaises(ValueError):parse(encode(synthetic()).replace("CAPTURED_INDEXED 9","CAPTURED_INDEXED 2147483648"))
    def alter(self,k,v):
        q=synthetic();q[k]=v
        with self.assertRaises(ValueError):check(q)
    def test_missing_capture(self):self.alter("CAPTURED_INDEXED",8)
    def test_no_draw(self):self.alter("DRAW_INDEXED",8)
    def test_wrong_results(self):self.alter("SUBMIT_OK",2)
    def test_wrong_layout_partition(self):self.alter("DSL_UBO",1)
    def test_wrong_write_partition(self):self.alter("WRITE_ROWS",1)
    def test_wrong_bind_partition(self):self.alter("BIND_OTHER",1)
    def test_truncated_population(self):self.alter("OVERSIZE",1)
    def test_second_device(self):self.alter("DEVICE_CREATED",2)
    def test_query_not_invocation(self):
        q=synthetic();q["QUERY_SUBMIT2"]=5;r=check(q)
        self.assertEqual(r["extension_or_newer_api_lookup_metrics"]["QUERY_SUBMIT2"],5)
        self.assertFalse(r["query_counts_are_invocation_counts"])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","live","abi","prior-abi","prior-memory","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_LIVE_API_CENSUS_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        f=a.private/"api-census.tsv";need(not (a.private/"api-census-error").exists() and f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=16384,"census_file")
        q=check(parse(f.read_text(encoding="ascii")))
        live=json.loads(a.live.read_text());abi=json.loads(a.abi.read_text());p=json.loads(a.prior_abi.read_text());m=json.loads(a.prior_memory.read_text())
        need(live["admitted_indexed_draws"]==live["captured_draw_commands"]==9 and live["validated_captured_stages"]==18 and live["window_states"]=={"admitted":6,"clear_draw_observed":0,"draw_shape_unproved":0},"capture_replay")
        need(p["run"]==48094819333 and p["conclusion"]=="success" and p["observed"]==abi and p["totals"]["coordinate_collision"]==14,"abi_replay")
        need(m["run"]==48107195865 and m["conclusion"]=="success" and m["observed"]["authored_coherent_host_bytes_verified"] and not m["original_binding_verified"],"memory_calibration")
        q.update(prior_abi_replayed_exact=True,prior_authored_memory_calibration_authenticated=True,validated_captured_stages=18,coordinate_collision_candidates=14)
        with a.out.open("x") as out:json.dump(q,out,sort_keys=True)
        print("GT_SH_LIVE_API_CENSUS "+json.dumps(q,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        msg=str(e);print("GT_SH_LIVE_API_CENSUS_INCONCLUSIVE="+(msg if re.fullmatch("[a-z_]{1,80}",msg) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()
