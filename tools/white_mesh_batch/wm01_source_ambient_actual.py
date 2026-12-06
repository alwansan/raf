"""Private source-derived trilight-only contrast on second-cohort residual cases.

Retain diagnostic A/B/A, replace only the middle B light arm with the
authenticated serialized trilight colors/intensity and no directional light.
Reflection, probes, shadows and fog remain isolated OFF. Never claim original
runtime lighting or original scene parity. Source values remain runner-private.
"""
import argparse,contextlib,json,re,struct,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_residual_light_actual as prior
from tools.white_mesh_batch import wm01_second_cohort_ambient_closure as closure
from tools.white_mesh_batch import wm01_original_global_settings as global_settings

base=closure.base
ambient=closure.ambient
need=prior.need;load=prior.load;sha=prior.sha
contrast=prior.contrast;light=prior.light;route=prior.route;second=prior.second
once=contrast.once
CASES=(0,3)
FIELDS=("source_ambient_sky","source_ambient_equator","source_ambient_ground")
def history():
    h=prior.history();old,sp,previous=closure.history()
    global_settings.history()
    r=load(Path("clients/WHITE_MESH/actual-47600942814.json"));q=r["observation"]
    need(r["run_id"]==47600942814 and r["job_id"]==145928782923 and r["head_sha"]=="1e27292a64414fc99b5ed467ea067ec7f86c326b" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_ORIGINAL_GLOBAL_SETTINGS" and q["global_owner_authenticated"] is q["global_owner_rehashed"] is True)
    s=q["settings"];need(s["unique_serialized_player_color_space_observed"] is True and len(s["player_settings"])==1 and s["player_settings"][0]["consistent_raw_color_space"]=="1")
    need(s["graphics_settings"][0]["m_LightsUseLinearIntensity"]==s["graphics_settings"][0]["m_LightsUseColorTemperature"]=="false")
    c=load(Path("clients/WHITE_MESH/actual-47600176635.json"))["observation"]["closure"]
    return h,old,sp,previous,c

def f32(x):
    need(type(x) in (int,float) and base.finite(x))
    y=struct.unpack("<f",struct.pack("<f",x))[0];need(base.finite(y) and y==x)
    return y

def packet(d,run_id):
    need(d["m_AmbientMode"]==1)
    result=dict(run_id=run_id,source_ambient_contrast=True,source_ambient_intensity=f32(d["m_AmbientIntensity"]))
    need(0<result["source_ambient_intensity"]<=8)
    for key,source in zip(FIELDS,ambient.COLORS[:3]):
        c=d[source];need(base.finite_color(c))
        result[key]=[f32(c[k]) for k in ("r","g","b","a")]
        need(all(0<=v<=1 for v in result[key]))
    need(len({tuple(result[k]) for k in FIELDS})==3)
    return result

def capture(a):
    _,old,sp,previous,c=history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
    need(a.packet.parent.is_dir() and not a.packet.exists())
    cfg=SimpleNamespace(manifest=a.manifest,out=a.packet,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    private={};original=base.illumination
    def hook(*args):
        records=args[3]
        def observe(g,chosen,chains,owner,paths,file):
            q=original(g,chosen,chains,owner,paths,file)
            need(q==old and ambient.spatial.spatial(g,chosen,chains,owner,paths,file)==sp)
            need(closure.audit(g,chosen,chains,owner,paths,file,records,previous)==c)
            ids=[i for i,x in g.table.items() if x.type.name=="RenderSettings"];need(len(ids)==1)
            private.update(packet(g.body(ids[0]),a.run_id));return q
        base.illumination=observe
        try:base.capture(*args[:-1],{})
        finally:base.illumination=original
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.packet.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            stage={"status":"INCONCLUSIVE"};base.direct.run(cfg,stage,multi_geometry_hook=hook)
            need(stage["source_owners_rehashed"] is True and len(private)==6)
            with a.packet.open("x") as f:json.dump(private,f,sort_keys=True)
        a.packet.chmod(0o600)
    except Exception:
        a.packet.unlink(missing_ok=True)
        raise ValueError("private_ambient_capture_failed") from None
    print("WM01_SOURCE_AMBIENT_PACKET=PASS private_only=true")

def stage_player(s):
    s=once(s,"public bool residual_light_contrast;public string run_id,scene;",
        "public bool residual_light_contrast,source_ambient_contrast;public float source_ambient_intensity;public float[] source_ambient_sky,source_ambient_equator,source_ambient_ground;public string run_id,scene;")
    s=once(s,"public bool residual_light_contrast;public int case_index,guest_api",
        "public bool residual_light_contrast,source_ambient_contrast;public int case_index,guest_api")
    s=once(s,"public bool light_intensity_schedule_exact,bundle_sha_exact",
        "public bool source_ambient_schedule_exact,light_intensity_schedule_exact,bundle_sha_exact")
    s=once(s,"static bool Vec(Vector2 v,float[] a)",
        """static bool ColorExact(Color a,Color b){return Same(a.r,b.r)&&Same(a.g,b.g)&&Same(a.b,b.b)&&Same(a.a,b.a);}
 static Color SourceColor(float[] a){Need(a!=null&&a.Length==4&&a.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)&&x>=0&&x<=1));return new Color(a[0],a[1],a[2],a[3]);}
 static bool Vec(Vector2 v,float[] a)""")
    s=once(s,"q.residual_light_contrast&&(q.case_index==0||q.case_index==3)",
        "q.residual_light_contrast&&q.source_ambient_contrast&&(q.case_index==0||q.case_index==3)")
    s=once(s,"r.residual_light_contrast=q.residual_light_contrast;",
        "r.residual_light_contrast=q.residual_light_contrast;r.source_ambient_contrast=q.source_ambient_contrast;")
    s=once(s,"Need(textureSlots.Length==9&&Same(sun.intensity,2f));",
        """Need(textureSlots.Length==9&&Same(sun.intensity,2f));
     var baseMode=RenderSettings.ambientMode;var baseSky=RenderSettings.ambientSkyColor;var baseEq=RenderSettings.ambientEquatorColor;var baseGround=RenderSettings.ambientGroundColor;var baseAmbient=RenderSettings.ambientIntensity;
     var sourceSky=SourceColor(q.source_ambient_sky);var sourceEq=SourceColor(q.source_ambient_equator);var sourceGround=SourceColor(q.source_ambient_ground);
     Need(baseMode==AmbientMode.Flat&&!Single.IsNaN(q.source_ambient_intensity)&&q.source_ambient_intensity>0&&q.source_ambient_intensity<=8);
     System.Action<bool> checkAmbient=(source)=>{
       Need(sun.enabled==!source&&RenderSettings.sun==(source?null:sun)&&RenderSettings.ambientMode==(source?AmbientMode.Trilight:baseMode));
       Need(ColorExact(RenderSettings.ambientSkyColor,source?sourceSky:baseSky)&&ColorExact(RenderSettings.ambientEquatorColor,source?sourceEq:baseEq)&&ColorExact(RenderSettings.ambientGroundColor,source?sourceGround:baseGround)&&Same(RenderSettings.ambientIntensity,source?q.source_ambient_intensity:baseAmbient));
       Need(Same(RenderSettings.reflectionIntensity,0f)&&!RenderSettings.fog&&mr.lightProbeUsage==LightProbeUsage.Off&&mr.reflectionProbeUsage==ReflectionProbeUsage.Off);
     };
     checkAmbient(false);""")
    s=once(s,'var levels=arm.name=="B"?new[]{2f,1f,2f}:new[]{2f};','var levels=arm.name=="B"?new[]{2f,0f,2f}:new[]{2f};')
    s=once(s,"sun.intensity=levels[k];Need(Same(sun.intensity,levels[k]));",
        """bool source=(arm.name=="B"&&k==1);
         sun.intensity=levels[k];sun.enabled=!source;RenderSettings.sun=source?null:sun;
         RenderSettings.ambientMode=source?AmbientMode.Trilight:baseMode;
         RenderSettings.ambientSkyColor=source?sourceSky:baseSky;
         RenderSettings.ambientEquatorColor=source?sourceEq:baseEq;
         RenderSettings.ambientGroundColor=source?sourceGround:baseGround;
         RenderSettings.ambientIntensity=source?q.source_ambient_intensity:baseAmbient;
         Need(Same(sun.intensity,levels[k]));checkAmbient(source);""")
    s=once(s,"Need(RenderSettings.sun==sun&&sun.transform.rotation==lightRotation",
        "Need(sun.transform.rotation==lightRotation")
    s=once(s,"Need(Same(sun.intensity,levels[k])&&RenderSettings.sun==sun&&sun.transform.rotation==lightRotation",
        "checkAmbient(source);Need(Same(sun.intensity,levels[k])&&sun.transform.rotation==lightRotation")
    s=once(s,"Need(Same(sun.intensity,2f));\n     }","checkAmbient(false);Need(Same(sun.intensity,2f));\n     }")
    s=once(s,"arm.light_intensity_schedule_exact=true;","arm.light_intensity_schedule_exact=true;arm.source_ambient_schedule_exact=true;")
    s=once(s,"r.arms.All(x=>x.light_intensity_schedule_exact)","r.arms.All(x=>x.light_intensity_schedule_exact&&x.source_ambient_schedule_exact)")
    return s

def stage(out):
    history();prior.stage(out)
    p=out/prior.prior.PLAYER;p.write_text(stage_player(p.read_text()))
    print("WM01_SOURCE_AMBIENT_STAGE=PASS source_free=true")

def prepare(a):
    history();prior.prepare(a)
    p=a.guest/"input.json";q=load(p);v=load(a.packet)
    need(set(v)=={"run_id","source_ambient_contrast","source_ambient_intensity",*FIELDS} and v["run_id"]==a.run_id and v["source_ambient_contrast"] is True)
    need(0<f32(v["source_ambient_intensity"])<=8 and all(len(v[k])==4 and all(0<=f32(x)<=1 for x in v[k]) for k in FIELDS))
    q.update(v);p.write_text(json.dumps(q,sort_keys=True)+"\n")

def classify(selected,pairs):
    r=light.classify(selected,pairs)
    need(r["catalog_exact_markers"]==6)
    need(all(v["light_rollback_pair_exact"] for v in r["views"]))
    # Removing the authored sun may legitimately select another catalog pair.
    # Do not call changed pairs light-only attribution.
    return dict(catalog_pairs=r["catalog_pairs"],unique_target_markers=r["unique_target_markers"],
        catalog_exact_markers=r["catalog_exact_markers"],unique_catalog_key_markers=r["unique_catalog_key_markers"],
        markers=r["markers"],views=[dict(view=v["view"],rollback_pair_exact=v["light_rollback_pair_exact"],
        ambient_pair_equals_diagnostic=v["half_pair_exact"]) for v in r["views"]],
        same_modules_across_contexts=r["same_modules_across_intensities"])

def measure(arms,raw):
    q=contrast.measure(arms,raw)
    for row in q["views"]:
        for k in list(row):
            if k.startswith("half_"):row["ambient_"+k[5:]]=row.pop(k)
    return q

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,cohort_index=2,game_runtime=False,physical_phone=False,
        original_lighting_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:
        h,*_=history();need(a.case_index in CASES)
        build=second.build_gate(a.build,a.thread,a.run_id,a.apk);second.case_gate(load(a.bundle_verify),a.case_index)
        o["phase"]="paired_guest";p=load(a.baseline/"input.json");v=load(a.packet)
        need(p["run_id"]==a.run_id and p["case_index"]==a.case_index and all(p[k]==x for k,x in v.items()) and p["source_ambient_contrast"] is True)
        for f in prior.FILES:need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        r=prior.admit_guest(a.baseline,"baseline",a,build,p);r2=prior.admit_guest(a.observed,"observed",a,build,p)
        need(all(x["source_ambient_contrast"] is True and all(y["source_ambient_schedule_exact"] is True for y in x["arms"]) for x in (r,r2)))
        for f in ("receipt.json","traced-raster.rgba"):need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        o.update(layer_off_on_frames_exact=80,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True,source_ambient_settings_readback_exact=True,source_linear_color_space_matched=True,
            reflection_and_probes_isolated_off=True,diagnostic_sun_disabled_in_ambient_arm=True)
        o["phase"]="raster";raw=(a.baseline/"traced-raster.rgba").read_bytes()
        o["raster"]=measure(r["arms"],raw)
        old_arms,old_pixels=prior.original_aba(r["arms"],raw,prior.coverage.FRAME)
        need(prior.coverage.measure(old_arms,old_pixels)==h["cases"][a.case_index]["views"])
        o["historical_aba_counters_exact"]=True
        o["phase"]="trace";need(light.archive(a.baseline/"trace.tar")=={})
        targets=light.targets(light.archive(a.observed/"trace.tar"),p["index_count"],route.layer.validate)
        o["phase"]="catalog";root=route.bundles.ROOT;inp=load(root/"input.json");built=load(root/"scene-bundle-build.json")
        need(inp["run_id"]==built["run_id"]==a.run_id and built["input_sha256"]==sha((root/"input.json").read_bytes()))
        _,tree=route.bundles.read_arm(root/"scene-bundles"/("case"+str(a.case_index))/"B"/"wm01-traced-scene",inp["cases"][a.case_index],built["arms"][3*a.case_index+1],1,{})
        shader=load(route.ir.P/"input.json");need(tree is not None and shader["run_id"]==a.run_id)
        o["route"]=classify(targets,route.catalog.catalog(tree,shader,a.decoder))
        o.update(status="OBSERVED_SECOND_COHORT_SOURCE_AMBIENT_ONLY_CONTRAST",phase="complete",source_ambient_only_subset=True,original_reflection_payload_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SOURCE_AMBIENT_ACTUAL "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_packet(self):
        d=dict(m_AmbientMode=1,m_AmbientIntensity=1)
        for i,k in enumerate(ambient.COLORS[:3]):d[k]=dict(r=i/4,g=.25,b=.5,a=1)
        self.assertEqual(len(packet(d,"1-1")),6)
        d["m_AmbientIntensity"]=0
        with self.assertRaises(ValueError):packet(d,"1-1")
    def test_stage(self):
        s=light.marked_player(contrast.SOURCE.read_text());t=stage_player(s)
        self.assertIn("AmbientMode.Trilight",t);self.assertIn("sun.enabled=!source",t)
        self.assertIn("source_ambient_schedule_exact=true",t);self.assertIn("checkAmbient(false)",t)
        with self.assertRaises(ValueError):stage_player(t)
    def test_route_change(self):
        a=("a","b");b=("c","d");pairs={(0,(str(i),)):a if i==0 else b for i in range(524)}
        selected={k:b if "half" in k else a for k in light.MARKERS}
        q=classify(selected,pairs);self.assertEqual(q["catalog_exact_markers"],6);self.assertFalse(q["same_modules_across_contexts"])
        selected["b_restore_v1"]=b
        with self.assertRaises(ValueError):classify(selected,pairs)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("capture","stage","prepare","verify"))
    for k in ("manifest","packet","out","guest","baseline","observed","build","thread","apk","bundle-verify","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="capture":capture(a);return 0
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
