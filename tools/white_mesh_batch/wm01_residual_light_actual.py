"""Actual second-cohort residual-light experiment (cases 0 and 3 only).

Keep original renderer and material bindings. Observe 2 -> 1 -> 2
diagnostic directional intensity, with exact prior A/B/A raster counters,
paired layer-off/on guests and independent catalog admission.
"""
import argparse,copy,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_residual_light_contrast as contrast
from tools.white_mesh_batch import wm01_residual_light_route as light
from tools.white_mesh_batch import wm01_normal_selected_route as route
from tools.white_mesh_batch import wm01_second_cohort_coverage_runtime as second
need=route.need;load=route.load;sha=route.sha
coverage=second.coverage;prior=route.prior
FILES=("bundle","integrated-bundle","mesh-bundle","input.json")
CASES=(0,3)

def history():
    contrast.history();second.history()
    a=load(Path("clients/WHITE_MESH/actual-47554982525-attempt2.json"));q=a["observation"]
    need(a["run_id"]==47554982525 and a["run_attempt"]==2 and a["job_id"]==145786094599 and a["head_sha"]=="66965c4f8c495f6f3e6b9f6e663d2278acdbcdc2" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_FOUR_SECOND_COHORT_DUAL_BACKGROUND_ABA" and q["cohort_index"]==2 and q["private_raster_frames_exact"]==192 and q["dual_background_union_equal_views"]==8)
    for i in CASES:
        r=a["cases"][i];need(r["case_index"]==i and r["cohort_index"]==2 and r["status"]=="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA" and r["actual_exposed_material_bindings_exact"] is True and r["actual_candidate_exposed_material_bindings_exact"] is True)
        need(r["views"]==q["cases"][i]["views"] and r["views"][1]["candidate"]["exact_white"]=={0:12,3:9}[i])
    return a

def stage(out):
    history();route.stage(out)
    (out/prior.PLAYER).write_text(light.marked_player(contrast.SOURCE.read_text()))
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'assert r["normal_contrast"] is True and r["case_index"]==2 and len(r["arms"])==1 and r["arms"][0]["file"]=="bundle"',
        'assert r["residual_light_contrast"] is True and r["case_index"] in (0,3) and [a["name"] for a in r["arms"]]==["A","B","A_rollback"] and [a["file"] for a in r["arms"]]==["bundle","integrated-bundle","mesh-bundle"]')
    t=prior.replace(t,'head -c 4194305','head -c 5242881');t=prior.replace(t,'== 4194304','== 5242880')
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_RESIDUAL_LIGHT_ACTUAL_STAGE=PASS source_free=true markers=6 frames=80")

def prepare(a):
    history();need(a.case_index in CASES);second.prepare(a)
    p=a.guest/"input.json";q=load(p)
    need(q["case_index"]==a.case_index and q["run_id"]==a.run_id)
    q["residual_light_contrast"]=True
    p.write_text(json.dumps(q,sort_keys=True)+"\n")

def original_aba(arms,raw,frame):
    # Select the unmodified 2-intensity observations from the 80-frame
    # schedule. Order A v0/v1, B v0/v1, A_rollback v0/v1.
    need(len(raw)==80*frame and [x["name"] for x in arms]==list(contrast.ARMS))
    q=copy.deepcopy(arms)
    for v in q[1]["views"]:
        need(len(v["frames"])==24);v["frames"]=v["frames"][:8]
    return q,b"".join(raw[a*frame:b*frame] for a,b in ((0,24),(40,48),(64,80)))

def admit_guest(root,arm,a,build,p):
    g=load(root/"guest-safe.json");d=load(root/"boot-diagnostic-safe.json");r=load(root/"receipt.json")
    need(g["run_id"]==p["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["layer_arm"]==arm)
    need(g["layer_disabled_exact"] is (arm=="baseline") and g["layer_enabled_exact"] is (arm=="observed"))
    need(g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["raster_pulled"] is True and g["fatal_signal_count"]==g["java_fatal_count"]==g["matched_process_records"]==0)
    need(r["input_sha256"]==sha((root/"input.json").read_bytes()) and r["case_index"]==a.case_index and r["residual_light_contrast"] is True and r["status"]=="OBSERVED" and r["phase"]=="complete")
    need(r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and r["unity_version"]=="2021.3.45f2" and r["width"]==r["height"]==128)
    need([x["name"] for x in r["arms"]]==list(contrast.ARMS))
    for x in r["arms"]:
        need(x["light_intensity_schedule_exact"] is True and all(x[k] is True for k in second.ARM_FLAGS) and x["shader_supported_rows"]==x["shader_names_exact"]==x["keyword_rows_exact"]==1 and x["hierarchy_depth"]==p["depth"] and x["texture_partition"]==x["texture_shapes_exact"]==x["nonnull_exact"]==3 and x["uv_exact"]==x["exposed_slot_rows"]==9 and x["null_exact"]==6)
    return r

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,cohort_index=2,
        game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_lighting_verified=False,
        original_payload_exported=False,XAPK=False)
    try:
        h=history();need(a.case_index in CASES)
        build=second.build_gate(a.build,a.thread,a.run_id,a.apk);second.case_gate(load(a.bundle_verify),a.case_index)
        o["phase"]="paired_guest";p=load(a.baseline/"input.json")
        need(p["run_id"]==a.run_id and p["case_index"]==a.case_index and p["residual_light_contrast"] is True)
        for f in FILES:need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        r=admit_guest(a.baseline,"baseline",a,build,p);admit_guest(a.observed,"observed",a,build,p)
        for f in ("receipt.json","traced-raster.rgba"):need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        o.update(layer_off_on_frames_exact=80,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True)
        o["phase"]="raster";pixels=(a.baseline/"traced-raster.rgba").read_bytes()
        o["raster"]=contrast.measure(r["arms"],pixels)
        old_arms,old_pixels=original_aba(r["arms"],pixels,coverage.FRAME)
        need(coverage.measure(old_arms,old_pixels)==h["cases"][a.case_index]["views"])
        o["historical_aba_counters_exact"]=True
        o["phase"]="trace";need(light.archive(a.baseline/"trace.tar")=={})
        selected=light.targets(light.archive(a.observed/"trace.tar"),p["index_count"],route.layer.validate)
        o["phase"]="catalog";root=route.bundles.ROOT;packet=load(root/"input.json");built=load(root/"scene-bundle-build.json")
        need(packet["run_id"]==built["run_id"]==a.run_id and built["input_sha256"]==sha((root/"input.json").read_bytes()))
        _,tree=route.bundles.read_arm(root/"scene-bundles"/("case"+str(a.case_index))/"B"/"wm01-traced-scene",packet["cases"][a.case_index],built["arms"][3*a.case_index+1],1,{})
        shader=load(route.ir.P/"input.json");need(tree is not None and shader["run_id"]==a.run_id)
        pairs=route.catalog.catalog(tree,shader,a.decoder)
        o["route"]=light.classify(selected,pairs);need(o["route"]["status"]=="OBSERVED_EXACT_INTENSITY_MODULE_IDENTITY")
        o.update(status="OBSERVED_SECOND_COHORT_RESIDUAL_LIGHT_CONTRAST",phase="complete",actual_selected_module_identity_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_RESIDUAL_LIGHT_ACTUAL "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p)
            self.assertIn("5242880",(p/prior.TRANSPORT).read_text())
            self.assertIn('arm.name=="B"&&bg=="black"?marker:null',(p/prior.PLAYER).read_text())
    def test_original_aba_order(self):
        arms=[dict(name=n,views=[dict(view=v,frames=list(range(24 if n=="B" else 8))) for v in range(2)]) for n in contrast.ARMS]
        q,b=original_aba(arms,bytes(range(80)),1)
        self.assertEqual(b,bytes([*range(24),*range(40,48),*range(64,80)]))
        self.assertEqual([len(v["frames"]) for a in q for v in a["views"]],[8]*6)
        self.assertEqual(len(arms[1]["views"][0]["frames"]),24)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"))
    for k in ("out","guest","baseline","observed","build","thread","apk","bundle-verify","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
