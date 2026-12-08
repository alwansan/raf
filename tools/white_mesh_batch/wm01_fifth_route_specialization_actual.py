"""Independent actual case0 schema2 admission, scoped to observed stage programs.

Reuse exact verified raster/transport/catalog gates, never feed schema2 to the
legacy route classifier. Original module + selected entry + mapped SpecId/value
is a captured program identity, NOT equivalence of specialized executable code,
the original PC renderer, or the entire graphics pipeline.
"""
import argparse,json,unittest,collections
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_route_transport as transport
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_fifth_shader_raster as raster
from tools.white_mesh_batch import wm01_fifth_shader_scene_transaction as aba
from tools.white_mesh_batch import wm01_fifth_route_evidence as routes
from tools.white_mesh_batch import wm01_route_specialization_observer as spec
from tools.white_mesh_batch import wm01_route_specialization_vulkan_canary as canary
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as receipts
need=transport.need;load=transport.load;sha=transport.sha
HOST_PIN="cad4f1887387cad537effdb8497489432476b056"
TARGET=0
ARMS=("a0","b0","a1")

def history():
    previous=spec.history();canary.history()
    p=receipts.read(48084440372,HOST_PIN);q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["inherited_controls"],p["specialization_controls"],p["canary_controls"])==(48084440372,147540999946,"6ceee9f2511e842afac0cbae743c2e4d01b6c0e8","success",13,9,5,2))
    need(p["source_free"] is p["both_clean_exit"] is p["artifact"]["log_and_api_metadata_agree"] is True)
    need(q["status"]=="OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY" and q["phase"]=="complete")
    need((q["paired_frames"],q["physical_frames"],q["exact_expected_rgba_pixels"],q["marker_windows"],q["draw_records"],q["isolated_arms"])==(12,24,3072,12,6,3))
    need(q["real_vulkan"] is q["cpu_vulkan"] is q["authored_only"] is q["raw_module_pair_exact_all_arms"] is q["specialized_pair_a_rollback_exact"] is q["specialized_pair_b_distinct"] is q["mapped_values_and_offsets_exact"] is q["rollback_pixels_exact"] is q["unmapped_padding_not_exported"] is True)
    need(q["actual_guest"] is q["actual_original_specialization_observed"] is q["original_module_identity_verified"] is q["game_runtime"] is False)
    return previous["selected_route"]["views"]

def trace_preflight(files):
    # Preserve bounded diagnostics even when schema2 cannot admit a record.
    # Never serialize module hashes, values, IDs, offsets or trace contents.
    counts=collections.Counter();stage_counts=collections.Counter();draws=0
    for name,raw in files.items():
        if not name.endswith(".json"):continue
        d=json.loads(raw);need(d["schema"]==2);draws+=1
        for r in spec.old.reasons(d):counts[r]+=1
        for stage,ext in (("vertex","vert"),("fragment","frag")):
            n,rows=spec.mapped(d[stage+"_specialization"])
            if rows:stage_counts[stage+"_nonempty_records"]+=1
            stage_counts[stage+"_mapped_entries"]+=len(rows)
            if d["complete"]:
                declared=spec.scalar_spec_ids(files[name[:-5]+"."+ext+".spv"])
                stage_counts[stage+"_unknown_specid_entries"]+=sum(i not in declared for i,_,_ in rows)
                stage_counts[stage+"_width_mismatch_entries"]+=sum(i in declared and declared[i]!=len(b) for i,_,b in rows)
    return dict(draw_records=draws,reason_counts=dict(counts),specialization_census=dict(stage_counts))

def attribution(windows,index_count,specs,reverse,saved,expected):
    need(set(windows)==set(contract.MARKERS) and len(expected)==2)
    views=[]
    for i in range(2):
        found=[contract.isolate(windows,f"{a}v{i}",index_count) for a in ARMS]
        (a0,pa),(b,pb),(a1,pr)=found
        row=dict(view=i,baseline=a0,candidate=b,rollback=a1)
        # Exact previous draw/empty topology; schema2 may improve admission
        # only after independent program validation. Never force positive match.
        for k in ("baseline","candidate","rollback"):
            z=row[k];need(z["empty0_draws"]==z["empty1_draws"]==0 and z["draw_window_draws"]==z["repeat_window_draws"]==1)
            need(z["empty_windows_equal"] is True and z["draw_repeat_commands_equal"] is True)
        need(pb is not None and all(not x[1] for x in pb))
        row["candidate_route"]=routes.classify_pair(spec.raw_pair(pb),specs,reverse,saved)
        need(b==expected[i]["candidate"] and row["candidate_route"]==expected[i]["candidate_route"])
        row["candidate_unspecialized"]=True
        row["original_raw_pair_observed"]=pa is not None
        row["rollback_raw_pair_observed"]=pr is not None
        row["baseline_both_stages_specialized"]=pa is not None and all(bool(x[1]) for x in pa)
        row["rollback_both_stages_specialized"]=pr is not None and all(bool(x[1]) for x in pr)
        row["baseline_rollback_raw_pair_exact"]=pa is not None and pr is not None and spec.raw_pair(pa)==spec.raw_pair(pr)
        row["baseline_rollback_specialized_pair_exact"]=pa is not None and pa==pr
        row["baseline_rollback_mapping_exact"]=False
        row["baseline_rollback_full_draw_signature_exact"]=False
        if pa is not None and pr is not None:
            wa=windows[f"a0v{i}d"];wr=windows[f"a1v{i}d"]
            need(len(wa)==len(wr)==1)
            row["baseline_rollback_mapping_exact"]=wa[0][-1]==wr[0][-1]
            row["baseline_rollback_full_draw_signature_exact"]=wa==wr
        if pa is not None:
            # Catalog is B's complete raw module index, not an A specialization
            # catalog. Keep raw-match cardinality explicitly separate.
            row["baseline_raw_catalog_route"]=routes.classify_pair(spec.raw_pair(pa),specs,reverse,saved)
            row["baseline_candidate_raw_pair_equal"]=spec.raw_pair(pa)==spec.raw_pair(pb)
            row["baseline_candidate_specialized_pair_equal"]=pa==pb
        row["full_observed_program_aba"]=all(row[k] for k in ("baseline_both_stages_specialized","rollback_both_stages_specialized","baseline_rollback_raw_pair_exact","baseline_rollback_specialized_pair_exact","baseline_rollback_mapping_exact"))
        views.append(row)
    return dict(views=views,isolated_candidate_views=2,unique_candidate_key_views=sum(x["candidate_route"]["unique_candidate_key"] for x in views),full_observed_program_aba_views=sum(x["full_observed_program_aba"] for x in views),original_raw_pair_observed_views=sum(x["original_raw_pair_observed"] for x in views),original_both_stages_specialized_views=sum(x["baseline_both_stages_specialized"] for x in views))

def verify(a,o):
    expected=history();need(a.case_index==TARGET)
    verify_case(a,o,expected)

def verify_case(a,o,expected,extra_attribution=None):
    # The case0 entry point remains unchanged; extension callers must bind their
    # exact per-case history before using the same verified transport gates.
    need(type(a.case_index) is int and a.case_index in (0,1,2) and len(expected)==2)
    historical=transport.history()
    build=raster.runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    raster.bundle_gate(load(a.bundle_verify),a.run_id)
    need(a.layer.is_file() and not a.layer.is_symlink())
    layer_sha=sha(a.layer.read_bytes())
    o["phase"]="paired_transport"
    for root,arm in ((a.baseline,"baseline"),(a.observed,"observed")):
        transport.transport_gate(load(root/"guest-safe.json"),load(root/"boot-diagnostic-safe.json"),build,a.run_id,arm,layer_sha)
    for n in ("input.json","bundle","integrated-bundle","mesh-bundle","receipt.json","traced-raster.rgba"):
        need((a.baseline/n).read_bytes()==(a.observed/n).read_bytes())
    # Re-run the actual guest admission on the layer-off arm, including
    # expected packet, bundle hashes, geometry/material/slot observations.
    q={};raster.verify(SimpleNamespace(**dict(vars(a),guest=a.baseline)),q)
    need(q["views"]==historical["cases"][a.case_index]["views"] and q["status"]=="OBSERVED_FIFTH_SHADER_ANDROID_RASTER_ABA")
    r=load(a.baseline/"receipt.json");p=load(a.baseline/"input.json")
    raw=(a.baseline/"traced-raster.rgba").read_bytes()
    rows=contract.parity(r,load(a.observed/"receipt.json"),raw,(a.observed/"traced-raster.rgba").read_bytes())
    need(rows==q["views"])
    o.update(layer_off_on_frames_exact=48,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True,historical_raster_metrics_exact=True)
    o["phase"]="trace";need(transport.archive(a.baseline/"trace.tar")=={})
    files=transport.archive(a.observed/"trace.tar")
    o["phase"]="specialization_preflight";o.update(trace_preflight(files))
    o["phase"]="specialization_trace";windows=spec.windows(files)
    need(sum(map(len,windows.values()))==12 and len(windows)==24)
    o.update(marker_windows=24,physical_frames=96)
    o["phase"]="catalog"
    packet,ref=aba.reference(a);scene_packet=load(aba.ROOT/"input.json");editor=load(aba.ROOT/"receipt.json")
    need(scene_packet["run_id"]==editor["run_id"]==p["run_id"]==a.run_id and scene_packet["candidate_lanes"]==packet["lanes"])
    arm=editor["arms"][1];i=a.case_index;need(arm["name"]=="B" and p["case_index"]==i)
    z=arm["scenes"][i]
    need(z["bundle_sha256"]==p["arms"][1]["sha256"])
    objects,res=aba.baseline.open_bundle(a.baseline/"integrated-bundle",z)
    rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
    refs=rr[0].read_typetree()["m_Materials"];need(len(refs)==1)
    obj=res.ptr(rr[0],refs[0],"Material")
    _,_,_,sh=aba.material(res,obj,objects,scene_packet,arm,packet,ref,a.decoder)
    actual=routes.actual_catalog(sh.read_typetree(),packet,a.decoder)
    specs,reverse=routes.compare_catalogs(packet,ref,actual)
    need(len(specs)==564)
    o.update(catalog_keys=len(specs),distinct_module_pairs=len(reverse),ambiguous_module_pairs=sum(len(x)>1 for x in reverse.values()))
    o["phase"]="attribution"
    q=attribution(windows,p["index_count"],specs,reverse,set(p["arms"][1]["materials"][0]["keywords"]),expected)
    o.update(q)
    if extra_attribution is not None:
        o["raw_stage_catalog_census"]=extra_attribution(windows,p["index_count"],specs,reverse)
    o.update(status="OBSERVED_FIFTH_SPECIALIZATION_PROGRAM_CENSUS",phase="complete",actual_guest=True,original_specialization_capture_observed=q["original_both_stages_specialized_views"]>0,full_observed_program_aba_verified=q["full_observed_program_aba_views"]==2,original_specialized_machine_code_verified=False,full_pipeline_identity_verified=False,original_module_identity_verified=False,actual_engine_selected_module_pairs_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        # Synthetic signatures exercise only attribution, not actual Vulkan.
        specs={(0,0):dict(declared={"X"},full_key={"X"},diagnostic=True)}
        reverse={("cv","cf"):[(0,0)]};saved={"X"}
        w={m:[] for m in contract.MARKERS}
        expected=[]
        c=routes.classify_pair(("cv","cf"),specs,reverse,saved)
        for v in range(2):
            for a in ARMS:
                p=(("cv",()),("cf",())) if a=="b0" else (("ov",((7,"01000000"),)),("of",((11,"02000000"),)))
                raw=((0,()),(0,())) if a=="b0" else ((4,((7,0,"01000000"),)),(4,((11,0,"02000000"),)))
                sig=("draw_indexed",12,1,p,False,"[]",raw)
                for x in ("d","r"):w[f"{a}v{v}{x}"]=[sig]
            expected.append(dict(candidate=contract.isolate(w,f"b0v{v}",12)[0],candidate_route=c))
        return w,specs,reverse,saved,expected
    def test_full_specialized_aba(self):
        w,s,r,k,e=self.fixture();q=attribution(w,12,s,r,k,e)
        self.assertEqual(q["full_observed_program_aba_views"],2)
        self.assertEqual(q["original_both_stages_specialized_views"],2)
        self.assertEqual(q["unique_candidate_key_views"],2)
        self.assertFalse(q["views"][0]["baseline_raw_catalog_route"]["catalog_module_pair_matched"])
    def test_same_raw_different_specialization_not_aba(self):
        w,s,r,k,e=self.fixture()
        for x in ("d","r"):
            z=w[f"a1v0{x}"][0];w[f"a1v0{x}"]=[(*z[:3],(("ov",((7,"03000000"),)),z[3][1]),*z[4:])]
        q=attribution(w,12,s,r,k,e);self.assertEqual(q["full_observed_program_aba_views"],1)
        self.assertTrue(q["views"][0]["baseline_rollback_raw_pair_exact"])
        self.assertFalse(q["views"][0]["baseline_rollback_specialized_pair_exact"])
    def test_mapping_change_not_exact_aba(self):
        w,s,r,k,e=self.fixture()
        for x in ("d","r"):
            z=w[f"a1v0{x}"][0];w[f"a1v0{x}"]=[(*z[:-1],((8,((7,4,"01000000"),)),z[-1][1]))]
        q=attribution(w,12,s,r,k,e);self.assertEqual(q["full_observed_program_aba_views"],1)
        self.assertTrue(q["views"][0]["baseline_rollback_specialized_pair_exact"])
    def test_candidate_drift_rejected(self):
        w,s,r,k,e=self.fixture()
        for x in ("d","r"):
            z=w[f"b0v0{x}"][0];w[f"b0v0{x}"]=[(*z[:3],(("cv",((7,"01000000"),)),z[3][1]),*z[4:])]
        with self.assertRaises(ValueError):attribution(w,12,s,r,k,e)
    def test_unresolved_not_promoted(self):
        w,s,r,k,e=self.fixture()
        for x in ("d","r"):
            z=w[f"a0v0{x}"][0];w[f"a0v0{x}"]=[(*z[:3],None,*z[4:6])]
        q=attribution(w,12,s,r,k,e)
        self.assertEqual(q["full_observed_program_aba_views"],1)
        self.assertFalse(q["views"][0]["original_raw_pair_observed"])
    def test_repeat_drift_rejected(self):
        w,s,r,k,e=self.fixture();z=w["a0v0r"][0];w["a0v0r"]=[(*z[:5],"changed",z[-1])]
        with self.assertRaises(ValueError):attribution(w,12,s,r,k,e)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","verify"))
    for k in ("out","baseline","observed","bundle-verify","build","thread","apk","layer","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=a.case_index,actual_guest=False,original_specialization_capture_observed=False,full_observed_program_aba_verified=False,original_module_identity_verified=False,actual_engine_selected_module_pairs_verified=False,original_specialized_machine_code_verified=False,full_pipeline_identity_verified=False,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_FIFTH_SPECIALIZATION_ACTUAL_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:verify(a,o)
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SPECIALIZATION_ACTUAL "+json.dumps(o,sort_keys=True))
    if a.mode=="controls":return 0 if o["status"]=="AUTHORED_FIFTH_SPECIALIZATION_ACTUAL_CONTROLS" else 2
    return 0 if o["status"]=="OBSERVED_FIFTH_SPECIALIZATION_PROGRAM_CENSUS" and o["phase"]=="complete" and o["case_index"]==TARGET else 2
if __name__=="__main__":raise SystemExit(main())
