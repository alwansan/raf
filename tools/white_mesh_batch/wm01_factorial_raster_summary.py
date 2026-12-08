"""Cross-case factorial raster census; do not turn color difference into repair.

Re-measure the exact same private frames already admitted by per-case guest
verification. Add direct A->SN comparison (not inferred from pair sums).
Retain conservative attribution and the limitation of color contribution,
not depth/fragment coverage, original lighting, or game/phone validation.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_shader_factorial_runtime as runtime
from tools.white_mesh_batch import wm01_astc_shader_factorial_raster_contract as raster
need=runtime.need;load=runtime.load;sha=runtime.sha
PAIRS=tuple(raster.PAIRS)+(("A","SN"),)
NAMES=("A","N","S","SN")
WHITE_KEYS=("baseline_white_to_candidate_chromatic_same_pixel","baseline_white_to_candidate_black_same_pixel","baseline_white_to_candidate_unobserved","baseline_white_to_candidate_other")

def authored_history():
    a=load(Path("clients/WHITE_MESH/actual-47979339321.json"));q=a["observation"]
    need(a["run_id"]==47979339321 and a["job_id"]==147184555938 and a["head_sha"]=="e84649d8de8f0e5c23f1ff2ec5d7bb08b5b549a4" and a["conclusion"]=="success" and a["authored_controls"]==7)
    need(q["status"]=="OBSERVED_AUTHORED_SEVEN_ARM_ANDROID_VULKAN_RASTER" and q["backend"]=="Vulkan" and q["device_family"]=="lavapipe" and q["guest_api"]==30 and q["actual_scene_loads"]==7 and q["actual_exposed_slots_exact"]==63 and q["native_bound_arms"]==2 and q["private_frames"]==112)
    need(q["repeat_rollback_exact"] is q["eight_input_byte_comparisons"] is q["synthetic_interaction_verified"] is True)
    need(q["original_game_assets"] is q["original_shader_restored"] is q["game_runtime"] is q["physical_phone"] is q["XAPK"] is False)
    need([v["view"] for v in q["views"]]==[0,1])
    for row,count in zip(q["views"],(4228,2114),strict=True):
        need([v["coverage"]["baseline_union"] for v in row["comparisons"]]==[count]*4 and all(v["coverage"]["dual_background_union_mask_equal"] for v in row["comparisons"]))
        need(row["comparisons"][0]["common_covered_rgb_changed"]==0 and row["comparisons"][1]["coverage"][WHITE_KEYS[0]]==row["comparisons"][2]["coverage"][WHITE_KEYS[0]]==count and row["interaction"]["nonzero_interaction_positions"]==count)
        need(row["interaction"]["max_channel_absolute_interaction_sum"]==128*count)
    return q

def classify(comp,metrics):
    a,b=comp["first"],comp["second"];need((a,b) in PAIRS)
    z=comp["coverage"];inter=z["union_intersection"];av=z["baseline_union"];bv=z["candidate_union"]
    for v in (inter,av,bv,z["baseline_only_union"],z["candidate_only_union"],*map(z.__getitem__,WHITE_KEYS)):
        need(type(v) is int and 0<=v<=raster.SIZE*raster.SIZE)
    need(av==inter+z["baseline_only_union"] and bv==inter+z["candidate_only_union"])
    equal=z["baseline_only_union"]==z["candidate_only_union"]==0
    need(z["dual_background_union_mask_equal"] is equal)
    need(sum(z[k] for k in WHITE_KEYS)==metrics[a]["exact_white"])
    changed=comp["common_covered_rgb_changed"];severe=comp["common_covered_max_rgb_error_gt32"];err=comp["common_covered_max_rgb_error_sum"]
    need(0<=severe<=changed<=inter and changed<=err<=255*changed)
    magenta=metrics[b]["magenta_like"];need(0<=magenta<=bv)
    white=z[WHITE_KEYS[0]];dependent=z["baseline_background_dependent_union"]+z["candidate_background_dependent_union"]
    if not av or not bv:status="EMPTY_CONTRIBUTION_ARM"
    elif magenta:status="CANDIDATE_MAGENTA_LIKE_PRESENT"
    elif not equal:status="COLOR_CONTRIBUTION_MASK_CHANGED"
    elif dependent:status="BACKGROUND_DEPENDENT_COLOR_CONTRIBUTION"
    elif white:status="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"
    elif changed:status="RGB_CHANGE_WITHOUT_WHITE_TO_CHROMATIC_EVIDENCE"
    else:status="NO_OBSERVED_RGB_CHANGE"
    return dict(first=a,second=b,classification=status,baseline_union=av,candidate_union=bv,common_contribution=inter,mask_equal=equal,baseline_exact_white=metrics[a]["exact_white"],candidate_magenta_like=magenta,white_to_chromatic=white,white_to_black=z[WHITE_KEYS[1]],white_to_unobserved=z[WHITE_KEYS[2]],common_rgb_changed=changed,common_max_rgb_error_sum=err,common_max_rgb_error_gt32=severe,background_dependent_positions_sum=dependent)

def analyze(arms,raw,expected):
    rows=raster.measure(arms,raw);need(rows==expected)
    frames,_=raster.unpack(arms,raw);out=[]
    for i,row in enumerate(rows):
        f=lambda n,bg:frames[n,i,bg]
        direct=dict(first="A",second="SN",**raster.compare(f("A","black"),f("A","white"),f("SN","black"),f("SN","white")))
        comparisons=row["comparisons"]+[direct]
        need([(z["first"],z["second"]) for z in comparisons]==list(PAIRS))
        results=[classify(z,row["metrics"]) for z in comparisons]
        common=row["interaction"]["common_four_arm_contribution_positions"]
        need(0<=row["interaction"]["nonzero_interaction_positions"]<=common<=min(z["common_contribution"] for z in results))
        out.append(dict(view=i,comparisons=results,interaction=row["interaction"]))
    return out

def summary(a):
    authored_history();runtime.bundle_gate(load(a.bundle_verify))
    build=runtime.runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    cases=[]
    for i in range(4):
        q=load(a.safe/f"factorial-vulkan-{i}.json");root=a.private/f"factorial-scene-{i}"
        r=load(root/"receipt.json");p=load(root/"input.json");g=load(root/"guest-safe.json")
        need(q["status"]=="OBSERVED_SEVEN_ARM_ASTC_SHADER_ANDROID_VULKAN_RASTER" and q["phase"]=="complete" and q["case_index"]==r["case_index"]==p["case_index"]==i)
        need(g["run_id"]==r["run_id"]==p["run_id"]==a.run_id and g["apk_sha256"]==build["apk_sha256"] and r["input_sha256"]==sha((root/"input.json").read_bytes()))
        need(q["backend"]=="Vulkan" and q["device_family"]=="lavapipe" and q["guest_api"]==30 and q["private_frames"]==112 and q["actual_scene_loads"]==7 and q["actual_exposed_slots_exact"]==63 and q["native_bound_arms"]==2)
        need(q["exact_repeat_rollback"] is q["all_bindings_stable"] is q["transport_clean_exit"] is q["transport_eight_input_byte_comparisons"] is q["transport_raster_pulled"] is True)
        need(q["game_runtime"] is q["physical_phone"] is q["XAPK"] is False)
        raw=(root/"traced-raster.rgba").read_bytes()
        cases.append(dict(case_index=i,all_arms_visible_in_both_views=q["android_runtime_draw_verified"],candidate_no_magenta=q["candidate_no_magenta"],views=analyze(r["arms"],raw,q["views"])))
    views=[v for c in cases for v in c["views"]];need(len(views)==8)
    totals=[]
    for j,(first,second) in enumerate(PAIRS):
        rows=[v["comparisons"][j] for v in views]
        need(all((z["first"],z["second"])==(first,second) for z in rows))
        accepted=[z for z in rows if z["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"]
        counts={}
        for z in rows:counts[z["classification"]]=counts.get(z["classification"],0)+1
        totals.append(dict(first=first,second=second,classification_view_counts=counts,mask_equal_views=sum(z["mask_equal"] for z in rows),white_to_chromatic_positions_observed=sum(z["white_to_chromatic"] for z in rows),conservative_white_to_chromatic_positions=sum(z["white_to_chromatic"] for z in accepted),conservative_white_to_chromatic_views=len(accepted),white_to_unobserved_positions=sum(z["white_to_unobserved"] for z in rows),common_rgb_changed_positions=sum(z["common_rgb_changed"] for z in rows),candidate_magenta_like_positions=sum(z["candidate_magenta_like"] for z in rows)))
    return dict(status="OBSERVED_FOUR_CASE_FACTORIAL_COLOR_CONTRIBUTION_CENSUS",run_id=a.run_id,case_count=4,views=8,private_frames=448,actual_scene_loads=28,actual_exposed_slots_exact=252,exact_repeat_rollback=True,all_arms_visible_cases=sum(c["all_arms_visible_in_both_views"] for c in cases),candidate_no_magenta_cases=sum(c["candidate_no_magenta"] for c in cases),pairs=totals,interaction_common_positions=sum(v["interaction"]["common_four_arm_contribution_positions"] for v in views),interaction_nonzero_positions=sum(v["interaction"]["nonzero_interaction_positions"] for v in views),cases=cases,authored_guest_control_admitted=True,depth_fragment_coverage_verified=False,original_pc_pixel_parity=False,original_lighting_verified=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_actual_authored_history(self):authored_history()
    def test_direct_combination_and_conservative_status(self):
        arms,raw=raster.Controls().fixture();rows=raster.measure(arms,raw);z=analyze(arms,raw,rows)
        for v in z:
            self.assertEqual(v["comparisons"][0]["classification"],"NO_OBSERVED_RGB_CHANGE")
            self.assertEqual(v["comparisons"][4]["classification"],"WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION")
            self.assertEqual(v["comparisons"][4]["white_to_chromatic"],1)
        with self.assertRaises(ValueError):analyze(arms,raw,rows[:1])
    def test_exclude_magenta_loss_background_dependence(self):
        arms,raw=raster.Controls().fixture();v=raster.measure(arms,raw)[0];m=v["metrics"];p=v["comparisons"][1]
        mm=dict(m,S=dict(m["S"],magenta_like=1))
        self.assertEqual(classify(p,mm)["classification"],"CANDIDATE_MAGENTA_LIKE_PRESENT")
        c=dict(p["coverage"],candidate_only_union=1,candidate_union=2,dual_background_union_mask_equal=False)
        self.assertEqual(classify(dict(p,coverage=c),m)["classification"],"COLOR_CONTRIBUTION_MASK_CHANGED")
        c=dict(p["coverage"],candidate_background_dependent_union=1)
        self.assertEqual(classify(dict(p,coverage=c),m)["classification"],"BACKGROUND_DEPENDENT_COLOR_CONTRIBUTION")
        c=dict(p["coverage"],baseline_white_to_candidate_chromatic_same_pixel=2)
        with self.assertRaises(ValueError):classify(dict(p,coverage=c),m)

def main():
    p=argparse.ArgumentParser()
    for k in ("safe","private","bundle-verify","build","thread","apk","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    try:o=summary(a)
    except Exception as e:o=dict(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure",game_runtime=False,physical_phone=False,XAPK=False)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FACTORIAL_CENSUS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
