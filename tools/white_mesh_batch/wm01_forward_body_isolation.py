"""Bounded source-derived ForwardBase body isolation, not material/runtime admission.
Compare exact single bodies restricted/unrestricted, no SVC and no router.
Only anonymous group/count diagnostics leave private staging.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
P=base.P;need=base.need;sha=base.sha
from tools.white_mesh_batch import wm01_forward_base_routers as forward
def history():
    forward.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47478989761.json").read_text());q=a["observation"];r=a["stage"]
    need(a["run"]==47478989761 and a["job"]==145545165379 and a["head"]=="dbb4894587aaf5ff9df1b02ed709ed7a9e4c1bdf" and a["conclusion"]=="failure" and a["artifact"]["id"]==15914569025 and a["authored_controls"]==3)
    need(r["source_owners_rehashed"] is True and r["forward_exact_original_pairs_staged"]==120 and r["forward_original_programs_translated"]==120 and r["forward_original_parameter_blobs"]==78 and r["forward_offline_pair_census"]["counts"]["accepted"]==120)
    need(q["source_bundles_built"]==0 and q["authored_bundles_built"]==2 and [x["compiler_errors"] for x in q["rows"]]==[1,1,0,0] and [x["registered"] for x in q["rows"]]==[80,40,80,40])
    a=json.loads(Path("clients/WHITE_MESH/actual-47479784737.json").read_text());q=a["observation"];r=a["stage"]
    need(a["run"]==47479784737 and a["job"]==145547736999 and a["head"]=="ac390d71607c11d92f51ad85dddf9dc7a1b23f03" and a["conclusion"]=="success" and a["artifact"]["id"]==15915023792 and a["authored_controls"]==3)
    need(r["source_owners_rehashed"] is True and r["integrated_unique_svc_requests"]==348 and r["integrated_source_subshader_pass_counts"]==[4,3] and q["decoded_pairs"]==q["exact_vertex_keys"]==q["exact_fragment_keys"]==524 and q["authored_integrated_key_coverage_exact"] is True)
def restrict(program):
    needle="#pragma use_dxc vulkan";need(program.count(needle)==1 and "#pragma only_renderers" not in program)
    return program.replace(needle,"#pragma only_renderers vulkan\n"+needle,1)
def groups(entries):
    # Group only byte-identical complete composed bodies within one pass.
    result={}
    for ordinal,pi,k,code,modules in entries:
        h=(pi,sha(code.encode()))
        if h not in result:result[h]=[]
        need(not result[h] or result[h][0][3]==code)
        result[h].append((ordinal,pi,k,code,modules))
    return list(result.values())
def capture(parsed,selected,composed,out):
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];entries=[]
    for i,(pi,k,*_) in enumerate(selected):
        folder=composed/f"pair-{i:04d}";code=(folder/"combined.hlsl").read_text()
        modules={str(model):forward.adapt.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
        entries.append((i,pi,k,code,modules))
    need(len(entries)==120)
    lanes=[]
    def add(pi,mode,group,program,members,expected,keys,active):
        i=len(lanes);raw,name,snapshot=base.materials.single_shader(parsed,pi,i,program)
        (P/f"probe{i}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=i,source_pass=pi,mode=mode,group=group,member_ordinals=members,name=name,sha256=sha(raw),shadow=False,instanced=False,keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=[dict(keywords=sorted(names[j] for j in k),modules=m) for k,m in zip(keys,expected,strict=True)],expected=snapshot))
    grouped=groups(entries);need(2<=len(grouped)<=120)
    for group,g in enumerate(grouped):
        i,pi,k,code,modules=g[0]
        need(all(e[4]==modules for e in g))
        program=base.sample.program(code)
        # Existing sample.program is restricted; change only the renderer pragma.
        need(program.count("#pragma only_renderers vulkan")==1)
        for mode,body in (("single_restricted",program),("single_unrestricted",program.replace("#pragma only_renderers vulkan\n","",1))):
            add(pi,mode,group,body,[e[0] for e in g],[modules],[frozenset()],set())
    need(len(lanes)==2*len(grouped) and len(lanes)<=240)
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(forward_body_isolation_ready=True,forward_body_groups=len(grouped),forward_body_group_population=[len(g) for g in grouped],forward_body_lanes=len(lanes),forward_exact_original_pairs_staged=120,forward_original_program_routing_admitted=False)
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            def hook(parsed,table,distinct,routes,root,measurements,report):
                selected,composed=forward.recover(parsed,table,distinct,routes,root,measurements,report);capture(parsed,selected,composed,report)
            base.domain.direct.run(a,o,multi_geometry_hook=lambda *args:base.domain.observe(*args,program_hook=hook))
            need(o["source_owners_rehashed"] is True and o["forward_body_isolation_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_FORWARD_BODY_ISOLATION"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FORWARD_BODY_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_FORWARD_BODY_ISOLATION" else 2
def registers(messages):
    """Public diagnostic vocabulary only; never emit literal source text."""
    text=" ".join((x.get("message") or "")+" "+(x.get("details") or "") for x in messages).casefold()
    return [k for k in ("invalid register","invalid register number","invalid register specification","invalid register semantic","expected register","expected a register","expected resource","register type","register index","register space","register class","expected 'b'","expected 't'","expected 's'","expected 'u'","resource binding","constant buffer","packoffset","register overlap","out of range","unexpected register","invalid spir-v","expected binding") if k in text]
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,engine_routes_verified=False,original_renderer_draw_verified=False,original_material_binding_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_FORWARD_BODY_ISOLATION" and s["source_owners_rehashed"] is True and s["forward_exact_original_pairs_staged"]==120)
        pkt=json.loads((P/"input.json").read_text());n=s["forward_body_lanes"];need(pkt["run_id"]==run and len(pkt["lanes"])==n==2*s["forward_body_groups"] and n<=240)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==n and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        rows=[];o["rows"]=rows
        for i,(x,b) in enumerate(zip(pkt["lanes"],r["rows"],strict=True)):
            need(x["ordinal"]==b["ordinal"]==i and x["sha256"]==sha((P/f"probe{i}.shader").read_bytes()))
            messages=b.get("compiler_messages") or []
            row=dict(ordinal=i,source_pass=x["source_pass"],group=x["group"],population=len(x["member_ordinals"]),mode=x["mode"],bundle_built=b["built"],compiler_errors=b["compiler_errors"],phase=b["phase"],compiler_diagnostics=base.diagnostic(messages,(P/f"probe{i}.shader").read_text()),register_diagnostic_classes=registers(messages),diagnostics_complete=not b.get("compiler_messages_truncated") and len(messages)==b["compiler_errors"]);rows.append(row)
            if not b["built"]:continue
            data=(P/f"bundle{i}"/"wm01-forward-body").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==b["bundle_sha256"])
            env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
            expected={"wm01_keyword_shader":"Shader"}|({"wm01_keyword_material":"Material"} if x["instanced"] else {})
            assets=serialized_container(owners[0],owners[0].read_typetree(),expected,{})
            t=assets["wm01_keyword_shader"].read_typetree();parsed=t["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(t["platforms"])==[18])
            names=parsed["m_KeywordNames"];flags=dict(zip(names,parsed["m_KeywordFlags"],strict=True))
            passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
            row["property_count_exact"]=len(parsed["m_PropInfo"]["m_Props"])==27
            row["lod_exact"]=parsed["m_SubShaders"][0]["m_LOD"]==x["expected"]["lod"]
            (platform,segments),=list(decoded_platforms(t));entries=records(segments);need(platform==18)
            v=base.lookup(stage_variants(passes[0]["progVertex"]),names,entries);f=base.lookup(stage_variants(passes[0]["progFragment"]),names,entries)
            if not f:f=v
            row["vertex_keys"]=base.prior.compare(x,set(v),flags);row["fragment_keys"]=base.prior.compare(x,set(f),flags)
            tmp=P/f"decoded{i}";tmp.mkdir(mode=0o700);cache={};counts=Counter()
            for y in x["variants"]:
                k=frozenset(y["keywords"])
                if k not in v or k not in f:counts["missing_key"]+=1;continue
                try:
                    actual=base.decode(v[k]|f[k],entries,decoder,tmp,cache)
                    if not actual["0"] or not actual["4"]:counts["missing_stage"]+=1;continue
                    c=base.sample.compare_modules(y["modules"],actual);counts["both_stages_valid"]+=1
                    if all(c[z] for z in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible")):counts["all_io_exact"]+=1
                    if c["vertex_resource_names_types_exact"] and c["fragment_resource_names_types_exact"]:counts["direct_resource_names_types_exact"]+=1
                except Exception:counts["module_measurement_failure"]+=1
            row["module_census"]=dict(counts)
        need(len(rows)==n and all(x["diagnostics_complete"] for x in rows))
        pair_counts=Counter();weighted=Counter()
        for i in range(0,n,2):
            a,b=rows[i:i+2];need(a["group"]==b["group"] and a["population"]==b["population"])
            category=("both_built" if a["bundle_built"] and b["bundle_built"] else "restricted_only" if a["bundle_built"] else "unrestricted_only" if b["bundle_built"] else "both_failed")
            pair_counts[category]+=1;weighted[category]+=a["population"]
        need(sum(weighted.values())==120)
        o.update(status="OBSERVED_FORWARD_BODY_ISOLATION",phase="complete",measurement_complete=True,body_groups=dict(pair_counts),source_pair_population_by_outcome=dict(weighted),strict_original_shader_admitted=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FORWARD_BODY_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_FORWARD_BODY_ISOLATION" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_restrict(self):self.assertEqual(restrict("#pragma use_dxc vulkan"),"#pragma only_renderers vulkan\n#pragma use_dxc vulkan")
    def test_group(self):self.assertEqual([len(g) for g in groups([(0,2,(),"a",{}),(1,2,(),"a",{}),(2,6,(),"a",{}),(3,2,(),"b",{})])],[2,1,1])
    def test_diagnostic(self):self.assertEqual(registers([{"message":"invalid register number private"}]),["invalid register","invalid register number"])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
