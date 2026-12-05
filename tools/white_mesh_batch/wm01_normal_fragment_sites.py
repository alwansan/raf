"""Extend the admitted normal-route experiment with static fragment sample sites.
Private trace, packet, actual binary and original signatures remain local.
"""
import argparse,json,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_normal_selected_route as route
from tools.white_mesh_batch import wm01_normal_route_resource_census as census
need=route.need;load=route.load;sha=route.sha

def history():
    a=load(Path("clients/WHITE_MESH/actual-47574459937.json"));q=a["route"]
    need(a["run_id"]==47574459937 and a["job_id"]==145844487119 and a["head_sha"]=="3d66eae85aad89e93dec817e7c34d2ef780714d0" and a["conclusion"]=="success" and a["authored_controls"]==57)
    need(q["status"]=="OBSERVED_CASE2_SELECTED_VULKAN_MODULE_PAIRS" and q["actual_selected_module_pairs_verified"] is True)
    need(q["layer_off_on_frames_exact"]==64 and q["receipt_pair_exact"] is q["both_clean_exit"] is q["four_inputs_exact"] is True)
    need(q["all_observed_draws"]==q["catalog_exact_markers"]==q["unique_catalog_key_markers"]==q["unique_target_markers"]==8)
    need(q["catalog_pairs"]==524 and q["distinct_module_pairs"]==436)
    need({m["marker"] for m in q["markers"]}==set(route.MARKERS) and all(m["lane_ordinal"]==0 and m["key_ordinal"]==20 and m["catalog_key_candidates"]==m["target_draw_count"]==1 for m in q["markers"]))
    need(all(v["all_four_pair_exact"] is v["etc_rollback_pair_exact"] is v["packed_unpacked_pair_exact"] is True for v in q["views"]))
    need(a["bundle_observation"]["total_exact_candidate_pairs_across_cases"]==2096)
    return q

def private_targets(files,rows):
    need(set(rows)==set(route.MARKERS) and all(len(x)==1 for x in rows.values()))
    selected={m:xs[0] for m,xs in rows.items()}
    fragments={}
    for n,raw in files.items():
        if not n.endswith(".frag.spv"):continue
        m=n[:-9].rsplit("-",1)[0]
        need(m in selected)
        if sha(raw)!=selected[m][1]:continue
        need(m not in fragments);fragments[m]=raw
    need(set(fragments)==set(selected))
    return selected,fragments

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=2,game_runtime=False,physical_phone=False,
        white_mesh_repair_verified=False,original_shader_sampling_semantics_verified=False,
        actual_sample_execution_verified=False,channel_consumption_verified=False,
        original_payload_exported=False,XAPK=False)
    try:
        h=history()
        # route.verify has its own safe output and strict all-pairs gate.
        # Preserve its result independently even if this new discriminator fails.
        r=argparse.Namespace(**vars(a));r.out=a.route_out
        o["phase"]="route";need(route.verify(r)==0)
        q=load(r.out)
        need(q["status"]==h["status"] and q["markers"]==h["markers"] and q["views"]==h["views"])
        need(q["catalog_pairs"]==h["catalog_pairs"] and q["distinct_module_pairs"]==h["distinct_module_pairs"] and q["all_observed_draws"]==h["all_observed_draws"])
        o.update(prior_selected_route_reproduced=True,layer_off_on_frames_exact=q["layer_off_on_frames_exact"],exact_route_markers=q["catalog_exact_markers"])
        o["phase"]="private_selected_fragments"
        inp=load(a.observed/"input.json");need(inp["run_id"]==a.run_id and inp["case_index"]==2)
        files=route.archive(a.observed/"trace.tar")
        rows,total=route.collect(files,inp["index_count"],route.layer.validate);need(total==8)
        selected,fragments=private_targets(files,rows)
        o["phase"]="same_run_scene_catalog"
        root=route.normal.ROOT;packet=load(root/"input.json");built=load(root/"scene-bundle-build.json")
        need(packet["run_id"]==built["run_id"]==a.run_id and built["input_sha256"]==sha((root/"input.json").read_bytes()))
        _,tree=route.bundles.read_arm(root/"scene-bundles/case2/B/wm01-traced-scene",packet["cases"][2],built["arms"][7],1,{})
        need(tree is not None)
        shader=load(route.ir.P/"input.json");need(shader["run_id"]==a.run_id)
        pairs=route.catalog.catalog(tree,shader,a.decoder)
        need(len(pairs)==524 and len(set(pairs.values()))==436 and all(x is not None for x in pairs.values()))
        need(route.classify(rows,pairs)["markers"]==h["markers"])
        o["phase"]="exact_fragment_metadata_and_sites"
        q=census.selected_fragment_census(tree,shader,pairs,selected,fragments,load(a.integrated_verify))
        o["observation"]=q
        need(q["exact_markers"]==8 and all(m["candidate_keys"]==1 for m in q["markers"]))
        # A complete absent or zero-site result is useful; unknown is not a PASS.
        need(all(m["complete"] is True and m["all_named_graphs_exact"] is True for m in q["markers"]))
        need(all({k:v for k,v in m.items() if k!="marker"}=={k:v for k,v in q["markers"][0].items() if k!="marker"} for m in q["markers"]))
        o.update(status="OBSERVED_CASE2_STATIC_SELECTED_FRAGMENT_SITES",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_NORMAL_FRAGMENT_SITES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_CASE2_STATIC_SELECTED_FRAGMENT_SITES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_private_target_join(self):
        raw=b"authored";p=("v",sha(raw));rows={m:[p] for m in route.MARKERS}
        files={m+"-0.frag.spv":raw for m in route.MARKERS}
        s,f=private_targets(files,rows);self.assertEqual(len(s),8);self.assertEqual(len(f),8)
        del files[route.MARKERS[0]+"-0.frag.spv"]
        with self.assertRaises(ValueError):private_targets(files,rows)
        files[route.MARKERS[0]+"-0.frag.spv"]=raw
        files[route.MARKERS[0]+"-1.frag.spv"]=raw
        with self.assertRaises(ValueError):private_targets(files,rows)

def main():
    p=argparse.ArgumentParser()
    for k in ("out","route-out","baseline","observed","baseline-verify","build","thread","apk","bundle-verify","decoder","integrated-verify"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True)
    return verify(p.parse_args())

if __name__=="__main__":raise SystemExit(main())
