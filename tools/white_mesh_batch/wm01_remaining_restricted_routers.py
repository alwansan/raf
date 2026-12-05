"""Three remaining source ForwardAdd/Deferred Vulkan routers without SVC.
No fixed-axis projection or body for excess keys. All programs runner-private.
Author three mask controls and DXC binding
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
COUNTS=[156,80,120,156,80,120,1,1]
from tools.white_mesh_batch import wm01_forward_restricted_routers as prior
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47481473380.json").read_text());q=a["observation"];s=a["stage"]
    need(a["run"]==47481473380 and a["job"]==145553217637 and a["head"]=="cd9eee655c5e6d3a72961ad5b5cd0ca36e345b55" and a["conclusion"]=="success" and a["authored_controls"]==4 and a["artifact"]["id"]==15916317562)
    need(s["source_owners_rehashed"] is True and s["forward_exact_original_pairs_staged"]==120 and q["status"]=="OBSERVED_FORWARD_RESTRICTED_ROUTERS" and q["source_bundles_built"]==q["authored_bundles_built"]==2 and q["source_decoded_pairs"]==q["source_exact_io_pairs"]==q["source_named_graph_exact_pairs"]==120 and q["svc_used"] is False)
    need(all(r["bundle_built"] and r["compiler_errors"]==0 and r["registered"]==r["rejected"]==0 for r in q["rows"]))
def tag_observation(p,expected):
    vals=[v for k,v in p["m_State"]["m_Tags"]["tags"] if k.casefold()=="lightmode"]
    known={x.casefold():x for x in cover.MODES}
    # Keep raw comparison separate. Only one recognized LightMode value is
    # allowed; normalization is case only, not a missing-tag fallback.
    return dict(raw_exact=vals==[expected],value_count=len(vals),casefold_exact=len(vals)==1 and vals[0].casefold()==expected.casefold(),observed_mode=known.get(vals[0].casefold(),"other") if len(vals)==1 else "missing_or_multiple")
def program(names,flags,entries):
    keys=[k for k,_ in entries];groups,fixed,superset=cover.plan(keys,flags)
    need(not fixed and len(superset) in (640,128,320))
    active=sorted(set().union(*keys)-fixed);projected={frozenset(k-fixed) for k in keys};need(len(projected)==len(keys))
    lines=["HLSLPROGRAM","#pragma target 5.0","#pragma only_renderers vulkan","#pragma use_dxc vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main"]
    lines.extend("#pragma "+("multi_compile_local" if b==1 else "multi_compile")+" "+("__ " if empty else "")+" ".join(names[i] for i in g) for g,empty,b in groups)
    for j,(k,body) in enumerate(entries):
        cond=" && ".join(("defined(" if i in k else "!defined(")+names[i]+")" for i in active)
        need(bool(cond) and "#pragma" not in body and "ENDHLSL" not in body)
        lines.extend([("#if " if j==0 else "#elif ")+cond,body])
    lines.extend(["#else","#error unmapped_original_remaining_keyword_set","#endif","ENDHLSL"])
    return "\n".join(lines)
def recover(parsed,table,distinct,routes,root,measurements,out):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.t3_spirv_interface_name_drift import read_reflection
    need(not P.exists());P.mkdir(mode=0o700)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    selected=[];tasks=[];indices=set();identities=set()
    for pi in (1,3,5):
        v,f,p,ov,of=routes[pi]
        need(len(p)==cover.COUNTS[pi] and measurements[pi]["light_mode"]==cover.MODES[pi])
        for k in sorted(p,key=repr):
            vn=len(tasks)
            for stage,r in ((1,v[k]),(0,f[k])):
                tasks.append((len(tasks),pi,stage,k,r,passes[pi]));indices.add(r["parameter_index"]);identities.add(r["ident"])
            selected.append((pi,frozenset(domain.route.keyword_key(k,len(names))),v[k],f[k],vn,vn+1))
    need(len(tasks)==712 and len(selected)==356 and all(x in distinct for x in identities))
    out["phase"]="remaining_exact_stage_translation";tmp=root/"remaining-exact";tmp.mkdir(mode=0o700);dirs={ident:tmp/f"program-{i:03d}" for i,ident in enumerate(sorted(identities))}
    with ThreadPoolExecutor(max_workers=4) as pool:
        translated=list(pool.map(lambda ident:domain.programs.translate_one((ident,distinct[ident]),dirs[ident],translate),sorted(identities)))
    need(all(all(flags) for _,flags in translated) and len(translated)==len(dirs))
    out.update(remaining_original_programs_translated=len(dirs),remaining_original_parameter_blobs=len(indices),phase="remaining_named_stage_binding")
    layouts={}
    for i in sorted(indices):
        x={};parse_parameter_blob(table[i][1],private_layout=x);layouts[i]=x
    bound=tmp/"bound";bound.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda t:param.stage_result(t,layouts,dirs,bound),tasks))
    out["remaining_stage_census"]=param.tally(results,("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted"))
    need(len(results)==712 and all(r["accepted"] for r in results))
    pair_tasks=[(pi,v,f,results[vn],results[fn]) for pi,k,v,f,vn,fn in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        check=list(pool.map(lambda t:param.pair_result(t[1],t[2],t[3],t[4],dirs,bound),pair_tasks))
    need(all(r["accepted"] for r in check));out["remaining_pairs_bound_exact"]=len(check)
    out["phase"]="remaining_exact_pair_compose";composed=tmp/"composed";composed.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rr=list(pool.map(lambda x:compose.combined_pair(x,dirs,bound,composed,pinned_varyings=True,stage_guard_probe=True),enumerate(pair_tasks)))
    out["remaining_offline_pair_census"]=compose.summarize(rr)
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
        for pi in (1,3,5):
            i=len(lanes);subset=[x for x in entries if x[1]==pi]
            keys=[x[2] for x in subset];groups,fixed,superset=cover.plan(keys,flags);active=set().union(*keys)-fixed
            pp=copy.deepcopy(parsed);p=[p for s in pp["m_SubShaders"] for p in s["m_Passes"]][pi]
            p["m_State"]["m_Name"]=f"WM01_PASS_{i}"
            prog=program(names,flags,[(x[2],base.authored_route_body(j+1) if control else x[3]) for j,x in enumerate(subset)])
            raw,name,snapshot=base.materials.single_shader(pp,pi,i,prog)
            (P/f"probe{i}.shader").write_bytes(raw)
            lanes.append(dict(ordinal=i,source_pass=pi,mode=cover.MODES[pi],pass_name=f"WM01_PASS_{i}",name=name,sha256=sha(raw),shadow=False,instanced=True,fixed_names=[],keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=[dict(keywords=sorted(names[j] for j in x[2]-fixed),modules=x[4]) for x in subset],candidate_keys=[dict(keywords=sorted(names[j] for j in k-fixed)) for k in superset],expected=snapshot,authored=control))
    for mode,raw in (("calibration_dxc",CAL.authored_shader("dxc")),("shared_dxc",SHARED.source("dxc"))):
        i=len(lanes);name="Hidden/WM01/BindingCalibration/dxc" if i==6 else "Hidden/WM01/SharedSampler/dxc"
        (P/f"probe{i}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=i,source_pass=-1,mode=mode,pass_name="",name=name,sha256=sha(raw),shadow=False,instanced=False,fixed_names=[],keywords=[],variants=[dict(keywords=[])]))
    need([len(x["variants"]) for x in lanes]==COUNTS)
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(remaining_router_ready=True,remaining_exact_original_pairs_staged=356,remaining_router_lane_counts=COUNTS,remaining_router_authored_controls=3)
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            domain.direct.run(a,o,multi_geometry_hook=lambda *args:domain.observe(*args,program_hook=capture))
            need(o["source_owners_rehashed"] is True and o["remaining_router_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_REMAINING_RESTRICTED_ROUTERS"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_REMAINING_RESTRICTED_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_REMAINING_RESTRICTED_ROUTERS" else 2
def read_bundle(i,x,b):
    import UnityPy
    from tools.white_mesh_batch.d_android_native_bundle import serialized_container
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    need(b["built"] and b["compiler_errors"]==0)
    raw=(P/f"probe{i}.shader").read_bytes();need(sha(raw)==x["sha256"])
    data=(P/f"bundle{i}"/"wm01-keyword-probe").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==b["bundle_sha256"])
    env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
    expected={"wm01_keyword_shader":"Shader"}
    if x["instanced"]:expected.update(wm01_keyword_material="Material")
    assets=serialized_container(owners[0],owners[0].read_typetree(),expected,{})
    tree=assets["wm01_keyword_shader"].read_typetree();parsed=tree["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(tree["platforms"])==[18])
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
    (platform,segments),=list(decoded_platforms(tree));need(platform==18)
    return parsed,passes[0],records(segments)
def tables_by_key(p,names,entries,expected_count):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    prog=p["progFragment"];rows=stage_variants(prog)
    if not rows:prog=p["progVertex"];rows=stage_variants(prog)
    registry=original_name_registry(p["m_NameIndices"]);indices=prog.get("m_ParameterBlobIndices",[]);result={}
    need(expected_count in (80,120,156) and expected_count<=len(rows)<=6*expected_count)
    for bucket,ordinal,row in rows:
        overrides=[]
        if bucket is not None and indices:
            ix=indices[bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
            d={};parse_parameter_blob(entries[ix][1],private_layout=d);overrides=d["resources"]
        elif row.get("m_Parameters"):raise ValueError("inline_parameter_schema")
        k=next(iter(base.lookup([(bucket,ordinal,row)],names,entries)))
        result.setdefault(k,[]).append(CAL.texture_rows(prog["m_CommonParameters"],registry,overrides))
    need(len(result)==expected_count and sum(map(len,result.values()))==len(rows))
    return result

def lane_request_count(lane,receipt,ordinal):
    count=len(lane["variants"])
    need(lane["ordinal"]==receipt["ordinal"]==ordinal and count==receipt["requested"]==COUNTS[ordinal])
    return count

def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,engine_routes_verified=False,full_original_shader_recovered=False)
    try:
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_REMAINING_RESTRICTED_ROUTERS" and s["source_owners_rehashed"] is True and s["remaining_exact_original_pairs_staged"]==356)
        pkt=json.loads((P/"input.json").read_text());need(pkt["run_id"]==run and len(pkt["lanes"])==8)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==8 and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        o["editor_lane_census"]=[dict(ordinal=i,built=b["built"],compiler_errors=b["compiler_errors"],phase=b["phase"],requested=b["requested"]) for i,b in enumerate(r["rows"])]
        controls={};o["same_run_dxc_controls"]=controls
        for i in (6,7):
            x=pkt["lanes"][i];b=r["rows"][i];z,p,entries=read_bundle(i,x,b);tmp=P/f"decode-{i}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(p,entries,decoder,tmp,binding_audit=True);tables=CAL.metadata_tables(p,entries)
            controls[i]=(CAL.calibrate(tables,actual["4"]) if i==6 else SHARED.calibrate_control(tables,actual["4"]))|dict(measurement_complete=True)
        need(controls[6]["image_candidates"]==controls[6]["sampler_candidates"]==["tag08_set0_low8"] and controls[7]["shared_sentinel_calibrated"] is True and controls[7]["shared_sentinel"]==-1)
        rows=[];o["rows"]=rows
        for i in range(6):
            x=pkt["lanes"][i];b=r["rows"][i];requested=lane_request_count(x,b,i)
            row=dict(ordinal=i,source_pass=x["source_pass"],authored=x["authored"],requested=b["requested"],registered=b["registered"],rejected=b["rejected"],bundle_built=b["built"],compiler_errors=b["compiler_errors"],phase=b["phase"],compiler_diagnostics=base.diagnostic(b.get("compiler_messages") or [],(P/f"probe{i}.shader").read_text()),diagnostics_complete=not b.get("compiler_messages_truncated") and len(b.get("compiler_messages") or [])==b["compiler_errors"],compiler_callbacks=strip.census(x,b.get("compiler_rows") or []));rows.append(row)
            if not b["built"]:continue
            z,p,entries=read_bundle(i,x,b);names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True))
            row["lightmode"]=tag_observation(p,x["mode"])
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
            prog_rows=stage_variants(p["progFragment"]) or stage_variants(p["progVertex"])
            row["serialized_metadata_rows"]=len(prog_rows)
            row["metadata_row_budget"]=6*requested
            row["phase"]="metadata_census"
            tables={} if x["authored"] else tables_by_key(p,names,entries,requested)
            row["metadata_keys"]=len(tables)
            row["metadata_rows_audited"]=sum(map(len,tables.values()))
            row["phase"]="module_census"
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
                    checks=[SHARED.check_table(t,aa,expected[k]["4"],controls[7]) for t in matches for aa in a["4"]]
                    graph+=bool(checks) and all(q["extended_metadata_map_exact"] and q["original_named_edges_exact"] for q in checks)
                except Exception:failures+=1
            row.update(phase="measured",decoded_pairs=valid,exact_io_pairs=io,named_graph_exact_pairs=graph,compatible_pairs=compatible,decode_failures=failures)
        o.update(measurement_complete=len(rows)==6,svc_used=False,source_bundles_built=sum(x["bundle_built"] for x in rows[:3]),authored_bundles_built=sum(x["bundle_built"] for x in rows[3:]),source_decoded_pairs=sum(x.get("decoded_pairs",0) for x in rows[:3]),source_exact_io_pairs=sum(x.get("exact_io_pairs",0) for x in rows[:3]),source_named_graph_exact_pairs=sum(x.get("named_graph_exact_pairs",0) for x in rows[:3]))
        need(all(x["bundle_built"] and x["registered"]==x["rejected"]==0 and x["requested"]==x.get("decoded_pairs") and x["properties_exact"] and x["lod_pass_type_exact"] and x["lightmode"]["casefold_exact"] and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) and x["compiler_callbacks"][0]["removed_original"]==x["compiler_callbacks"][0]["missing_original"]==x["compiler_callbacks"][0]["unexpected_kept"]==0 for x in rows))
        need(o["source_decoded_pairs"]==o["source_exact_io_pairs"]==o["source_named_graph_exact_pairs"]==356)
        o.update(status="OBSERVED_REMAINING_RESTRICTED_ROUTERS",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_REMAINING_RESTRICTED_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_REMAINING_RESTRICTED_ROUTERS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_restricted(self):
        import itertools
        names=["A","B","C","D","E","F","G"]
        entries=[(frozenset(k),"float4 gt_vs_main(){return 0;} float4 gt_fs_main(){return 0;}") for r in range(8) for k in itertools.combinations(range(7),r)]
        text=program(names,[0]*7,entries);self.assertIn("#pragma only_renderers vulkan",text);self.assertIn("#error unmapped_original_remaining_keyword_set",text)
    def test_fixed_rejected(self):
        with self.assertRaises(ValueError):program(["A"],[0],[(frozenset({0}),"body")])
    def test_lane_request_count(self):
        # The private lane carries variants, not the editor receipt field requested.
        for i,n in enumerate(COUNTS):
            lane=dict(ordinal=i,variants=[{}]*n);receipt=dict(ordinal=i,requested=n)
            self.assertEqual(lane_request_count(lane,receipt,i),n)
            with self.assertRaises(ValueError):lane_request_count(lane,dict(ordinal=i,requested=n+1),i)
    def test_metadata_budget(self):
        from unittest.mock import patch
        p={"progFragment":{"m_CommonParameters":{}}, "progVertex":{}, "m_NameIndices":[]}
        rows=[(None,j,{}) for j in range(468)]
        with patch("scripts.w1_recover_depth_passes.stage_variants",return_value=rows),patch("scripts.b25_foam_cb_namebridge.original_name_registry",return_value={}),patch.object(base,"lookup",side_effect=lambda r,n,e:{frozenset({str(r[0][1]%156)}):{0}}),patch.object(CAL,"texture_rows",return_value=[]):
            q=tables_by_key(p,[],[],156)
            self.assertEqual(len(q),156);self.assertEqual(sum(map(len,q.values())),468)
    def test_tag_case(self):
        q=tag_observation({"m_State":{"m_Tags":{"tags":[["LIGHTMODE","FORWARDBASE"]]}}},"ForwardBase");self.assertTrue(q["casefold_exact"]);self.assertFalse(q["raw_exact"])
    def test_tag_missing(self):self.assertFalse(tag_observation({"m_State":{"m_Tags":{"tags":[]}}},"ForwardBase")["casefold_exact"])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
