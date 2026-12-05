"""Seven-pass authored integration control for the original two-subshader topology.
Only source declaration keys, properties and render-state layout are reused.
The shader bodies and unique diagnostic pass names are authored. No recovery
claim, no material engine selection, and no orphan route assignment.
"""
import argparse,contextlib,copy,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from tools.white_mesh_batch import wm01_forward_base_routers as forward
from tools.white_mesh_batch import wm01_keyword_strip_probe as strip
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_direct_multi_layout_repair as repair
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
P=base.P;need=base.need;sha=base.sha
def registrations(lanes):
    return [{"mode":mode,"keywords":list(k)} for mode,k in sorted({(lane["mode"],tuple(v["keywords"])) for lane in lanes for v in lane["variants"]})]
def stage_packet(parsed,routes,measurements,out):
    from scripts.w1_depth_shaderlab import tags,render_state
    need(not P.exists());P.mkdir(mode=0o700)
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];props=parsed["m_PropInfo"]["m_Props"]
    need(len(props)==27 and sum(len(s["m_Passes"]) for s in parsed["m_SubShaders"])==7)
    shader_name="Hidden/WM01/IntegratedAuthoredDomain"
    lines=["// authored bodies, source layout and keyword domain only",f'Shader "{shader_name}" {{',"Properties {",*[repair.serialize_row(parsed,p) for p in props],"}"]
    lanes=[];source_pass_names=[];subshaders=[]
    for si,sub in enumerate(parsed["m_SubShaders"]):
        lines.extend(["SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"])])
        subshaders.append(dict(lod=sub["m_LOD"],tags=sub["m_Tags"],count=len(sub["m_Passes"])))
        for li,p in enumerate(sub["m_Passes"]):
            pi=len(lanes);v,f,pk,ov,of=routes[pi];keys={frozenset(cover.prior.route.keyword_key(k,len(names))) for k in pk}
            mode=cover.MODES[pi];need(measurements[pi]["light_mode"]==mode and len(keys)==cover.COUNTS[pi])
            raw,lane=strip.fixture(names,flags,keys,pi,mode);text=raw.decode();program=text[text.index("HLSLPROGRAM"):text.index("ENDHLSL")+len("ENDHLSL")]
            # Distinguish actual pass bodies even where keys overlap.
            program=program.replace("0.25,0.5,1)",f"{(pi+1)/16:.4f},0.5,1)")
            need(program.count("HLSLPROGRAM")==program.count("ENDHLSL")==1)
            state=copy.deepcopy(p["m_State"]);need(state["m_LOD"]==sub["m_LOD"])
            source_pass_names.append(state.get("m_Name",""));state["m_Name"]=lane["pass_name"];state["m_LOD"]=0
            lines.extend(["Pass {",render_state(state,allow_selective_color_mask=True),program,"}"])
            lane.update(subshader=si,local_pass=li,expected_state=copy.deepcopy(p["m_State"]),expected_type=p["m_Type"],expected_lod=sub["m_LOD"])
            lanes.append(lane)
        lines.append("}")
    # Omit source Fallback and CustomEditor in this authored diagnostic; no
    # implicit external pass import, no editor customization.
    lines.append("}");raw=("\n".join(lines)+"\n").encode();need(len(raw)<4*1024**2)
    requests=registrations(lanes);need(0<len(requests)<=524 and len(lanes)==7)
    packet=dict(name=shader_name,sha256=sha(raw),lanes=lanes,registrations=requests,properties=props,subshaders=subshaders)
    (P/"candidate.shader").write_bytes(raw);(P/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    mode_population={m:sum(r["mode"]==m for r in requests) for m in sorted({r["mode"] for r in requests})}
    out.update(integrated_domain_ready=True,integrated_source_passes=7,integrated_source_subshader_pass_counts=[s["count"] for s in subshaders],integrated_source_pass_names_distinct=len(set(source_pass_names)),integrated_source_pass_names_empty=sum(not x for x in source_pass_names),integrated_projected_pass_keys=524,integrated_unique_svc_requests=len(requests),integrated_svc_requests_by_mode=mode_population,integrated_svc_cross_pass_duplicates=524-len(requests),authored_shader_bodies=True)
def hook(parsed,table,distinct,routes,root,measurements,out):stage_packet(parsed,routes,measurements,out)
def stage(manifest,out,run):
    forward.history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            cover.prior.direct.run(a,o,multi_geometry_hook=lambda *args:cover.prior.observe(*args,program_hook=hook))
            need(o["source_owners_rehashed"] is True and o["integrated_domain_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_INTEGRATED_AUTHORED_DOMAIN"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_INTEGRATED_DOMAIN_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_INTEGRATED_AUTHORED_DOMAIN" else 2
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,authored_shader_bodies=True,original_shader_programs_installed=False,engine_routes_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_INTEGRATED_AUTHORED_DOMAIN" and s["source_owners_rehashed"] is True and s["integrated_projected_pass_keys"]==524)
        packet=json.loads((P/"input.json").read_text());need(packet["run_id"]==run and len(packet["lanes"])==7 and packet["registrations"]==registrations(packet["lanes"]) and sha((P/"candidate.shader").read_bytes())==packet["sha256"])
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        o.update(editor_phase=r["phase"],editor_failure_category=r.get("failure_category") if r.get("failure_category") in {"InvalidOperationException","ArgumentException","UnityException","IOException"} else None,registered=r["registered"],rejected=r["rejected"],requested=r["requested"],compiler_errors=r["compiler_errors"],bundle_built=r["built"],registration_error_categories=dict(Counter(base.prior.reason(x) for x in r.get("registration_errors") or [])))
        rows=[];o["rows"]=rows
        callbacks=r.get("compiler_rows") or []
        need(all(type(x["ordinal"]) is int and 0<=x["ordinal"]<7 for x in callbacks))
        for i,x in enumerate(packet["lanes"]):rows.append(dict(ordinal=i,mode=x["mode"],compiler_callbacks=strip.census(x,[a for a in callbacks if a["ordinal"]==i])))
        need(r["built"] is True and r["compiler_errors"]==0)
        data=(P/"bundle"/"wm01-integrated-domain").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==r["bundle_sha256"])
        env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_variants":"ShaderVariantCollection","wm01_integrated_material":"Material"},o)
        tree=assets["wm01_integrated_shader"].read_typetree();z=tree["m_ParsedForm"];need(z["m_Name"]==packet["name"] and list(tree["platforms"])==[18])
        (platform,segments),=list(decoded_platforms(tree));need(platform==18);entries=records(segments)
        names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True))
        o["properties_exact"]=layout.packed(z["m_PropInfo"]["m_Props"])==layout.packed(packet["properties"])
        o["subshader_topology_exact"]=[len(a["m_Passes"]) for a in z["m_SubShaders"]]==[a["count"] for a in packet["subshaders"]]
        need(o["subshader_topology_exact"])
        tmp=P/"decoded";tmp.mkdir(mode=0o700);cache={}
        for i,(x,row) in enumerate(zip(packet["lanes"],rows,strict=True)):
            sub=z["m_SubShaders"][x["subshader"]];p=sub["m_Passes"][x["local_pass"]]
            row["lightmode"]=forward.tag_observation(p,x["mode"])
            row["source_tag_table_exact"]=layout.packed(p["m_State"]["m_Tags"])==layout.packed(x["expected_state"]["m_Tags"])
            row["diagnostic_pass_name_exact"]=p["m_State"]["m_Name"]==x["pass_name"]
            row["diagnostic_pass_name_casefold_exact"]=p["m_State"]["m_Name"].casefold()==x["pass_name"].casefold()
            row["lod_pass_type_exact"]=sub["m_LOD"]==x["expected_lod"] and p["m_Type"]==x["expected_type"]
            row["non_name_state_exact"]=layout.packed({k:v for k,v in p["m_State"].items() if k!="m_Name"})==layout.packed({k:v for k,v in x["expected_state"].items() if k!="m_Name"})
            v=base.lookup(stage_variants(p["progVertex"]),names,entries);f=base.lookup(stage_variants(p["progFragment"]),names,entries);row["combined_fragment_table"]=not bool(f)
            if not f:f=v
            def normalize(m):
                result={}
                for k,idx in m.items():result.setdefault(strip.projected(x,k),set()).update(idx)
                return result
            v=normalize(v);f=normalize(f);row["vertex_keys"]=base.prior.compare(x,set(v),flags);row["fragment_keys"]=base.prior.compare(x,set(f),flags)
            want={frozenset(a["keywords"]) for a in x["variants"]};valid=ambiguous=0
            for k in want&v.keys()&f.keys():
                a=base.decode(v[k]|f[k],entries,decoder,tmp,cache)
                if a["0"] and a["4"]:valid+=1
                if len(a["0"])!=1 or len(a["4"])!=1:ambiguous+=1
            row.update(decoded_pairs=valid,ambiguous_pairs=ambiguous)
        o.update(decoded_pairs=sum(x["decoded_pairs"] for x in rows),exact_vertex_keys=sum(x["vertex_keys"]["exact_matches"] for x in rows),exact_fragment_keys=sum(x["fragment_keys"]["exact_matches"] for x in rows))
        need(o["properties_exact"] and r["registered"]==r["requested"]==len(packet["registrations"]) and r["rejected"]==0)
        need(all(x["lightmode"]["casefold_exact"] and x["diagnostic_pass_name_casefold_exact"] and x["lod_pass_type_exact"] and x["decoded_pairs"]==cover.COUNTS[i] and x["ambiguous_pairs"]==0 and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) and x["compiler_callbacks"][0]["missing_original"]==x["compiler_callbacks"][0]["removed_original"]==x["compiler_callbacks"][0]["unexpected_kept"]==0 for i,x in enumerate(rows)))
        o.update(status="OBSERVED_INTEGRATED_AUTHORED_DOMAIN",phase="complete",authored_integrated_key_coverage_exact=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_INTEGRATED_DOMAIN_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_INTEGRATED_AUTHORED_DOMAIN" else 2
class Controls(unittest.TestCase):
    def test_history(self):forward.history()
    def test_svc_union(self):
        a=dict(mode="ForwardBase",variants=[dict(keywords=["A"]),dict(keywords=["B"])])
        b=dict(mode="ForwardBase",variants=[dict(keywords=["B"])])
        c=dict(mode="ShadowCaster",variants=[dict(keywords=["B"])])
        self.assertEqual(len(registrations([a,b,c])),3)
    def test_same_key_different_pass_mode(self):
        self.assertEqual(len(registrations([dict(mode=m,variants=[dict(keywords=[])]) for m in ("ForwardBase","ShadowCaster")])),2)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
