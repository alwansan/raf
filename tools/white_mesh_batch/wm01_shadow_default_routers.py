"""Integrate all 48 shadow keys using independently admitted default-path bodies.
Verify key-specific actual modules and matching serialized texture graphs.
No assertion of runtime route selection, material upload, or game repair.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_shadow_adapter_groups as adapt
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
P=base.P;need=base.need;sha=base.sha
cal=adapt.cal;shared=adapt.shared
def history():
    adapt.history();adapt.adapter_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47472615537.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47472615537 and a["job"]==145524542445 and a["head"]=="1e39736a320ab3067143464e0d7be6b58876d0ef" and a["conclusion"]=="success" and a["authored_controls"]==5 and a["artifact"]["id"]==15911449819)
    need(s["source_owners_rehashed"] is True and s["shadow_adapter_candidate_groups"]==18 and s["shadow_adapter_candidate_population"]==36 and q["built_groups"]==18 and q["built_source_pairs"]==q["decoded_source_pairs"]==q["named_resource_graph_exact_pairs"]==q["varying_type_multiset_exact_pairs"]==36 and q["exact_io_source_pairs"]==q["exact_resource_source_pairs"]==0)
    need(q["same_run_default_controls"]["calibration_default"]["image_candidates"]==["tag08_set0_low8"] and q["same_run_default_controls"]["shared_default"]["shared_sentinel_calibrated"] is True)
    return s,q
def body(program):
    prefix="HLSLPROGRAM\n#pragma target 5.0\n#pragma only_renderers vulkan\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
    need(program.startswith(prefix) and program.endswith("\nENDHLSL"))
    text=program[len(prefix):-len("\nENDHLSL")]
    need("#pragma" not in text and "ENDHLSL" not in text and "[[vk::location" not in text)
    return text
def raw_default(code,folder,pi):
    if "[[vk::location" in code:
        text,r=adapt.semantic.probe(code,folder,pi)
        if not r.get("applied"):return None,dict(semantic_admitted=False)
        return text,dict(semantic_admitted=True,semantic_mode=r["mode"],comparison_only_location_remap=r.get("comparison_only_location_remap") is True)
    r=adapt.guard.binary_identity(code,folder,"unchanged-default-body")
    return (code if r["accepted"] else None),dict(semantic_admitted=r["accepted"],semantic_mode="unchanged_no_location_attributes",comparison_only_location_remap=False)
def default_router(names,flags,entries):
    text=base.routed_program(names,flags,entries);directive="#pragma use_dxc vulkan\n"
    need(text.count(directive)==1 and "#pragma only_renderers" not in text)
    return text.replace(directive,"",1)
def capture(parsed,selected,composed,out):
    s,q=history();rawstage,rawq=adapt.history()
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];entries=[]
    for i,(pi,k,*_) in enumerate(selected):
        folder=composed/f"pair-{i:04d}"
        code=(folder/"combined.hlsl").read_text()
        modules={str(model):adapt.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
        entries.append((i,pi,k,code,modules))
    grouped=adapt.prior.groups(entries)
    need(len(grouped)==24 and [len(g) for g in grouped]==rawstage["shadow_body_group_population"])
    bodies={};rows=[]
    for group,g in enumerate(grouped):
        i,pi,k,code,modules=g[0];folder=composed/f"pair-{i:04d}"
        need(all(e[4]==modules for e in g))
        if rawq["rows"][2+group*2]["bundle_built"]:
            text,r=raw_default(code,folder,pi)
            r["mode"]="previous_raw_success_to_default"
        else:
            program,r=adapt.adapt(code,folder,pi,allow_unguarded=group in (10,11))
            text=body(program) if program is not None else None;r["mode"]="previous_adapter_success"
        rows.append(dict(group=group,source_pass=pi,population=len(g),staged=text is not None,**r))
        if text is not None:
            for ordinal,*_ in g:bodies[ordinal]=text
    out.update(shadow_router_body_groups=rows,shadow_router_admitted_pairs=len(bodies),shadow_router_group_count=sum(r["staged"] for r in rows))
    # The two full routers are fail-closed; never insert a substitute body.
    need(len(bodies)==48)
    lanes=[]
    for pi in (2,6):
        subset=[e for e in entries if e[1]==pi];active=set().union(*(e[2] for e in subset))
        program=default_router(names,flags,[(e[2],bodies[e[0]]) for e in subset])
        ordinal=len(lanes);raw,name,snapshot=base.materials.single_shader(parsed,pi,ordinal,program)
        (P/f"probe{ordinal}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=ordinal,source_pass=pi,mode="default_full_router",name=name,sha256=sha(raw),shadow=True,instanced=True,keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=[dict(keywords=sorted(names[j] for j in e[2]),modules=e[4]) for e in subset],expected=snapshot))
    for mode,raw in (("calibration_default",cal.authored_shader("default")),("shared_default",shared.source("default"))):
        ordinal=len(lanes);name="Hidden/WM01/BindingCalibration/default" if mode=="calibration_default" else "Hidden/WM01/SharedSampler/default"
        (P/f"probe{ordinal}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=ordinal,source_pass=-1,mode=mode,name=name,sha256=sha(raw),shadow=False,instanced=False,keywords=[],variants=[dict(keywords=[])]))
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(shadow_router_ready=True,shadow_exact_original_pairs_staged=48,shadow_router_lane_counts=[32,16,1,1])
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            def hook(parsed,table,distinct,routes,root,measurements,report):
                base.capture(parsed,table,distinct,routes,root,measurements,report,isolation_hook=capture)
            base.domain.direct.run(a,o,multi_geometry_hook=lambda *args:base.domain.observe(*args,program_hook=hook))
            need(o["source_owners_rehashed"] is True and o["shadow_router_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_SHADOW_DEFAULT_ROUTERS"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_ROUTER_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_SHADOW_DEFAULT_ROUTERS" else 2
def tables_by_key(p,names,entries):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    prog=p["progFragment"];rows=stage_variants(prog)
    if not rows:prog=p["progVertex"];rows=stage_variants(prog)
    registry=original_name_registry(p["m_NameIndices"]);indices=prog.get("m_ParameterBlobIndices",[]);result={}
    need(0<len(rows)<=256)
    for bucket,ordinal,row in rows:
        overrides=[]
        if bucket is not None and indices:
            ix=indices[bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
            d={};parse_parameter_blob(entries[ix][1],private_layout=d);overrides=d["resources"]
        elif row.get("m_Parameters"):raise ValueError("inline_parameter_schema")
        k=next(iter(base.lookup([(bucket,ordinal,row)],names,entries)))
        result.setdefault(k,[]).append(cal.texture_rows(prog["m_CommonParameters"],registry,overrides))
    return result
def decode(indices,entries,decoder,tmp,cache):
    import subprocess
    from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
    from scripts.w1_recover_graphics_programs import command
    result={"0":{},"4":{}}
    for ix in sorted(indices):
        if ix not in cache:
            records=[]
            for raw in unity_vulkan_modules(entries[ix][1]):
                if raw[:4]==b"LOMS":
                    r=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15);need(r.returncode==0);raw=r.stdout
                h=sha(raw);path=tmp/(h+".spv");path.write_bytes(raw)
                need(command(["spirv-val","--target-env","vulkan1.1",str(path)]))
                model=spirv_execution_models(raw);need(model in ({0},{4}))
                records.append((str(next(iter(model))),h,adapt.signature(path)))
            need(bool(records));cache[ix]=records
        for model,h,sig in cache[ix]:result[model][h]=sig
    return {k:list(v.values()) for k,v in result.items()}
def read_bundle(i,x,b,with_svc):
    import UnityPy
    from tools.white_mesh_batch.d_android_native_bundle import serialized_container
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    need(b["built"] and b["compiler_errors"]==0)
    raw=(P/f"probe{i}.shader").read_bytes();need(sha(raw)==x["sha256"])
    data=(P/f"bundle{i}"/"wm01-keyword-probe").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==b["bundle_sha256"])
    env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
    expected={"wm01_keyword_shader":"Shader"}
    if with_svc:expected.update(wm01_keyword_variants="ShaderVariantCollection",wm01_keyword_material="Material")
    assets=serialized_container(owners[0],owners[0].read_typetree(),expected,{})
    tree=assets["wm01_keyword_shader"].read_typetree();parsed=tree["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(tree["platforms"])==[18])
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
    (platform,segments),=list(decoded_platforms(tree));need(platform==18)
    return parsed,passes[0],records(segments)
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,engine_routes_verified=False,original_renderer_draw_verified=False,original_material_binding_verified=False,full_original_shader_recovered=False)
    try:
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_SHADOW_DEFAULT_ROUTERS" and s["source_owners_rehashed"] is True and s["shadow_router_admitted_pairs"]==48)
        pkt=json.loads((P/"input.json").read_text());need(pkt["run_id"]==run and len(pkt["lanes"])==4)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==4 and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        controls={};o["same_run_default_controls"]=controls
        for i in (2,3):
            x=pkt["lanes"][i];b=r["rows"][i];need(x["ordinal"]==b["ordinal"]==i)
            parsed,p,entries=read_bundle(i,x,b,False);tmp=P/f"decoded{i}";tmp.mkdir(mode=0o700)
            actual=base.sample.pass_modules(p,entries,decoder,tmp,binding_audit=True)
            tables=cal.metadata_tables(p,entries)
            controls[x["mode"]]=(cal.calibrate(tables,actual["4"]) if i==2 else shared.calibrate_control(tables,actual["4"]))|dict(measurement_complete=True)
        need(controls["calibration_default"]["image_candidates"]==controls["calibration_default"]["sampler_candidates"]==["tag08_set0_low8"] and controls["shared_default"]["shared_sentinel_calibrated"] is True and controls["shared_default"]["shared_sentinel"]==-1)
        rows=[];o["rows"]=rows
        for i in (0,1):
            x=pkt["lanes"][i];b=r["rows"][i];need(x["ordinal"]==b["ordinal"]==i and b["requested"]==len(x["variants"])==[32,16][i])
            m=b.get("compiler_messages") or [];row=dict(ordinal=i,source_pass=x["source_pass"],requested=b["requested"],registered=b["registered"],registration_rejected=b["rejected"],bundle_built=b["built"],compiler_errors=b["compiler_errors"],compiler_diagnostics=base.diagnostic(m,(P/f"probe{i}.shader").read_text()),registration_error_categories=dict(Counter(base.prior.reason(z) for z in b.get("registration_errors") or [])),compiler_callbacks=base.prior.compiler_census(x,b.get("compiler_rows") or []));rows.append(row)
            if not b["built"]:continue
            parsed,p,entries=read_bundle(i,x,b,True)
            names=parsed["m_KeywordNames"];flags=dict(zip(names,parsed["m_KeywordFlags"],strict=True))
            row["properties_exact"]=parsed["m_PropInfo"]["m_Props"]==x["expected"]["properties"]
            row["lod_pass_type_exact"]=parsed["m_SubShaders"][0]["m_LOD"]==x["expected"]["lod"] and p["m_Type"]==x["expected"]["pass_type"]
            v=base.lookup(stage_variants(p["progVertex"]),names,entries);f=base.lookup(stage_variants(p["progFragment"]),names,entries)
            row["combined_fragment_table"]=not bool(f)
            if not f:f=v
            row["vertex_keys"]=base.prior.compare(x,set(v),flags);row["fragment_keys"]=base.prior.compare(x,set(f),flags)
            tables=tables_by_key(p,names,entries);tmp=P/f"decoded{i}";tmp.mkdir(mode=0o700);cache={};counts=Counter()
            for y in x["variants"]:
                key=frozenset(y["keywords"])
                if key not in v or key not in f or key not in tables:counts["missing_route"]+=1;continue
                try:
                    actual=decode(v[key]|f[key],entries,decoder,tmp,cache)
                    if not actual["0"] or not actual["4"]:counts["missing_stage"]+=1;continue
                    counts["decoded_valid_pairs"]+=1
                    c=base.sample.compare_modules(y["modules"],actual)
                    for k,z in c.items():
                        if z is True:counts[k]+=1
                    if all(c[z] for z in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible")):counts["all_io_exact"]+=1
                    if all(Counter(a["outputs"].values())==Counter(y["modules"]["0"]["outputs"].values()) for a in actual["0"]) and all(Counter(a["inputs"].values())==Counter(y["modules"]["4"]["inputs"].values()) for a in actual["4"]):counts["varying_type_multiset_exact"]+=1
                    checks=[shared.check_table(t,a,y["modules"]["4"],controls["shared_default"]) for t in tables[key] for a in actual["4"]]
                    counts["metadata_comparisons"]+=len(checks)
                    if checks and all(z["extended_metadata_map_exact"] and z["original_named_edges_exact"] for z in checks):counts["named_resource_graph_exact"]+=1
                except Exception:counts["route_measurement_failure"]+=1
            row["route_census"]=dict(counts)
        o.update(measurement_complete=len(rows)==2,registered_pairs=sum(x["registered"] for x in rows),router_bundles_built=sum(x["bundle_built"] for x in rows),decoded_pairs=sum(x.get("route_census",{}).get("decoded_valid_pairs",0) for x in rows),named_graph_exact_pairs=sum(x.get("route_census",{}).get("named_resource_graph_exact",0) for x in rows),exact_io_pairs=sum(x.get("route_census",{}).get("all_io_exact",0) for x in rows),strict_original_shader_admitted=False)
        need(all(x["bundle_built"] and x["registered"]==x["requested"] and x["properties_exact"] and x["lod_pass_type_exact"] and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) and x["route_census"].get("decoded_valid_pairs")==x["route_census"].get("named_resource_graph_exact")==x["requested"] for x in rows))
        o.update(status="OBSERVED_SHADOW_DEFAULT_ROUTERS",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_ROUTER_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SHADOW_DEFAULT_ROUTERS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_body(self):
        raw=base.sample.program("float4 gt_vs_main(){return 0;} float4 gt_fs_main(){return 0;}").replace("#pragma use_dxc vulkan\n","")
        self.assertIn("gt_vs_main",body(raw))
    def test_router(self):
        a="float4 gt_vs_main(){return 0;} float4 gt_fs_main(){return 0;}"
        p=default_router(["A"],[1],[(frozenset(),a),(frozenset({0}),a)])
        self.assertIn("#error Unmapped_original_shadow_keyword_set",p);self.assertNotIn("use_dxc",p);self.assertNotIn("only_renderers",p)
    def test_raw_default_failure(self):
        from unittest.mock import patch
        with patch.object(adapt.semantic,"probe",return_value=("unchanged",{"applied":False})):
            self.assertIsNone(raw_default("[[vk::location(0)]]",Path("."),2)[0])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
