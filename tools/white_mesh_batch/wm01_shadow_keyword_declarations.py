"""Source-keyword declarations with authored probe bodies, not recovered shaders.
Compare actual Unity Android variant registration and serialized key/flag tables
for the two exactly factorable ShadowCaster domains. No game route selection.
"""
import argparse,contextlib,hashlib,itertools,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as prior
P=Path("wm01-multi-layout-private")
PROJECT=Path("wm01-multi-layout-project")
def need(x):prior.need(x)
def sha(x):return hashlib.sha256(x).hexdigest()
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47465916331.json").read_text());q=a["observation"]
    need(a["run"]==47465916331 and a["job"]==145502554189 and a["head"]=="12811e1d898304499797ffc061bfa24003aef0af" and a["conclusion"]=="success" and a["authored_controls"]==5 and a["artifact"]["id"]==15909851692)
    need(q["source_owners_rehashed"] is True and q["multi_keyword_domain_measurement_complete"] is True and q["multi_keyword_full_pairs"]==524 and q["multi_keyword_saved_raw_flag_counts"]==[{"1":2},{"1":1}] and q["multi_keyword_pragmas_admitted"] is False)
    rows=q["multi_keyword_domains"];need([r["light_mode"] for r in rows]==["ForwardBase","ForwardAdd","ShadowCaster","Deferred","ForwardBase","ForwardAdd","ShadowCaster"])
    need([r["paired_domain"]["one_hot_declaration_shape_possible"] for r in rows]==[False,False,True,False,False,False,True])
def failed_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47466873967.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47466873967 and a["job"]==145505746562 and a["head"]=="8948ad448fc2b7a488c7bda9216f97850c8c8b9a" and a["conclusion"]=="failure" and a["authored_controls"]==5 and a["artifact"]["id"]==15910051766)
    need(s["source_owners_rehashed"] is True and q["measurement_complete"] is True and len(q["rows"])==4)
    for i,r in enumerate(q["rows"]):
        need(r["ordinal"]==i and r["bundle_built"] is True and r["compiler_errors"]==r["registered"]==0 and r["registration_rejected"]==r["requested"]==(32 if i<2 else 16))
        need(all(r[z]["exact_matches"]==16 and r[z]["flag_mismatches"]==r[z]["unexpected"]==0 for z in ("vertex","fragment")))
    for pi,count in ((2,16),(6,8)):
        need(all(x["saved_absent_pass"]==1 and x["pass_saved_union"]["paired"]==count for x in s["multi_pass_local_material_projection"][pi]))
def groups(keys,flags):
    keys=set(map(frozenset,keys));need(bool(keys) and len(keys)<=32)
    active=set().union(*keys);need(not set.intersection(*(set(k) for k in keys)))
    left=set(active);result=[]
    while left:
        seed=min(left);g={seed};prev=set()
        while prev!=g:
            prev=set(g);g.update(i for i in left if any(not any({i,j}<=k for k in keys) for j in prev if i!=j))
        left-=g;choices={k&g for k in keys}
        need(all(len(k)<=1 for k in choices) and len({flags[i] for i in g})==1 and choices- {frozenset()}=={frozenset({i}) for i in g})
        result.append((sorted(g),frozenset() in choices,flags[seed]))
    all_keys={frozenset(x for group in combo for x in group) for combo in itertools.product(*[([() ] if empty else [])+[(i,) for i in g] for g,empty,b in result])}
    need(all_keys==keys)
    return result
def pass_projection(p,v,f,wanted,flags):
    used=set().union(*v,*f);paired_used=set().union(*p);flag1={i for i,b in enumerate(flags) if b==1}
    rows=[]
    for w in wanted:
        row=dict(saved_absent_pass=len(w-used),saved_absent_paired=len(w-paired_used),saved_active_pass=len(w&used))
        for name,scope in (("pass_flag1",used&flag1),("paired_flag1",paired_used&flag1),("pass_saved_union",used&set().union(*wanted))):
            match=lambda k:k&scope==w&scope
            row[name]=dict(paired=sum(match(k) for k in p),orphan_vs=sum(match(k) for k in v-p),orphan_fs=sum(match(k) for k in f-p))
        rows.append(row)
    return rows
def fixture(names,flags,keys,ordinal,shadow,*,restrict=True,mode="restricted",instanced=False):
    active=sorted(set().union(*keys));decl=[]
    for g,empty,b in groups(keys,flags):
        need(b in (0,1))
        decl.append("#pragma "+("multi_compile_local" if b==1 else "multi_compile")+" "+(" __ " if empty else "")+" ".join(names[i] for i in g))
    title=f"Hidden/WM01/KeywordProbe{ordinal}"
    mask=["float keywordMask(){float v=0.0;"]
    for j,i in enumerate(active):
        mask += [f"#if defined({names[i]})",f"v += {1<<j}.0;","#endif"]
    mask+=["return v;}"]
    raw="\n".join([f'Shader "{title}" {{ SubShader {{ Pass {{', 'Tags { "LightMode"="ShadowCaster" }' if shadow else '',"HLSLPROGRAM","#pragma target 4.5","#pragma only_renderers vulkan" if restrict else "", "#pragma use_dxc vulkan","#pragma vertex vert","#pragma fragment frag",*decl,*mask,
        "struct V {float4 p:SV_Position;};",
        "V vert(float4 p:POSITION){V o;o.p=p+float4(keywordMask()*0.000001,0,0,0);return o;}",
        "float4 frag(V i):SV_Target{return float4(keywordMask()/256.0,0.25,0.5,1);}",
        "ENDHLSL","} } }",""]).encode()
    return raw,dict(ordinal=ordinal,name=title,shadow=shadow,mode=mode,instanced=instanced,sha256=sha(raw),keywords=[dict(name=names[i],flag=flags[i]) for i in active],variants=[dict(keywords=sorted(names[i] for i in k)) for k in sorted(keys,key=lambda x:tuple(sorted(x)))])
def stage_hook(names,flags,wanted,routes,measurements,out):
    need(len(routes)==7 and not P.exists());P.mkdir(mode=0o700);lanes=[];projections=[]
    for pi,(v,f,p,ov,of) in enumerate(routes):
        convert=lambda ks:{frozenset(prior.route.keyword_key(k,len(names))) for k in ks}
        pk,vk,fk=convert(p),convert(v),convert(f)
        projections.append(pass_projection(pk,vk,fk,wanted,flags))
        if pi not in (2,6):continue
        need(pk==vk==fk and len(pk)==(32 if pi==2 else 16) and measurements[pi]["light_mode"]=="ShadowCaster")
        for mode,restrict,instanced in (("restricted",True,False),("editor_unrestricted",False,False),("editor_unrestricted_instanced_material",False,True)):
            i=len(lanes);raw,row=fixture(names,flags,pk,i,True,restrict=restrict,mode=mode,instanced=instanced);row["source_pass"]=pi
            (P/f"probe{i}.shader").write_bytes(raw);lanes.append(row)
    for shadow in (False,True):
        i=len(lanes);raw,row=fixture(["WM01_AUTHORED_TOGGLE"],[1],{frozenset(),frozenset({0})},i,shadow,restrict=False,mode="authored_control");row["source_pass"]=-1
        (P/f"probe{i}.shader").write_bytes(raw);lanes.append(row)
    need(len(lanes)==8)
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(multi_shadow_declaration_staged=True,multi_shadow_lane_counts=[len(x["variants"]) for x in lanes],multi_pass_local_material_projection=projections,multi_shadow_scope_mapping_hypothesis=True)
def stage(manifest,out,run):
    history();failed_history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        def hook(*args):prior.observe(*args,shadow_hook=stage_hook)
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            prior.direct.run(a,o,multi_geometry_hook=hook)
            need(o["source_owners_rehashed"] is True and o["multi_shadow_declaration_staged"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_ORIGINAL_SHADOW_KEYWORD_DECLARATIONS"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_KEYWORD_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_ORIGINAL_SHADOW_KEYWORD_DECLARATIONS" else 2
def observed_keys(table,names,entries):
    result=set();invalid=0
    for _,_,r in table:
        ids=r.get("m_KeywordIndices")
        if any(r.get(k) for k in ("m_GlobalKeywordIndices","m_LocalKeywordIndices")) or type(ids) is not list or len(ids)!=len(set(ids)) or not all(type(i) is int and 0<=i<len(names) for i in ids):
            invalid+=1;continue
        ix=r.get("m_BlobIndex")
        if type(ix) is not int or not 0<=ix<len(entries) or not entries[ix][1]:
            invalid+=1;continue
        result.add(frozenset(names[i] for i in ids))
    return result,invalid
def compare(keys,actual,flags):
    want={frozenset(x["keywords"]) for x in keys["variants"]};declared={x["name"]:x["flag"] for x in keys["keywords"]}
    active=set().union(*actual);return dict(expected=len(want),observed=len(actual),exact_matches=len(want&actual),missing=len(want-actual),unexpected=len(actual-want),active_non_source_names=len(active-declared.keys()),declared_flags_checked=len(declared.keys()&flags.keys()),flag_mismatches=sum(flags[n]!=declared[n] for n in declared.keys()&flags.keys()),missing_declared_flags=len(declared.keys()-flags.keys()))
PUBLIC_AXES={"INSTANCING_ON","PROCEDURAL_INSTANCING_ON","DOTS_INSTANCING_ON","SHADOWS_DEPTH","SHADOWS_CUBE","SHADOWS_SCREEN","UNITY_PASS_SHADOWCASTER","LOD_FADE_CROSSFADE","LIGHTMAP_ON","DYNAMICLIGHTMAP_ON","STEREO_INSTANCING_ON","STEREO_MULTIVIEW_ON","UNITY_SINGLE_PASS_STEREO"}
def missing_axes(lane,observed):
    wanted={frozenset(x["keywords"]) for x in lane["variants"]};declared={x["name"]:x["flag"] for x in lane["keywords"]}
    rows=[]
    for n in sorted(declared):
        w=sum(n in k for k in wanted);a=sum(n in k for k in observed);m=sum(n in k for k in wanted-observed)
        if not m:continue
        rows.append(dict(axis=n if n in PUBLIC_AXES else "anonymous",raw_flag=declared[n],expected_enabled=w,observed_enabled=a,missing_enabled=m,missing_disabled=len(wanted-observed)-m))
    return rows
def reason(message):
    x=message.casefold()
    if "pass" in x and ("not found" in x or "does not have" in x or "doesn't have" in x or "no pass" in x):return "pass_or_variant_unavailable"
    if "keyword" in x and ("not found" in x or "not exist" in x or "not valid" in x or "invalid" in x):return "keyword_invalid_or_unavailable"
    if "variant" in x:return "variant_rejected"
    if "keyword" in x:return "keyword_rejected"
    return "other_argument_exception"
def compiler_census(lane,rows):
    wanted={frozenset(x["keywords"]) for x in lane["variants"]}
    result=[]
    for stage in ("Vertex","Fragment"):
        group=[r for r in rows if r["stage"]==stage]
        actual={frozenset(r["keywords"]) for r in group if r["platform"]=="Vulkan"}
        result.append(dict(stage=stage,callbacks_rows=len(group),non_vulkan_rows=sum(r["platform"]!="Vulkan" for r in group),exact_matches=len(wanted&actual),missing=len(wanted-actual),unexpected=len(actual-wanted),missing_axes=missing_axes(lane,actual)))
    return result
def verify(stage_path,out,run):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,authored_shader_bodies=True,original_shader_programs_installed=False,engine_routes_verified=False,original_material_binding_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_ORIGINAL_SHADOW_KEYWORD_DECLARATIONS" and s["source_owners_rehashed"] is True and s["multi_shadow_lane_counts"]==[32,32,32,16,16,16,2,2])
        pkt=json.loads((P/"input.json").read_text());need(pkt["run_id"]==run and len(pkt["lanes"])==8)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==8 and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        rows=[];o["rows"]=rows
        for i,(x,b) in enumerate(zip(pkt["lanes"],r["rows"],strict=True)):
            need(x["ordinal"]==b["ordinal"]==i and b["requested"]==len(x["variants"]) and x["sha256"]==sha((P/f"probe{i}.shader").read_bytes()))
            row=dict(ordinal=i,source_pass=x["source_pass"],shadow=x["shadow"],mode=x["mode"],instanced_material=x["instanced"],requested=b["requested"],registered=b["registered"],registration_rejected=b["rejected"],compiler_errors=b["compiler_errors"],bundle_built=b["built"],phase=b["phase"]);rows.append(row)
            from collections import Counter
            errors=b.get("registration_errors") or []
            row["registration_error_categories"]=dict(Counter(reason(m) for m in errors))
            row["registration_argument_exceptions"]=len(errors)
            row["registration_add_or_contains_false"]=b["add_or_contains_false"]
            need(row["registration_argument_exceptions"]+row["registration_add_or_contains_false"]==row["registration_rejected"])
            declared={v["name"]:v["flag"] for v in x["keywords"]}
            space={v["name"]:v["overridable"] for v in b.get("keyword_space") or []}
            row["editor_keyword_space_missing"]=len(declared.keys()-space.keys())
            row["editor_keyword_scope_mismatches"]=sum(space[n]!=(declared[n]==0) for n in declared.keys()&space.keys())
            row["compiler_callbacks"]=compiler_census(x,b.get("compiler_rows") or [])
            if not b["built"]:continue
            path=P/f"bundle{i}"/"wm01-keyword-probe";data=path.read_bytes();need(0<len(data)<=32*1024**2 and sha(data)==b["bundle_sha256"])
            env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
            audit={};assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_keyword_shader":"Shader","wm01_keyword_variants":"ShaderVariantCollection"}|({"wm01_keyword_material":"Material"} if x["instanced"] else {}),audit)
            t=assets["wm01_keyword_shader"].read_typetree();parsed=t["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(t["platforms"])==[18])
            names=parsed["m_KeywordNames"];flags=dict(zip(names,parsed["m_KeywordFlags"],strict=True));need(len(flags)==len(names))
            passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
            (platform,segments),=list(decoded_platforms(t));entries=records(segments);need(platform==18)
            v=stage_variants(passes[0]["progVertex"]);f=stage_variants(passes[0]["progFragment"])
            for label,table in (("vertex",v),("fragment",f or v)):
                ks,invalid=observed_keys(table,names,entries);row[label]=compare(x,ks,flags)|dict(invalid_rows=invalid,combined_table=label=="fragment" and not f,missing_axes=missing_axes(x,ks))
            row["exact_declaration_metadata"]=all(row[label]["missing"]==row[label]["unexpected"]==row[label]["flag_mismatches"]==row[label]["missing_declared_flags"]==row[label]["invalid_rows"]==0 for label in ("vertex","fragment"))
        o.update(measurement_complete=len(rows)==8,exact_declaration_lanes=sum(z.get("exact_declaration_metadata") is True for z in rows))
        need(all(z["bundle_built"] and z["compiler_errors"]==0 and z["requested"]==z["registered"]+z["registration_rejected"] for z in rows))
        o.update(source_shadow_strict_lanes=sum(z["registered"]==z["requested"] and z.get("exact_declaration_metadata") is True for z in rows[:6]),authored_control_lanes_exact=sum(z["registered"]==z["requested"] and z.get("exact_declaration_metadata") is True for z in rows[6:]))
        if all(z["registered"]==z["requested"] and z.get("exact_declaration_metadata") is True for z in rows):
            o.update(status="OBSERVED_SHADOW_KEYWORD_DECLARATION_METADATA",phase="complete")
        else:o.update(status="OBSERVED_SHADOW_KEYWORD_REGISTRATION_DISCRIMINATOR",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_KEYWORD_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SHADOW_KEYWORD_DECLARATION_METADATA" else 2
class Controls(unittest.TestCase):
    def test_history(self):history();failed_history()
    def test_group_product(self):self.assertEqual(groups([(),(0,),(1,),(2,),(0,2),(1,2)],[1,1,0]),[([0,1],True,1),([2],True,0)])
    def test_reject_correlated(self):
        with self.assertRaises(ValueError):groups([(),(0,1),(0,2),(1,2)],[1,1,1])
    def test_missing_pass_axis(self):
        p={frozenset(),frozenset({1})}
        q=pass_projection(p,p,p,[{0},{1}],[1,1])
        self.assertEqual(q[0]["saved_absent_pass"],1);self.assertEqual(q[0]["pass_flag1"]["paired"],1)
    def test_missing_axis(self):
        row={"variants":[{"keywords":[]},{"keywords":["INSTANCING_ON"]}],"keywords":[{"name":"INSTANCING_ON","flag":0}]}
        q=missing_axes(row,{frozenset()})
        self.assertEqual(q,[dict(axis="INSTANCING_ON",raw_flag=0,expected_enabled=1,observed_enabled=0,missing_enabled=1,missing_disabled=0)])
    def test_private_reason(self):
        self.assertEqual(reason("secret shader does not have a variant for pass secret"),"pass_or_variant_unavailable")
        self.assertEqual(reason("private text"),"other_argument_exception")
    def test_compiler_rows(self):
        row={"variants":[{"keywords":[]}],"keywords":[]}
        q=compiler_census(row,[dict(stage="Vertex",platform="Vulkan",keywords=[])])
        self.assertEqual(q[0]["exact_matches"],1);self.assertEqual(q[1]["missing"],1)
    def test_fixture(self):
        raw,row=fixture(["A","B","C"],[1,1,0],{frozenset(x) for x in [(),(0,),(1,),(2,),(0,2),(1,2)]},0,True)
        self.assertIn(b"multi_compile_local",raw);self.assertEqual(len(row["variants"]),6)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id)
if __name__=="__main__":raise SystemExit(main())
