"""WM02 actual Android Unity compiler census of every paired original route.
31 separately isolated single-pass source programs and two same-DXC authored
controls. No keyword router selection, orphan pairing, game or production.
"""
import argparse,contextlib,copy,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_original_921_keyword_routes import shaderlab_layout
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from tools.white_mesh_batch import wm02_four_pass_unity_sample as sample4

layout=sample4.layout;sample=sample4.sample;cal=sample4.cal;shared=sample4.shared;tagged=sample4.tagged
samplerless=sample4.samplerless;diff=sample4.state_diff;detail=sample4.detail
tx=sample4.tx;pre=sample4.pre;need=sample4.need;load=sample4.load
PRIVATE=sample4.PRIVATE;PROJECT=sample4.PROJECT
STAGED="PREPARED_WM02_ALL31_ISOLATED_UNITY_ROUTES"
OBSERVED="OBSERVED_WM02_ALL31_ISOLATED_UNITY_ROUTES"
COUNTS=(8,13,8,2)
FIELDS=("properties_exact","state_type_exact_except_program_id","directives_exact","all_io_exact","interstage_compatible",
        "vertex_resource_names_types_exact","fragment_resource_names_types_exact","fragment_resource_shape_exact","fragment_calibrated_graph_exact")

def history():
    sample4.drift_history()
    p=load(Path("clients/WHITE_MESH/actual-48300805184.json"));s=p["stage_observation"];q=p["verify_observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48300805184,148292268242,"451bb1f56cb101c89912c98c82dc1d91c71f1ea0","success",8,21))
    need(p["cleanup_success"] and s["source_rehash_gate_passed"] and s["wm02_unity_sample_drift_mode"] and q["status"]==sample4.OBSERVED and q["wm02_historical_raw_drift_reproduced"] and q["wm02_resource_drift_measurement_complete"])
    d=q["wm02_pass_state_drift"];need(d["root_totals"]=={"gpuProgramID":4} and d["directive_exact_passes"]==4 and d["changed_directive_groups"]=={})
    rs=q["wm02_resource_drift_per_pass"];need(len(rs)==4 and q["wm02_metadata_graph_measurement_complete_passes"]==4)
    for i,r in enumerate(rs):
        need(r["metadata_measurement_complete"] and len(r["graph_comparisons"])==3)
        for g in r["graph_comparisons"]:
            z=g["hypotheses"]["shared_minus_one"]
            need(z["original_named_edges_exact"] and z["original_sampler_groups_exact"] and z["sentinel_graph_resolved"]==(1 if i==0 else 0)
                 and z["extended_metadata_map_exact"]==(i!=0) and not g["independently_calibrated_in_this_run"])
    return q

def isolated_shader(parsed,pi,ordinal,hlsl):
    before=layout.packed(layout.layout_snapshot(parsed))
    need(0<=pi<4 and 0<=ordinal<31 and len(parsed["m_SubShaders"])==1 and len(parsed["m_PropInfo"]["m_Props"])==16)
    p=copy.deepcopy(parsed)
    p["m_Name"]=f"Hidden/WM02/IsolatedRoute{ordinal}"
    sub=p["m_SubShaders"][0];sub["m_Passes"]=[sub["m_Passes"][pi]]
    rows=[dict(subshader=0,pass_=0,original_state=sub["m_Passes"][0]["m_State"])]
    rows[0]["pass"]=rows[0].pop("pass_")
    text,stats=shaderlab_layout(p,rows,expected_property_count=16)
    need(stats["original_authored_property_count"]==16 and stats["original_render_states_serialized"]==1 and text.count(sample4.MARKER)==1)
    raw=text.replace(sample4.MARKER,sample.program(hlsl)).encode()
    need(0<len(raw)<=32*1024**2 and layout.packed(layout.layout_snapshot(parsed))==before)
    return raw,layout.layout_snapshot(p)

def signature(path):
    v=sample.signature(read_reflection(path));b=path.read_bytes()
    return v|dict(sampled_pairs=cal.sampled_pairs(b),image_accesses=samplerless.image_accesses(b))

def prepare(parsed,pairs,orphans,tasks,pt,ot,results,dirs,temp,root,o,run):
    h=sample4.history()
    need(re.fullmatch(r"[0-9]+-[0-9]+",run) and not PRIVATE.exists() and not PROJECT.exists())
    for k in ("wm02_combined_pinned_pair_census","wm02_source_layout","wm02_source_route_classification","wm02_named_stage_census","wm02_named_pair_census"):need(o[k]==h[k])
    need(len(pt)==len(pairs)==31 and len(ot)==len(orphans)==8 and tuple(sum(x[0]==i for x in pt) for i in range(4))==COUNTS)
    PRIVATE.mkdir(mode=0o700);lanes=[]
    for j,(pi,v,f) in enumerate(pt):
        folder=root/"combined"/f"pair-{j:04d}"
        raw,snapshot=isolated_shader(parsed,pi,j,layout.read(folder/"combined.hlsl",32*1024**2).decode())
        (PRIVATE/f"lane-{j}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=j,kind="source",pass_ordinal=pi,name=snapshot["name"],sha=layout.digest(raw),expected=snapshot,
                          modules={str(m):signature(folder/(suffix+".spv")) for m,suffix in ((0,"vert"),(4,"frag"))}))
    for j,kind,raw,name in ((31,"calibration",cal.authored_shader("dxc"),"Hidden/WM01/BindingCalibration/dxc"),
                            (32,"shared",shared.source("dxc"),"Hidden/WM01/SharedSampler/dxc")):
        (PRIVATE/f"lane-{j}.shader").write_bytes(raw);lanes.append(dict(ordinal=j,kind=kind,name=name,sha=layout.digest(raw)))
    (PRIVATE/"packet.json").write_bytes(layout.packed(dict(schema=1,run=run,lanes=lanes)))
    editor=PROJECT/"Assets/Editor";editor.mkdir(parents=True)
    (editor/"Wm02AllRouteImport.cs").write_bytes(Path(__file__).with_name("Wm02AllRouteImport.cs").read_bytes())
    (PROJECT/"Packages").mkdir();(PROJECT/"Packages/manifest.json").write_text('{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}}\n')
    (PROJECT/"ProjectSettings").mkdir();(PROJECT/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    o.update(wm02_all31_stage_ready=True,wm02_all31_stage_run=run,wm02_all31_paired_lanes=31,wm02_all31_control_lanes=2,
             wm02_all31_pass_counts=list(COUNTS),wm02_all31_orphan_lanes_synthesized=0)

def stage(a,o):
    history();old=tx.identity_plan;captured={};extra={};base_extra={}
    def compose(*xs):
        sample4.prior.observe_composition(*xs);prepare(*xs,a.run_id)
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:sample4.prior.prior.observe(a,*xs,extra,composition_hook=compose))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_all31_stage_ready"])
        o.update(captured);o.update(extra);o.update(status=STAGED,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old

def observe_bundle(p,l,decoder,root):
    import UnityPy
    j=p["ordinal"];need(j==l["ordinal"] and p["sha"]==l["sourceSha"]==l["assetSha"] and l["bundleBuilt"] is True and l["imported"] is True and l["shaderError"] is False and l["errors"]==0)
    need(l["propertyCount"]==(16 if j<31 else 27))
    raw=layout.read(PRIVATE/f"lane-{j}.shader",32*1024**2);need(layout.digest(raw)==p["sha"])
    b=layout.read(PROJECT/f"ProbeResults/Private/{j}/wm02-lane-{j}",128*1024**2);need(layout.digest(b)==l["bundleSha"])
    trees=[obj.read_typetree() for obj in UnityPy.load(b).objects if obj.type.name=="Shader"]
    matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
    need(len(matches)==1 and list(matches[0]["platforms"])==[18])
    tree=matches[0];parsed=tree["m_ParsedForm"];passes=[x for sub in parsed["m_SubShaders"] for x in sub["m_Passes"]]
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==18];need(len(passes)==len(tables)==1)
    folder=root/str(j);folder.mkdir(mode=0o700)
    modules=sample.pass_modules(passes[0],tables[0],decoder,folder,binding_audit=True)
    need(bool(modules["0"]) and bool(modules["4"]))
    return layout.layout_snapshot(parsed),modules,cal.metadata_tables(passes[0],tables[0])

def calibrate_controls(lanes,editor,decoder,root):
    observed={}
    for j in (31,32):
        p,l=lanes[j],editor[j];need(p["kind"]==("calibration" if j==31 else "shared"))
        need(p["sha"]==layout.digest(cal.authored_shader("dxc") if j==31 else shared.source("dxc")))
        try:
            _,m,t=observe_bundle(p,l,decoder,root)
            result=cal.calibrate(t,m["4"]) if j==31 else shared.calibrate_control(t,m["4"])
            observed[p["kind"]]=result|dict(measurement_complete=True,bundle_built=True)
        except Exception as e:observed[p["kind"]]=dict(measurement_complete=False,bundle_built=l["bundleBuilt"],failure_type=type(e).__name__)
    normal=observed["calibration"];common=observed["shared"]
    gate=normal.get("measurement_complete") and tagged.MODE in normal.get("image_candidates",[]) and tagged.MODE in normal.get("sampler_candidates",[])
    gate=bool(gate and common.get("measurement_complete") and common.get("shared_sentinel_calibrated") and common.get("shared_sentinel")==-1)
    return observed,gate

def compare_route(p,l,decoder,root,controls,gate):
    r=dict(ordinal=p["ordinal"],pass_ordinal=p["pass_ordinal"],bundle_built=l["bundleBuilt"],measurement_complete=False)
    try:
        need(p["ordinal"]==l["ordinal"] and p["sha"]==l["sourceSha"]==l["assetSha"])
        if not l["bundleBuilt"]:
            r["compiler_rejection_observed"]=l["imported"] is True and l["shaderError"] is True and l["errors"]>0
            return r
        actual,modules,tables=observe_bundle(p,l,decoder,root)
        e=p["expected"];need(len(e["subshaders"])==len(actual["subshaders"])==1 and len(e["subshaders"][0]["passes"])==len(actual["subshaders"][0]["passes"])==1)
        es,as_=e["subshaders"][0],actual["subshaders"][0];ep,ap=es["passes"][0],as_["passes"][0]
        roots,leaves=diff.field_diffs(ep["state"],ap["state"])
        # Keep strict raw state comparison separate from the single measured ID field.
        state_exact=layout.packed(ep)==layout.packed(ap)
        ea={k:v for k,v in ep["state"].items() if k!="gpuProgramID"};aa={k:v for k,v in ap["state"].items() if k!="gpuProgramID"}
        header=all(e[k]==actual[k] for k in ("name","fallback","custom_editor")) and es["lod"]==as_["lod"] and layout.packed(es["tags"])==layout.packed(as_["tags"])
        r.update(properties_exact=layout.packed(e["properties"])==layout.packed(actual["properties"]),headers_exact=header,
                 state_type_raw_exact=state_exact,state_type_exact_except_program_id=ep["type"]==ap["type"] and layout.packed(ea)==layout.packed(aa),
                 directives_exact=diff.directive_diff(ep["state"],ap["state"])["exact"],state_root_differences=roots,state_leaf_differences=leaves)
        c=sample.compare_modules(p["modules"],modules);r.update(c)
        r["all_io_exact"]=all(c[k] for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact"))
        rr=detail.resource_details(p["modules"],modules)
        r["fragment_resource_shape_exact"]=all(x["kind_type_array_counts_exact"] for x in rr["4"])
        r["resource_multisets"]=rr
        comparisons=[]
        for table in tables:
            for m in modules["4"]:
                if gate:
                    try:
                        row=shared.check_table(table,m,p["modules"]["4"],controls["shared"])
                        # Independently recognize non-sampled direct accesses;
                        # do not permit shared sentinel to admit a direct fetch.
                        if not row["extended_metadata_map_exact"] or not row["original_named_edges_exact"]:
                            t=tagged.check_tagged_table(table,m,p["modules"]["4"])
                            if t["tagged_metadata_map_exact"] and t["original_named_sampler_edge_groups_exact"] and t["original_sample_instruction_multiplicities_exact"] and m["image_accesses"]["total"]==p["modules"]["4"]["image_accesses"]["total"]==0:
                                row=row|dict(extended_metadata_map_exact=True,original_named_edges_exact=True,tagged_path_exact=True)
                    except Exception as ex:row=dict(failure_type=type(ex).__name__)
                else:row=dict(calibration_unproved=True)
                comparisons.append(row)
        r["metadata_comparison_count"]=len(comparisons)
        r["fragment_calibrated_graph_exact"]=gate and bool(comparisons) and all(x.get("extended_metadata_map_exact") and x.get("original_named_edges_exact") for x in comparisons)
        r["measurement_complete"]=True
    except Exception as e:r.update(failure_type=type(e).__name__)
    return r

def summarize(rows):
    need(len(rows)==31 and [x["ordinal"] for x in rows]==list(range(31)) and tuple(sum(r["pass_ordinal"]==i for r in rows) for i in range(4))==COUNTS)
    def count(rs):
        return dict(observed=len(rs),bundle_built=sum(x.get("bundle_built") is True for x in rs),
                    measured=sum(x.get("measurement_complete") is True for x in rs),
                    compiler_rejections=sum(x.get("compiler_rejection_observed") is True for x in rs),
                    **{k:sum(x.get(k) is True for x in rs) for k in FIELDS},
                    all_structural_diagnostic=sum(all(x.get(k) is True for k in ("properties_exact","headers_exact","state_type_exact_except_program_id","directives_exact","all_io_exact","interstage_compatible","vertex_resource_names_types_exact","fragment_resource_shape_exact","fragment_calibrated_graph_exact")) for x in rs))
    return dict(total=count(rows),per_pass=[count([x for x in rows if x["pass_ordinal"]==i]) for i in range(4)],
                failed_ordinals=[r["ordinal"] for r in rows if not all(r.get(k) is True for k in ("measurement_complete","properties_exact","headers_exact","state_type_exact_except_program_id","directives_exact","all_io_exact","interstage_compatible","vertex_resource_names_types_exact","fragment_resource_shape_exact","fragment_calibrated_graph_exact"))],
                raw_state_exact=sum(r.get("state_type_raw_exact") is True for r in rows),
                metadata_comparisons=sum(r.get("metadata_comparison_count",0) for r in rows),
                failure_types=dict(Counter(r["failure_type"] for r in rows if "failure_type" in r)))

def verify(a,o):
    history();s=load(a.stage);need(s["status"]==STAGED and s["source_rehash_gate_passed"] and s["wm02_all31_stage_ready"] and s["wm02_all31_stage_run"]==a.run_id)
    pb=layout.read(PRIVATE/"packet.json",64*1024**2);p=json.loads(pb);lanes=p["lanes"]
    need(p["schema"]==1 and p["run"]==a.run_id and len(lanes)==33 and [x["ordinal"] for x in lanes]==list(range(33)))
    o["phase"]="actual_guarded_editor_receipt"
    for name in ("editor-output-private","method-entered"):need(layout.read(PRIVATE/name,128).decode().strip()==a.run_id)
    need(layout.read(PRIVATE/"editor-exit-code",32).decode().strip()=="0")
    receipt=load(PROJECT/"ProbeResults/build-safe.json");editor=receipt["lanes"]
    need(receipt["runId"]==a.run_id and receipt["packetSha"]==layout.digest(pb) and receipt["vulkanOnly"] and receipt["complete"] and len(editor)==33 and [x["ordinal"] for x in editor]==list(range(33)))
    o.update(editor_actual_complete=True,editor_vulkan_only=True,editor_batch_groups=receipt["batchGroups"],editor_fallback_groups=receipt["fallbackGroups"])
    with tempfile.TemporaryDirectory(prefix="wm02-all31-reflect-",dir=PRIVATE) as d:
        root=Path(d);o["phase"]="same_run_dxc_calibration"
        controls,gate=calibrate_controls(lanes,editor,a.decoder,root)
        o.update(wm02_same_run_dxc_calibration=controls,wm02_same_run_tagged_and_shared_sentinel_calibrated=gate)
        o["phase"]="all31_actual_route_census"
        rows=[compare_route(p,l,a.decoder,root,controls,gate) for p,l in zip(lanes[:31],editor[:31],strict=True)]
    q=summarize(rows);o.update(wm02_all31_census=q,wm02_all31_rows=[{k:v for k,v in r.items() if k!="resource_multisets"} for r in rows],
        wm02_all31_measurement_complete=q["total"]["measured"]+q["total"]["compiler_rejections"]==31,
        wm02_all31_structural_diagnostic_exact=q["total"]["all_structural_diagnostic"]==31,
        wm02_full_original_shader_recovered=False,wm02_engine_route_selection_verified=False,wm02_runtime_binding_verified=False,
        wm02_numeric_equivalence_verified=False,wm02_normalized_production_admission=False,status=OBSERVED,phase="complete")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","tool","stage","decoder","out"):p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:
            with (PRIVATE/"verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_ALL31_UNITY_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in (STAGED,OBSERVED) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_summary_does_not_promote_missing_or_mismatched_rows(self):
        rows=[];n=0
        for i,count in enumerate(COUNTS):
            for _ in range(count):
                rows.append(dict(ordinal=n,pass_ordinal=i,bundle_built=True,measurement_complete=True,headers_exact=True,**{k:True for k in FIELDS}));n+=1
        rows[3]["fragment_calibrated_graph_exact"]=False
        s=summarize(rows);self.assertEqual((s["total"]["observed"],s["total"]["all_structural_diagnostic"],s["failed_ordinals"]),(31,30,[3]))
        with self.assertRaises(ValueError):summarize(rows[:-1])
    def test_controls_dont_change_shader_state(self):
        self.assertEqual(len(cal.authored_shader("dxc").split(b"SamplerState ")),4)
        self.assertEqual(len(shared.source("dxc").split(b"SamplerState ")),3)
        self.assertNotEqual(cal.authored_shader("dxc"),shared.source("dxc"))
if __name__=="__main__":raise SystemExit(main())
