"""Expand the previously observed shadow compiler adapter to exact failed
body groups. Require offline binary identity or explicitly proved location-only
comparison before admitting any candidate to isolated Unity compilation.
No runtime binding, full shader route or game admission.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_shadow_body_isolation as prior
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_direct_multi_unity_stage_guard as guard
from tools.white_mesh_batch import wm01_direct_multi_unity_fragment_coordinate as coordinate
from tools.white_mesh_batch import wm01_direct_multi_unity_semantic_default as semantic
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal
from tools.white_mesh_batch import wm01_direct_multi_unity_shared_sampler as shared
from tools.white_mesh_batch.wm01_direct_multi_unity_samplerless import image_accesses
P=base.P;need=base.need;sha=base.sha
def history():
    prior.history();semantic.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47470769033.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47470769033 and a["job"]==145518535540 and a["head"]=="20e6be778be4209da0074748b1978020fb66e858" and a["conclusion"]=="success" and a["authored_controls"]==4 and a["artifact"]["id"]==15911852748)
    need(s["source_owners_rehashed"] is True and s["shadow_body_groups"]==24 and s["shadow_body_lanes"]==50 and s["shadow_exact_original_pairs_staged"]==48 and q["measurement_complete"] is True and q["status"]=="OBSERVED_SHADOW_BODY_ISOLATION" and q["body_groups"]=={"both_built":4,"both_failed":18,"restricted_only":2} and q["source_pair_population_by_outcome"]=={"both_built":8,"both_failed":36,"restricted_only":4})
    b=json.loads(Path("clients/WHITE_MESH/actual-47454816849.json").read_text())
    need(b["run"]==47454816849 and b["head"]=="7f7115e01d9368fd874eb76038f1e0d80f6568b3" and b["conclusion"]=="success" and b["verify"]["full_sample_bundle_built"] is True)
    for k in ("multi_unity_stage_guard_applied_passes","multi_unity_fragment_coordinate_applied_passes","multi_unity_semantic_default_applied_passes","multi_unity_compiler_switch_default_passes"):
        need(b["stage"][k]==[2,6])
    return s,q
def adapter_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47471761496.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47471761496 and a["job"]==145521747188 and a["head"]=="96e5a17a62bdd0b59c1bbffad2ab993fc72b468c" and a["conclusion"]=="success" and a["authored_controls"]==4 and a["artifact"]["id"]==15911468510)
    need(s["source_owners_rehashed"] is True and s["shadow_adapter_candidate_groups"]==16 and s["shadow_adapter_candidate_population"]==34 and q["measurement_complete"] is True and q["built_groups"]==16 and q["built_source_pairs"]==q["decoded_source_pairs"]==34 and q["exact_io_source_pairs"]==q["exact_resource_source_pairs"]==0)
    need([r["group"] for r in s["shadow_adapter_groups"] if not r["candidate_staged"]]==[10,11])
    return s,q
def signature(path):
    from scripts.t3_spirv_interface_name_drift import read_reflection
    raw=path.read_bytes()
    return base.sample.signature(read_reflection(path))|dict(sampled_pairs=cal.sampled_pairs(raw),image_accesses=image_accesses(raw))
def unguarded_coordinate(source,folder):
    parts=json.loads((folder/"stage-sections.json").read_text())
    need(source=="\n".join([*parts[0],*parts[1:]]))
    changes,counts=coordinate.coordinate_edits(parts)
    if not changes:return None,dict(candidate=False,**counts)
    shared_decl,v,f=parts
    for lo,hi,text in reversed(changes):f=f[:lo]+text+f[hi:]
    candidate="\n".join([*shared_decl,v,f])
    q=guard.binary_identity(candidate,folder,"unguarded-coordinate")
    return (candidate if q["accepted"] else None),dict(candidate=q["accepted"],**counts,binary_comparison=q)
def adapt(source,folder,pi,*,allow_unguarded=False):
    g,gr=guard.probe(source,folder,pi)
    result=dict(guard_exact=gr.get("applied") is True and gr.get("offline_binary_identity") is True,guard_mode=gr.get("mode","not_admitted"),coordinate_exact=False,semantic_admitted=False,comparison_only_location_remap=False)
    result["guard_failure"]=gr.get("failure_phase","none")
    result["guard_attempts"]=gr.get("attempts",[])
    if not result["guard_exact"]:
        if not allow_unguarded:return None,result
        try:c,r=unguarded_coordinate(source,folder)
        except Exception as e:
            result["unguarded_coordinate"]=dict(candidate=False,failure_type=type(e).__name__ if type(e).__name__ in {"ValueError","OSError","KeyError","TypeError","IndexError"} else "other")
            return None,result
        result["unguarded_coordinate"]=r
        if c is None:return None,result
        result.update(coordinate_exact=True,coordinate_casts=r["fragment_sampling_calls"],coordinate_failure="none",adapter_mode="unguarded_coordinate")
    else:
        c,cr=coordinate.probe(g,folder,pi)
        result.update(coordinate_exact=cr.get("applied") is True and cr.get("offline_binary_identity") is True,coordinate_casts=cr.get("casts",0),coordinate_failure=cr.get("failure_phase","none"),adapter_mode="guarded_coordinate")
    # The earlier successful shadow sample used all three transformations.
    # Do not silently drop any step for a new source-body group.
    if not result["coordinate_exact"]:return None,result
    t,sr=semantic.probe(c,folder,pi)
    result.update(semantic_admitted=sr.get("applied") is True,semantic_mode=sr.get("mode","not_admitted"),comparison_only_location_remap=sr.get("comparison_only_location_remap") is True)
    if not result["semantic_admitted"]:return None,result
    need("[[vk::location" not in t)
    program=base.sample.program(t)
    directive="#pragma use_dxc vulkan\n";need(program.count(directive)==1)
    return program.replace(directive,"",1),result
def capture(parsed,selected,composed,out):
    from scripts.t3_spirv_interface_name_drift import read_reflection
    s,q=history();adapter_history();entries=[]
    for i,(pi,k,*_) in enumerate(selected):
        folder=composed/f"pair-{i:04d}";code=(folder/"combined.hlsl").read_text()
        modules={str(model):signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
        entries.append((i,pi,k,code,modules))
    grouped=prior.groups(entries)
    need(len(grouped)==24 and [len(g) for g in grouped]==s["shadow_body_group_population"])
    lanes=[];rows=[]
    for group,g in enumerate(grouped):
        before=q["rows"][2+group*2];other=q["rows"][3+group*2]
        need(before["group"]==other["group"]==group and before["population"]==other["population"]==len(g))
        if before["bundle_built"]:continue
        need(not other["bundle_built"])
        i,pi,k,code,modules=g[0];need(pi==before["source_pass"] and all(e[4]==modules for e in g))
        folder=composed/f"pair-{i:04d}"
        program,r=adapt(code,folder,pi,allow_unguarded=group in (10,11));r.update(group=group,source_pass=pi,population=len(g),candidate_staged=program is not None);rows.append(r)
        if program is None:continue
        ordinal=len(lanes);raw,name,snapshot=base.materials.single_shader(parsed,pi,ordinal,program)
        (P/f"probe{ordinal}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=ordinal,source_pass=pi,mode="adapted_default_restricted",group=group,member_ordinals=[e[0] for e in g],name=name,sha256=sha(raw),shadow=True,instanced=False,keywords=[],variants=[dict(keywords=[],modules=modules)],expected=snapshot))
    need(len(rows)==18 and sum(r["population"] for r in rows)==36 and len(lanes)<=18)
    for mode,raw in (("calibration_default",cal.authored_shader("default")),("shared_default",shared.source("default"))):
        ordinal=len(lanes);name="Hidden/WM01/BindingCalibration/default" if mode=="calibration_default" else "Hidden/WM01/SharedSampler/default"
        (P/f"probe{ordinal}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=ordinal,source_pass=-1,mode=mode,group=-1,member_ordinals=[],name=name,sha256=sha(raw),shadow=False,instanced=False,keywords=[],variants=[dict(keywords=[])]))
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(shadow_metadata_controls=2,shadow_adapter_ready=True,shadow_adapter_groups=rows,shadow_adapter_candidate_groups=len(lanes)-2,shadow_adapter_candidate_population=sum(r["population"] for r in rows if r["candidate_staged"]),shadow_exact_original_pairs_staged=48,shadow_adapter_production_admitted=False)
def stage(manifest,out,run):
    history();adapter_history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            def hook(parsed,table,distinct,routes,root,measurements,report):
                base.capture(parsed,table,distinct,routes,root,measurements,report,isolation_hook=capture)
            base.domain.direct.run(a,o,multi_geometry_hook=lambda *args:base.domain.observe(*args,program_hook=hook))
            need(o["source_owners_rehashed"] is True and o["shadow_adapter_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_SHADOW_ADAPTER_GROUPS"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_ADAPTER_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_SHADOW_ADAPTER_GROUPS" else 2
def io_shape(expected,actual):
    def compare(old,new):
        a=Counter(old.values());b=Counter(new.values())
        return dict(type_multiset_exact=a==b,location_type_exact=old==new,expected_count=len(old),actual_count=len(new),unique_type_only_bijection=a==b and all(n==1 for n in a.values()))
    return dict(vertex_to_fragment=compare(expected["0"]["outputs"],actual["0"][0]["outputs"]),fragment_inputs=compare(expected["4"]["inputs"],actual["4"][0]["inputs"]))
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,engine_routes_verified=False,original_renderer_draw_verified=False,original_material_binding_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_SHADOW_ADAPTER_GROUPS" and s["source_owners_rehashed"] is True and s["shadow_exact_original_pairs_staged"]==48 and len(s["shadow_adapter_groups"])==18)
        pkt=json.loads((P/"input.json").read_text());n=s["shadow_adapter_candidate_groups"];need(pkt["run_id"]==run and len(pkt["lanes"])==n+2 and 0<=n<=18)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==n+2 and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        rows=[];o["rows"]=rows;controls={}
        for i in (n,n+1):
            x=pkt["lanes"][i];b=r["rows"][i];mode=x["mode"];need(mode==("calibration_default" if i==n else "shared_default") and x["ordinal"]==b["ordinal"]==i and b["built"] and b["compiler_errors"]==0)
            raw=(P/f"probe{i}.shader").read_bytes();need(sha(raw)==x["sha256"] and raw==(cal.authored_shader("default") if i==n else shared.source("default")))
            data=(P/f"bundle{i}"/"wm01-shadow-body").read_bytes();need(sha(data)==b["bundle_sha256"] and 0<len(data)<=128*1024**2)
            env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
            assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_keyword_shader":"Shader"},{})
            tree=assets["wm01_keyword_shader"].read_typetree();parsed=tree["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(tree["platforms"])==[18])
            passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
            (platform,segments),=list(decoded_platforms(tree));entries=records(segments);need(platform==18)
            tmp=P/f"decoded-control{i}";tmp.mkdir(mode=0o700)
            actual=base.sample.pass_modules(passes[0],entries,decoder,tmp,binding_audit=True)
            tables=cal.metadata_tables(passes[0],entries)
            c=cal.calibrate(tables,actual["4"]) if i==n else shared.calibrate_control(tables,actual["4"])
            controls[mode]=c|dict(measurement_complete=True)
        o["same_run_default_controls"]=controls
        need(controls["calibration_default"]["image_candidates"]==controls["calibration_default"]["sampler_candidates"]==["tag08_set0_low8"] and controls["shared_default"]["shared_sentinel_calibrated"] is True and controls["shared_default"]["shared_sentinel"]==-1)
        for i,(x,b) in enumerate(zip(pkt["lanes"][:n],r["rows"][:n],strict=True)):
            need(x["ordinal"]==b["ordinal"]==i and x["sha256"]==sha((P/f"probe{i}.shader").read_bytes()))
            m=b.get("compiler_messages") or []
            row=dict(ordinal=i,source_pass=x["source_pass"],group=x["group"],population=len(x["member_ordinals"]),bundle_built=b["built"],compiler_errors=b["compiler_errors"],phase=b["phase"],compiler_diagnostics=base.diagnostic(m,(P/f"probe{i}.shader").read_text()),register_diagnostic_classes=prior.registers(m),diagnostics_complete=not b.get("compiler_messages_truncated") and len(m)==b["compiler_errors"]);rows.append(row)
            if not b["built"]:continue
            data=(P/f"bundle{i}"/"wm01-shadow-body").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==b["bundle_sha256"])
            env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
            assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_keyword_shader":"Shader"},{})
            t=assets["wm01_keyword_shader"].read_typetree();parsed=t["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(t["platforms"])==[18])
            passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
            row["property_count_exact"]=len(parsed["m_PropInfo"]["m_Props"])==27
            row["lod_exact"]=parsed["m_SubShaders"][0]["m_LOD"]==x["expected"]["lod"]
            (platform,segments),=list(decoded_platforms(t));entries=records(segments);need(platform==18)
            names=parsed["m_KeywordNames"]
            v=base.lookup(stage_variants(passes[0]["progVertex"]),names,entries);f=base.lookup(stage_variants(passes[0]["progFragment"]),names,entries)
            if not f:f=v
            key=frozenset();need(set(v)==set(f)=={key})
            tmp=P/f"decoded{i}";tmp.mkdir(mode=0o700)
            try:
                actual=base.sample.pass_modules(passes[0],entries,decoder,tmp,binding_audit=True)
                if not actual["0"] or not actual["4"]:row["both_stages_valid"]=False;continue
                c=base.sample.compare_modules(x["variants"][0]["modules"],actual);row["both_stages_valid"]=True
                row["interfaces"]=c
                row["all_io_exact"]=all(c[z] for z in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible"))
                row["direct_resource_names_types_exact"]=c["vertex_resource_names_types_exact"] and c["fragment_resource_names_types_exact"]
                row["varying_shape"]=io_shape(x["variants"][0]["modules"],actual)
                row["named_resource_graph"]=shared.source_census(passes[0],entries,x["variants"][0]["modules"],actual,controls["calibration_default"],controls["shared_default"])
                graph=row["named_resource_graph"]
                row["named_resource_graph_exact"]=graph["measurement_complete"] is True and bool(graph["comparisons"]) and all(z["extended_metadata_map_exact"] and z["original_named_edges_exact"] for z in graph["comparisons"])
            except Exception as e:row["module_measurement_failure"]=type(e).__name__
        need(len(rows)==n and all(x["diagnostics_complete"] for x in rows))
        o.update(status="OBSERVED_SHADOW_ADAPTER_GROUPS",phase="complete",measurement_complete=True,offline_candidate_groups=n,offline_candidate_population=s["shadow_adapter_candidate_population"],built_groups=sum(x["bundle_built"] for x in rows),built_source_pairs=sum(x["population"] for x in rows if x["bundle_built"]),decoded_source_pairs=sum(x["population"] for x in rows if x.get("both_stages_valid") is True),exact_io_source_pairs=sum(x["population"] for x in rows if x.get("all_io_exact") is True),exact_resource_source_pairs=sum(x["population"] for x in rows if x.get("direct_resource_names_types_exact") is True),named_resource_graph_exact_pairs=sum(x["population"] for x in rows if x.get("named_resource_graph_exact") is True),varying_type_multiset_exact_pairs=sum(x["population"] for x in rows if all(z["type_multiset_exact"] for z in x.get("varying_shape",{"missing":{"type_multiset_exact":False}}).values())),strict_original_shader_admitted=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_ADAPTER_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SHADOW_ADAPTER_GROUPS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history();adapter_history()
    def test_io_shape(self):
        old={"0":{"outputs":{"0":"vec2","1":"vec3"}},"4":{"inputs":{"0":"vec2","1":"vec3"}}}
        new={"0":[{"outputs":{"1":"vec2","0":"vec3"}}],"4":[{"inputs":{"1":"vec2","0":"vec3"}}]}
        q=io_shape(old,new);self.assertTrue(q["vertex_to_fragment"]["type_multiset_exact"]);self.assertFalse(q["vertex_to_fragment"]["location_type_exact"])
    def test_guard_failure(self):
        from unittest.mock import patch
        with patch.object(guard,"probe",return_value=("same",{"applied":False})):
            p,r=adapt("same",Path("."),2);self.assertIsNone(p);self.assertFalse(r["guard_exact"])
    def test_coordinate_failure(self):
        from unittest.mock import patch
        with patch.object(guard,"probe",return_value=("guarded",{"applied":True,"offline_binary_identity":True})),patch.object(coordinate,"probe",return_value=("guarded",{"applied":False})):
            p,r=adapt("same",Path("."),2);self.assertIsNone(p);self.assertFalse(r["coordinate_exact"])
    def test_all_gates(self):
        from unittest.mock import patch
        with patch.object(guard,"probe",return_value=("g",{"applied":True,"offline_binary_identity":True})),patch.object(coordinate,"probe",return_value=("c",{"applied":True,"offline_binary_identity":True})),patch.object(semantic,"probe",return_value=("float4 gt_vs_main(){return 0;} float4 gt_fs_main(){return 0;}",{"applied":True,"comparison_only_location_remap":True})):
            p,r=adapt("same",Path("."),2);self.assertNotIn("use_dxc",p);self.assertIn("only_renderers vulkan",p);self.assertTrue(r["comparison_only_location_remap"])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
