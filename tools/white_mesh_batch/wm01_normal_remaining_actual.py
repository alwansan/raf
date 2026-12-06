"""Actual remaining first-cohort native normal contrast, cases 0,1,3 only.
Keep the proven case2 player and observers unchanged on disk. Reuse exact
same-run scene gates, paired guest and bounded pre-input retry. No production
format choice, full game or original lighting assertion.
"""
import argparse,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_normal_scene_contrast as normal
from tools.white_mesh_batch import wm01_normal_selected_route as route
from tools.white_mesh_batch import wm01_normal_product_mip_census as product
need=normal.need;load=normal.load;sha=normal.sha
ROOT=normal.ROOT;runtime=normal.runtime;prior=normal.prior
CASES=(0,1,3)
SHAPES={0:(1024,1024,11,5592404),1:(256,256,9,349524),3:(512,512,10,1398100)}
COUNTS={0:(7,4),1:(9,3),3:(10,3)}
FILES=("bundle","integrated-bundle","mesh-bundle","input.json")

def history():
    normal.history();route.history();product.history()
    p=load(Path("clients/WHITE_MESH/actual-47592442469.json"));q=p["observation"]
    need(p["conclusion"]=="success" and p["head_sha"]=="8a7863333a6ea5b1d47fe79699b41b18d09fd0a9" and q["status"]=="OBSERVED_FIRST_COHORT_NORMAL_PRODUCT_MIP_CENSUS")
    need(q["source_normal_mips"]==41 and q["source_packed_vs_unpacked_total"]["product_green_exact"]==3233108 and q["source_packed_vs_android_etc_total"]["product_green_max_gt_32_over_255"]==41976)
    h=load(Path("clients/WHITE_MESH/actual-47553958146.json"))
    need(h["run_id"]==47553958146 and h["conclusion"]=="failure")
    old={x["case_index"]:x for x in h["cases"] if x["case_index"] in CASES}
    need(set(old)==set(CASES))
    for i,x in old.items():
        need(x["status"]=="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA" and x["phase"]=="complete" and x["clean_exit"] is x["black_background_historical_counters_exact"] is x["repeat_rollback_exact"] is True)
        need(x["private_raster_frames_exact"]==48 and x["dual_background_union_equal_views"]==2)
        arm=x["arms"][1];d,n=COUNTS[i]
        need(arm["hierarchy_depth"]==d and arm["nonnull_exact"]==arm["texture_partition"]==arm["texture_shapes_exact"]==n and arm["null_exact"]==9-n and arm["uv_exact"]==arm["exposed_slot_rows"]==9)
    return old

def stage(out):
    history();route.stage(out)
    p=out/prior.PLAYER;s=p.read_text()
    s=prior.replace(s,"q.normal_contrast&&q.arms.Length==1&&q.case_index==2&&q.normal_slot","q.normal_contrast&&q.arms.Length==1&&(q.case_index==0||q.case_index==1||q.case_index==3)&&q.normal_slot")
    s=prior.replace(s,"originalFormat==34&&spec.width==1024&&spec.height==1024&&spec.mips==11&&q.normal_bytes==5592404&&tex.width",
        "originalFormat==34&&((q.case_index==0&&spec.width==1024&&spec.height==1024&&spec.mips==11&&q.normal_bytes==5592404)||(q.case_index==1&&spec.width==256&&spec.height==256&&spec.mips==9&&q.normal_bytes==349524)||(q.case_index==3&&spec.width==512&&spec.height==512&&spec.mips==10&&q.normal_bytes==1398100))&&tex.width")
    p.write_text(s)
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'r["normal_contrast"] is True and r["case_index"]==2 and len(r["arms"])==1','r["normal_contrast"] is True and r["case_index"] in (0,1,3) and len(r["arms"])==1')
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_NORMAL_REMAINING_STAGE=PASS source_free=true")

def target(packet,source,i):
    need(i in CASES);q=packet["cases"][i];need(q["case_index"]==i and len(q["textures"])==COUNTS[i][1])
    keys=[(x["guid"],x["file_id"]) for x in q["textures"]]
    lookup={(x["guid"],x["file_id"]):x["source"] for x in source["targets"]}
    need(len(lookup)==len(source["targets"])==13 and len(set(keys))==len(keys))
    hits=[(j,k,lookup[k]) for j,k in enumerate(keys) if (lookup[k]["format"],lookup[k]["color_space"],lookup[k]["usage"])==(12,0,3)]
    need(len(hits)==1);j,k,x=hits[0]
    rows=[r for r in q["materials"][0]["slots"] if (r["guid"],r["file_id"])==k]
    need(len(rows)==1 and rows[0]["name"]=="_BumpMap")
    need((x["width"],x["height"],x["mips"])==SHAPES[i][:3] and x["sampler"] is not None and x["chain_status"]=="OBSERVED_BC_CHAIN")
    return j,k,x

def prepare(a):
    history();i=a.case_index;need(i in CASES);runtime.prepare(a)
    q=load(a.guest/"input.json");p=load(ROOT/"input.json");s=load(ROOT/"source-mip-private.json");b=load(ROOT/"scene-bundle-build.json")
    need(p["run_id"]==s["run_id"]==b["run_id"]==a.run_id and s["input_sha256"]==b["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    j,k,x=target(p,s,i);w,h,m,n=SHAPES[i]
    raw,decoded=product.decoded(x);variants,shape=normal.native.payloads(raw,w,h,m)
    need(variants["packed"]==decoded and sum(shape)==len(decoded)==n)
    need(q["textures"][j]==dict(width=w,height=h,mips=m,format=34))
    compiled,_=runtime.bundles.read_arm(ROOT/"scene-bundles"/f"case{i}"/"B"/"wm01-traced-scene",p["cases"][i],b["arms"][3*i+1],1,{})
    need(compiled["textures"][k][:4]==(w,h,m,34))
    arm=q["arms"][1];need(sha((a.guest/"integrated-bundle").read_bytes())==arm["sha256"] and arm["shaders"]==["Hidden/WM01/IntegratedOriginalRoutes"])
    shutil.copyfile(a.guest/"integrated-bundle",a.guest/"bundle");arm["file"]="bundle";q["arms"]=[arm]
    for mode,file in (("packed","integrated-bundle"),("unpacked","mesh-bundle")):
        (a.guest/file).write_bytes(variants[mode])
    q.update(normal_contrast=True,normal_slot="_BumpMap",normal_texture_index=j,normal_sampler=x["sampler"],normal_packed_sha=sha(variants["packed"]),normal_unpacked_sha=sha(variants["unpacked"]),normal_bytes=n)
    need(q["normal_packed_sha"]!=q["normal_unpacked_sha"])
    (a.guest/"input.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    need(set(x.name for x in a.guest.iterdir())==set(FILES))

def admit(root,arm,a,build,p):
    g=load(root/"guest-safe.json");d=load(root/"boot-diagnostic-safe.json");r=load(root/"receipt.json")
    need(g["run_id"]==p["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["layer_arm"]==arm)
    need(g["layer_disabled_exact"] is (arm=="baseline") and g["layer_enabled_exact"] is (arm=="observed"))
    need(g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["raster_pulled"] is True and g["fatal_signal_count"]==g["java_fatal_count"]==g["matched_process_records"]==0)
    need(r["input_sha256"]==sha((root/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and r["unity_version"]=="2021.3.45f2")
    need(r["case_index"]==p["case_index"]==a.case_index and r["frames_written"]==64)
    for k in ("normal_packed_exact","normal_unpacked_exact","normal_rollback_exact","only_normal_binding_changed","normal_dimensions_exact","normal_unique_slot_exact","normal_source_sampler_exact","sampler_filter_exact","sampler_aniso_exact","sampler_bias_exact","sampler_wrap_u_exact","sampler_wrap_v_exact","sampler_wrap_w_exact"):
        need(r[k] is True)
    depth,n=COUNTS[a.case_index];need(p["depth"]==depth)
    need([x["name"] for x in r["arms"]]==list(normal.NAMES))
    for x in r["arms"]:
        need(normal.admit_scene_state(x) and all(x[k] is True for k in runtime.ARM_FLAGS))
        need(x["shader_supported_rows"]==x["shader_names_exact"]==x["keyword_rows_exact"]==1 and x["hierarchy_depth"]==depth and x["texture_partition"]==x["texture_shapes_exact"]==x["nonnull_exact"]==n and x["uv_exact"]==x["exposed_slot_rows"]==9 and x["null_exact"]==9-n)
    return r

def checkpoint(root):
    try:return normal.safe_progress(load(root/"receipt.json"))
    except Exception:return dict(receipt_present=False)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,game_runtime=False,physical_phone=False,
        original_lighting_verified=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        old=history()[a.case_index];i=a.case_index
        build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk);runtime.case_gate(load(a.bundle_verify),i)
        o["phase"]="paired_guest";o["guest_checkpoints"]={k:checkpoint(r) for k,r in (("baseline",a.guest),("observed",a.observed))}
        p=load(a.guest/"input.json");need(p["case_index"]==i and p["normal_bytes"]==SHAPES[i][3] and p["normal_contrast"] is True)
        for f in FILES:need((a.guest/f).read_bytes()==(a.observed/f).read_bytes())
        need(sha((a.guest/"integrated-bundle").read_bytes())==p["normal_packed_sha"] and sha((a.guest/"mesh-bundle").read_bytes())==p["normal_unpacked_sha"])
        r=admit(a.guest,"baseline",a,build,p);admit(a.observed,"observed",a,build,p)
        for f in ("receipt.json","traced-raster.rgba"):need((a.guest/f).read_bytes()==(a.observed/f).read_bytes())
        o.update(layer_off_on_frames_exact=64,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True)
        o["phase"]="raster";frames=(a.guest/"traced-raster.rgba").read_bytes();rows=normal.measure(r["arms"],frames)
        for v,z in enumerate(rows):
            need(z["baseline"]==old["views"][v]["candidate"])
            need(z["comparisons"][0]["coverage"]["baseline_union"]==old["views"][v]["coverage"]["candidate_union"])
        o.update(views=rows,historical_baselines_exact=True,repeat_rollback_exact=True,only_normal_binding_changed=True,
            native_bytes_per_texture=p["normal_bytes"],etc1_bytes_per_texture=sum(x[3] for x in normal.cross.layout(*SHAPES[i][:3],34)))
        o["phase"]="trace";need(route.archive(a.guest/"trace.tar")=={})
        captures,total=route.collect(route.archive(a.observed/"trace.tar"),p["index_count"],route.layer.validate)
        o["phase"]="catalog";packet=load(ROOT/"input.json");b=load(ROOT/"scene-bundle-build.json")
        need(packet["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
        _,tree=route.bundles.read_arm(ROOT/"scene-bundles"/f"case{i}"/"B"/"wm01-traced-scene",packet["cases"][i],b["arms"][3*i+1],1,{})
        need(tree is not None);sp=load(route.ir.P/"input.json");need(sp["run_id"]==a.run_id)
        pairs=route.catalog.catalog(tree,sp,a.decoder);need(len(pairs)==524 and all(x is not None for x in pairs.values()))
        q=route.classify(captures,pairs);o["route"]=dict(q,catalog_pairs=524,distinct_module_pairs=len(set(pairs.values())),all_observed_draws=total)
        need(q["unique_target_markers"]==q["catalog_exact_markers"]==8 and all(v["all_four_pair_exact"] for v in q["views"]))
        o.update(status="OBSERVED_REMAINING_CASE_NATIVE_NORMAL_CONTRAST",phase="complete",same_selected_module_pairs=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NORMAL_REMAINING_CASE "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);s=(p/prior.PLAYER).read_text();self.assertIn("q.case_index==3&&spec.width==512",s);self.assertIn("q.case_index==1&&spec.width==256",s)
    def test_sizes(self):
        for w,h,m,n in SHAPES.values():self.assertEqual(sum(max(1,w>>i)*max(1,h>>i)*4 for i in range(m)),n)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"))
    for k in ("out","bundle-verify","build","thread","apk","guest","observed","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int,choices=CASES);a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
