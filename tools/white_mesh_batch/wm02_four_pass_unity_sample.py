"""WM02 original four-pass Unity Android Vulkan import discriminator.
Use one deterministic exact source pair per pass (not material-selected).
Actual serialized properties, states and modules are measured independently.
No original source payload publication, runtime or production installation.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_original_921_keyword_routes import shaderlab_layout
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from tools.white_mesh_batch import wm02_combined_pinned_layout as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_multi_state_diff as state_diff
from tools.white_mesh_batch import wm01_direct_multi_unity_detail as detail
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal
from tools.white_mesh_batch import wm01_direct_multi_unity_samplerless as samplerless
from tools.white_mesh_batch import wm01_direct_multi_unity_tagged_binding as tagged
from tools.white_mesh_batch import wm01_direct_multi_unity_shared_sampler as shared

tx=prior.tx;pre=prior.pre;need=prior.need;load=prior.load
PRIVATE=Path("wm02-unity-private");PROJECT=Path("wm02-unity-project")
STAGED="PREPARED_WM02_FOUR_PASS_UNITY_SAMPLE"
OBSERVED="OBSERVED_WM02_FOUR_PASS_UNITY_SAMPLE"
MARKER="// Original stage programs attach here"

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48295603748.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48295603748,148274048820,"bb9abd0c474232e050b8d3342fc4a5c2bffb8aa8","success",4,17))
    need(p["cleanup_success"] and q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["wm02_combined_pairs_all_exact_interstage"] and q["wm02_combined_pairs_all_resource_names_types_exact"] and q["wm02_combined_pairs_all_location_shapes_exact"] and q["wm02_source_route_classification_complete"])
    c=q["wm02_combined_pinned_pair_census"];need(not c["failure_counts"] and all(v==31 for v in c["total"].values()))
    need(all(all(v==n for v in row.values()) for row,n in zip(c["per_pass"],(8,13,8,2),strict=True)))
    s=q["wm02_source_layout"];k=q["wm02_source_route_classification"]
    need(s["property_count"]==16 and s["pass_count"]==4 and s["header_exact"] and all(r["exact"] for r in s["pass_states"]) and s["profiles"]["strict"]["full_layout_exact"])
    need(k["keyword_registry_count"]==27 and k["totals"]["unambiguous_singleton_sets"]==31 and k["totals"]["orphan_only_sets"]==8 and k["totals"]["conflicting_pair_sets"]==0 and k["totals"]["paired_sets_with_orphans"]==0)
    return q

def drift_history():
    p=load(Path("clients/WHITE_MESH/actual-48298909273.json"));s=p["stage_observation"];q=p["verify_observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48298909273,148285615599,"4cf910aab9adae0aec73e53f8e07d34cbf28ab40","success",5,21))
    need(p["cleanup_success"] and s["status"]==STAGED and s["source_rehash_gate_passed"] and s["wm02_unity_sample_source_pairs"]==4)
    need(q["status"]==OBSERVED and q["editor_exit_zero"] and q["editor_bundle_success"] and q["actual_vulkan_serialization_observed"]
         and q["wm02_editor_method_marker_present"] and q["wm02_editor_wrapper_marker_present"] and q["wm02_editor_receipt_present"]
         and q["exact_property_rows"]==16 and q["exact_pass_lod_rows"]==4 and q["exact_pass_state_and_type_rows"]==0
         and q["pass_topology_exact"] and q["exact_shader_and_subshader_headers"] and not q["serialized_layout_exact"] and not q["wm02_four_sample_pairs_accepted"])
    need(q["wm02_unity_module_counts"]==dict(fragment_inputs_exact=4,fragment_outputs_exact=4,fragment_resource_names_types_exact=1,
         interstage_compatible=4,vertex_inputs_exact=4,vertex_outputs_exact=4,vertex_resource_names_types_exact=4))
    return q

def classify_state_drift(expected,actual):
    before,after=layout.packed(expected),layout.packed(actual)
    es,ass=expected["subshaders"],actual["subshaders"]
    need(len(es)==len(ass)==1 and len(es[0]["passes"])==len(ass[0]["passes"])==4)
    rows=[];roots=Counter();leaves=Counter();directives=Counter()
    for p,q in zip(es[0]["passes"],ass[0]["passes"],strict=True):
        r,l=state_diff.field_diffs(p["state"],q["state"])
        d=state_diff.directive_diff(p["state"],q["state"])
        roots.update(r);leaves.update(l);directives.update(d["changed_directive_groups"])
        rows.append(dict(pass_type_exact=p["type"]==q["type"],different_root_fields=r,different_leaf_categories=l,shaderlab_directives=d))
    need(layout.packed(expected)==before and layout.packed(actual)==after)
    return dict(per_pass=rows,root_totals=dict(roots),leaf_totals=dict(leaves),changed_directive_groups=dict(directives),
                comparable_passes=sum(r["shaderlab_directives"]["comparable"] for r in rows),
                directive_exact_passes=sum(r["shaderlab_directives"]["exact"] for r in rows),
                input_unchanged=True,normalized_admission=False,runtime_equivalence_verified=False)

def graph_comparison(table,module,expected):
    # This is a same-bundle metadata/SSA diagnostic. Existing tagged/sentinel
    # encodings are hypotheses here, not a newly calibrated compiler contract.
    # Every table/mapping must still match independently; no debug-name guess.
    modes={}
    for name,fn in (
        ("tagged",lambda:tagged.check_tagged_table(table,module,expected)),
        ("samplerless_minus_one",lambda:samplerless.check_table(table,module,expected,-1)),
        ("shared_minus_one",lambda:shared.check_table(table,module,expected,{"shared_sentinel_calibrated":False})),
    ):
        try:modes[name]=fn()
        except Exception as e:modes[name]=dict(measurement_unproved=True,failure_type=type(e).__name__)
    return dict(hypotheses=modes,metadata_rows=len(table),
                actual_sample_ops=module["sampled_pairs"]["total"],original_sample_ops=expected["sampled_pairs"]["total"],
                actual_unresolved_sample_ops=module["sampled_pairs"]["unknown"],original_unresolved_sample_ops=expected["sampled_pairs"]["unknown"],
                actual_direct_ops=module["image_accesses"]["total"],original_direct_ops=expected["image_accesses"]["total"],
                actual_unresolved_direct_ops=module["image_accesses"]["unknown"],original_unresolved_direct_ops=expected["image_accesses"]["unknown"],
                independently_calibrated_in_this_run=False,runtime_binding_verified=False)

def resource_drift(p,entries,expected,actual):
    r=dict(multisets=detail.resource_details(expected,actual),metadata_measurement_complete=False,graph_comparisons=[])
    try:
        tables=cal.metadata_tables(p,entries)
        need(bool(tables) and bool(actual["4"]))
        for t in tables:
            for m in actual["4"]:r["graph_comparisons"].append(graph_comparison(t,m,expected["4"]))
        r["metadata_measurement_complete"]=len(r["graph_comparisons"])==len(tables)*len(actual["4"])
    except Exception as e:r["metadata_failure_type"]=type(e).__name__
    return r

def select(pt):
    need(len(pt)==31 and [sum(t[0]==i for t in pt) for i in range(4)]==[8,13,8,2])
    return [next(j for j,t in enumerate(pt) if t[0]==i) for i in range(4)]

def assemble(base,programs):
    need(len(programs)==4 and base.count(MARKER)==4 and all(p.count("HLSLPROGRAM")==p.count("ENDHLSL")==1 for p in programs))
    parts=base.split(MARKER);out=parts[0]
    for program,tail in zip(programs,parts[1:],strict=True):out+=program+tail
    need(MARKER not in out and 0<len(out.encode())<=32*1024**2)
    return out.replace("// Private layout fragment. Attach recovered HLSL before import.","// Four exact source pair samples only; not complete original keyword routing.",1).encode()

def compare_layout(expected,actual):
    ep,ap=expected["properties"],actual["properties"]
    es,ass=expected["subshaders"],actual["subshaders"]
    need(len(ep)==16 and len(es)==1 and len(es[0]["passes"])==4)
    packed=layout.packed
    topology=len(es)==len(ass) and all(len(x["passes"])==len(y["passes"]) for x,y in zip(es,ass))
    rows=[(x,y) for a,b in zip(es,ass) for x,y in zip(a["passes"],b["passes"])]
    prop=sum(packed(x)==packed(y) for x,y in zip(ep,ap))
    lod=sum(x["state"]["m_LOD"]==y["state"]["m_LOD"] for x,y in rows)
    remainder=sum(packed({k:v for k,v in x["state"].items() if k!="m_LOD"})==packed({k:v for k,v in y["state"].items() if k!="m_LOD"}) for x,y in rows)
    state=sum(packed(x)==packed(y) for x,y in rows)
    header=topology and all(expected[k]==actual[k] for k in ("name","fallback","custom_editor")) and all(packed({k:v for k,v in x.items() if k!="passes"})==packed({k:v for k,v in y.items() if k!="passes"}) for x,y in zip(es,ass))
    return dict(imported_properties=len(ap),exact_property_rows=prop,imported_passes=sum(len(s["passes"]) for s in ass),pass_topology_exact=topology,
                exact_pass_lod_rows=lod,exact_pass_non_lod_state_rows=remainder,exact_pass_state_and_type_rows=state,exact_shader_and_subshader_headers=header,
                serialized_layout_exact=header and len(ap)==prop==16 and state==4)

def prepare(parsed,pairs,orphans,tasks,pt,ot,results,dirs,temp,root,o,run,*,drift=False):
    h=history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) and not PRIVATE.exists() and not PROJECT.exists())
    for k in ("wm02_combined_pinned_pair_census","wm02_source_layout","wm02_source_route_classification","wm02_named_stage_census","wm02_named_pair_census"):need(o[k]==h[k])
    chosen=select(pt);expected=[];programs=[]
    for j in chosen:
        folder=root/"combined"/f"pair-{j:04d}"
        text=layout.read(folder/"combined.hlsl",32*1024**2).decode()
        programs.append(sample.program(text))
        sig={}
        for m,s in ((0,"vert"),(4,"frag")):
            path=folder/(s+".spv");v=sample.signature(read_reflection(path))
            if drift:
                b=path.read_bytes();v.update(sampled_pairs=cal.sampled_pairs(b),image_accesses=samplerless.image_accesses(b))
            sig[str(m)]=v
        expected.append(sig)
    rows=[{"subshader":0,"pass":i,"original_state":p["m_State"]} for i,p in enumerate(parsed["m_SubShaders"][0]["m_Passes"])]
    base,stats=shaderlab_layout(parsed,rows,expected_property_count=16)
    need(stats["original_authored_property_count"]==16 and stats["original_render_states_serialized"]==4)
    snapshot=layout.layout_snapshot(parsed);raw=assemble(base,programs)
    PRIVATE.mkdir(mode=0o700);(PRIVATE/"candidate.shader").write_bytes(raw)
    (PRIVATE/"packet.json").write_bytes(layout.packed(dict(schema=1,run=run,candidate_sha=layout.digest(raw),expected=snapshot,modules=expected,drift_mode=drift)))
    editor=PROJECT/"Assets/Editor";editor.mkdir(parents=True)
    (editor/"Wm02FourPassImport.cs").write_bytes(Path(__file__).with_name("Wm02FourPassImport.cs").read_bytes())
    (PROJECT/"Packages").mkdir();(PROJECT/"Packages/manifest.json").write_text('{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}}\n')
    (PROJECT/"ProjectSettings").mkdir();(PROJECT/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    o.update(wm02_unity_sample_stage_ready=True,wm02_unity_sample_run_id=run,wm02_unity_sample_source_pairs=4,wm02_unity_sample_pass_counts=[1,1,1,1],wm02_unity_sample_material_route_selected=False,wm02_unity_sample_drift_mode=drift)

def stage(a,o):
    history();old=tx.identity_plan;captured={};extra={};base_extra={}
    def compose(*xs):
        prior.observe_composition(*xs);prepare(*xs,a.run_id,drift=a.drift)
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:prior.prior.observe(a,*xs,extra,composition_hook=compose))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_unity_sample_stage_ready"])
        o.update(captured);o.update(extra);o.update(status=STAGED,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old

def present_file(path):
    return path.is_file() and not path.is_symlink() and 0<path.stat().st_size

def verify(a,o):
    import UnityPy
    o["phase"]="history";history()
    o["phase"]="same_run_stage_receipt";q=load(a.stage)
    need(q["status"]==STAGED and q["source_rehash_gate_passed"] and q["wm02_unity_sample_stage_ready"] and q["wm02_unity_sample_run_id"]==a.run_id and q["wm02_unity_sample_source_pairs"]==4)
    o["phase"]="same_run_candidate_packet"
    raw=layout.read(PRIVATE/"candidate.shader",32*1024**2)
    pb=layout.read(PRIVATE/"packet.json",32*1024**2);packet=json.loads(pb)
    need(packet["schema"]==1 and packet["run"]==a.run_id and packet["candidate_sha"]==layout.digest(raw) and len(packet["modules"])==4 and packet["drift_mode"]==q["wm02_unity_sample_drift_mode"]==a.drift)
    o["phase"]="actual_guarded_editor_entry"
    marker=PRIVATE/"editor-output-private";exit_code=PRIVATE/"editor-exit-code"
    entered=PRIVATE/"method-entered";receipt_path=PROJECT/"ProbeResults/build-safe.json"
    o.update(wm02_editor_wrapper_marker_present=present_file(marker),wm02_editor_exit_marker_present=present_file(exit_code),
             wm02_editor_method_marker_present=present_file(entered),wm02_editor_receipt_present=present_file(receipt_path),
             wm02_editor_private_log_present=present_file(PRIVATE/"editor.log"),
             wm02_editor_private_stdout_present=present_file(PRIVATE/"editor-stdout.log"))
    if not o["wm02_editor_wrapper_marker_present"]:raise ValueError("wm02_editor_wrapper_not_observed")
    need(layout.read(marker,128).decode().strip()==a.run_id)
    o["phase"]="actual_guarded_editor_exit"
    if not o["wm02_editor_exit_marker_present"]:raise ValueError("wm02_editor_exit_not_observed")
    child=layout.read(exit_code,32).decode().strip()
    need(re.fullmatch(r"[0-9]{1,3}",child) is not None)
    o["editor_exit_zero"]=child=="0"
    o["phase"]="actual_editor_method_entry"
    if not o["wm02_editor_method_marker_present"]:raise ValueError("wm02_editor_method_not_observed")
    need(layout.read(entered,128).decode().strip()==a.run_id)
    o["phase"]="actual_editor_receipt"
    if not o["wm02_editor_receipt_present"]:raise ValueError("wm02_editor_receipt_not_observed")
    receipt=load(receipt_path)
    need(receipt["runId"]==a.run_id and receipt["candidateSha"]==layout.digest(raw) and receipt["packetSha"]==layout.digest(pb))
    o["phase"]="actual_imported_candidate_bytes"
    need(layout.read(PROJECT/"Assets/Wm02FourPass.shader",32*1024**2)==raw)
    o.update(editor_exit_zero=child=="0",editor_imported=receipt["imported"],editor_shader_has_error=receipt["shaderError"],
             editor_vulkan_only=receipt["vulkanOnly"],editor_property_count=receipt["propertyCount"],
             editor_phase=receipt["phase"] if receipt["phase"] in ("start","import","bundle","complete") else "other",editor_bundle_success=receipt["success"])
    # A genuine compiler rejection is an observation, never a passed import.
    if not receipt["success"]:
        need(receipt["vulkanOnly"] and receipt["imported"] and receipt["shaderError"] and child!="0")
        o.update(status=OBSERVED,phase="compiler_rejected",actual_vulkan_serialization_observed=False,wm02_four_sample_pairs_accepted=False)
        return
    need(child=="0" and receipt["imported"] and not receipt["shaderError"] and receipt["vulkanOnly"] and receipt["propertyCount"]==16)
    bundle=layout.read(PROJECT/"ProbeResults/Private/wm02-four-pass",64*1024**2)
    need(layout.digest(bundle)==receipt["bundleSha"])
    o["phase"]="actual_serialized_shader"
    matches=[]
    for obj in UnityPy.load(bundle).objects:
        if obj.type.name!="Shader":continue
        tree=obj.read_typetree()
        if tree["m_ParsedForm"]["m_Name"]==packet["expected"]["name"]:matches.append(tree)
    need(len(matches)==1 and list(matches[0]["platforms"])==[18])
    tree=matches[0];parsed=tree["m_ParsedForm"]
    actual_layout=layout.layout_snapshot(parsed)
    o.update(compare_layout(packet["expected"],actual_layout),actual_vulkan_serialization_observed=True,private_bundle_bytes=len(bundle))
    if a.drift:
        o["phase"]="actual_pass_state_difference_census"
        o["wm02_pass_state_drift"]=classify_state_drift(packet["expected"],actual_layout)
    o["phase"]="actual_compiled_modules"
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==18];need(len(tables)==1)
    passes=[p for s in parsed["m_SubShaders"] for p in s["m_Passes"]];need(len(passes)==4)
    rows=[];drifts=[]
    with tempfile.TemporaryDirectory(prefix="wm02-private-reflection-",dir=PRIVATE) as d:
        for i,p in enumerate(passes):
            folder=Path(d)/str(i);folder.mkdir(mode=0o700)
            try:
                modules=sample.pass_modules(p,tables[0],a.decoder,folder,binding_audit=a.drift)
                rows.append(sample.compare_modules(packet["modules"][i],modules))
            except Exception as e:
                rows.append(dict(module_comparison_unproved=True,failure_type=type(e).__name__))
                if a.drift:drifts.append(dict(module_comparison_unproved=True))
                continue
            if a.drift:
                try:drifts.append(resource_drift(p,tables[0],packet["modules"][i],modules))
                except Exception as e:drifts.append(dict(resource_comparison_unproved=True,failure_type=type(e).__name__))
    keys=("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact","interstage_compatible")
    if a.drift:
        o["phase"]="actual_resource_drift_reconciliation"
        h=drift_history()
        observed={k:sum(x.get(k) is True for x in rows) for k in keys}
        o["wm02_historical_raw_drift_reproduced"]=observed==h["wm02_unity_module_counts"] and all(o[k]==h[k] for k in ("exact_property_rows","exact_pass_lod_rows","exact_pass_non_lod_state_rows","exact_pass_state_and_type_rows","exact_shader_and_subshader_headers","serialized_layout_exact"))
        o["wm02_resource_drift_per_pass"]=drifts
        o["wm02_resource_drift_measurement_complete"]=len(drifts)==4 and all("multisets" in x for x in drifts)
        o["wm02_metadata_graph_measurement_complete_passes"]=sum(x.get("metadata_measurement_complete") is True for x in drifts)
        o["wm02_compiler_metadata_runtime_binding_verified"]=False
        need(o["wm02_historical_raw_drift_reproduced"] and o["wm02_resource_drift_measurement_complete"])
    o.update(wm02_unity_module_rows=rows,wm02_unity_module_counts={k:sum(x.get(k) is True for x in rows) for k in keys},
             wm02_four_sample_pairs_accepted=all(all(x.get(k) is True for k in keys) for x in rows),
             wm02_full_original_shader_recovered=False,status=OBSERVED,phase="complete")

def safe_failure(e):
    allowed={"wm02_editor_wrapper_not_observed","wm02_editor_exit_not_observed","wm02_editor_method_not_observed","wm02_editor_receipt_not_observed"}
    return str(e) if isinstance(e,ValueError) and str(e) in allowed else "private_failure"

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","tool","stage","decoder","out"):p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",required=True);p.add_argument("--drift",action="store_true");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False,wm02_full_original_shader_recovered=False,wm02_engine_route_selection_verified=False)
    try:
        if a.drift:drift_history()
        if a.mode=="stage":stage(a,o)
        else:
            with (PRIVATE/"verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=safe_failure(e))
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_FOUR_PASS_UNITY_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in (STAGED,OBSERVED) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_drift_history(self):drift_history()
    def test_metadata_hypothesis_not_runtime_admission(self):
        e={"descriptors":[],"sampled_pairs":{"total":0,"unknown":0,"pairs":[]},"image_accesses":{"total":0,"unknown":0,"rows":[]}}
        r=graph_comparison({},e,e)
        self.assertFalse(r["independently_calibrated_in_this_run"])
        self.assertFalse(r["runtime_binding_verified"])
        self.assertEqual(set(r["hypotheses"]),{"tagged","samplerless_minus_one","shared_minus_one"})
    def test_resource_name_drift_not_exact(self):
        x=[["separate_samplers","sampler_A","sampler",[],1]]
        y=[["separate_samplers","A","sampler",[],1]]
        q=detail.compare_resources(x,y)
        self.assertTrue(q["kind_type_array_counts_exact"])
        self.assertTrue(q["sampler_prefix_projection_exact"])
        self.assertFalse(q["exact"])
        self.assertFalse(q["resource_binding_equivalence_verified"])
    def test_missing_or_linked_marker(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"marker";self.assertFalse(present_file(p))
            p.write_text("fixture");self.assertTrue(present_file(p))
            q=p.with_name("linked");q.symlink_to(p);self.assertFalse(present_file(q))
            self.assertEqual(safe_failure(ValueError("wm02_editor_wrapper_not_observed")),"wm02_editor_wrapper_not_observed")
            self.assertEqual(safe_failure(ValueError("/private/path")),"private_failure")
    def test_selection(self):
        pt=[(i,n,n+1) for i,c in enumerate((8,13,8,2)) for n in range(c)]
        self.assertEqual(select(pt),[0,8,21,29])
        with self.assertRaises(ValueError):select(pt[:-1])
    def test_assemble(self):
        out=assemble(MARKER*4,["HLSLPROGRAM\nENDHLSL"]*4)
        self.assertNotIn(MARKER.encode(),out)
        with self.assertRaises(ValueError):assemble(MARKER*3,["HLSLPROGRAM\nENDHLSL"]*4)
    def test_state_drift_not_hidden(self):
        e=dict(name="a",properties=[dict(n=i) for i in range(16)],subshaders=[dict(lod=0,tags={},passes=[dict(type=0,state=dict(m_LOD=0,x=i)) for i in range(4)])],fallback="",custom_editor="")
        a=json.loads(json.dumps(e));a["subshaders"][0]["passes"][1]["state"]["x"]=9
        q=compare_layout(e,a);self.assertEqual((q["exact_property_rows"],q["exact_pass_non_lod_state_rows"],q["serialized_layout_exact"]),(16,3,False))
if __name__=="__main__":raise SystemExit(main())
