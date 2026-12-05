"""Private source-only calibration of actual translated Pass0 route markers.

Rejoin the original 82-owner cohort independently of exporter GUIDs. Preserve
exact paired routes separately from vertexlight-projected candidates. Compile
unmodified combined pairs, then their diagnostic copies, and admit only the
exact original interface plus the single new marker location. No Unity,
production asset, original missing-fragment or runtime-route claim.
"""
import argparse,contextlib,gc,hashlib,json,re,tempfile,unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_ambient_input_audit as ambient
from tools.gt_full_b46_native_arrays import priority_translated_route_marker as marker
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import direct_array_orphan_candidate as orphan
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import shader_translation as tr
from tools.gt_full_b46_native_arrays import priority_native_engine_camera_gate as camera
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts import gt_zip2_payloads as zip2

BASE=ambient.BASE
need=direct.need
SUCCESS="OBSERVED_ORIGINAL_TRANSLATED_PASS0_MARKER_COMPILER_ABI"
FAILURES=frozenset(("marker_struct","marker_field_shape","marker_field_location","marker_unpinned_varying","marker_duplicate_field","marker_entrypoint","marker_argument_shape","marker_duplicate_argument","marker_entrypoint_reference","marker_mask","marker_collision","marker_location_budget","marker_vertex_result","marker_fragment_input","marker_fragment_argument","marker_position","marker_original_interface","marker_no_free_location","marker_fragment_result","marker_fragment_target","marker_interface_stages","marker_compiled_interface_drift","compile","validate","normalize","reflection_entry","source_pin_population","combined_source_pin_population","combined_source_pin_identity","combined_interface_struct_presence","combined_interface_struct_duplicate","marker_audit_original_interface","marker_audit_source_pins"))
def safe_failure(ex):
    if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and ex.args[0] in FAILURES:
        return ex.args[0]
    return "private_contract_unproved"

def load(name):
    return json.loads((BASE/name).read_text())

def prior():
    ambient.prior()
    x=load("priority-native-translated-route-marker-controls-actual-47544443941.json")
    q=x["observed"]
    need(x["actual_run"]==47544443941 and x["job_conclusion"]=="success" and x["host_controls_passed"]==9 and q["authored_masks"]==16 and q["paired_masks"]==q["projected_masks"]==8 and q["original_source_acquired"] is False,"marker_audit_prior_authored")
    a=load("priority-native-ambient-literal-route-actual-47540586691.json")
    o=a["observed"]
    need(a["actual_run"]==47540586691 and a["job_conclusion"]=="success" and o["source_unchanged"] is True and o["index_form_counts"]["literal_in_span"]==719 and o["pass0_original_stage_reports_complete"] is True and o["stage_counts"]=={"mapped":74} and o["program_states"]=={"roundtrip_vulkan11_valid":58},"marker_audit_prior_source")
    parts=camera.route_partition(load("priority-public-engine-route-probe-actual-47516486589.json"))
    expected={(1,m,parts[m]) for m in marker.MASKS}|{(0,m,"paired") for m in marker.PAIRED}
    actual={(1 if r["stage"]=="vertex" else 0,r["mask"],r["partition"]) for r in o["pass0_original_stage_reports"]}
    need(len(o["pass0_original_stage_reports"])==24 and actual==expected,"marker_audit_prior_population")
    return parts

def route_pairs(parsed,rows,pairs,codes,parts):
    pl,orphans,passes=abi.layout_records(parsed,rows,pairs)
    packet,_=keyword_routes(parsed,pl,orphans,passes)
    groups=candidate.exact_route_pairs(parsed,rows,pairs,packet)
    first=min(groups)
    need(len(groups)==4 and len(groups[first])==8 and sum(map(len,groups.values()))==33,"marker_audit_pair_scope")
    original=ambient.public_route_rows(parsed,rows,pairs,parts)
    used={k for v,f in pairs for k in (v,f)}
    missing=[k for k in rows if k not in used]
    need(len(missing)==8 and all(k[:2]==first and k[2]==1 for k in missing),"marker_audit_orphan_scope")
    routes={}
    def add(v,f,partition):
        mask,state=original[v]
        need(state==partition and mask not in routes,"marker_audit_mask_join")
        if partition=="paired":
            need(original[f]==(mask,"paired"),"marker_audit_paired_mask")
        else:
            need(original[f]==(mask&~8,"paired"),"marker_audit_projected_mask")
        routes[mask]=(v,f,partition)
    for v,f in groups[first]:add(v,f,"paired")
    meta=lambda k:json.loads(rows[k][0])
    for k in missing:
        state,v,f,bit=orphan.project(k,groups[first],meta,parsed["m_KeywordNames"])
        need(state=="vertexlight_projection_candidate" and bit=="VERTEXLIGHT_ON" and orphan.verify_varyings(codes[rows[k][2]],codes[rows[f][2]])>=0,"marker_audit_projection")
        add(k,f,"projected_candidate")
    need({m:r[2] for m,r in routes.items()}==parts,"marker_audit_route_population")
    return routes

def check_pair(body,original,mask,folder):
    spans,_=pin.combined_pin_spans(body,original)
    need(len(spans)==sum(map(len,original)),"marker_audit_source_pins")
    before=[]
    for stage in (1,0):
        _,iface,_=pin.compile_one(body,stage,folder,"base-"+str(stage))
        before.append(iface)
    need(set(before[0])==original[0] and set(before[1])==original[1] and all(before[0].get(k)==v for k,v in before[1].items()),"marker_audit_original_interface")
    changed,loc=marker.instrument(body,mask)
    after=[]
    for stage in (1,0):
        _,iface,_=pin.compile_one(changed,stage,folder,"marker-"+str(stage))
        after.append(iface)
    marker.check_interfaces(before,after,loc)
    return {"marker_location":loc,"vertex_original_locations":len(before[0]),"fragment_original_locations":len(before[1]),"original_interface_exact":True,"marker_extension_exact":True}

def actual(a,out):
    import UnityPy
    parts=prior();known=zip2.manifest(a.zip2)
    with tempfile.TemporaryDirectory(prefix="gt-original-translated-marker-private-",dir=a.out.parent) as tmp:
        root=Path(tmp)/"source"
        out["phase"]="authenticate_original_owners"
        acq=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in direct.OWNERS],byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355 and acq["file_sha256_and_size_verified"] is True,"marker_audit_source_acquisition")
        out["phase"]="source_renderer_material_shader_join"
        mats,slots,shaders,counts=ambient.source_graph(root,known)
        options=ambient.select_candidates(mats,slots,shaders)
        out.update(source_owners=82,source_materials=len(mats),source_slot_counts=dict(counts),weight_partition_candidates=len(options))
        matches=[]
        for sk,oa,ob in options:
            env=UnityPy.load(str(root/"Raft"/"Raft_Data"/sk[0]))
            obj=env.file.objects.get(sk[1])
            need(obj is not None and obj.type.name=="Shader","marker_audit_typed_shader")
            t=obj.read_typetree()
            try:
                sub,n,rows,codes,pairs=direct.program_inventory(t)
                if n==4 and len(rows)==74 and len(codes)==58 and len(pairs)==33 and sum(map(len,codes.values()))==249164:
                    tables=[abi.records(parts_) for platform,parts_ in abi.decoded_platforms(t) if platform==4]
                    need(len(tables)==1,"marker_audit_parameter_table")
                    matches.append((t["m_ParsedForm"],tables[0],rows,codes,pairs))
            except (ValueError,KeyError,TypeError,IndexError):pass
            del t,env;gc.collect()
        out["exact_program_population_candidates"]=len(matches)
        need(len(matches)==1,"marker_audit_source_cohort")
        parsed,table,rows,codes,pairs=matches[0]
        routes=route_pairs(parsed,rows,pairs,codes,parts)
        out["phase"]="regenerate_exact_original_programs"
        work=Path(tmp)/"programs";work.mkdir(mode=0o700)
        dirs={k:work/("program-%03d"%i) for i,k in enumerate(sorted(codes))}
        def one(k):
            d=dirs[k];d.mkdir(mode=0o700)
            need(hashlib.sha256(codes[k]).hexdigest()==k[1],"marker_audit_program_hash")
            return tr.state_of(abi.translate(codes[k],k[0],d),k,codes[k])
        with ThreadPoolExecutor(max_workers=2) as pool:states=Counter(pool.map(one,sorted(codes)))
        out["program_states"]=dict(states)
        need(states=={tr.STATES[0]:58},"marker_audit_translation")
        out["phase"]="instrument_actual_translated_pass0"
        cache={};reports=[];counts=Counter()
        for mask,(v,f,partition) in sorted(routes.items()):
            row={"mask":mask,"partition":partition,"state":"unproved"}
            try:
                _,body,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                with tempfile.TemporaryDirectory(prefix="pair-",dir=tmp) as folder:
                    row.update(check_pair(body,original,mask,Path(folder)))
                row["state"]="exact_original_interface_plus_marker"
            except Exception as ex:
                row["rejection"]=safe_failure(ex)
            reports.append(row);counts[row["state"]]+=1
        need(len(reports)==16 and {r["mask"] for r in reports}==marker.MASKS,"marker_audit_report_population")
        need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"marker_audit_source_rehash")
        out.update(status=SUCCESS if counts["exact_original_interface_plus_marker"]==16 else "OBSERVED_ORIGINAL_TRANSLATED_PASS0_MARKER_ABI_REJECTIONS",phase="complete",source_unchanged=True,source_shader_weight=5883,source_materials_selected=3,source_scene_owners_selected=2,route_reports=reports,route_counts=dict(counts),all_16_marker_interfaces_exact=counts["exact_original_interface_plus_marker"]==16,paired_exact=sum(r["state"]=="exact_original_interface_plus_marker" and r["partition"]=="paired" for r in reports),projected_candidate_exact=sum(r["state"]=="exact_original_interface_plus_marker" and r["partition"]=="projected_candidate" for r in reports))

class Controls(unittest.TestCase):
    def test_prior(self):
        self.assertEqual(prior(),{m:"paired" if m in marker.PAIRED else "projected_candidate" for m in marker.MASKS})
    def test_safe_rejection(self):
        self.assertEqual(safe_failure(ValueError("marker_fragment_input")),"marker_fragment_input")
        self.assertEqual(safe_failure(ValueError("marker_private_name_123")),"private_contract_unproved")
        self.assertEqual(safe_failure(RuntimeError("compile")),"private_contract_unproved")
    def test_compiler_adapter(self):
        # The authored pair uses the same pinned locations and both entries
        # expected by the genuine regenerated combined pair adapter.
        with tempfile.TemporaryDirectory(prefix="gt-marker-adapter-controls-") as folder:
            # The original pin scanner requires oN/vN names and exact structs.
            row=check_pair(marker.FIXTURE,({0,3},{3}),3,Path(folder))
        self.assertTrue(row["original_interface_exact"] and row["marker_extension_exact"])
        self.assertEqual(row["marker_location"],1)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--zip2",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_TRANSLATED_PASS0_MARKER_ABI",phase="start",original_identifiers_exported=False,original_payload_exported=False,original_fragment_identity_proven=False,original_runtime_keyword_route_verified=False,native_camera_marker_observed=False,production=False,device=False,XAPK=False)
    try:
        with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"marker_audit_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_TRANSLATED_ROUTE_MARKER "+json.dumps(out,sort_keys=True))
    return 0 if out.get("all_16_marker_interfaces_exact") is True else 2
if __name__=="__main__":raise SystemExit(main())
