"""Authored Unity keyword-stripping discriminator for original seven domains.
Real source key sets only; all programs are authored probes. One isolated
shader per original pass ordinal to avoid ambiguity of repeated LightModes.
Fixed ForwardBase DIRECTIONAL axis is explicitly projected, not inferred.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_shadow_default_routers as router
P=base.P;need=base.need;sha=base.sha
COUNTS=cover.COUNTS;COVERS=[128,640,32,128,64,320,16]
def history():
    cover.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47477150905.json").read_text());q=a["observation"]
    need(a["run"]==47477150905 and a["job"]==145539225012 and a["head"]=="1951159425713349e1d28ecc9a29c76fefb7e512" and a["conclusion"]=="success" and a["authored_controls"]==7 and a["artifact"]["id"]==15914254590)
    need(q["source_owners_rehashed"] is True and q["keyword_cover_superset_total"]==1328 and q["keyword_cover_paired_total"]==524 and q["keyword_cover_extra_total"]==804 and q["keyword_cover_unity_admitted"] is False)
    need([r["minimum_cartesian_superset"] for r in q["keyword_cover_rows"]]==COVERS)
    b=json.loads(Path("clients/WHITE_MESH/actual-47476323423.json").read_text());r=b["observation"]
    need(b["run"]==47476323423 and b["head"]=="53dcb3bd0d82fb5c0da94029c6b07657d839ee07" and b["conclusion"]=="success" and r["isolated_visible_slots"]==r["isolated_chromatic_slots"]==3 and r["full_renderer_visible_views"]==r["full_renderer_chromatic_views"]==2 and r["captures_compared"]==32 and r["white_mesh_repair_verified"] is False)
def fixture(names,flags,keys,ordinal,mode):
    groups,fixed,superset=cover.plan(keys,flags);active=set().union(*keys)-fixed
    need({names[i] for i in fixed}==({"DIRECTIONAL"} if mode=="ForwardBase" else set()))
    need(all(flags[i]==0 for i in fixed))
    expected={frozenset(names[i] for i in k-fixed) for k in keys}
    candidates={frozenset(names[i] for i in k-fixed) for k in superset}
    need(len(expected)==len(keys) and len(candidates)==len(superset))
    decl=["#pragma "+("multi_compile_local" if flag==1 else "multi_compile")+" "+("__ " if empty else "")+" ".join(names[i] for i in g) for g,empty,flag in groups]
    # Authored distinct mask only; extras deliberately have no original
    # recovered body. The filter must remove their exact keys before build.
    mask=["float wmMask(){float v=0.0;"]
    for j,i in enumerate(sorted(active)):
        mask += [f"#if defined({names[i]})",f"v += {1<<j}.0;","#endif"]
    mask+=["return v;}"]
    name=f"Hidden/WM01/StripProbe{ordinal}"
    raw=("\n".join([f'Shader "{name}" {{ SubShader {{ Pass {{',f'Name "WM01_PASS_{ordinal}"',f'Tags {{ "LightMode"="{mode}" }}',"HLSLPROGRAM","#pragma target 4.5","#pragma use_dxc vulkan","#pragma vertex vert","#pragma fragment frag",*decl,*mask,"struct V {float4 p:SV_Position;};","V vert(float4 p:POSITION){V o;o.p=p+float4(wmMask()*0.0000001,0,0,0);return o;}","float4 frag(V i):SV_Target{return float4(wmMask()/16384.0,0.25,0.5,1);}","ENDHLSL","} } }",""])).encode()
    return raw,dict(ordinal=ordinal,source_pass=ordinal,mode=mode,pass_name=f"WM01_PASS_{ordinal}",name=name,sha256=sha(raw),instanced=True,shadow=mode=="ShadowCaster",fixed_names=sorted(names[i] for i in fixed),keywords=[dict(name=names[i],flag=flags[i]) for i in sorted(active)],variants=[dict(keywords=sorted(k)) for k in sorted(expected,key=lambda k:tuple(sorted(k)))],candidate_keys=[dict(keywords=sorted(k)) for k in sorted(candidates,key=lambda k:tuple(sorted(k)))])
def hook(names,flags,wanted,routes,measurements,out):
    need(len(routes)==7 and not P.exists());P.mkdir(mode=0o700);lanes=[]
    for pi,(v,f,p,ov,of) in enumerate(routes):
        keys={frozenset(cover.prior.route.keyword_key(k,len(names))) for k in p}
        need(len(keys)==COUNTS[pi] and measurements[pi]["light_mode"]==cover.MODES[pi])
        raw,lane=fixture(names,flags,keys,pi,cover.MODES[pi]);need(len(lane["candidate_keys"])==COVERS[pi])
        (P/f"probe{pi}.shader").write_bytes(raw);lanes.append(lane)
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(strip_probe_ready=True,strip_probe_requested=COUNTS,strip_probe_candidate_counts=COVERS,strip_probe_engine_fixed_projection=[len(x["fixed_names"]) for x in lanes],authored_shader_bodies=True)
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            cover.prior.direct.run(a,o,multi_geometry_hook=lambda *args:cover.prior.observe(*args,shadow_hook=hook))
            need(o["source_owners_rehashed"] is True and o["strip_probe_ready"] is True)
            p=P/"input.json";d=json.loads(p.read_text());d["run_id"]=run;p.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_KEYWORD_STRIP_PROBE"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_STRIP_PROBE_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_KEYWORD_STRIP_PROBE" else 2
def projected(x,key):
    # Only the one documented fixed source axis may be omitted.
    return frozenset(key)-frozenset(x["fixed_names"])
def census(x,rows):
    want={frozenset(v["keywords"]) for v in x["variants"]};candidate={frozenset(v["keywords"]) for v in x["candidate_keys"]}
    result=[]
    for stage in ("Vertex","Fragment"):
        rs=[r for r in rows if r["stage"]==stage];vulkan=[r for r in rs if r["platform"]=="Vulkan"]
        incoming={projected(x,r["keywords"]) for r in vulkan};kept={projected(x,r["keywords"]) for r in vulkan if r["kept"]};removed={projected(x,r["keywords"]) for r in vulkan if not r["kept"]}
        result.append(dict(stage=stage,callback_rows=len(rs),non_vulkan_rows=len(rs)-len(vulkan),incoming_distinct=len(incoming),kept_distinct=len(kept),removed_distinct=len(removed),missing_original=len(want-kept),unexpected_kept=len(kept-want),removed_original=len(removed&want),removed_cover_extras=len(removed&(candidate-want)),incoming_outside_cover=len(incoming-candidate),fixed_axis_observed=sum(bool(set(r["keywords"])&set(x["fixed_names"])) for r in vulkan)))
    return result
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,authored_shader_bodies=True,original_shader_programs_installed=False,engine_routes_verified=False)
    try:
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_KEYWORD_STRIP_PROBE" and s["source_owners_rehashed"] is True and s["strip_probe_requested"]==COUNTS)
        packet=json.loads((P/"input.json").read_text());need(packet["run_id"]==run and len(packet["lanes"])==7)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["input_sha256"]==sha((P/"input.json").read_bytes()) and len(r["rows"])==7)
        rows=[];o["rows"]=rows
        for i,(x,b) in enumerate(zip(packet["lanes"],r["rows"],strict=True)):
            need(x["ordinal"]==b["ordinal"]==i and b["requested"]==COUNTS[i] and len(x["candidate_keys"])==COVERS[i])
            row=dict(ordinal=i,mode=x["mode"],requested=b["requested"],registered=b["registered"],rejected=b["rejected"],bundle_built=b["built"],compiler_errors=b["compiler_errors"],phase=b["phase"],registration_error_categories=dict(Counter(base.prior.reason(z) for z in b.get("registration_errors") or [])),compiler_callbacks=census(x,b.get("compiler_rows") or []));rows.append(row)
            if not b["built"]:continue
            z,p,entries=router.read_bundle(i,x,b,True);names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True))
            v=base.lookup(stage_variants(p["progVertex"]),names,entries);f=base.lookup(stage_variants(p["progFragment"]),names,entries)
            row["combined_fragment_table"]=not bool(f)
            if not f:f=v
            def normalize(m):
                result={}
                for k,indices in m.items():result.setdefault(projected(x,k),set()).update(indices)
                return result
            v=normalize(v);f=normalize(f);row["vertex_keys"]=base.prior.compare(x,set(v),flags);row["fragment_keys"]=base.prior.compare(x,set(f),flags)
            row["serialized_lightmode_exact"]=[value for tag,value in p["m_State"]["m_Tags"]["tags"] if tag.casefold()=="lightmode"]==[x["mode"]]
            want={frozenset(a["keywords"]) for a in x["variants"]};tmp=P/f"decode-{i}";tmp.mkdir(mode=0o700);cache={};valid=0;ambiguous=0
            for k in want&v.keys()&f.keys():
                try:
                    a=router.decode(v[k]|f[k],entries,decoder,tmp,cache)
                    if a["0"] and a["4"]:valid+=1
                    if len(a["0"])!=1 or len(a["4"])!=1:ambiguous+=1
                except Exception:pass
            row["decoded_pairs"]=valid;row["ambiguous_pairs"]=ambiguous
        o.update(measurement_complete=len(rows)==7,registered_pairs=sum(x["registered"] for x in rows),bundles_built=sum(x["bundle_built"] for x in rows),decoded_pairs=sum(x.get("decoded_pairs",0) for x in rows),serialized_exact_keys=sum(x.get("vertex_keys",{}).get("exact_matches",0) for x in rows))
        need(all(x["bundle_built"] and x["registered"]==x["requested"]==x.get("decoded_pairs") and x["ambiguous_pairs"]==0 and x["serialized_lightmode_exact"] and x["compiler_callbacks"][0]["removed_original"]==0 and x["compiler_callbacks"][0]["unexpected_kept"]==0 and x["compiler_callbacks"][0]["missing_original"]==0 and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) for x in rows))
        o.update(status="OBSERVED_KEYWORD_STRIP_PROBE",phase="complete",authored_exact_projected_domain_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_STRIP_PROBE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_KEYWORD_STRIP_PROBE" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_project_fixed(self):
        self.assertEqual(projected({"fixed_names":["DIRECTIONAL"]},["DIRECTIONAL","A"]),frozenset({"A"}))
    def test_never_project_extra(self):
        self.assertEqual(projected({"fixed_names":["DIRECTIONAL"]},["DIRECTIONAL","A","OTHER"]),frozenset({"A","OTHER"}))
    def test_fixture(self):
        raw,x=fixture(["DIRECTIONAL","A","B"],[0,1,1],{frozenset({0}),frozenset({0,1}),frozenset({0,2})},0,"ForwardBase")
        self.assertEqual(x["fixed_names"],["DIRECTIONAL"]);self.assertEqual(len(x["candidate_keys"]),3);self.assertNotIn(b"#pragma multi_compile DIRECTIONAL",raw)
    def test_strip_census(self):
        x=dict(fixed_names=[],variants=[dict(keywords=["A"])],candidate_keys=[dict(keywords=["A"]),dict(keywords=["B"])])
        q=census(x,[dict(stage="Vertex",platform="Vulkan",keywords=["A"],kept=True),dict(stage="Vertex",platform="Vulkan",keywords=["B"],kept=False)])[0]
        self.assertEqual((q["missing_original"],q["unexpected_kept"],q["removed_cover_extras"]),(0,0,1))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
