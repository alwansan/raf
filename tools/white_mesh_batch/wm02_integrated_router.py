"""WM02 four-pass integrated original-pair router discriminator.

Admit only the 31 exact source pairs, never a body for any of the 27 cover
extras or eight unpaired vertex keys. Exact serialized keyword population,
compiler callbacks, per-key module signatures and calibrated texture graph
are measured independently. Fixed axes and renamed diagnostic pass names
are explicitly not original engine-selection parity.
"""
import argparse,contextlib,copy,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_original_921_keyword_routes import shaderlab_layout
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,variant_key
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from tools.white_mesh_batch import wm02_keyword_cover as prior
from tools.white_mesh_batch import wm02_all31_unity_routes as isolated
from tools.white_mesh_batch import wm01_keyword_strip_probe as strip
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_shadow_default_routers as decoder

sample4=isolated.sample4;layout=isolated.layout;sample=isolated.sample
cal=isolated.cal;shared=isolated.shared;tagged=isolated.tagged
tx=prior.tx;pre=prior.pre;need=prior.need;load=prior.load
PRIVATE=isolated.PRIVATE;PROJECT=isolated.PROJECT
STAGED="PREPARED_WM02_EXACT_FOUR_PASS_ROUTER"
OBSERVED="OBSERVED_WM02_EXACT_FOUR_PASS_ROUTER"
COUNTS=(8,13,8,2);COVERS=(8,40,8,2)
NAME="Hidden/WM02/ExactFourPassDiagnostic"

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48304337863.json"));q=p["observation"];c=q["wm02_keyword_census"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48304337863,148304640393,"409d2b7e7322e7dfa6044b8da51ea9ba983311e6","success",4,16))
    need(p["cleanup_success"] and q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["wm02_keyword_projection_measurement_complete"] and q["wm02_source_material_keywords_rejoined"]==16)
    need(c["cover_complete"] and c["cover_paired_keys"]==31 and c["minimum_cover_total"]==58 and c["extra_neither_stage_total"]==27 and c["extra_cover_total"]==27 and c["exact_without_strip_passes"]==3 and c["orphan_vertex_total"]==8 and c["source_keyword_flag_counts"]=={"0":27})
    need(c["saved_union_axes"]==0 and c["materials"]==16 and c["source_slots"]==16718)
    need(tuple(x["minimum_cover"]["minimum_cartesian_superset"] for x in c["passes"])==COVERS)
    return c

def emit(names,flags,entries):
    keys=[k for k,_ in entries];need(len(keys)==len(set(keys))>0)
    groups,fixed,superset=prior.cover.plan(keys,flags)
    active=sorted(set().union(*keys)-fixed);need(len({k-fixed for k in keys})==len(keys))
    lines=["HLSLPROGRAM","#pragma target 5.0","#pragma only_renderers vulkan","#pragma use_dxc vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main"]
    lines.extend("#pragma "+("multi_compile_local" if b==1 else "multi_compile")+" "+("__ " if blank else "")+" ".join(names[i] for i in g) for g,blank,b in groups)
    for j,(k,body) in enumerate(entries):
        need(0<len(body)<=16*1024**2 and "#pragma" not in body and "ENDHLSL" not in body)
        cond=" && ".join(("defined(" if i in k else "!defined(")+names[i]+")" for i in active) or "1"
        lines.extend([("#if " if j==0 else "#elif ")+cond,body])
    lines.extend(["#else","#error wm02_unmapped_original_keyword_set","#endif","ENDHLSL"])
    return "\n".join(lines),fixed,superset,active

def mode(p):
    rows=[v for k,v in p["m_State"]["m_Tags"]["tags"] if k.casefold()=="lightmode"]
    need(len(rows)<=1)
    if not rows:return "Normal"
    modes={x.casefold():x for x in ("ForwardBase","ForwardAdd","Deferred","ShadowCaster","Meta","Vertex","VertexLM","VertexLMRGBM","PrepassBase","PrepassFinal","MotionVectors","ScriptableRenderPipeline","ScriptableRenderPipelineDefaultUnlit")}
    if rows[0].casefold()=="always":return "Normal"
    need(rows[0].casefold() in modes)
    return modes[rows[0].casefold()]

def prepare(parsed,pairs,orphans,tasks,pt,ot,results,dirs,temp,root,o,run):
    historical=history();h=sample4.history()
    for k in ("wm02_combined_pinned_pair_census","wm02_source_layout","wm02_source_route_classification","wm02_named_stage_census","wm02_named_pair_census"):need(o[k]==h[k])
    need(len(pt)==len(pairs)==31 and len(ot)==len(orphans)==8 and not PRIVATE.exists() and not PROJECT.exists() and re.fullmatch(r"[0-9]+-[0-9]+",run))
    names,flags,domains=prior.domains(parsed,pairs,orphans)
    p=copy.deepcopy(parsed);p["m_Name"]=NAME
    lanes=[];programs=[]
    original=layout.packed(layout.layout_snapshot(parsed))
    for pi,(v,f) in enumerate(domains):
        indices=[j for j,x in enumerate(pt) if x[0]==pi];need(len(indices)==COUNTS[pi])
        entries=[];variants=[]
        for j in indices:
            row=pairs[j];need(row["pass"]==pi)
            vs=row["vs"]
            key=frozenset(prior.route.keyword_key((vs["player_bucket"],variant_key(vs["original_variant_metadata"])),len(names)))
            folder=root/"combined"/f"pair-{j:04d}"
            entries.append((key,layout.read(folder/"combined.hlsl",16*1024**2).decode()))
            variants.append((key,{str(m):isolated.signature(folder/(suffix+".spv")) for m,suffix in ((0,"vert"),(4,"frag"))}))
        need({k for k,_ in entries}==v&f)
        need(prior.cover.compare(v&f,v,f,flags)==historical["passes"][pi]["minimum_cover"])
        program,fixed,superset,active=emit(names,flags,entries)
        need(len(superset)==COVERS[pi] and len(superset-(v&f))==(27 if pi==1 else 0)
             and not (superset-(v&f))&(v|f))
        pas=p["m_SubShaders"][0]["m_Passes"][pi];pass_name=f"WM02_PASS_{pi}";pas["m_State"]["m_Name"]=pass_name
        lanes.append(dict(ordinal=pi,mode=mode(pas),pass_name=pass_name,fixed_names=sorted(names[i] for i in fixed),
            keywords=[dict(name=names[i],flag=flags[i]) for i in active],
            variants=[dict(keywords=sorted(names[i] for i in k-fixed),modules=m) for k,m in variants],
            candidate_keys=[dict(keywords=sorted(names[i] for i in k-fixed)) for k in sorted(superset,key=lambda k:tuple(sorted(k)))]))
        programs.append(program)
    states=[dict(subshader=0,**{"pass":i},original_state=pa["m_State"]) for i,pa in enumerate(p["m_SubShaders"][0]["m_Passes"])]
    text,stat=shaderlab_layout(p,states,expected_property_count=16)
    need(stat["original_render_states_serialized"]==4 and stat["original_authored_property_count"]==16)
    raw=sample4.assemble(text,programs)
    need(layout.packed(layout.layout_snapshot(parsed))==original and raw.count(b"#error wm02_unmapped_original_keyword_set")==4)
    PRIVATE.mkdir(mode=0o700);(PRIVATE/"candidate.shader").write_bytes(raw)
    controls=[]
    for i,kind,data,name in ((0,"calibration",cal.authored_shader("dxc"),"Hidden/WM01/BindingCalibration/dxc"),(1,"shared",shared.source("dxc"),"Hidden/WM01/SharedSampler/dxc")):
        (PRIVATE/f"control{i}.shader").write_bytes(data)
        controls.append(dict(ordinal=i,kind=kind,name=name,compiler="dxc",sha256=layout.digest(data)))
    packet=dict(schema=1,run_id=run,name=NAME,sha256=layout.digest(raw),lanes=lanes,controls=controls,expected=layout.layout_snapshot(p),
        original_keyword_registry=[dict(name=n,flag=f) for n,f in zip(names,flags,strict=True)])
    (PRIVATE/"input.json").write_bytes(layout.packed(packet))
    editor=PROJECT/"Assets/Editor";editor.mkdir(parents=True)
    (editor/"Wm02IntegratedOriginalBuild.cs").write_bytes(Path(__file__).with_name("Wm02IntegratedOriginalBuild.cs").read_bytes())
    (PROJECT/"Packages").mkdir();(PROJECT/"Packages/manifest.json").write_text('{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}}\n')
    (PROJECT/"ProjectSettings").mkdir();(PROJECT/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    o.update(wm02_router_stage_ready=True,wm02_router_stage_run=run,wm02_router_exact_source_pairs=31,
        wm02_router_declared_cover=58,wm02_router_unassigned_cover_extras=27,wm02_router_orphan_pairs_synthesized=0,
        wm02_router_fixed_axes_counts=[len(x["fixed_names"]) for x in lanes],wm02_router_diagnostic_pass_names=True)

def stage(a,o):
    history();old=tx.identity_plan;captured={};extra={};base_extra={}
    def compose(*xs):
        sample4.prior.observe_composition(*xs);prepare(*xs,a.run_id)
    def hook(cfg,src,chosen):
        result=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:sample4.prior.prior.observe(a,*xs,extra,composition_hook=compose))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return result
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_router_stage_ready"])
        o.update(captured);o.update(extra);o.update(status=STAGED,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old

def load_shader(data,name):
    import UnityPy
    hits=[obj.read_typetree() for obj in UnityPy.load(data).objects if obj.type.name=="Shader"]
    hits=[t for t in hits if t["m_ParsedForm"]["m_Name"]==name];need(len(hits)==1 and list(hits[0]["platforms"])==[18])
    t=hits[0];tables=[records(parts) for platform,parts in decoded_platforms(t) if platform==18];need(len(tables)==1)
    return t["m_ParsedForm"],tables[0]

def same_run_controls(packet,receipt,smol,tmp):
    observed={}
    need(len(packet["controls"])==len(receipt["controls"])==2)
    for i,(p,b) in enumerate(zip(packet["controls"],receipt["controls"],strict=True)):
        data=cal.authored_shader("dxc") if i==0 else shared.source("dxc")
        need(p["ordinal"]==b["ordinal"]==i and b["built"] and b["compiler_errors"]==0 and p["sha256"]==layout.digest(data)==layout.digest(layout.read(PRIVATE/f"control{i}.shader",32*1024**2)))
        raw=layout.read(PRIVATE/f"controlbundle{i}"/"wm02-control",128*1024**2);need(layout.digest(raw)==b["bundle_sha256"])
        z,entries=load_shader(raw,p["name"])
        passes=[x for s in z["m_SubShaders"] for x in s["m_Passes"]];need(len(passes)==1)
        folder=tmp/f"control{i}";folder.mkdir(mode=0o700)
        m=sample.pass_modules(passes[0],entries,smol,folder,binding_audit=True)
        t=cal.metadata_tables(passes[0],entries)
        observed[p["kind"]]=cal.calibrate(t,m["4"]) if i==0 else shared.calibrate_control(t,m["4"])
    n=observed["calibration"];s=observed["shared"]
    need(n["image_candidates"]==n["sampler_candidates"]==[tagged.MODE] and s["shared_sentinel_calibrated"] and s["shared_sentinel"]==-1)
    return observed

def tables_by_key(p,names,entries):
    prog=p["progFragment"];rows=stage_variants(prog)
    if not rows:prog=p["progVertex"];rows=stage_variants(prog)
    registry=original_name_registry(p["m_NameIndices"]);indices=prog.get("m_ParameterBlobIndices",[]);result={}
    need(0<len(rows)<=240)
    for bucket,ordinal,row in rows:
        overrides=[]
        if bucket is not None and indices:
            ix=indices[bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
            d={};parse_parameter_blob(entries[ix][1],private_layout=d);overrides=d["resources"]
        elif row.get("m_Parameters"):raise ValueError("inline_parameter_schema")
        k=next(iter(base.lookup([(bucket,ordinal,row)],names,entries)))
        result.setdefault(k,[]).append(cal.texture_rows(prog["m_CommonParameters"],registry,overrides))
    return result

def normalize(lane,m):
    result={}
    for k,idx in m.items():result.setdefault(strip.projected(lane,k),set()).update(idx)
    return result

def compare_keys(lane,actual,flags):
    want={frozenset(x["keywords"]) for x in lane["variants"]}
    used={x["name"]:x["flag"] for x in lane["keywords"]}
    return dict(expected=len(want),actual=len(actual),exact_matches=len(want&set(actual)),missing=len(want-set(actual)),
        unexpected=len(set(actual)-want),missing_declared_flags=sum(k not in flags for k in used),
        flag_mismatches=sum(k in flags and flags[k]!=b for k,b in used.items()))

def measure_pass(p,lane,names,flags,entries,tmp,cache,smol,controls):
    vs=base.lookup(stage_variants(p["progVertex"]),names,entries);fs=base.lookup(stage_variants(p["progFragment"]),names,entries)
    combined=not bool(fs)
    if combined:fs=vs
    vs,fs=normalize(lane,vs),normalize(lane,fs)
    want={frozenset(x["keywords"]):x["modules"] for x in lane["variants"]};tables=tables_by_key(p,names,entries)
    by_key={}
    for k,t in tables.items():by_key.setdefault(strip.projected(lane,k),[]).extend(t)
    row=dict(vertex_keys=compare_keys(lane,vs,flags),fragment_keys=compare_keys(lane,fs,flags),
             combined_fragment_table=combined,metadata_missing=len(want.keys()-by_key.keys()),metadata_unexpected=len(by_key.keys()-want.keys()))
    counts=Counter();failed=[]
    for j,(k,e) in enumerate(want.items()):
        if k not in vs or k not in fs:failed.append(j);continue
        try:
            m=decoder.decode(vs[k]|fs[k],entries,smol,tmp,cache)
            if len(m["0"])!=1 or len(m["4"])!=1:counts["ambiguous"]+=1;failed.append(j);continue
            counts["decoded"]+=1
            c=sample.compare_modules(e,m)
            io=all(c[s] for s in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact"))
            graph=[]
            for table in by_key.get(k,[]):
                for frag in m["4"]:
                    q=shared.check_table(table,frag,e["4"],controls["shared"])
                    graph.append(q["extended_metadata_map_exact"] and q["original_named_edges_exact"])
            exact=bool(graph) and all(graph)
            counts["exact_io"]+=io;counts["compatible"]+=c["interstage_compatible"];counts["vertex_resources"]+=c["vertex_resource_names_types_exact"]
            counts["fragment_raw_resources"]+=c["fragment_resource_names_types_exact"];counts["calibrated_graph"]+=exact
            counts["metadata_comparisons"]+=len(graph);counts["metadata_exact"]+=sum(graph)
            if not (io and c["interstage_compatible"] and c["vertex_resource_names_types_exact"] and exact):failed.append(j)
        except Exception as ex:counts["unproved"]+=1;failed.append(j)
    row.update({k:counts[k] for k in ("decoded","ambiguous","exact_io","compatible","vertex_resources","fragment_raw_resources","calibrated_graph","metadata_comparisons","metadata_exact","unproved")})
    row["failed_local_ordinals"]=failed
    return row

def verify(a,o):
    history();s=load(a.stage);need(s["status"]==STAGED and s["source_rehash_gate_passed"] and s["wm02_router_stage_ready"] and s["wm02_router_stage_run"]==a.run_id)
    pb=layout.read(PRIVATE/"input.json",64*1024**2);pkt=json.loads(pb);lanes=pkt["lanes"]
    need(pkt["schema"]==1 and pkt["run_id"]==a.run_id and pkt["name"]==NAME and len(lanes)==4 and tuple(len(x["variants"]) for x in lanes)==COUNTS)
    need(layout.digest(layout.read(PRIVATE/"candidate.shader",32*1024**2))==pkt["sha256"])
    o["phase"]="actual_guarded_editor_receipt"
    for n in ("editor-output-private","method-entered"):need(layout.read(PRIVATE/n,128).decode().strip()==a.run_id)
    need(layout.read(PRIVATE/"editor-exit-code",32).decode().strip()=="0")
    receipt=load(PRIVATE/"build.json")
    need(receipt["run_id"]==a.run_id and receipt["unity_version"]=="2021.3.45f2" and receipt["input_sha256"]==layout.digest(pb) and receipt["vulkan_only"] and receipt["requested"]==31)
    o.update(editor_actual_entry=True,editor_vulkan_only=True,bundle_built=receipt["built"],compiler_errors=receipt["compiler_errors"],editor_phase=receipt["phase"] if receipt["phase"] in ("entry","import","build","controls","complete") else "other")
    callbacks=receipt.get("compiler_rows") or []
    need(all(type(x["ordinal"]) is int and 0<=x["ordinal"]<4 for x in callbacks))
    rows=[dict(pass_ordinal=i,compiler_callbacks=strip.census(lane,[x for x in callbacks if x["ordinal"]==i])) for i,lane in enumerate(lanes)]
    o["wm02_router_rows"]=rows
    if not receipt["built"]:
        o.update(status=OBSERVED,phase="bundle_not_built",wm02_exact_integrated_shader_admitted=False);return
    need(receipt["compiler_errors"]==0)
    o["phase"]="actual_integrated_bundle"
    raw=layout.read(PRIVATE/"bundle"/"wm02-integrated-original",128*1024**2);need(layout.digest(raw)==receipt["bundle_sha256"])
    z,entries=load_shader(raw,pkt["name"]);actual=layout.layout_snapshot(z);o.update(sample4.compare_layout(pkt["expected"],actual))
    need(o["pass_topology_exact"])
    pp=pkt["expected"]["subshaders"][0]["passes"];ap=actual["subshaders"][0]["passes"]
    o["wm02_only_program_id_state_drift"]=[x["type"]==y["type"] and layout.packed({k:v for k,v in x["state"].items() if k!="gpuProgramID"})==layout.packed({k:v for k,v in y["state"].items() if k!="gpuProgramID"}) for x,y in zip(pp,ap,strict=True)]
    o["wm02_reconstructed_directives_exact"]=[isolated.diff.directive_diff(x["state"],y["state"])["exact"] for x,y in zip(pp,ap,strict=True)]
    names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True));need(len(names)==len(flags))
    with tempfile.TemporaryDirectory(prefix="wm02-router-reflect-",dir=PRIVATE) as d:
        tmp=Path(d);o["phase"]="same_run_dxc_controls";controls=same_run_controls(pkt,receipt,a.decoder,tmp);o["wm02_same_run_calibration"]=controls
        folder=tmp/"decoded";folder.mkdir(mode=0o700);cache={}
        o["phase"]="serialized_per_key_module_and_metadata_census"
        for p,lane,row in zip(z["m_SubShaders"][0]["m_Passes"],lanes,rows,strict=True):row.update(measure_pass(p,lane,names,flags,entries,folder,cache,a.decoder,controls))
    key_exact=lambda r:all(r[side]["missing"]==r[side]["unexpected"]==r[side]["flag_mismatches"]==r[side]["missing_declared_flags"]==0 for side in ("vertex_keys","fragment_keys")) and r["metadata_missing"]==r["metadata_unexpected"]==0
    callback_exact=lambda r:bool(any(x["callback_rows"] for x in r["compiler_callbacks"])) and all(x["missing_original"]==x["removed_original"]==x["unexpected_kept"]==0 for x in r["compiler_callbacks"] if x["callback_rows"])
    total={k:sum(r[k] for r in rows) for k in ("decoded","exact_io","compatible","vertex_resources","fragment_raw_resources","calibrated_graph","metadata_comparisons","metadata_exact","ambiguous","unproved")}
    admission=all(key_exact(r) and callback_exact(r) and not r["failed_local_ordinals"] for r in rows) and total["decoded"]==31 and all(o["wm02_only_program_id_state_drift"]) and all(o["wm02_reconstructed_directives_exact"]) and o["exact_property_rows"]==16 and o["exact_shader_and_subshader_headers"]
    o.update(wm02_router_totals=total,wm02_exact_serialized_key_passes=sum(key_exact(r) for r in rows),
        wm02_exact_callback_passes=sum(callback_exact(r) for r in rows),
        wm02_exact_integrated_shader_admitted=admission,wm02_router_diagnostic_pass_names=True,
        wm02_engine_route_selection_verified=False,wm02_runtime_binding_verified=False,wm02_numeric_equivalence_verified=False,
        wm02_production_admission=False,wm02_full_original_shader_recovered=False,status=OBSERVED,phase="complete")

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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_INTEGRATED_ROUTER_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in (STAGED,OBSERVED) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_emit_no_body_for_extra(self):
        keys=[frozenset(x) for x in ({0},{1},{0,1})]
        text,f,s,a=emit(["A","B"],[0,0],[(k,"body"+str(i)) for i,k in enumerate(keys)])
        self.assertEqual(len(s),4);self.assertEqual(text.count("#elif"),2)
        self.assertIn("#error wm02_unmapped_original_keyword_set",text)
        self.assertEqual(text.count("body"),3)
    def test_fixed_axis_projection_preserves_unexpected(self):
        lane=dict(fixed_names=["FIX"],variants=[dict(keywords=["A"])],keywords=[dict(name="A",flag=0)])
        q=normalize(lane,{frozenset({"FIX","A"}):{1},frozenset({"A","EXTRA"}):{2}})
        r=compare_keys(lane,q,{"A":0});self.assertEqual((r["exact_matches"],r["unexpected"]),(1,1))
    def test_duplicate_route_rejected(self):
        with self.assertRaises(ValueError):emit(["A"],[0],[(frozenset({0}),"a"),(frozenset({0}),"b")])
if __name__=="__main__":raise SystemExit(main())
