"""Private original-derived skybox ShaderLab and material Android import.
Use the exact one previously admitted source pair and preserve zero declared
Properties, all 26 serialized saved rows, and original pass/tag state.
Unity compiler and runtime admission are independent, no payload publication.
"""
import argparse,contextlib,copy,hashlib,json,math,re,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_source_skybox_pair as pair
from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
from scripts.w1_depth_shaderlab import tags,render_state
from scripts.t3_spirv_interface_name_drift import read_reflection
from tools.gt_top_original_renderer.probe import keywords
from tools.white_mesh_batch.d_android_native_bundle import serialized_container
need=pair.need
ROOT=Path("wm01-skybox-private")
NAME="Hidden/WM01/SourceSkyboxCandidate"
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def history():
    pair.history();r=load(Path("clients/WHITE_MESH/actual-47613308170.json"));q=r["observation"]
    need(r["run_id"]==47613308170 and r["job_id"]==145967701033 and r["head_sha"]=="cb41910661cfab588d4ef37831b6e96a9e955571" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_EXACT_SOURCE_SKYBOX_OFFLINE_PAIR" and q["translated_source_stages"]==q["unique_parameter_blobs"]==2 and q["pair_contract"]["vulkan_varyings"]==7 and q["offline_pair_census"]["counts"]["accepted"]==1)
    return q
def bits(v):
    need(type(v) in (float,int) and math.isfinite(v))
    raw=struct.pack("<f",v);need(struct.unpack("<f",raw)[0]==v);return raw.hex()
def material_rows(mat):
    saved=mat["m_SavedProperties"]
    colors=pair.prior.propmap(saved["m_Colors"]);floats=pair.prior.propmap(saved["m_Floats"])
    need(len(colors)==6 and len(floats)==20 and not saved["m_Ints"] and not saved["m_TexEnvs"] and not keywords(mat))
    need(all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*",n) for n in (*colors,*floats)))
    c=[dict(name=n,value=[v[k] for k in ("r","g","b","a")]) for n,v in colors.items()];f=[dict(name=n,value=v) for n,v in floats.items()]
    for row in c:
        for v in row["value"]:bits(v)
    for row in f:bits(row["value"])
    return c,f
def shaderlab(parsed,hlsl):
    need(len(parsed["m_PropInfo"]["m_Props"])==0 and len(parsed["m_SubShaders"])==1)
    sub=parsed["m_SubShaders"][0];need(len(sub["m_Passes"])==1)
    p=sub["m_Passes"][0];state=copy.deepcopy(p["m_State"])
    need(p["m_Type"]==0 and state["m_LOD"] in (0,sub["m_LOD"]))
    state["m_LOD"]=0
    # No fallback or editor script is installed for this isolated candidate.
    text="\n".join([f'Shader "{NAME}" {{',"Properties {}","SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"]),"Pass {",render_state(state,allow_selective_color_mask=True),sample.program(hlsl),"}","}","Fallback Off","}",""])
    raw=text.encode();need(0<len(raw)<=4*1024**2)
    return raw,dict(lod=sub["m_LOD"],tags=sub["m_Tags"],pass_type=p["m_Type"],state=p["m_State"],source_fallback_present=bool(parsed.get("m_FallbackName")),source_custom_editor_present=bool(parsed.get("m_CustomEditorName")))
def stage(a,o):
    old=history();need(ROOT.is_dir() and not (ROOT/"input.json").exists())
    private={};report={}
    origmat,origroute,origcompose=pair.prior.material,pair.prior.route_census,pair.compose.combined_pair
    def mat(m,parsed):private.update(mat=m,parsed=parsed);return origmat(m,parsed)
    def route(t):return origroute(t)
    def compose(task,dirs,bound,root,**kw):
        q=origcompose(task,dirs,bound,root,**kw)
        if q["accepted"]:
            folder=root/"pair-0000";private["hlsl"]=(folder/"combined.hlsl").read_text()
            private["modules"]={str(model):sample.signature(read_reflection(folder/(suffix+".spv"))) for model,suffix in ((0,"vert"),(4,"frag"))}
        return q
    pair.prior.material=mat;pair.prior.route_census=route;pair.compose.combined_pair=compose
    try:pair.run(a,report)
    finally:pair.prior.material=origmat;pair.prior.route_census=origroute;pair.compose.combined_pair=origcompose
    need(all(report[k]==old[k] for k in ("historical_provenance_exact","source_owners_rehashed","stage_census","pair_contract","saved_material_stage_profiles","offline_pair_census","status")))
    o["phase"]="shaderlab_serialization";raw,state=shaderlab(private["parsed"],private["hlsl"]);c,f=material_rows(private["mat"])
    (ROOT/"candidate.shader").write_bytes(raw)
    packet=dict(run_id=a.run_id,shader_sha256=sha(raw),colors=c,floats=f,source_layout=state,modules=private["modules"])
    (ROOT/"input.json").write_text(json.dumps(packet,sort_keys=True,allow_nan=False)+"\n")
    o.update(status="PREPARED_SOURCE_SKYBOX_NATIVE_IMPORT",phase="complete",source_owners_rehashed=True,offline_pair_receipt_exact=True,source_property_count=0,saved_color_rows=len(c),saved_float_rows=len(f),source_fallback_present=state["source_fallback_present"],source_custom_editor_present=state["source_custom_editor_present"])
def values(tree,packet):
    c,f=material_rows(tree)
    def color(rows):return {r["name"]:tuple(bits(v) for v in r["value"]) for r in rows}
    def scalar(rows):return {r["name"]:bits(r["value"]) for r in rows}
    need(color(c)==color(packet["colors"]) and scalar(f)==scalar(packet["floats"]))
    return dict(colors_exact=len(c),floats_exact=len(f),ints=0,textures=0,keywords=0,source_saved_order_exact=[r["name"] for r in c]==[r["name"] for r in packet["colors"]] and [r["name"] for r in f]==[r["name"] for r in packet["floats"]])
def verify(a,o):
    import UnityPy
    history();s=load(a.stage_receipt);need(s["status"]=="PREPARED_SOURCE_SKYBOX_NATIVE_IMPORT" and s["source_owners_rehashed"] is True)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and p["shader_sha256"]==sha((ROOT/"candidate.shader").read_bytes()))
    o.update(editor_phase=r["phase"],editor_failure_category=r.get("failure_category"),editor_shader_errors=r["shader_errors"])
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id and (ROOT/"editor-exit-code").read_text().strip()=="0")
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and all(r[k] is True for k in ("android_target","private_guard","vulkan_only","shader_imported","shader_zero_properties","material_shader_exact","material_reload_exact","assets_removed")))
    need(r["shader_errors"]==0 and r["colors_written"]==r["reloaded_colors"]==6 and r["floats_written"]==r["reloaded_floats"]==20)
    o.update(editor_import_and_reload_exact=True,editor_exposed_saved_colors=r["exposed_saved_colors"],editor_exposed_saved_floats=r["exposed_saved_floats"],phase="independent_material_asset")
    saved=(ROOT/"saved.mat").read_bytes();need(0<len(saved)<=4*1024**2)
    mats=[x for x in UnityPy.load(saved).objects if x.type.name=="Material"];need(len(mats)==1)
    o["saved_asset"]=values(mats[0].read_typetree(),p)
    o["phase"]="independent_android_bundle";data=(ROOT/"bundle"/"wm01-skybox").read_bytes();need(0<len(data)==r["bundle_bytes"]<=16*1024**2 and sha(data)==r["bundle_sha256"])
    env=UnityPy.load(data);owners=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owners)==1)
    assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_skybox_shader":"Shader","wm01_skybox_material":"Material"},{})
    sh,mat=assets["wm01_skybox_shader"],assets["wm01_skybox_material"];tree=sh.read_typetree();m=mat.read_typetree()
    need(m["m_Shader"]==dict(m_FileID=0,m_PathID=sh.path_id));o["bundle_material"]=values(m,p)
    parsed=tree["m_ParsedForm"];need(parsed["m_Name"]==NAME and len(parsed["m_PropInfo"]["m_Props"])==0 and list(tree["platforms"])==[18] and len(parsed["m_SubShaders"])==1)
    sub=parsed["m_SubShaders"][0];need(len(sub["m_Passes"])==1);sp=sub["m_Passes"][0];layout=p["source_layout"];need(sp["m_Type"]==layout["pass_type"] and sub["m_LOD"]==layout["lod"])
    o["source_tags_exact"]=sub["m_Tags"]==layout["tags"] and sp["m_State"]["m_Tags"]==layout["state"]["m_Tags"]
    o["state_differing_field_count"]=sum(sp["m_State"].get(k)!=layout["state"].get(k) for k in set(sp["m_State"])|set(layout["state"]))
    o["state_exact_excluding_compiler_id_and_pass_name"]=all(sp["m_State"].get(k)==layout["state"].get(k) for k in (set(sp["m_State"])|set(layout["state"]))-{"gpuProgramID","m_Name"})
    o["phase"]="decoded_android_modules";(platform,segments),=list(pair.prior.decoded_platforms(tree));need(platform==18)
    tmp=ROOT/"decoded";tmp.mkdir(mode=0o700);actual=sample.pass_modules(sp,pair.prior.records(segments),a.decoder,tmp);comparison=sample.compare_modules(p["modules"],actual)
    o["android_module_comparison"]=comparison
    need(comparison["vertex_modules"]==comparison["fragment_modules"]==1 and comparison["interstage_compatible"])
    o.update(status="OBSERVED_SOURCE_SKYBOX_ANDROID_IMPORT",phase="complete",actual_android_bundle=True,material_saved_rows_exact=True,actual_skybox_render_verified=False,actual_material_gpu_upload_verified=False,original_generated_reflection_reproduced=False,source_shaderlab_property_count=0)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","out","stage-receipt","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SOURCE_SKYBOX_NATIVE_IMPORT "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_float(self):
        self.assertEqual(bits(1.),"0000803f");self.assertNotEqual(bits(0.),bits(-0.))
        with self.assertRaises(ValueError):bits(float("nan"))
    def test_saved_rows(self):
        tree=dict(m_ShaderKeywords="",m_SavedProperties=dict(m_Colors=[("c"+str(i),dict(r=.25,g=.5,b=.75,a=1.)) for i in range(6)],m_Floats=[("f"+str(i),float(i)) for i in range(20)],m_Ints=[],m_TexEnvs=[]))
        c,f=material_rows(tree);self.assertEqual(values(tree,dict(colors=c,floats=f))["colors_exact"],6)
        f[0]["value"]=1.
        with self.assertRaises(ValueError):values(tree,dict(colors=c,floats=f))
if __name__=="__main__":raise SystemExit(main())
