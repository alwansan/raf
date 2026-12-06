"""Isolated Vulkan test of the five authenticated prefix-derived texture candidates.
Reacquire exact source prefix and streams in the same private runner. Preserve
native compressed bytes and source sampler; face-major is a candidate, not
original cubemap orientation proof. Never publish private texture data,
property names, source identities, screenshots, APKs or guest raw captures.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_prefix_payload as payload
from tools.white_mesh_batch import wm01_source_skybox_runtime as prior
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar

need=prior.need
LABELS=("clear","custom","authored_a","authored_b","source_off","source_on","source_off_rollback","source_on_repeat","source_without_0","source_without_1","source_without_2","source_without_3","source_without_4","authored_a_rollback")
MASKS=(0,0,0,0,0,31,0,31,30,29,27,23,15,0)

def history():
    payload.history();prior.history()
    r=prior.load(Path("clients/WHITE_MESH/actual-47635223036.json"));q=r["observation"]
    need(r["run_id"]==47635223036 and r["job_id"]==146036693564 and r["head_sha"]=="1989f41ecb2109697013852956ad34ca0a7cc15b" and r["conclusion"]=="success")
    s=q["stream_payload"];need(s["all_candidate_ranges_authenticated"] is True and s["assets_completed"]==5 and s["candidate_bytes_authenticated"]==2708848 and s["providers_authenticated"]==1 and s["provider_bytes_authenticated"]==1779131136 and s["decoded_candidate_slices"]==24)
    need(all(x["source_sampler_admitted"] is True and x["color_space_raw"]==0 and x["nonblack_slices"]==x["decoded_candidate_slices"] and x["bc7_reserved_mode_blocks"]==0 for x in s["rows"]))
    return q

def signature(item):
    return tuple(item[k] for k in ("kind","fmt","width","height","mips","faces","size"))

def prepare_payload(a,o):
    old=history();original=payload.capture;observed=payload.observe
    target=a.texture_private;need(target.is_dir() and not list(target.iterdir()))
    rows=[];raw_total=0
    def capture_hook(args,ctx,candidates,report):
        g,chosen,chains,owner,owners,file=ctx
        keys=payload.agreed(candidates);by_sig={}
        for i,(prop,(kind,(n,pid))) in enumerate(sorted(keys.items())):
            obj=file(n).objects.get(pid);need(obj is not None and obj.type.name==kind)
            item=payload.descriptor(obj.read_typetree(check_read=True),kind)
            sig=signature(item);need(sig not in by_sig)
            by_sig[sig]=(i,prop,item)
        need(len(by_sig)==5)
        def observe_hook(raw,item):
            nonlocal raw_total
            result=observed(raw,item);i,prop,expected=by_sig.pop(signature(item));need(item==expected)
            need(item["sampler"] is not None and item["color_space"]==0)
            name="Wm01SkyTexture"+str(i);p=target/(name+".bytes");need(not p.exists())
            p.write_bytes(raw);p.chmod(0o600)
            rows.append(dict(property=prop,kind=item["kind"],file=name,sha256=prior.sha(raw),
                width=item["width"],height=item["height"],mips=item["mips"],faces=item["faces"],fmt=item["fmt"],bytes=len(raw),color_space=item["color_space"],
                slices=[n for _,_,n in item["levels"]]*item["faces"],**item["sampler"]))
            raw_total+=len(raw);return result
        payload.observe=observe_hook
        try:original(args,ctx,candidates,report)
        finally:payload.observe=observed
        need(not by_sig)
    payload.capture=capture_hook
    try:payload.run(a,o)
    finally:payload.capture=original;payload.observe=observed
    need(o["status"]=="OBSERVED_SKYBOX_PREFIX_CANDIDATE_PAYLOADS" and o["stream_payload"]==old["stream_payload"] and o["prefix_candidate_groups"]==old["prefix_candidate_groups"])
    rows.sort(key=lambda x:x["property"]);need(len(rows)==5 and raw_total==2708848 and sum(len(x["slices"]) for x in rows)==24)
    packet=dict(run_id=a.run_id,items=rows)
    p=target/"Wm01SkyboxTextures.json";p.write_text(json.dumps(packet,sort_keys=True)+"\n");p.chmod(0o600)
    o.update(status="PREPARED_PRIVATE_SKYBOX_GLOBAL_TEXTURES",phase="complete",private_candidate_textures=5,private_candidate_bytes=raw_total,private_candidate_slices=24)

def stage(a):
    history();prior.stage(a)
    res=a.project/"Assets/Resources";p=prior.load(a.texture_private/"Wm01SkyboxTextures.json")
    need(p["run_id"]==a.run_id and len(p["items"])==5 and len({x["property"] for x in p["items"]})==5)
    for i,item in enumerate(p["items"]):
        need(item["file"]=="Wm01SkyTexture"+str(i))
        name=item["file"]+".bytes";raw=(a.texture_private/name).read_bytes()
        need(len(raw)==item["bytes"]==sum(item["slices"]) and prior.sha(raw)==item["sha256"])
        dst=res/name;need(not dst.exists());dst.write_bytes(raw);dst.chmod(0o600)
    dst=res/"Wm01SkyboxTextures.json";need(not dst.exists());dst.write_bytes((a.texture_private/dst.name).read_bytes());dst.chmod(0o600)
    t=a.transport.read_text()
    t=prior.engine.once(t,'len(r["rows"])==6','len(r["rows"])==14 and r["texture_uploads_exact"]==5 and r["source_slices_exact"]==24 and r["global_restore_exact"] is True')
    t=prior.engine.once(t,'("start","setup","source_bundle","clear","custom","authored_a","authored_b","source","authored_a_rollback","cleanup","complete")',
        '("start","setup","source_bundle","texture_upload","clear","custom","authored_a","authored_b","source_off","source_on","source_off_rollback","source_on_repeat","source_without_0","source_without_1","source_without_2","source_without_3","source_without_4","authored_a_rollback","cleanup","complete")')
    t=prior.engine.once(t,'WM01_SOURCE_SKYBOX_GUEST_RECEIPT=PASS','WM01_SKYBOX_GLOBAL_TEXTURE_GUEST_RECEIPT=PASS')
    a.transport.write_text(t)
    import subprocess
    subprocess.run(["bash","-n",str(a.transport)],check=True)

def view_summary(views):
    rows=[]
    for f in range(6):
        aa,ar,bb,br=views[f*4:f*4+4]
        a,b=prior.rgb(aa,prior.N),prior.rgb(bb,prior.N)
        finite=lambda x:all(math.isfinite(v) for v in x)
        rows.append(dict(finite_rgb=sum(finite(x) for x in a),finite_nonblack=sum(finite(x) and x!=(0.,0.,0.) for x in a),
            exact_black=a.count((0.,0.,0.)),exact_white=a.count((1.,1.,1.)),
            dual_clear_equal=sum(finite(x) and x==y for x,y in zip(a,b,strict=True)),
            repeat_exact=aa==ar and bb==br))
    return rows

def contrast(a,b):
    changed=finite_both=finite_nonblack_gain=0
    for i in range(0,24,4):
        x,y=prior.rgb(a[i],prior.N),prior.rgb(b[i],prior.N)
        for u,v in zip(x,y,strict=True):
            fu=all(math.isfinite(j) for j in u);fv=all(math.isfinite(j) for j in v)
            finite_both+=fu and fv
            changed+=fu and fv and u!=v
            finite_nonblack_gain+=(not fu or u==(0.,0.,0.)) and fv and v!=(0.,0.,0.)
    return dict(finite_both_pixels=finite_both,finite_changed_pixels=changed,new_finite_nonblack_pixels=finite_nonblack_gain)

def verify(a,o):
    history();q=prior.load(a.packet);need(q["run_id"]==a.run_id)
    f=read_tar(a.guest/"baseline.tar");need(set(f)=={"receipt.json"} and f["receipt.json"]==(a.guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"]);o["phase"]="guest_receipt"
    need(r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe")
    need(r["bundle_sha256"]==q["bundle_sha256"] and r["source_bundle_exact"] is r["source_material_shader_exact"] is True and r["source_property_count"]==0)
    need(r["android_player"] is r["linear"] is r["float_target"] is r["authored_control_exact"] is r["no_local_probes"] is r["global_restore_exact"] is True and r["graphics_multi_threaded"] is False)
    need(r["texture_uploads_exact"]==5 and r["source_slices_exact"]==24)
    need([x["label"] for x in r["rows"]]==list(LABELS));sky={};probe={}
    for row,mask in zip(r["rows"],MASKS,strict=True):
        label=row["label"];need(row["settings_exact"] is row["global_readback_exact"] is True and row["global_mask"]==mask and row["default_mode"]==(1 if label=="custom" else 0))
        need(len(row["sky_base64"])==24 and len(row["probe_base64"])==14)
        sv=[prior.decode(x,prior.N) for x in row["sky_base64"]];pv=[prior.decode(x,18) for x in row["probe_base64"]]
        need(row["sky_repeat_exact"]==all(sv[i]==sv[i+1] for i in range(0,24,2)) and row["probe_repeat_exact"]==all(pv[i]==pv[i+1] for i in range(0,14,2)))
        need(pv[-1]==pv[-2]==prior.engine.authored_bytes("a"));sky[label]=sv;probe[label]=pv
    o["phase"]="camera_raster"
    o["sky_rows"]={k:view_summary(sky[k]) for k in LABELS}
    c=prior.view_census(sky["clear"])
    o["clear_control_exact"]=all(x["finite_rgb"]==x["repeat_a_exact"]==x["repeat_b_exact"]==prior.N and x["dual_clear_equal"]==0 and x["unique_rgb"]==1 for x in c)
    o["authored_sky_controls_exact"]=all(x["dual_clear_equal"]==x["authored_exact_a"]==x["authored_exact_b"]==prior.N for k,v in prior.COLORS.items() for x in prior.view_census(sky[k],want=v))
    o["authored_sky_rollback_exact"]=sky["authored_a"]==sky["authored_a_rollback"]
    o["custom_cube_positive_control_exact"]=all(probe["custom"][i]==prior.engine.authored_bytes("a") for i in range(4))
    o["source_off_rollback_exact"]=sky["source_off"]==sky["source_off_rollback"]
    o["source_on_repeat_exact"]=sky["source_on"]==sky["source_on_repeat"]
    o["source_binding_contrast"]=contrast(sky["source_off"],sky["source_on"])
    o["leave_one_out_contrast"]={str(i):contrast(sky["source_on"],sky["source_without_"+str(i)]) for i in range(5)}
    o["source_on_dual_clear_finite_pixels"]=sum(x["dual_clear_equal"] for x in o["sky_rows"]["source_on"])
    o["source_on_finite_nonblack_pixels"]=sum(x["finite_nonblack"] for x in o["sky_rows"]["source_on"])
    o.update(actual_guest_renderer=True,candidate_native_uploads_exact=5,candidate_native_slices_exact=24,global_readback_exact_all_arms=True,
        global_restore_exact=True,clean_exit=a.outcome=="success",phase="control_gate",full_script_layout_verified=False,
        original_face_order_verified=False,original_texture_ownership_verified=False)
    need(all(o[k] for k in ("clear_control_exact","authored_sky_controls_exact","authored_sky_rollback_exact","custom_cube_positive_control_exact","clean_exit")))
    o["source_binding_nonblack_causal_contrast_verified"]=o["source_off_rollback_exact"] and o["source_on_repeat_exact"] and o["source_binding_contrast"]["new_finite_nonblack_pixels"]>0 and o["source_on_dual_clear_finite_pixels"]==6*prior.N
    o.update(status="OBSERVED_SKYBOX_GLOBAL_TEXTURE_ANDROID_CANDIDATE",phase="complete",measurement_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("payload","stage","verify"))
    for k in ("manifest","exe","texture-private","layout","source","project","transport","packet","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="stage":stage(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,original_skybox_render_equivalence_verified=False,XAPK=False)
    try:
        if a.mode=="payload":
            with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):prepare_payload(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_GLOBAL_TEXTURE_RUNTIME "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_PRIVATE_SKYBOX_GLOBAL_TEXTURES","OBSERVED_SKYBOX_GLOBAL_TEXTURE_ANDROID_CANDIDATE") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_schedule(self):
        self.assertEqual(MASKS[4:8],(0,31,0,31));self.assertEqual(MASKS[8:13],tuple(31^(1<<i) for i in range(5)))
    def test_finite_contrast(self):
        def views(p):return [struct.pack("<4f",*p)*prior.N]*24
        a,b=views((0,0,0,1)),views((.2,.3,.4,1))
        self.assertEqual(contrast(a,b)["new_finite_nonblack_pixels"],6*prior.N)
        self.assertEqual(contrast(b,b)["finite_changed_pixels"],0)
        self.assertTrue(all(x["dual_clear_equal"]==prior.N for x in view_summary(b)))
if __name__=="__main__":raise SystemExit(main())
