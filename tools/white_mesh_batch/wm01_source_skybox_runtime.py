"""Private actual Android Skybox-mode candidate measurement, not game parity.
The original-derived material bundle is embedded only in a disposable runner
APK. Compare camera dual-clear rasters and engine slots against authored A/B
and Custom controls. Publish aggregate counts only, not pixel or source data.
"""
import argparse,base64,hashlib,json,math,shutil,struct,subprocess,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_engine_reflection_bindings as engine
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar

LABELS=("clear","custom","authored_a","authored_b","source","authored_a_rollback")
FIELDS=("raw0","raw1","hdr0","hdr1","decoded0","decoded1","control")
N=16*16
COLORS={"authored_a":(.25,.5,.125),"authored_b":(.75,.125,.5),"authored_a_rollback":(.25,.5,.125)}
def need(x):
    if not x:raise ValueError("source_skybox_runtime_contract")
def load(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def history():
    engine.history()
    r=load(Path("clients/WHITE_MESH/actual-47623184372.json"));q=r["observation"];v=q["varying_semantics"]
    need(r["run_id"]==47623184372 and r["job_id"]==145998696422 and r["head_sha"]=="0f1442e4af9a766fed25179b2b55cbdb0f7da8a1" and r["conclusion"]=="success")
    need(q["all_named_image_graphs_exact"] is True and q["material"]["colors_exact"]==6 and q["material"]["floats_exact"]==20 and v["sentinel_identity_complete"] is v["same_cross_stage_identity_map"] is v["all_interpolation_decorations_exact"] is True)
    need(all(x["actual_explicit_semantic_count"]==0 and x["independent_identity_matches"]==7 for x in v["stage_rows"].values()))
    need(all(q[k] is False for k in ("game_runtime","runtime_binding_verified","original_skybox_render_verified","white_mesh_repair_verified","XAPK")))

AUTHORED_SHADER="""Shader "Hidden/WM01/AuthoredSkybox" {
 Properties { _DiagnosticColor ("Diagnostic Color", Vector) = (0,0,0,1) }
 SubShader { Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
 Pass { Cull Off ZWrite Off ZTest Always
 HLSLPROGRAM
 #pragma target 3.5
 #pragma only_renderers vulkan
 #pragma vertex vert
 #pragma fragment frag
 #include "UnityCG.cginc"
 float4 _DiagnosticColor;
 struct V {float4 pos:SV_POSITION;};
 V vert(float4 p:POSITION){V o;o.pos=UnityObjectToClipPos(p);return o;}
 float4 frag(V i):SV_Target{return _DiagnosticColor;}
 ENDHLSL
 } } Fallback Off
}
"""
def stage(a):
    history();layout=load(a.layout);v=layout["varying_semantics"]
    need(layout["phase"]=="complete" and layout["status"]=="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT" and layout["all_named_image_graphs_exact"] is True)
    need(v["sentinel_identity_complete"] is v["same_cross_stage_identity_map"] is v["all_interpolation_decorations_exact"] is True)
    need(layout["material"]["colors_exact"]==6 and layout["material"]["floats_exact"]==20 and layout["state_difference_fields"]==["gpuProgramID"])
    root=a.source;receipt=load(root/"compiler-receipt.json");packet=load(root/"input.json")
    need(receipt["run_id"]==packet["run_id"]==a.run_id and receipt["input_sha256"]==sha((root/"input.json").read_bytes()) and receipt["complete"] is True)
    row=[x for x in receipt["rows"] if x["label"]=="raw_default"];need(len(row)==1 and row[0]["built"] is True and row[0]["shader_errors"]==0)
    data=(root/"raw_default/wm01-skybox").read_bytes()
    need(0<len(data)<=16*1024**2 and sha(data)==row[0]["bundle_sha256"])
    res=a.project/"Assets/Resources";need(res.is_dir())
    q=dict(run_id=a.run_id,bundle_sha256=sha(data),bundle_bytes=len(data))
    for p,b in ((res/"Wm01SourceSkyboxBundle.bytes",data),(res/"Wm01SkyboxInput.json",(json.dumps(q,sort_keys=True)+"\n").encode()),(res/"Wm01AuthoredSkybox.shader",AUTHORED_SHADER.encode()),(a.packet,(json.dumps(q,sort_keys=True)+"\n").encode())):
        need(not p.exists());p.write_bytes(b);p.chmod(0o600)
    engine.stage(a.project,a.transport)
    t=a.transport.read_text()
    t=engine.once(t,'assert r["authored_control_exact"] is True and r["no_local_probes"] is True and len(r["rows"])==7','assert r["authored_control_exact"] is True and r["no_local_probes"] is True and r["source_bundle_exact"] is True and len(r["rows"])==6')
    t=engine.once(t,'WM01_ENGINE_REFLECTION_GUEST_RECEIPT=PASS','WM01_SOURCE_SKYBOX_GUEST_RECEIPT=PASS')
    t=engine.once(t,'original_assets_loaded=False','source_candidate_in_private_player=True')
    t=engine.once(t,'("start","setup","draw","complete")','("start","setup","source_bundle","clear","custom","authored_a","authored_b","source","authored_a_rollback","cleanup","complete")')
    # Preserve the underlying signed x86_64 transport and exact teardown gate.
    t=engine.once(t,'deadline=$((SECONDS+180))','deadline=$((SECONDS+300))')
    a.transport.write_text(t);subprocess.run(["bash","-n",str(a.transport)],check=True)

def rgba(b,n):
    need(len(b)==n*16)
    return tuple(struct.iter_unpack("<4f",b))
def rgb(b,n):return tuple(x[:3] for x in rgba(b,n))
def decode(s,n):
    need(type(s) is str and len(s)<=n*24);b=base64.b64decode(s,validate=True);need(len(b)==n*16);return b
def view_census(views,clear=None,want=None):
    need(len(views)==24)
    counts=[]
    for f in range(6):
        a,a2,b,b2=(rgb(x,N) for x in views[f*4:f*4+4])
        row=dict(finite_rgb=sum(all(math.isfinite(v) for v in p) for p in a),repeat_a_exact=sum(x==y for x,y in zip(a,a2,strict=True)),repeat_b_exact=sum(x==y for x,y in zip(b,b2,strict=True)),
            dual_clear_equal=sum(x==y for x,y in zip(a,b,strict=True)),exact_white=sum(x==(1.,1.,1.) for x in a),exact_black=sum(x==(0.,0.,0.) for x in a),unique_rgb=len(set(a)))
        if clear is not None:
            ca,cb=rgb(clear[f*4],N),rgb(clear[f*4+2],N)
            row["both_clear_baselines_changed"]=sum(x!=u and y!=v for x,y,u,v in zip(a,b,ca,cb,strict=True))
        if want is not None:row["authored_exact_a"]=a.count(want);row["authored_exact_b"]=b.count(want)
        counts.append(row)
    return counts
def changed(a,b,n):
    return sum(x!=y for x,y in zip(rgba(a,n),rgba(b,n),strict=True))
def verify(a,o):
    history();q=load(a.packet);need(q["run_id"]==a.run_id)
    f=read_tar(a.guest/"baseline.tar");need(set(f)=={"receipt.json"} and f["receipt.json"]==(a.guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"]);o["phase"]="guest_receipt"
    need(r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe")
    need(r["bundle_sha256"]==q["bundle_sha256"] and r["source_bundle_exact"] is r["source_material_shader_exact"] is True and r["source_property_count"]==0)
    need(r["android_player"] is r["linear"] is r["float_target"] is r["authored_control_exact"] is r["no_local_probes"] is True and r["graphics_multi_threaded"] is False)
    need([x["label"] for x in r["rows"]]==list(LABELS));sky={};probe={}
    for row in r["rows"]:
        label=row["label"];need(row["settings_exact"] is True and row["default_mode"]==(1 if label=="custom" else 0))
        need(row["environment_update_requested"]==(label not in ("clear","custom")))
        need(len(row["sky_base64"])==24 and len(row["probe_base64"])==14)
        sv=[decode(x,N) for x in row["sky_base64"]];pv=[decode(x,18) for x in row["probe_base64"]]
        need(row["sky_repeat_exact"]==all(sv[i]==sv[i+1] for i in range(0,24,2)) and row["probe_repeat_exact"]==all(pv[i]==pv[i+1] for i in range(0,14,2)))
        need(pv[-1]==pv[-2]==engine.authored_bytes("a"));sky[label]=sv;probe[label]=pv
    o["phase"]="camera_raster"
    o["sky_rows"]={k:view_census(sky[k],sky["clear"],COLORS.get(k)) for k in LABELS}
    o["clear_control_exact"]=all(x["finite_rgb"]==x["repeat_a_exact"]==x["repeat_b_exact"]==N and x["dual_clear_equal"]==0 and x["unique_rgb"]==1 for x in o["sky_rows"]["clear"])
    o["authored_sky_controls_exact"]=all(x["dual_clear_equal"]==x["authored_exact_a"]==x["authored_exact_b"]==x["repeat_a_exact"]==x["repeat_b_exact"]==N for k in COLORS for x in o["sky_rows"][k])
    o["source_dual_clear_independent_pixels"]=sum(x["dual_clear_equal"] for x in o["sky_rows"]["source"])
    o["source_both_clear_baselines_changed_pixels"]=sum(x["both_clear_baselines_changed"] for x in o["sky_rows"]["source"])
    o["source_finite_pixels"]=sum(x["finite_rgb"] for x in o["sky_rows"]["source"])
    o["source_sky_raster_clearly_nonclear"]=o["clear_control_exact"] and o["authored_sky_controls_exact"] and o["source_dual_clear_independent_pixels"]==o["source_both_clear_baselines_changed_pixels"]==o["source_finite_pixels"]==6*N
    o["phase"]="engine_reflection_slots"
    o["custom_cube_positive_control_exact"]=all(probe["custom"][i]==engine.authored_bytes("a") for i in range(4))
    o["probe_contrast"]={k:{field:changed(probe["authored_a"][2*i],probe[k][2*i],18) for i,field in enumerate(FIELDS[:-1])} for k in ("clear","custom","authored_b","source","authored_a_rollback")}
    o["probe_finite"]={k:{field:sum(all(math.isfinite(x) for x in v) for v in rgba(probe[k][2*i],18)) for i,field in enumerate(FIELDS[:-1])} for k in LABELS}
    o["probe_repeats_exact"]={k:all(v[i]==v[i+1] for i in range(0,14,2)) for k,v in probe.items()}
    o["authored_sky_rollback_exact"]=sky["authored_a"]==sky["authored_a_rollback"]
    o["environment_update_exceptions"]=sum(x["environment_update_exception"] for x in r["rows"])
    o.update(source_material_loaded_exact=True,actual_guest_renderer=True,skybox_mode_readback_exact=True,manual_global_binding=False,no_local_probes=True,source_probe_original_cube_comparison=False,clean_exit=a.outcome=="success",phase="control_gate")
    need(o["clear_control_exact"] and o["authored_sky_controls_exact"] and o["custom_cube_positive_control_exact"] and o["authored_sky_rollback_exact"] and o["clean_exit"])
    o.update(status="OBSERVED_SOURCE_SKYBOX_ANDROID_CANDIDATE",phase="complete",measurement_complete=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for x in ("layout","source","project","transport","packet","guest","out"):p.add_argument("--"+x,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="stage":stage(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_skybox_render_equivalence_verified=False,original_generated_reflection_equivalence_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SOURCE_SKYBOX_RUNTIME "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_dual_clear(self):
        def fill(c):return struct.pack("<4f",*c)*N
        a,b,c=fill((1,0,1,1)),fill((0,1,0,1)),fill((.25,.5,.125,1))
        clear=[a,a,b,b]*6;sky=[c]*24
        self.assertTrue(all(x["dual_clear_equal"]==0 for x in view_census(clear)))
        self.assertTrue(all(x["dual_clear_equal"]==x["both_clear_baselines_changed"]==x["authored_exact_a"]==N for x in view_census(sky,clear,(.25,.5,.125))))
        self.assertTrue(all(x["both_clear_baselines_changed"]==0 for x in view_census(clear,clear)))
    def test_decoder(self):
        a=engine.authored_bytes("a");self.assertEqual(decode(base64.b64encode(a).decode(),18),a)
        self.assertEqual(changed(a,engine.authored_bytes("b"),18),18)
        with self.assertRaises(ValueError):decode("AAAA",18)
if __name__=="__main__":raise SystemExit(main())
