"""Strict ninth-capture count prefix. Never substitutes for destroy/lifetime proof."""
import argparse,json,re,unittest,tempfile
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_live_api_census.verify import FIELDS,PAIRS,need,synthetic,encode
from tools.gt_full_b46_native_arrays.sh_live_api_lifecycle.lifecycle import file_state,NAMES

def check_prefix(q):
    need(set(q)==set(FIELDS) and all(type(v) is int and 0<=v<=2147483647 for v in q.values()),"count_schema")
    need(q["DEVICE_CREATED"]==1 and q["DEVICE_DESTROYED"]==0 and q["OVERSIZE"]==0,"device_or_extent")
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
    return dict(scope="original_derived_isolated_unity_editor_api_capture_prefix",
        core_api_metrics={k:v for k,v in q.items() if not k.startswith("QUERY_")},
        extension_or_newer_api_lookup_metrics={k:v for k,v in q.items() if k.startswith("QUERY_")},
        metric_count=len(q),direct_indexed_capture_replayed=True,capture_prefix_aggregate_only=True,process_lifetime_aggregate_only=False,
        device_destroy_required_for_full_census=True,full_lifetime_census_verified=False,
        counter_snapshot_is_atomic_transaction=False,per_draw_api_attribution_verified=False,
        query_counts_are_invocation_counts=False,zero_counts_prove_absence=False,
        complete_api_coverage_verified=False,original_runtime_binding_verified=False,
        original_runtime_descriptor_values_verified=False,original_binary_module_identity_verified=False,
        original_identifiers_exported=False,original_payload_exported=False,mapped_memory_bytes_read=False,
        production=False,device=False,XAPK=False)

def read_prefix(root):
    marks={k:file_state(root/("api-life-"+k),True)[0] for k in NAMES}
    error=file_state(root/"api-census-error",True)[0]
    ss,snap=file_state(root/"api-life-capture9.tsv")
    fs,final=file_state(root/"api-census.tsv")
    need(marks["start"]=="valid" and marks["multiple"]=="absent" and error=="absent","device_or_error_marker")
    need(all(v!="invalid" for v in marks.values()) and fs!="invalid","invalid_lifecycle_file")
    need(marks["finish-failed"]=="absent" and marks["finish-inactive"]=="absent","finish_failure")
    need(ss=="valid","prefix_file")
    result=check_prefix(snap)
    need((fs=="valid")== (marks["finish-written"]=="valid"),"final_marker_consistency")
    need(marks["finish-enter"]=="valid" or fs=="absent","finish_entry_consistency")
    if final is not None:
        need(final["DEVICE_CREATED"]==1 and final["DEVICE_DESTROYED"]==1 and all(final[k]>=snap[k] for k in FIELDS),"later_count_monotonicity")
    result.update(lifecycle_markers=marks,final_file_state=fs,device_destroy_hook_observed=marks["finish-enter"]=="valid",
                  snapshot_boundary="ninth_successful_scoped_capture_after_command_recording_hook",
                  later_queue_submission_or_teardown_not_required_for_prefix=True,
                  ninth_capture_may_precede_submission=True)
    return result

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.q=synthetic();self.q["DEVICE_DESTROYED"]=0
        (self.root/"api-life-start").write_bytes(b"1")
    def write(self): (self.root/"api-life-capture9.tsv").write_text(encode(self.q))
    def test_prefix(self):
        self.write();r=read_prefix(self.root)
        self.assertTrue(r["capture_prefix_aggregate_only"]);self.assertFalse(r["full_lifetime_census_verified"])
        self.assertFalse(r["device_destroy_hook_observed"])
    def test_missing(self):
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_destroy_at_prefix(self):
        self.q["DEVICE_DESTROYED"]=1;self.write()
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_missing_draw(self):
        self.q["CAPTURED_INDEXED"]=8;self.write()
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_wrong_partition(self):
        self.q["WRITE_ROWS"]=1;self.write()
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_error_marker(self):
        self.write();(self.root/"api-census-error").write_bytes(b"1")
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_multiple(self):
        self.write();(self.root/"api-life-multiple").write_bytes(b"1")
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_invalid_start(self):
        self.write();(self.root/"api-life-start").write_bytes(b"bad")
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_final_inconsistent(self):
        self.write();(self.root/"api-life-finish-written").write_bytes(b"1")
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_later_destroy(self):
        self.write();self.q["DEVICE_DESTROYED"]=1
        (self.root/"api-census.tsv").write_text(encode(self.q))
        for k in ("finish-enter","finish-written"):(self.root/("api-life-"+k)).write_bytes(b"1")
        r=read_prefix(self.root);self.assertTrue(r["device_destroy_hook_observed"]);self.assertFalse(r["full_lifetime_census_verified"])
    def test_later_nonmonotonic(self):
        self.q["MEM_ALLOC"]=1;self.write();self.q["MEM_ALLOC"]=0;self.q["DEVICE_DESTROYED"]=1
        (self.root/"api-census.tsv").write_text(encode(self.q))
        for k in ("finish-enter","finish-written"):(self.root/("api-life-"+k)).write_bytes(b"1")
        with self.assertRaises(ValueError):read_prefix(self.root)
    def test_lookup_not_invocation(self):
        self.q["QUERY_SUBMIT2"]=2;self.write();r=read_prefix(self.root)
        self.assertEqual(r["extension_or_newer_api_lookup_metrics"]["QUERY_SUBMIT2"],2);self.assertFalse(r["query_counts_are_invocation_counts"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","live","abi","prior-abi","prior-memory","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_API_PREFIX_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=read_prefix(a.private)
        live=json.loads(a.live.read_text());abi=json.loads(a.abi.read_text());p=json.loads(a.prior_abi.read_text());m=json.loads(a.prior_memory.read_text())
        need(live["admitted_indexed_draws"]==live["captured_draw_commands"]==9 and live["validated_captured_stages"]==18 and live["window_states"]=={"admitted":6,"clear_draw_observed":0,"draw_shape_unproved":0},"capture_replay")
        need(p["run"]==48094819333 and p["conclusion"]=="success" and p["observed"]==abi and p["totals"]["coordinate_collision"]==14,"abi_replay")
        need(m["run"]==48107195865 and m["conclusion"]=="success" and m["observed"]["authored_coherent_host_bytes_verified"] and not m["original_binding_verified"],"memory_calibration")
        q.update(prior_abi_replayed_exact=True,prior_authored_memory_calibration_authenticated=True,validated_captured_stages=18,coordinate_collision_candidates=14)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_API_PREFIX "+json.dumps(q,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        msg=str(e);print("GT_SH_API_PREFIX_INCONCLUSIVE="+(msg if re.fullmatch("[a-z_]{1,80}",msg) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()
