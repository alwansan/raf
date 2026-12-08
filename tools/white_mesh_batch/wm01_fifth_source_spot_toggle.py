"""Source-derived Spot toggle diagnostic: private packet and authored player.

B1/B2 use identical source trilight and differ only in the enabled Spot.
Explicit null cookie readback is NOT effective source-default cookie parity.
No Unity/guest claim from these controls; no original source values exported.
"""
import argparse,json,struct,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_fifth_source_spot_contract as spot
from tools.white_mesh_batch import wm01_fifth_source_ambient as ambient
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as recovery
from tools.gt_original_light_hierarchy.audit import local,flag,vec,qnorm,qmul,rotate,rotation_chain
from scripts.w1_probe_original_shader_links import resolve_pointer

sp=spot.sp;context=sp.context;scope=sp.scope
route=ambient.route;light=ambient.light;raster=ambient.raster;aba=ambient.aba
need=ambient.need;load=ambient.load;sha=ambient.sha
PRIVATE=aba.ROOT/"spot-input-private.json"
PIN="69dff8067a398fa77ba01ac1ba266da38a224ae8"
CONTEXTS=("diagnostic","source_trilight_spot_off","source_trilight_spot_on","diagnostic_rollback")
FIELDS=("spot_position","spot_rotation","spot_color","spot_intensity","spot_range","spot_angle","spot_inner_angle","spot_culling_mask","spot_rendering_mask","spot_render_mode","spot_cookie_null","spot_shadow_none")

def history():
    expected,spatial=spot.history();p=recovery.read(48060449761,PIN);q=p["observation"];z=q["spot"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(48060449761,147456846186,"560bbbc56b3c1a3749feeb2a2073605fd4e27990","success",18,78))
    need(p["artifact"]["log_and_api_metadata_agree"] is True and q["status"]=="OBSERVED_FIFTH_SOURCE_SPOT_CONTRACT" and q["source_rehash_gate_passed"] is True)
    need(q["active_spot_count"]==1 and q["possible_case_indices"]==[2] and q["geometrically_excluded_case_indices"]==[0,1] and q["all_three_masks_included"] is True)
    need(z["numeric_metadata_admitted"] and z["scale"]==dict(all_uniform=True,all_unit=True,nonzero=True,positive=True) and z["inner_outer_angle_order_admitted"])
    need(z["cookie"]==dict(effective_runtime_cookie_verified=False,explicit_light_pointer="null",payload_admitted=False,scene_default_pointer="builtin_owner_unavailable"))
    need(z["shadow"]["type"]=="0" and z["enums"]["m_RenderMode"]=="2" and z["flags"]["m_UseColorTemperature"]=="false" and z["exact_spot_reproduction_admitted"] is False)
    return expected,spatial,z

def f32_round(v):
    need(spot.finite(v) and abs(v)<=1e12)
    return struct.unpack("<f",struct.pack("<f",v))[0]
def signed_mask(v):
    x=context.precedent.mask(v);need(x is not None)
    return x if x<1<<31 else x-(1<<32)

def validate_packet(p,run):
    need(set(p)=={"run_id","source_spot_contrast",*FIELDS} and p["run_id"]==run and p["source_spot_contrast"] is True)
    for k,n in (("spot_position",3),("spot_rotation",4),("spot_color",4)):
        need(type(p[k]) is list and len(p[k])==n and all(f32_round(v)==v for v in p[k]))
    need(abs(sum(x*x for x in p["spot_rotation"])-1)<1e-6 and all(0<=x<=1e6 for x in p["spot_color"]))
    for k,lo,hi in (("spot_intensity",0,1e6),("spot_range",0,1e6),("spot_angle",0,179),("spot_inner_angle",-1,179)):
        need(lo<p[k]<=hi and f32_round(p[k])==p[k])
    need(0<=p["spot_inner_angle"]<=p["spot_angle"])
    need(all(type(p[k]) is int and -(1<<31)<=p[k]<(1<<31) for k in ("spot_culling_mask","spot_rendering_mask")))
    need(type(p["spot_render_mode"]) is int and p["spot_render_mode"]==2 and p["spot_cookie_null"] is p["spot_shadow_none"] is True)
    return p

def make_packet(d,chain,run):
    trs=[(a,qnorm(vec(t["m_LocalRotation"],("x","y","z","w"))),vec(t["m_LocalPosition"],("x","y","z")),vec(t["m_LocalScale"],("x","y","z"))) for a,_,t in chain]
    need(all(a is True and s==(1.,1.,1.) for a,_,_,s in trs))
    q=(0.,0.,0.,1.)
    for _,local_q,_,_ in reversed(trs):q=qnorm(qmul(q,local_q))
    need(max(abs(a-b) for a,b in zip(rotate(q,(0.,0.,1.)),rotation_chain(trs)))<1e-8)
    m=sp.geometry.draw.world(chain);need(len(m)==16 and m[12:]==[0,0,0,1])
    p=dict(run_id=run,source_spot_contrast=True,spot_position=[f32_round(m[i]) for i in (3,7,11)],spot_rotation=[f32_round(x) for x in q],
        spot_color=[ambient.f32(d["m_Color"][k]) for k in ("r","g","b","a")],
        spot_intensity=ambient.f32(d["m_Intensity"]),spot_range=ambient.f32(d["m_Range"]),
        spot_angle=ambient.f32(d["m_SpotAngle"]),spot_inner_angle=ambient.f32(d["m_InnerSpotAngle"]),
        spot_culling_mask=signed_mask(d["m_CullingMask"]),spot_rendering_mask=signed_mask(d["m_RenderingLayerMask"]),
        spot_render_mode=d["m_RenderMode"],spot_cookie_null=True,spot_shadow_none=True)
    need(d["m_Type"]==0 and flag(d["m_Enabled"])[0] is True and d["m_Shadows"]["m_Type"]==0 and flag(d["m_UseColorTemperature"])[0] is False)
    need(d["m_Cookie"]=={"m_FileID":0,"m_PathID":0})
    return validate_packet(p,run)

def source_stage(a,o):
    _,previous,contract=history();original=scope.observe;captured={};mask_encoding={}
    need(not PRIVATE.exists())
    def wrapper(src,chosen,**kw):
        paths=context.staged_owners(src);file=context.restricted_file(src,paths);rows=[]
        upstream=kw.get("hierarchy_hook")
        def hook(G,go,d,ego,owner,export_owner,t,orig,h,c):
            if upstream is not None:upstream(G,go,d,ego,owner,export_owner,t,orig,h,c)
            need(owner in paths)
            rows.append(dict(sp.renderer_box(G,go,owner,orig,paths,file),case_index=len(rows),owner=owner,graph=G))
        kw["hierarchy_hook"]=hook
        r=original(src,chosen,**kw)
        need(r["inventory_unchanged"] and r["original_renderer_filter_mesh_graphs_exact"]==r["mesh_geometry_exact"]==3)
        need([x["case_index"] for x in rows]==[0,1,2] and len({x["owner"] for x in rows})==1 and len({x["renderer"] for x in rows})==3)
        g=rows[0]["graph"];owner=rows[0]["owner"];need(all(x["graph"] is g for x in rows) and len(g.table)==sp.census.COUNT)
        lights=list(sp.light_rows(g));need(Counter(x["type"] for x in lights)==sp.TYPES and [sp.classify(x,lights) for x in rows]==previous["cases"])
        selected=[]
        for j,v in g.table.items():
            if v.type.name!="Light":continue
            d=g.body(j)
            if d.get("m_Type")!=0:continue
            go=local(d["m_GameObject"],g.table,{("GameObject",1)});need(j in g.ids(go))
            chain=g.chain(g.transform_for(go),go);enabled=flag(d.get("m_Enabled"))[0]
            need(enabled is not None and all(a is not None for a,_,_ in chain))
            if enabled and all(a for a,_,_ in chain):selected.append((d,chain))
        need(len(selected)==1)
        rs=[i for i,x in g.table.items() if x.type.name=="RenderSettings"];need(len(rs)==1)
        def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
        def lookup(k):
            if k[0] not in paths:return "owner_unavailable",None
            x=file(k[0]).objects.get(k[1]);return ("typed",x.type.name) if x is not None else ("object_unavailable",None)
        d,chain=selected[0];need(spot.spot_contract(d,chain,owner,resolve,lookup,src.records,g.body(rs[0]))==contract)
        packet=make_packet(d,chain,a.run_id);need(all(packet["spot_culling_mask"]&(1<<x["layer"]) for x in rows))
        if captured:need(captured==packet)
        else:captured.update(packet)
        mask_encoding["culling_mask_serialized_as_layer_mask"]=isinstance(d["m_CullingMask"],dict)
        need(context.staged_owners(src)==paths)
        return r
    try:
        scope.observe=wrapper
        ambient.source_stage(a,o)
    finally:scope.observe=original
    need(o["status"]=="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE" and o["source_rehash_gate_passed"] and o["source_ambient_packet_private"] and o["full_stage_handoff_verified"])
    validate_packet(captured,a.run_id)
    with PRIVATE.open("x") as f:json.dump(captured,f,sort_keys=True)
    PRIVATE.chmod(0o600)
    o.update(source_spot_packet_private=True,source_spot_contract_historical_exact=True,source_spatial_history_exact=True,
             normalized_culling_mask_admitted=True,original_effective_cookie_verified=False,spot_runtime_contribution_verified=False,**mask_encoding)

def player_source():
    s=ambient.player_source()
    def r(a,b):
        nonlocal s
        s=raster.prior.replace(s,a,b)
    r("public bool source_ambient_contrast;","public bool source_ambient_contrast,source_spot_contrast,spot_cookie_null,spot_shadow_none;public float[] spot_position,spot_rotation,spot_color;public float spot_intensity,spot_range,spot_angle,spot_inner_angle;public int spot_culling_mask,spot_rendering_mask,spot_render_mode;")
    r("public bool source_ambient_schedule_exact,","public bool spot_schedule_exact,source_ambient_schedule_exact,")
    r("q.source_ambient_contrast&&q.arms.Length","q.source_ambient_contrast&&q.source_spot_contrast&&q.arms.Length")
    r("GameObject camObj=null,sunObj=null;","GameObject camObj=null,sunObj=null,spotObj=null;")
    r("checkAmbient(true,false);\n     var keys=",'''checkAmbient(true,false);
     Light spotLight=null;Vector3 spotPos=Vector3.zero;Quaternion spotRot=Quaternion.identity;Color spotColor=Color.black;
     if(arm.name=="B"){
       Need(q.spot_cookie_null&&q.spot_shadow_none&&q.spot_render_mode==2&&q.spot_position.Length==3&&q.spot_rotation.Length==4&&q.spot_color.Length==4);
       Need(q.spot_position.Concat(q.spot_rotation).Concat(q.spot_color).All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)));
       Need(q.spot_intensity>0&&q.spot_range>0&&q.spot_angle>0&&q.spot_angle<=179&&q.spot_inner_angle>=0&&q.spot_inner_angle<=q.spot_angle&&(q.spot_culling_mask&(1<<q.layer))!=0);
       spotPos=new Vector3(q.spot_position[0],q.spot_position[1],q.spot_position[2]);spotRot=new Quaternion(q.spot_rotation[0],q.spot_rotation[1],q.spot_rotation[2],q.spot_rotation[3]);
       spotColor=new Color(q.spot_color[0],q.spot_color[1],q.spot_color[2],q.spot_color[3]);
       spotObj=new GameObject("WM01 source-derived spot diagnostic");spotLight=spotObj.AddComponent<Light>();spotLight.enabled=false;
       spotLight.type=LightType.Spot;spotLight.transform.position=spotPos;spotLight.transform.rotation=spotRot;
       spotLight.color=spotColor;spotLight.intensity=q.spot_intensity;spotLight.range=q.spot_range;spotLight.spotAngle=q.spot_angle;spotLight.innerSpotAngle=q.spot_inner_angle;
       spotLight.renderMode=(LightRenderMode)q.spot_render_mode;spotLight.cullingMask=q.spot_culling_mask;spotLight.renderingLayerMask=q.spot_rendering_mask;
       spotLight.cookie=null;spotLight.shadows=LightShadows.None;spotLight.useColorTemperature=false;
     }
     System.Action<bool> checkSpot=(on)=>{
       if(arm.name!="B"){Need(!on&&spotLight==null);return;}
       Need(spotLight!=null&&spotLight.enabled==on&&spotLight.type==LightType.Spot&&spotLight.cookie==null&&spotLight.shadows==LightShadows.None&&!spotLight.useColorTemperature);
       Need((spotLight.transform.position-spotPos).sqrMagnitude<1e-10f&&Mathf.Abs(Quaternion.Dot(spotLight.transform.rotation,spotRot))>0.999999f);
       Need(ColorExact(spotLight.color,spotColor)&&Same(spotLight.intensity,q.spot_intensity)&&Same(spotLight.range,q.spot_range)&&Same(spotLight.spotAngle,q.spot_angle)&&Same(spotLight.innerSpotAngle,q.spot_inner_angle));
       Need((int)spotLight.renderMode==q.spot_render_mode&&spotLight.cullingMask==q.spot_culling_mask&&spotLight.renderingLayerMask==q.spot_rendering_mask&&QualitySettings.pixelLightCount==1);
     };
     checkSpot(false);
     var keys=''')
    r('bool source=arm.name=="B"&&k==2;','bool source=arm.name=="B"&&(k==1||k==2);bool spotOn=arm.name=="B"&&k==2;')
    r("RenderSettings.ambientIntensity=source?q.source_ambient_intensity:baseIntensity;\n         checkAmbient(enabled,source);","RenderSettings.ambientIntensity=source?q.source_ambient_intensity:baseIntensity;\n         if(spotLight!=null)spotLight.enabled=spotOn;checkSpot(spotOn);checkAmbient(enabled,source);")
    r("checkAmbient(enabled,source);Need(Same(sun.intensity,levels[k])","checkSpot(spotOn);checkAmbient(enabled,source);Need(Same(sun.intensity,levels[k])")
    r("checkAmbient(true,false);Need(Same(sun.intensity,2f));","checkSpot(false);checkAmbient(true,false);Need(Same(sun.intensity,2f));")
    r("arm.source_ambient_schedule_exact=true;","arm.source_ambient_schedule_exact=true;arm.spot_schedule_exact=true;")
    r("r.arms.All(x=>x.light_schedule_exact&&x.source_ambient_schedule_exact)","r.arms.All(x=>x.light_schedule_exact&&x.source_ambient_schedule_exact&&x.spot_schedule_exact)")
    r("if(camObj!=null)Destroy(camObj);if(sunObj!=null)","if(spotObj!=null){spotObj.SetActive(false);Destroy(spotObj);}if(camObj!=null)Destroy(camObj);if(sunObj!=null)")
    return s

def stage(out):
    history();ambient.stage(out);(out/raster.prior.PLAYER).write_text(player_source())
    print("WM01_FIFTH_SPOT_STAGE=PASS source_free=true frames=96 contexts=4")

def expected_packet(a):
    p,files=ambient.expected_packet(a);p.update(validate_packet(load(PRIVATE),a.run_id));return p,files
def prepare(a):
    ambient.prepare(a);p=a.guest/"input.json";q=load(p);q.update(validate_packet(load(PRIVATE),a.run_id));p.write_text(json.dumps(q,sort_keys=True)+"\n")

def measure(arms,raw,case=None):
    need(all(a["source_ambient_schedule_exact"] is True and a["spot_schedule_exact"] is True for a in arms))
    q=light.measure(arms,raw,case);frames,_=light.frames_and_replay(arms,raw)
    old=None
    if case is not None:
        p=recovery.read(48043682345,recovery.AMBIENT)
        old=next(x["observation"]["views"] for x in p["cases"] if x["case_index_from_preceding_guest_stage"]==case)
    for v in q["views"]:
        i=v["view"];v["spot_off"]=v.pop("half");v["spot_on"]=v.pop("quarter")
        if old is not None:need(v["spot_off"]==old[i]["source_trilight"])
        a=[frames["B",i,"half_"+bg+"_draw"] for bg in ("black","white")]
        b=[frames["B",i,"quarter_"+bg+"_draw"] for bg in ("black","white")]
        v["off_to_on"]=light.partition(a,b)
        v["rgb_changed_both_backgrounds"]=sum(all(a[j][k:k+3]!=b[j][k:k+3] for j in (0,1)) for k in range(0,light.FRAME,4))
    q["historical_trilight_off_partition_exact"]=case is not None
    return q

def classify(windows,index_count,specs,reverse,saved,rows):
    need(set(windows)==set(route.MARKERS) and [v["view"] for v in rows]==[0,1])
    out=[]
    for i in range(2):
        a0=route.contract.isolate(windows,f"a0v{i}",index_count);a1=route.contract.isolate(windows,f"a1v{i}",index_count)
        b=[route.contract.isolate(windows,f"b{k}v{i}",index_count) for k in range(4)]
        matches=[route.routes.classify_pair(x[1],specs,reverse,saved) if x[1] is not None else None for x in b]
        admitted=[m is not None and m["unique_diagnostic_key"] and m["all_matching_keys_saved_projection_compatible"] for m in matches]
        rollback=admitted[0] and admitted[3] and b[0][1]==b[3][1]
        paired=bool(rollback and admitted[1] and admitted[2] and b[1][1]==b[2][1])
        z=rows[i]["off_to_on"]
        out.append(dict(view=i,baseline=a0[0],rollback=a1[0],baseline_rollback_module_pair_exact=a0[1] is not None and a0[1]==a1[1],
            contexts=[dict(context=n,observation=x[0],catalog=m) for n,x,m in zip(CONTEXTS,b,matches,strict=True)],
            diagnostic_rollback_pair_exact=bool(rollback),spot_off_on_same_unique_diagnostic_pair=paired,
            spot_off_on_both_unique_diagnostic_pairs=bool(admitted[1] and admitted[2]),
            conservative_rgb_changes=rows[i]["rgb_changed_both_backgrounds"] if paired and z["contribution_mask_exact"] and z["background_dependent"]==0 else 0))
    return out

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
    o.update(status="OBSERVED_FIFTH_SOURCE_SPOT_TOGGLE",phase="complete",case_index=a.case_index,catalog_keys=len(specs),route_views=views,
        source_ambient_settings_readback_exact=True,source_linear_color_space_matched=True,source_spot_schedule_readback_exact=True,
        explicit_null_cookie_readback=True,original_effective_cookie_verified=False,original_lighting_verified=False,
        diagnostic_pixel_light_count=1,original_light_quality_verified=False,reflection_probes_and_other_lights_not_restored=True,
        spot_off_on_same_unique_diagnostic_pair=all(v["spot_off_on_same_unique_diagnostic_pair"] for v in views),
        conservative_rgb_changes=sum(v["conservative_rgb_changes"] for v in views),
        full_aba_module_identity_verified=False,spot_runtime_contribution_verified=False,intervention_scope="WITHIN_B_ONLY")

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_packet_and_masks(self):
        d,c,_=spot.Controls().fixture();d["m_UseColorTemperature"]=False;d["m_Shadows"]["m_Type"]=0
        d["m_CullingMask"]={"m_Bits":0xffffffff}
        q=make_packet(d,c,"fixture");self.assertEqual(q["spot_culling_mask"],-1)
        self.assertEqual(q["spot_position"],[0.,0.,0.]);self.assertEqual(q["spot_rotation"],[0.,0.,0.,1.])
        for k,v in (("spot_render_mode",1),("spot_cookie_null",False),("spot_inner_angle",90.)):
            with self.subTest(k=k),self.assertRaises(ValueError):validate_packet(dict(q,**{k:v}),"fixture")
        with self.assertRaises(ValueError):signed_mask({"m_Bits":True})
    def test_transform_order(self):
        d,c,_=spot.Controls().fixture();d["m_UseColorTemperature"]=False;d["m_Shadows"]["m_Type"]=0
        c[0][2]["m_LocalPosition"]["z"]=3.
        self.assertEqual(make_packet(d,c,"fixture")["spot_position"],[0.,0.,3.])
        c[0][2]["m_LocalScale"]["z"]=2.
        with self.assertRaises(ValueError):make_packet(d,c,"fixture")
    def test_player(self):
        s=player_source()
        for a in ('bool source=arm.name=="B"&&(k==1||k==2)','bool spotOn=arm.name=="B"&&k==2','spotLight.cookie=null','spotLight.shadows=LightShadows.None','checkSpot(spotOn)','spot_schedule_exact=true','spotObj.SetActive(false)','96L*Size*Size*4'):
            self.assertIn(a,s)
        self.assertEqual(s.count("checkSpot(spotOn)"),2)
        self.assertEqual(s.count("spotLight.enabled=spotOn"),1)
    def test_measure(self):
        a,raw=light.Controls().fixture()
        for x in a:x.update(source_ambient_schedule_exact=True,spot_schedule_exact=True)
        q=measure(a,raw)
        self.assertTrue(all(v["rgb_changed_both_backgrounds"]==1 and v["off_to_on"]["contribution_mask_exact"] for v in q["views"]))
        a[1]["spot_schedule_exact"]=False
        with self.assertRaises(ValueError):measure(a,raw)
    def test_route_change(self):
        w={k:[] for k in route.MARKERS}
        for k in w:
            if k.endswith(("d","r")):w[k]=[("draw_indexed",12,1,None if k.startswith("a") else ("v","f"),False,"[]")]
        specs={(0,("x",)):dict(declared=set(),full_key=set(),diagnostic=True),(1,("y",)):dict(declared=set(),full_key=set(),diagnostic=True)}
        rev={("v","f"):[(0,("x",))],("v","g"):[(1,("y",))]}
        rows=[dict(view=i,off_to_on=dict(contribution_mask_exact=True,background_dependent=0),rgb_changed_both_backgrounds=2) for i in range(2)]
        q=classify(w,12,specs,rev,set(),rows);self.assertTrue(all(x["conservative_rgb_changes"]==2 for x in q))
        for k in ("b2v0d","b2v0r"):w[k]=[("draw_indexed",12,1,("v","g"),False,"[]")]
        q=classify(w,12,specs,rev,set(),rows);self.assertFalse(q[0]["spot_off_on_same_unique_diagnostic_pair"]);self.assertEqual(q[0]["conservative_rgb_changes"],0)
        self.assertTrue(q[0]["spot_off_on_both_unique_diagnostic_pairs"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage","source","prepare","verify"));p.add_argument("--out",type=Path);p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--run-id");p.add_argument("--case-index",type=int)
    for k in ("guest","baseline","observed","build","thread","apk","layer","decoder","bundle-verify"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,original_lighting_verified=False,original_effective_cookie_verified=False,original_payload_exported=False,production_modified=False,physical_phone=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_FIFTH_SPOT_TOGGLE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_guest=False,actual_source_packet=False,actual_player_build=False)
    else:
        try:source_stage(a,o) if a.mode=="source" else verify(a,o)
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SPOT_TOGGLE "+json.dumps(o,sort_keys=True))
    if a.mode=="controls":return 0 if o["status"]=="AUTHORED_FIFTH_SPOT_TOGGLE_CONTROLS" else 2
    if a.mode=="source":return 0 if o["status"]=="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE" and o["phase"]=="complete" and o.get("source_spot_packet_private") is True else 2
    return 0 if o["status"]=="OBSERVED_FIFTH_SOURCE_SPOT_TOGGLE" and o["phase"]=="complete" and o.get("case_index")==a.case_index else 2
if __name__=="__main__":raise SystemExit(main())
