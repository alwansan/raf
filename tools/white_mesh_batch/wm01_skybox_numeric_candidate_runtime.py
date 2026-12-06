"""Private actual Vulkan contrast: exact IL float literals and raw saved RGBA
candidates, independently toggle with native texture bindings held constant.

The saved RGBA values are not asserted to be the original global values or
Color API conversion. No guessed values or original code execution. Keep
property names, source values, raw textures and raster captures private.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_global_texture_runtime as texture
from tools.white_mesh_batch import wm01_skybox_numeric_call_paths as callpaths
from tools.white_mesh_batch import wm01_skybox_numeric_operands as operands
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric
from tools.white_mesh_batch import wm01_source_skybox_runtime as prior
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
need=prior.need
LABELS=("clear","custom","authored_a","authored_b","textures_only","literal_only","textures_only_rollback","saved_colors_only","combined","textures_only_final","combined_repeat","authored_a_rollback")
TEXTURE_MASKS=(0,0,0,0,31,31,31,31,31,31,31,0)
NUMERIC_MASKS=(0,0,0,0,0,7,0,24,31,0,31,0)

def history():
    texture.history();callpaths.history()
    r=prior.load(Path("clients/WHITE_MESH/actual-47640520477.json"));q=r["observation"]
    need(r["run_id"]==47640520477 and r["job_id"]==146053616039 and r["head_sha"]=="f75721121298990760fc1c0b7e3f4222db6d3eb9" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_CALL_PATHS" and q["dependency_census"]["setter_methods_with_declared_lifecycle_path"]==3)
    return q
def f32bits(v):
    need(type(v) in (int,float) and math.isfinite(v));return struct.unpack("<i",struct.pack("<f",v))[0]
def signed_hex(s):
    need(type(s) is str and len(s)==8)
    n=int(s,16);v=struct.unpack("<f",struct.pack("<I",n))[0];need(math.isfinite(v));return struct.unpack("<i",struct.pack("<I",n))[0]
def packet_items(groups,details,colors):
    fragment=groups["fragment_unresolved_owner"];saved=groups["fragment_saved_material"]
    rows=[d for d in details if d["kind"]=="literal_f32" and d["setter_kind"]=="global_numeric_or_other" and d["prop"] in fragment]
    need(len(rows)==3 and len({d["prop"] for d in rows})==3 and all(d["value_type"]=="System.Single" for d in rows))
    # Only use exact unique setter sites, never choose between different writes.
    need(all(sum(x["prop"]==d["prop"] for x in details)==1 for d in rows))
    items=[dict(property=d["prop"],kind="literal_f32",bits=[signed_hex(d["literal"])]) for d in sorted(rows,key=lambda d:d["prop"])]
    need(len(saved)==2 and saved<=set(colors))
    for name in sorted(saved):
        ds=[d for d in details if d["prop"]==name]
        need(len(ds)==1 and ds[0]["setter_kind"]=="global_numeric_or_other" and ds[0]["value_type"] in ("UnityEngine.Color","UnityEngine.Vector4"))
        v=colors[name];need(type(v) is list and len(v)==4)
        items.append(dict(property=name,kind="saved_rgba_candidate",bits=[f32bits(x) for x in v]))
    need(len({x["property"] for x in items})==5)
    return items
def numbers(a,o):
    old=history();details=[];groups={};old_parse=numeric.parse;old_sum=numeric.summarize
    def parse(raw,targets):
        numeric.parse=old_parse
        try:events,ds=operands.parse_details(raw,targets)
        finally:numeric.parse=parse
        details.extend(ds);return events
    def summary(g,events,images):
        groups.update(g);return old_sum(g,events,images)
    numeric.parse=parse;numeric.summarize=summary
    try:numeric.run(a,o)
    finally:numeric.parse=old_parse;numeric.summarize=old_sum
    need(o["status"]=="OBSERVED_SKYBOX_NUMERIC_STATIC_SETTERS" and o["numeric_groups"]==old["numeric_groups"])
    source=prior.load(a.source/"input.json");need(source["run_id"]==a.run_id and len(source["colors"])==6)
    colors={x["name"]:x["value"] for x in source["colors"]};need(len(colors)==6)
    items=packet_items(groups,details,colors)
    target=a.texture_private/"Wm01SkyboxNumbers.json";need(not target.exists())
    target.write_text(json.dumps(dict(run_id=a.run_id,items=items),sort_keys=True)+"\n");target.chmod(0o600)
    o.update(status="PREPARED_PRIVATE_SKYBOX_NUMERIC_CANDIDATES",phase="complete",exact_literal_sites=3,saved_rgba_candidate_inputs=2,original_numeric_values_verified=False)

def stage(a):
    history();texture.stage(a)
    src=a.texture_private/"Wm01SkyboxNumbers.json";raw=src.read_bytes();packet=json.loads(raw)
    need(packet["run_id"]==a.run_id and len(packet["items"])==5 and [x["kind"] for x in packet["items"]]==["literal_f32"]*3+["saved_rgba_candidate"]*2)
    dst=a.project/"Assets/Resources"/src.name;need(not dst.exists());dst.write_bytes(raw);dst.chmod(0o600)
    q=prior.load(a.packet);q["numeric_packet_sha256"]=prior.sha(raw);a.packet.write_text(json.dumps(q,sort_keys=True)+"\n")
    t=a.transport.read_text()
    t=prior.engine.once(t,'len(r["rows"])==14 and r["texture_uploads_exact"]==5 and r["source_slices_exact"]==24 and r["global_restore_exact"] is True',
        'len(r["rows"])==12 and r["texture_uploads_exact"]==5 and r["source_slices_exact"]==24 and r["global_restore_exact"] is True and r["numeric_restore_exact"] is True and r["numeric_packet_items"]==5')
    t=prior.engine.once(t,'("start","setup","source_bundle","texture_upload","clear","custom","authored_a","authored_b","source_off","source_on","source_off_rollback","source_on_repeat","source_without_0","source_without_1","source_without_2","source_without_3","source_without_4","authored_a_rollback","cleanup","complete")',
        '("start","setup","source_bundle","texture_upload","numeric_packet","clear","custom","authored_a","authored_b","textures_only","literal_only","textures_only_rollback","saved_colors_only","combined","textures_only_final","combined_repeat","authored_a_rollback","cleanup","complete")')
    t=prior.engine.once(t,'WM01_SKYBOX_GLOBAL_TEXTURE_GUEST_RECEIPT=PASS','WM01_SKYBOX_NUMERIC_CANDIDATE_GUEST_RECEIPT=PASS')
    a.transport.write_text(t)
    import subprocess
    subprocess.run(["bash","-n",str(a.transport)],check=True)

def verify(a,o):
    history();q=prior.load(a.packet);need(q["run_id"]==a.run_id)
    f=read_tar(a.guest/"baseline.tar");need(set(f)=={"receipt.json"} and f["receipt.json"]==(a.guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"]);o["phase"]="guest_receipt"
    need(r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe")
    need(r["bundle_sha256"]==q["bundle_sha256"] and r["numeric_packet_sha256"]==q["numeric_packet_sha256"] and r["numeric_packet_items"]==5)
    need(r["source_bundle_exact"] is r["source_material_shader_exact"] is True and r["source_property_count"]==0)
    need(r["android_player"] is r["linear"] is r["float_target"] is r["authored_control_exact"] is r["no_local_probes"] is r["global_restore_exact"] is r["numeric_restore_exact"] is True and r["graphics_multi_threaded"] is False)
    need(r["texture_uploads_exact"]==5 and r["source_slices_exact"]==24)
    need([x["label"] for x in r["rows"]]==list(LABELS));sky={};probe={}
    for row,tm,nm in zip(r["rows"],TEXTURE_MASKS,NUMERIC_MASKS,strict=True):
        label=row["label"];need(row["settings_exact"] is row["global_readback_exact"] is row["numeric_readback_exact"] is True and row["global_mask"]==tm and row["numeric_mask"]==nm and row["default_mode"]==(1 if label=="custom" else 0))
        need(len(row["sky_base64"])==24 and len(row["probe_base64"])==14)
        sv=[prior.decode(x,prior.N) for x in row["sky_base64"]];pv=[prior.decode(x,18) for x in row["probe_base64"]]
        need(row["sky_repeat_exact"]==all(sv[i]==sv[i+1] for i in range(0,24,2)) and row["probe_repeat_exact"]==all(pv[i]==pv[i+1] for i in range(0,14,2)))
        need(pv[-1]==pv[-2]==prior.engine.authored_bytes("a"));sky[label]=sv;probe[label]=pv
    o["phase"]="camera_raster";o["sky_rows"]={k:texture.view_summary(sky[k]) for k in LABELS}
    c=prior.view_census(sky["clear"])
    o["clear_control_exact"]=all(x["finite_rgb"]==x["repeat_a_exact"]==x["repeat_b_exact"]==prior.N and x["dual_clear_equal"]==0 and x["unique_rgb"]==1 for x in c)
    o["authored_sky_controls_exact"]=all(x["dual_clear_equal"]==x["authored_exact_a"]==x["authored_exact_b"]==prior.N for k,v in prior.COLORS.items() for x in prior.view_census(sky[k],want=v))
    o["authored_sky_rollback_exact"]=sky["authored_a"]==sky["authored_a_rollback"]
    o["custom_cube_positive_control_exact"]=all(probe["custom"][i]==prior.engine.authored_bytes("a") for i in range(4))
    o["textures_only_rollback_exact"]=sky["textures_only"]==sky["textures_only_rollback"]==sky["textures_only_final"]
    o["combined_repeat_exact"]=sky["combined"]==sky["combined_repeat"]
    o["numeric_candidate_contrasts"]={k:texture.contrast(sky["textures_only"],sky[k]) for k in ("literal_only","saved_colors_only","combined")}
    o["finite_nonblack_pixels"]={k:sum(x["finite_nonblack"] for x in v) for k,v in o["sky_rows"].items()}
    o["dual_clear_finite_pixels"]={k:sum(x["dual_clear_equal"] for x in v) for k,v in o["sky_rows"].items()}
    o.update(actual_guest_renderer=True,candidate_native_uploads_exact=5,candidate_native_slices_exact=24,numeric_readback_exact_all_arms=True,numeric_restore_exact=True,global_restore_exact=True,clean_exit=a.outcome=="success",phase="control_gate",original_numeric_values_verified=False,original_face_order_verified=False,full_script_layout_verified=False)
    need(all(o[k] for k in ("clear_control_exact","authored_sky_controls_exact","authored_sky_rollback_exact","custom_cube_positive_control_exact","clean_exit")))
    o["isolated_combined_nonblack_contrast_verified"]=o["textures_only_rollback_exact"] and o["combined_repeat_exact"] and o["numeric_candidate_contrasts"]["combined"]["new_finite_nonblack_pixels"]>0 and o["dual_clear_finite_pixels"]["combined"]==6*prior.N
    o.update(status="OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID",phase="complete",measurement_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("payload","numbers","stage","verify"))
    for k in ("manifest","exe","texture-private","layout","source","project","transport","packet","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="stage":stage(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,original_skybox_render_equivalence_verified=False,XAPK=False)
    try:
        if a.mode in ("payload","numbers"):
            with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                (texture.prepare_payload if a.mode=="payload" else numbers)(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_NUMERIC_CANDIDATE_RUNTIME "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_PRIVATE_SKYBOX_GLOBAL_TEXTURES","PREPARED_PRIVATE_SKYBOX_NUMERIC_CANDIDATES","OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_bits(self):
        self.assertEqual(signed_hex("bf800000"),f32bits(-1.0))
        with self.assertRaises(ValueError):signed_hex("7fc00000")
    def test_packet(self):
        groups={"fragment_unresolved_owner":{"a","b","c"},"fragment_saved_material":{"x","y"}}
        ds=[dict(prop=n,kind="literal_f32",setter_kind="global_numeric_or_other",value_type="System.Single",literal="3f800000") for n in "abc"]
        ds.extend(dict(prop=n,kind="method_result",setter_kind="global_numeric_or_other",value_type="UnityEngine.Color") for n in "xy")
        colors={n:[1.,2.,3.,4.] for n in "xy"};q=packet_items(groups,ds,colors)
        self.assertEqual(len(q),5);self.assertEqual(q[3]["bits"],list(map(f32bits,colors["x"])))
        with self.assertRaises(ValueError):packet_items(groups,ds+[ds[0]],colors)
    def test_schedule(self):
        self.assertEqual(TEXTURE_MASKS[4:11],(31,)*7);self.assertEqual(NUMERIC_MASKS[4:11],(0,7,0,24,31,0,31))
if __name__=="__main__":raise SystemExit(main())
