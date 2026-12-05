"""Two exact source ForwardBase routers, with original keys projected only
through the already observed fixed DIRECTIONAL axis. No body for excess keys.
All programs are runner-private. Author two mask controls and DXC binding
controls. A compiled bundle is not runtime routing or game repair.
"""
import argparse,contextlib,copy,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from tools.white_mesh_batch import wm01_keyword_strip_probe as strip
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_shadow_default_routers as router
from tools.white_mesh_batch import wm01_shadow_adapter_groups as adapt
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
P=base.P;need=base.need;sha=base.sha
domain=base.domain;param=base.param;compose=base.compose;pinned=base.pinned;sample=base.sample
CAL=adapt.cal;SHARED=adapt.shared
COUNTS=[80,40,80,40,1,1]
def history():
    strip.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47478071054.json").read_text());q=a["observation"];s=a["stage"]
    need(a["run"]==47478071054 and a["job"]==145542178691 and a["head"]=="b6c9f17da7ac79d0376c60bcbc06f7e5339902a0" and a["conclusion"]=="failure" and a["authored_controls"]==5 and a["artifact"]["id"]==15915047117)
    need(s["source_owners_rehashed"] is True and q["measurement_complete"] is True and q["registered_pairs"]==q["decoded_pairs"]==q["serialized_exact_keys"]==524 and q["bundles_built"]==7)
    for r,n,c in zip(q["rows"],cover.COUNTS,[128,640,32,128,64,320,16],strict=True):
        cb=r["compiler_callbacks"][0]
        need(r["registered"]==r["decoded_pairs"]==n and r["ambiguous_pairs"]==r["compiler_errors"]==0 and r["serialized_lightmode_exact"] is False and cb["incoming_distinct"]==c and cb["kept_distinct"]==n and cb["removed_cover_extras"]==c-n and cb["removed_original"]==cb["unexpected_kept"]==cb["missing_original"]==0)
        need(all(r[z]["missing"]==r[z]["unexpected"]==r[z]["flag_mismatches"]==r[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")))
def tag_observation(p,expected):
    vals=[v for k,v in p["m_State"]["m_Tags"]["tags"] if k.casefold()=="lightmode"]
    known={x.casefold():x for x in cover.MODES}
    # Keep raw comparison separate. Only one recognized LightMode value is
    # allowed; normalization is case only, not a missing-tag fallback.
    return dict(raw_exact=vals==[expected],value_count=len(vals),casefold_exact=len(vals)==1 and vals[0].casefold()==expected.casefold(),observed_mode=known.get(vals[0].casefold(),"other") if len(vals)==1 else "missing_or_multiple")
def program(names,flags,entries):
    keys=[k for k,_ in entries];groups,fixed,superset=cover.plan(keys,flags)
    need({names[i] for i in fixed}=={"DIRECTIONAL"} and len(superset) in (128,64))
    active=sorted(set().union(*keys)-fixed);projected={frozenset(k-fixed) for k in keys};need(len(projected)==len(keys))
    lines=["HLSLPROGRAM","#pragma target 5.0","#pragma use_dxc vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main"]
    lines.extend("#pragma "+("multi_compile_local" if b==1 else "multi_compile")+" "+("__ " if empty else "")+" ".join(names[i] for i in g) for g,empty,b in groups)
    for j,(k,body) in enumerate(entries):
        cond=" && ".join(("defined(" if i in k else "!defined(")+names[i]+")" for i in active)
        need(bool(cond) and "#pragma" not in body and "ENDHLSL" not in body)
        lines.extend([("#if " if j==0 else "#elif ")+cond,body])
    lines.extend(["#else","#error unmapped_original_forward_keyword_set","#endif","ENDHLSL"])
    return "\n".join(lines)
def recover(parsed,table,distinct,routes,root,measurements,out):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.t3_spirv_interface_name_drift import read_reflection
    need(not P.exists());P.mkdir(mode=0o700)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    selected=[];tasks=[];indices=set();identities=set()
    for pi in (0,4):
        v,f,p,ov,of=routes[pi]
        need(len(p)==(80 if pi==0 else 40) and measurements[pi]["light_mode"]=="ForwardBase")
        for k in sorted(p,key=repr):
            vn=len(tasks)
            for stage,r in ((1,v[k]),(0,f[k])):
                tasks.append((len(tasks),pi,stage,k,r,passes[pi]));indices.add(r["parameter_index"]);identities.add(r["ident"])
            selected.append((pi,frozenset(domain.route.keyword_key(k,len(names))),v[k],f[k],vn,vn+1))
    need(len(tasks)==240 and len(selected)==120 and all(x in distinct for x in identities))
    out["phase"]="forward_exact_stage_translation";tmp=root/"forward-exact";tmp.mkdir(mode=0o700);dirs={ident:tmp/f"program-{i:03d}" for i,ident in enumerate(sorted(identities))}
    with ThreadPoolExecutor(max_workers=4) as pool:
        translated=list(pool.map(lambda ident:domain.programs.translate_one((ident,distinct[ident]),dirs[ident],translate),sorted(identities)))
    need(all(all(flags) for _,flags in translated) and len(translated)==len(dirs))
    out.update(forward_original_programs_translated=len(dirs),forward_original_parameter_blobs=len(indices),phase="forward_named_stage_binding")
    layouts={}
    for i in sorted(indices):
        x={};parse_parameter_blob(table[i][1],private_layout=x);layouts[i]=x
    bound=tmp/"bound";bound.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda t:param.stage_result(t,layouts,dirs,bound),tasks))
    out["forward_stage_census"]=param.tally(results,("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted"))
    need(len(results)==240 and all(r["accepted"] for r in results))
    pair_tasks=[(pi,v,f,results[vn],results[fn]) for pi,k,v,f,vn,fn in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        check=list(pool.map(lambda t:param.pair_result(t[1],t[2],t[3],t[4],dirs,bound),pair_tasks))
    need(all(r["accepted"] for r in check));out["forward_pairs_bound_exact"]=len(check)
    out["phase"]="forward_exact_pair_compose";composed=tmp/"composed";composed.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rr=list(pool.map(lambda x:compose.combined_pair(x,dirs,bound,composed,pinned_varyings=True,stage_guard_probe=False),enumerate(pair_tasks)))
    out["forward_offline_pair_census"]=compose.summarize(rr)
    need(all(pinned.exact_interstage(r) and all(r[k] for k in ("vertex_io_locations_exact","fragment_io_locations_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact")) for r in rr))
    return selected,composed
def capture(parsed,table,distinct,routes,root,measurements,out):
    selected,composed=recover(parsed,table,distinct,routes,root,measurements,out)
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];lanes=[];entries=[]
    for i,(pi,k,*_) in enumerate(selected):
        folder=composed/f"pair-{i:04d}"
        modules={str(model):adapt.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
        entries.append((i,pi,k,(folder/"combined.hlsl").read_text(),modules))
    for control in (False,True):
        for pi in (0,4):
            i=len(lanes);subset=[x for x in entries if x[1]==pi]
            keys=[x[2] for x in subset];groups,fixed,superset=cover.plan(keys,flags);active=set().union(*keys)-fixed
            pp=copy.deepcopy(parsed);p=[p for s in pp["m_SubShaders"] for p in s["m_Passes"]][pi]
            p["m_State"]["m_Name"]=f"WM01_PASS_{i}"
            prog=program(names,flags,[(x[2],base.authored_route_body(j+1) if control else x[3]) for j,x in enumerate(subset)])
            raw,name,snapshot=base.materials.single_shader(pp,pi,i,prog)
            (P/f"probe{i}.shader").write_bytes(raw)
            lanes.append(dict(ordinal=i,source_pass=pi,mode="ForwardBase",pass_name=f"WM01_PASS_{i}",name=name,sha256=sha(raw),shadow=False,instanced=True,fixed_names=["DIRECTIONAL"],keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=[dict(keywords=sorted(names[j] for j in x[2]-fixed),modules=x[4]) for x in subset],candidate_keys=[dict(keywords=sorted(names[j] for j in k-fixed)) for k in superset],expected=snapshot,authored=control))
    for mode,raw in (("calibration_dxc",CAL.authored_shader("dxc")),("shared_dxc",SHARED.source("dxc"))):
        i=len(lanes);name="Hidden/WM01/BindingCalibration/dxc" if i==4 else "Hidden/WM01/SharedSampler/dxc"
        (P/f"probe{i}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=i,source_pass=-1,mode=mode,pass_name="",name=name,sha256=sha(raw),shadow=False,instanced=False,fixed_names=[],keywords=[],variants=[dict(keywords=[])]))
    need([len(x["variants"]) for x in lanes]==COUNTS)
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(forward_router_ready=True,forward_exact_original_pairs_staged=120,forward_router_lane_counts=COUNTS,forward_router_authored_controls=2)
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            domain.direct.run(a,o,multi_geometry_hook=lambda *args:domain.observe(*args,program_hook=capture))
            need(o["source_owners_rehashed"] is True and o["forward_router_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_FORWARD_BASE_ROUTERS"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FORWARD_BASE_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_FORWARD_BASE_ROUTERS" else 2
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,engine_routes_verified=False,full_original_shader_recovered=False)
    try:
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_FORWARD_BASE_ROUTERS" and s["source_owners_rehashed"] is True and s["forward_exact_original_pairs_staged"]==120)
        pkt=json.loads((P/"input.json").read_text());need(pkt["run_id"]==run and len(pkt["lanes"])==6)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==6 and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        controls={};o["same_run_dxc_controls"]=controls
        for i in (4,5):
            x=pkt["lanes"][i];b=r["rows"][i];z,p,entries=router.read_bundle(i,x,b,False);tmp=P/f"decode-{i}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(p,entries,decoder,tmp,binding_audit=True);tables=CAL.metadata_tables(p,entries)
            controls[i]=(CAL.calibrate(tables,actual["4"]) if i==4 else SHARED.calibrate_control(tables,actual["4"]))|dict(measurement_complete=True)
        need(controls[4]["image_candidates"]==controls[4]["sampler_candidates"]==["tag08_set0_low8"] and controls[5]["shared_sentinel_calibrated"] is True and controls[5]["shared_sentinel"]==-1)
        rows=[];o["rows"]=rows
        for i in range(4):
            x=pkt["lanes"][i];b=r["rows"][i];need(x["ordinal"]==b["ordinal"]==i and b["requested"]==COUNTS[i])
            row=dict(ordinal=i,source_pass=x["source_pass"],authored=x["authored"],requested=b["requested"],registered=b["registered"],rejected=b["rejected"],bundle_built=b["built"],compiler_errors=b["compiler_errors"],phase=b["phase"],compiler_callbacks=strip.census(x,b.get("compiler_rows") or []));rows.append(row)
            if not b["built"]:continue
            z,p,entries=router.read_bundle(i,x,b,True);names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True))
            row["lightmode"]=tag_observation(p,"ForwardBase")
            row["properties_exact"]=z["m_PropInfo"]["m_Props"]==x["expected"]["properties"]
            row["lod_pass_type_exact"]=z["m_SubShaders"][0]["m_LOD"]==x["expected"]["lod"] and p["m_Type"]==x["expected"]["pass_type"]
            v=base.lookup(stage_variants(p["progVertex"]),names,entries);f=base.lookup(stage_variants(p["progFragment"]),names,entries);row["combined_fragment_table"]=not bool(f)
            if not f:f=v
            def normalize(mapping):
                result={}
                for k,indices in mapping.items():result.setdefault(strip.projected(x,k),set()).update(indices)
                return result
            v=normalize(v);f=normalize(f)
            row["vertex_keys"]=base.prior.compare(x,set(v),flags);row["fragment_keys"]=base.prior.compare(x,set(f),flags)
            tmp=P/f"decode-{i}";tmp.mkdir(mode=0o700);cache={};valid=0;io=0;graph=0;compatible=0;failures=0
            tables={} if x["authored"] else router.tables_by_key(p,names,entries)
            expected={frozenset(t["keywords"]):t["modules"] for t in x["variants"]}
            for k in expected.keys()&v.keys()&f.keys():
                try:
                    a=router.decode(v[k]|f[k],entries,decoder,tmp,cache)
                    if len(a["0"])!=1 or len(a["4"])!=1:continue
                    valid+=1
                    if x["authored"]:continue
                    c=sample.compare_modules(expected[k],a);compatible+=c["interstage_compatible"]
                    io+=all(c[j] for j in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact"))
                    matches=[t for key,ts in tables.items() if strip.projected(x,key)==k for t in ts]
                    checks=[SHARED.check_table(t,aa,expected[k]["4"],controls[5]) for t in matches for aa in a["4"]]
                    graph+=bool(checks) and all(q["extended_metadata_map_exact"] and q["original_named_edges_exact"] for q in checks)
                except Exception:failures+=1
            row.update(decoded_pairs=valid,exact_io_pairs=io,named_graph_exact_pairs=graph,compatible_pairs=compatible,decode_failures=failures)
        o.update(source_bundles_built=sum(x["bundle_built"] for x in rows[:2]),authored_bundles_built=sum(x["bundle_built"] for x in rows[2:]),source_decoded_pairs=sum(x.get("decoded_pairs",0) for x in rows[:2]),source_exact_io_pairs=sum(x.get("exact_io_pairs",0) for x in rows[:2]),source_named_graph_exact_pairs=sum(x.get("named_graph_exact_pairs",0) for x in rows[:2]))
        need(all(x["bundle_built"] and x["registered"]==x["requested"]==x.get("decoded_pairs") and x["properties_exact"] and x["lod_pass_type_exact"] and x["lightmode"]["casefold_exact"] and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) and x["compiler_callbacks"][0]["removed_original"]==x["compiler_callbacks"][0]["missing_original"]==x["compiler_callbacks"][0]["unexpected_kept"]==0 for x in rows))
        need(o["source_decoded_pairs"]==o["source_exact_io_pairs"]==o["source_named_graph_exact_pairs"]==120)
        o.update(status="OBSERVED_FORWARD_BASE_ROUTERS",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FORWARD_BASE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_FORWARD_BASE_ROUTERS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_tag_case(self):
        q=tag_observation({"m_State":{"m_Tags":{"tags":[["LIGHTMODE","FORWARDBASE"]]}}},"ForwardBase");self.assertTrue(q["casefold_exact"]);self.assertFalse(q["raw_exact"])
    def test_tag_missing(self):self.assertFalse(tag_observation({"m_State":{"m_Tags":{"tags":[]}}},"ForwardBase")["casefold_exact"])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
