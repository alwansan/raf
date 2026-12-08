"""Fifth source-derived ambient contrast, with a no-sun flat control.

Same exact three source graphs and verified 564-key candidate. Only B changes:
diagnostic sun/flat -> no sun/flat -> no sun/source trilight -> diagnostic
rollback. Legacy frame prefixes half_/quarter_ are transport labels ONLY.
Original point/spot lights, reflection, fog, probes and shadows are not restored.
No original payload/values outside the private runner.
"""
import argparse,json,struct,unittest,tempfile
from pathlib import Path
from tools.white_mesh_batch import wm01_fifth_residual_light_route as route
from tools.white_mesh_batch import wm01_fifth_source_light_retry as census

light=route.light;raster=route.raster;aba=route.aba
context=census.light;scope=context.scope
need=route.need;load=route.load;sha=route.sha
FIELDS=("source_ambient_sky","source_ambient_equator","source_ambient_ground")
SOURCE_FIELDS=("m_AmbientSkyColor","m_AmbientEquatorColor","m_AmbientGroundColor")
CONTEXTS=("diagnostic","no_sun_flat","source_trilight","diagnostic_rollback")
PRIVATE=aba.ROOT/"ambient-input-private.json"

def history():
    census.history();route.selected_admission()
    p=load(Path("clients/WHITE_MESH/actual-48040405238.json"));q=p["observation"]["source_light_context"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48040405238,147387941970,"ca14499218d450eff99e67f285bb7c4136ef1ce8","success",17))
    need(q["status"]=="OBSERVED_FIFTH_SOURCE_LIGHT_CONTEXT" and q["source_rehash_gate_passed"] is True and q["scene_owner_count"]==1 and q["exact_renderer_graphs"]==3)
    s,=q["scenes"];need(s["scene_object_count"]==census.COUNT and s["case_indices"]==[0,1,2] and s["active_light_type_enum_counts"]=={"0":1,"2":105})
    need(s["source_light_counts"]["serialized_active"]==106 and s["source_light_counts"]["all_activity_proved"] and all(x["active_light_mask_counts"]=={"included":106} for x in s["cases"]))
    z,=[x for x in s["scene_settings"] if x["type"]=="RenderSettings"]
    need(z["decoded"] is True and z["ambient_mode"]=="1" and z["ambient_intensity_finite"] is True)
    p=load(Path("clients/WHITE_MESH/actual-47600942814.json"));g=p["observation"]
    need((p["run_id"],p["head_sha"],p["conclusion"])==(47600942814,"1e27292a64414fc99b5ed467ea067ec7f86c326b","success"))
    need(g["status"]=="OBSERVED_ORIGINAL_GLOBAL_SETTINGS" and g["global_owner_authenticated"] is g["global_owner_rehashed"] is True)
    s=g["settings"];need(s["unique_serialized_player_color_space_observed"] is True and len(s["player_settings"])==1 and s["player_settings"][0]["consistent_raw_color_space"]=="1")
    return q

def f32(v):
    need(type(v) in (float,int) and context.finite(v))
    q=struct.unpack("<f",struct.pack("<f",v))[0];need(context.finite(q) and q==v)
    return q

def validate_packet(p,run):
    need(set(p)=={"run_id","source_ambient_contrast","source_ambient_intensity",*FIELDS} and p["run_id"]==run and p["source_ambient_contrast"] is True)
    need(0<f32(p["source_ambient_intensity"])<=8)
    need(all(type(p[k]) is list and len(p[k])==4 and all(0<=f32(v)<=1 for v in p[k]) for k in FIELDS))
    need(len({tuple(p[k]) for k in FIELDS})==3)
    return p

def packet(g,run):
    ids=[i for i,o in g.table.items() if o.type.name=="RenderSettings"];need(len(ids)==1)
    d=g.body(ids[0]);need(d["m_AmbientMode"]==1)
    p=dict(run_id=run,source_ambient_contrast=True,source_ambient_intensity=f32(d["m_AmbientIntensity"]))
    for k,field in zip(FIELDS,SOURCE_FIELDS,strict=True):
        c=d[field];need(context.finite_color(c));p[k]=[f32(c[x]) for x in ("r","g","b","a")]
    return validate_packet(p,run)

def source_stage(a,o):
    expected=history();old=scope.observe;captured={};values={}
    def wrapper(src,chosen,**kw):
        upstream=kw.get("hierarchy_hook")
        def capture(G,*args):
            if upstream is not None:upstream(G,*args)
            fresh=packet(G,a.run_id)
            if values:need(values==fresh)
            else:values.update(fresh)
        kw["hierarchy_hook"]=capture
        r,q=context.observe(old,src,chosen,admitted_scene_count=census.COUNT,**kw)
        need(dict(q,source_rehash_gate_passed=True)==expected)
        captured.update(q);return r
    target=a.out;full=target.with_name("full-stage.json")
    need(target!=full and not full.exists() and not target.exists() and not PRIVATE.exists())
    try:
        scope.observe=wrapper;a.out=full;aba.stage(a,o)
    finally:scope.observe=old;a.out=target
    s=load(full);need(s["status"]=="PREPARED_FIFTH_FULL_UNITY_IMPORT" and s["run_id"]==a.run_id and s["full_candidate_keys"]==564 and s["source_rehash_gate_passed"] is True)
    need(o["source_rehash_gate_passed"] is True and captured["exact_renderer_graphs"]==3)
    validate_packet(values,a.run_id)
    with PRIVATE.open("x") as f:json.dump(values,f,sort_keys=True)
    PRIVATE.chmod(0o600)
    o.update(full_stage_handoff_verified=True,source_ambient_packet_private=True,source_light_context_historical_exact=True,source_linear_color_space_observed=True)

def player_source():
    s=route.player_source()
    def r(a,b):
        nonlocal s
        s=raster.prior.replace(s,a,b)
    r("class Input {public string run_id,scene;","class Input {public bool source_ambient_contrast;public float source_ambient_intensity;public float[] source_ambient_sky,source_ambient_equator,source_ambient_ground;public string run_id,scene;")
    r("public bool light_schedule_exact,scene_valid_before,","public bool source_ambient_schedule_exact,light_schedule_exact,scene_valid_before,")
    r("static bool Same(float x,float y)", """static bool ColorExact(Color a,Color b){return Same(a.r,b.r)&&Same(a.g,b.g)&&Same(a.b,b.b)&&Same(a.a,b.a);}
 static Color SourceColor(float[] a){Need(a!=null&&a.Length==4&&a.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)&&x>=0&&x<=1));return new Color(a[0],a[1],a[2],a[3]);}
 static bool Same(float x,float y)""")
    r("q.arms.Length==3&&q.arms.All","q.source_ambient_contrast&&q.arms.Length==3&&q.arms.All")
    r("var lightAmbient=RenderSettings.ambientLight;var camRotation=cam.transform.rotation;", """var camRotation=cam.transform.rotation;
     var baseMode=RenderSettings.ambientMode;var baseSky=RenderSettings.ambientSkyColor;var baseEq=RenderSettings.ambientEquatorColor;var baseGround=RenderSettings.ambientGroundColor;var baseIntensity=RenderSettings.ambientIntensity;
     var sourceSky=SourceColor(q.source_ambient_sky);var sourceEq=SourceColor(q.source_ambient_equator);var sourceGround=SourceColor(q.source_ambient_ground);
     Need(baseMode==AmbientMode.Flat&&!Single.IsNaN(q.source_ambient_intensity)&&q.source_ambient_intensity>0&&q.source_ambient_intensity<=8);
     System.Action<bool,bool> checkAmbient=(enabled,source)=>{
       Need(sun.enabled==enabled&&RenderSettings.sun==(enabled?sun:null)&&RenderSettings.ambientMode==(source?AmbientMode.Trilight:baseMode));
       Need(ColorExact(RenderSettings.ambientSkyColor,source?sourceSky:baseSky)&&ColorExact(RenderSettings.ambientEquatorColor,source?sourceEq:baseEq)&&ColorExact(RenderSettings.ambientGroundColor,source?sourceGround:baseGround)&&Same(RenderSettings.ambientIntensity,source?q.source_ambient_intensity:baseIntensity));
       Need(Same(RenderSettings.reflectionIntensity,0f)&&!RenderSettings.fog&&mr.lightProbeUsage==LightProbeUsage.Off&&mr.reflectionProbeUsage==ReflectionProbeUsage.Off&&mr.shadowCastingMode==ShadowCastingMode.Off&&!mr.receiveShadows);
     };
     checkAmbient(true,false);""")
    r('var levels=arm.name=="B"?new[]{2f,1f,.5f,2f}:new[]{2f};','var levels=arm.name=="B"?new[]{2f,0f,0f,2f}:new[]{2f};')
    r("sun.intensity=levels[k];", """bool enabled=arm.name!="B"||k==0||k==3;bool source=arm.name=="B"&&k==2;
         sun.intensity=levels[k];sun.enabled=enabled;RenderSettings.sun=enabled?sun:null;
         RenderSettings.ambientMode=source?AmbientMode.Trilight:baseMode;
         RenderSettings.ambientSkyColor=source?sourceSky:baseSky;
         RenderSettings.ambientEquatorColor=source?sourceEq:baseEq;
         RenderSettings.ambientGroundColor=source?sourceGround:baseGround;
         RenderSettings.ambientIntensity=source?q.source_ambient_intensity:baseIntensity;
         checkAmbient(enabled,source);""")
    r("&&RenderSettings.sun==sun&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask&&sun.type==LightType.Directional&&sun.shadows==LightShadows.None&&sun.renderMode==LightRenderMode.ForcePixel&&RenderSettings.ambientLight==lightAmbient","&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask&&sun.type==LightType.Directional&&sun.shadows==LightShadows.None&&sun.renderMode==LightRenderMode.ForcePixel")
    r("Need(Same(sun.intensity,levels[k])&&RenderSettings.sun==sun&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask&&RenderSettings.ambientLight==lightAmbient);","checkAmbient(enabled,source);Need(Same(sun.intensity,levels[k])&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask);")
    r("       Need(Same(sun.intensity,2f));","       checkAmbient(true,false);Need(Same(sun.intensity,2f));")
    r("arm.light_schedule_exact=true;","arm.light_schedule_exact=true;arm.source_ambient_schedule_exact=true;")
    r("r.arms.All(x=>x.light_schedule_exact)","r.arms.All(x=>x.light_schedule_exact&&x.source_ambient_schedule_exact)")
    return s

def stage(out):
    history();route.stage(out);(out/raster.prior.PLAYER).write_text(player_source())
    print("WM01_FIFTH_AMBIENT_STAGE=PASS source_free=true frames=96 contexts=4")

def expected_packet(a):
    p,files=raster.expected_packet(a);v=validate_packet(load(PRIVATE),a.run_id)
    p.update(v);return p,files

def prepare(a):
    # Reuse exact original bundle preparation and append only the same-run
    # authenticated private source settings; existing input readbacks unchanged.
    raster.prepare(a);p=a.guest/"input.json";q=load(p)
    q.update(validate_packet(load(PRIVATE),a.run_id))
    p.write_text(json.dumps(q,sort_keys=True)+"\n")

def measure(arms,raw,case=None):
    need(all(a["source_ambient_schedule_exact"] is True for a in arms))
    q=light.measure(arms,raw,case)
    frames,_=light.frames_and_replay(arms,raw)
    for v in q["views"]:
        v["no_sun_flat"]=v.pop("half");v["source_trilight"]=v.pop("quarter")
        i=v["view"]
        a=[frames["B",i,"half_"+bg+"_draw"] for bg in ("black","white")]
        b=[frames["B",i,"quarter_"+bg+"_draw"] for bg in ("black","white")]
        v["flat_to_trilight"]=light.partition(a,b)
        v["flat_to_trilight_rgb_changed_both_backgrounds"]=sum(all(a[j][k:k+3]!=b[j][k:k+3] for j in (0,1)) for k in range(0,light.FRAME,4))
    return q

def classify(windows,index_count,specs,reverse,saved,rows):
    need(set(windows)==set(route.MARKERS) and [v["view"] for v in rows]==[0,1])
    results=[]
    for v in range(2):
        a0=route.contract.isolate(windows,f"a0v{v}",index_count);a1=route.contract.isolate(windows,f"a1v{v}",index_count)
        b=[route.contract.isolate(windows,f"b{k}v{v}",index_count) for k in range(4)]
        matches=[route.routes.classify_pair(x[1],specs,reverse,saved) if x[1] is not None else None for x in b]
        admitted=[m is not None and m["unique_diagnostic_key"] and m["all_matching_keys_saved_projection_compatible"] for m in matches]
        rollback=admitted[0] and admitted[3] and b[0][1]==b[3][1]
        def pair(i,j):return bool(rollback and admitted[i] and admitted[j] and b[i][1]==b[j][1])
        def conservative(name,i):
            z=rows[v][name]
            return z["white_to_chromatic"] if pair(0,i) and z["contribution_mask_exact"] and z["background_dependent"]==0 else 0
        results.append(dict(view=v,baseline=a0[0],rollback=a1[0],baseline_rollback_module_pair_exact=a0[1] is not None and a0[1]==a1[1],
            contexts=[dict(context=n,observation=x[0],catalog=m) for n,x,m in zip(CONTEXTS,b,matches,strict=True)],
            diagnostic_rollback_pair_exact=bool(rollback),no_sun_flat_same_diagnostic_pair=pair(0,1),source_trilight_same_diagnostic_pair=pair(0,2),flat_to_trilight_same_pair=pair(1,2),
            no_sun_flat_conservative_white_to_chromatic=conservative("no_sun_flat",1),source_trilight_conservative_white_to_chromatic=conservative("source_trilight",2)))
    return results

def verify(a,o):
    history();route.selected_admission();need(a.case_index in light.TARGETS)
    build=raster.runtime.build_gate(a.build,a.thread,a.run_id,a.apk);raster.bundle_gate(load(a.bundle_verify),a.run_id)
    need(a.layer.is_file() and not a.layer.is_symlink())
    layer_sha=sha(a.layer.read_bytes());o["phase"]="paired_transport"
    for root,arm in ((a.baseline,"baseline"),(a.observed,"observed")):
        route.route.transport_gate(load(root/"guest-safe.json"),load(root/"boot-diagnostic-safe.json"),build,a.run_id,arm,layer_sha)
    for n in ("input.json","bundle","integrated-bundle","mesh-bundle","receipt.json","traced-raster.rgba"):
        need((a.baseline/n).read_bytes()==(a.observed/n).read_bytes())
    o["phase"]="guest_bindings"
    p=load(a.baseline/"input.json");r=load(a.baseline/"receipt.json")
    expected,_=expected_packet(a);need(p==expected)
    for x in p["arms"]:need(sha((a.baseline/x["file"]).read_bytes())==x["sha256"])
    need(r["run_id"]==p["run_id"]==a.run_id and r["input_sha256"]==sha((a.baseline/"input.json").read_bytes()) and r["case_index"]==p["case_index"]==a.case_index)
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
    need(r["width"]==r["height"]==light.SIZE and len(r["arms"])==3)
    for x,z in zip(r["arms"],p["arms"],strict=True):raster.factor.guest_arm(x,z,p["depth"])
    o["phase"]="raster";route.markers(r)
    measured=measure(r["arms"],(a.baseline/"traced-raster.rgba").read_bytes(),a.case_index)
    o.update(measured,layer_off_on_frames_exact=96,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True)
    o["phase"]="trace";need(route.archive(a.baseline/"trace.tar")=={})
    windows=route.contract.trace_windows(route.archive(a.observed/"trace.tar"),markers=route.MARKERS)
    o.update(observed_draw_records=sum(map(len,windows.values())),marker_windows=len(windows))
    o["phase"]="catalog"
    packet,ref=aba.reference(a);scene_packet=load(aba.ROOT/"input.json");editor=load(aba.ROOT/"receipt.json")
    need(scene_packet["run_id"]==editor["run_id"]==p["run_id"]==a.run_id and scene_packet["candidate_lanes"]==packet["lanes"])
    arm=editor["arms"][1];i=a.case_index;need(arm["name"]=="B")
    z=arm["scenes"][i];need(z["bundle_sha256"]==p["arms"][1]["sha256"])
    objects,res=aba.baseline.open_bundle(a.baseline/"integrated-bundle",z)
    rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
    refs=rr[0].read_typetree()["m_Materials"];need(len(refs)==1)
    obj=res.ptr(rr[0],refs[0],"Material")
    _,_,_,sh=aba.material(res,obj,objects,scene_packet,arm,packet,ref,a.decoder)
    actual=route.routes.actual_catalog(sh.read_typetree(),packet,a.decoder)
    specs,reverse=route.routes.compare_catalogs(packet,ref,actual);need(len(specs)==564)
    o["phase"]="attribution"
    views=classify(windows,p["index_count"],specs,reverse,set(p["arms"][1]["materials"][0]["keywords"]),measured["views"])
    o.update(status="OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST",phase="complete",case_index=a.case_index,catalog_keys=len(specs),route_views=views,
             source_ambient_settings_readback_exact=True,source_linear_color_space_matched=True,local_lights_reflection_probes_fog_shadows_not_restored=True,
             no_sun_flat_same_diagnostic_modules=all(v["no_sun_flat_same_diagnostic_pair"] for v in views),
             source_trilight_same_diagnostic_modules=all(v["source_trilight_same_diagnostic_pair"] for v in views),
             flat_to_trilight_same_modules=all(v["flat_to_trilight_same_pair"] for v in views),
             full_aba_module_identity_verified=all(v["baseline_rollback_module_pair_exact"] and v["diagnostic_rollback_pair_exact"] for v in views),
             no_sun_flat_conservative_white_to_chromatic=sum(v["no_sun_flat_conservative_white_to_chromatic"] for v in views),
             source_trilight_conservative_white_to_chromatic=sum(v["source_trilight_conservative_white_to_chromatic"] for v in views))

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_packet(self):
        from types import SimpleNamespace
        d=dict(m_AmbientMode=1,m_AmbientIntensity=1.)
        for i,k in enumerate(SOURCE_FIELDS):d[k]=dict(r=i/4,g=.25,b=.5,a=1.)
        g=SimpleNamespace(table={1:SimpleNamespace(type=SimpleNamespace(name="RenderSettings"))},body=lambda _:d)
        p=packet(g,"fixture");self.assertEqual(len(p),6)
        with self.assertRaises(ValueError):validate_packet(p,"other")
        d["m_AmbientIntensity"]=0
        with self.assertRaises(ValueError):packet(g,"fixture")
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);s=(p/raster.prior.PLAYER).read_text()
            for a in ('new[]{2f,0f,0f,2f}','k==2','AmbientMode.Trilight','sun.enabled=enabled','checkAmbient(true,false)','source_ambient_schedule_exact=true','96L*Size*Size*4'):
                self.assertIn(a,s)
            self.assertNotIn("lightAmbient",s)
    def test_measure(self):
        arms,raw=light.Controls().fixture()
        for a in arms:a["source_ambient_schedule_exact"]=True
        q=measure(arms,raw)
        self.assertTrue(all(v["no_sun_flat"]["white_to_chromatic"]==1 and v["source_trilight"]["white_to_black"]==1 for v in q["views"]))
        self.assertTrue(all(v["flat_to_trilight_rgb_changed_both_backgrounds"]==1 for v in q["views"]))
        arms[1]["source_ambient_schedule_exact"]=False
        with self.assertRaises(ValueError):measure(arms,raw)
    def test_changed_route(self):
        w={k:[] for k in route.MARKERS}
        for k in w:
            if k.endswith(("d","r")):w[k]=[("draw_indexed",12,1,None if k.startswith("a") else ("v","f"),False,"[]")]
        specs={(0,("x",)):dict(declared=set(),full_key=set(),diagnostic=True),(1,("y",)):dict(declared=set(),full_key=set(),diagnostic=True)}
        rev={("v","f"):[(0,("x",))],("v","g"):[(1,("y",))]}
        p=dict(white_to_chromatic=2,contribution_mask_exact=True,background_dependent=0)
        rows=[dict(view=v,no_sun_flat=p,source_trilight=p) for v in range(2)]
        q=classify(w,12,specs,rev,set(),rows);self.assertTrue(all(x["flat_to_trilight_same_pair"] and x["source_trilight_conservative_white_to_chromatic"]==2 for x in q))
        for k in ("b2v0d","b2v0r"):w[k]=[("draw_indexed",12,1,("v","g"),False,"[]")]
        q=classify(w,12,specs,rev,set(),rows);self.assertFalse(q[0]["source_trilight_same_diagnostic_pair"]);self.assertEqual(q[0]["source_trilight_conservative_white_to_chromatic"],0)
        self.assertTrue(q[0]["no_sun_flat_same_diagnostic_pair"])
        for k in ("b3v0d","b3v0r"):w[k]=[("draw_indexed",12,1,("v","g"),False,"[]")]
        q=classify(w,12,specs,rev,set(),rows);self.assertFalse(q[0]["diagnostic_rollback_pair_exact"]);self.assertEqual(q[0]["no_sun_flat_conservative_white_to_chromatic"],0)

    def test_cli_status_and_case_binding(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import sys
        cases=[
            ("OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST", "complete", 0, 0),
            ("OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST", "complete", 2, 2),
            ("OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST", "complete", None, 2),
            ("OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST", "trace", 0, 2),
            ("INCONCLUSIVE", "complete", 0, 2),
            ("PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE", "complete", 0, 2),
        ]
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"result.json"
            for status,phase,index,rc in cases:
                with self.subTest(status=status,phase=phase,index=index):
                    def synthetic_verify(a,o):
                        self.assertEqual(a.case_index,0)
                        o.update(status=status,phase=phase)
                        if index is not None:o["case_index"]=index
                    with patch.object(sys,"argv",["ambient","verify","--case-index","0","--out",str(out)]),patch(__name__+".verify",side_effect=synthetic_verify):
                        self.assertEqual(main(),rc)
                    row=load(out);self.assertEqual(row["status"],status)
                    self.assertEqual(row.get("case_index"),index)

def exit_code(a,o):
    status=o["status"]
    if a.mode=="controls":return 0 if status=="AUTHORED_FIFTH_SOURCE_AMBIENT_CONTROLS" else 2
    if a.mode=="source":return 0 if status=="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE" and o.get("phase")=="complete" else 2
    if a.mode=="verify":
        return 0 if (status=="OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST" and o.get("phase")=="complete" and type(o.get("case_index")) is int and o["case_index"]==a.case_index and a.case_index in light.TARGETS) else 2
    return 2

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage","source","prepare","verify"));p.add_argument("--out",type=Path);p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--run-id");p.add_argument("--case-index",type=int)
    for k in ("guest","baseline","observed","build","thread","apk","layer","decoder","bundle-verify"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,original_lighting_verified=False,original_payload_exported=False,production_modified=False,physical_phone=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_FIFTH_SOURCE_AMBIENT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_guest=False,actual_source_packet=False,actual_player_build=False)
    else:
        try:source_stage(a,o) if a.mode=="source" else verify(a,o)
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SOURCE_AMBIENT "+json.dumps(o,sort_keys=True))
    return exit_code(a,o)
if __name__=="__main__":raise SystemExit(main())
