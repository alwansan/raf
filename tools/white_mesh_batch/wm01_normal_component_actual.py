"""Compare direct sample component evidence in original-derived composed
and rebuilt Android SPIR-V for the historically observed lane0/key20.

No new runtime selection; no original PC instruction or full dataflow
equivalence claim. Source-derived composed module is not raw PC DXBC.
All descriptor coordinates, keys, hashes and shader bytes stay private.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_integrated_original_routes as ir
from tools.white_mesh_batch import wm01_scene_bundle_probe as bundle
from tools.white_mesh_batch import wm01_normal_route_resource_census as resource
from tools.white_mesh_batch import wm01_normal_component_census as component
from tools.white_mesh_batch import wm01_android_layer_canary as layer
need=component.need
P=ir.P
LANE=0;ORDINAL=20

def load(p):return json.loads(p.read_text())
def normalized(x):return json.loads(json.dumps(x,sort_keys=True))

def history():
    a=load(Path("clients/WHITE_MESH/actual-47574459937.json"));r=a["route"]
    need(a["run_id"]==47574459937 and a["conclusion"]=="success" and a["head_sha"]=="3d66eae85aad89e93dec817e7c34d2ef780714d0")
    need(r["status"]=="OBSERVED_CASE2_SELECTED_VULKAN_MODULE_PAIRS" and r["catalog_pairs"]==524 and r["distinct_module_pairs"]==436 and r["actual_selected_module_pairs_verified"] is True)
    need(len(r["markers"])==8 and all(m["lane_ordinal"]==LANE and m["key_ordinal"]==ORDINAL and m["catalog_key_candidates"]==1 for m in r["markers"]))
    b=load(Path("clients/WHITE_MESH/actual-47585307398.json"));q=b["combined"]
    need(b["run_id"]==47585307398 and b["conclusion"]=="success" and b["head_sha"]=="366f3fa6db43e4df5b1357fb2d316662d191ba4b")
    need(q["status"]=="OBSERVED_FOUR_NORMAL_CHANNEL_CONTRASTS_ACROSS_TWO_RUNS" and q["paired_frame_comparisons"]==256 and [x["channel"] for x in q["channels"]]==["A","G","R","B"])
    need([x["changed_rgb_black"] for x in q["channels"]]==[451,453,586,0] and all(x["lost"]==x["gained"]==0 for x in q["channels"]))
    return q

def projected_source(selected,flags):
    subset=[(i,k) for i,(lane,k,*_) in enumerate(selected) if lane==LANE]
    need(len(subset)==ir.cover.COUNTS[LANE])
    _,fixed,_=ir.cover.plan([k for _,k in subset],flags)
    return subset,fixed

def pick(rows,ordinal=ORDINAL):
    # Do not infer the historical variant from source order.
    need(len(rows)>ordinal and len({k for _,k in rows})==len(rows))
    return sorted(rows,key=lambda x:x[1])[ordinal]

def capture_source(parsed,selected,composed,run):
    subset,fixed=projected_source(selected,parsed["m_KeywordFlags"])
    names=parsed["m_KeywordNames"]
    i,key=pick([(i,tuple(sorted(names[j] for j in k-fixed))) for i,k in subset])
    raw=(composed/f"pair-{i:04d}"/"frag.spv").read_bytes()
    need(20<=len(raw)<=component.LIMIT);layer.validate(raw,4)
    f=P/"component-source-private.spv";need(not f.exists());f.write_bytes(raw)
    (P/"component-source-private.json").write_text(json.dumps(dict(run_id=run,lane=LANE,key=list(key),sha256=ir.sha(raw)),sort_keys=True)+"\n")

def stage(a):
    history();original=ir.recover
    def capture(parsed,table,distinct,routes,root,measurements,out):
        selected,composed=original(parsed,table,distinct,routes,root,measurements,out)
        capture_source(parsed,selected,composed,a.run_id)
        return selected,composed
    ir.recover=capture
    try:rc=ir.stage(a.manifest,a.out,a.run_id)
    finally:ir.recover=original
    if rc:return rc
    try:
        packet=load(P/"input.json");p=load(P/"component-source-private.json")
        key=sorted(tuple(sorted(x["keywords"])) for x in packet["lanes"][LANE]["variants"])[ORDINAL]
        need(p["run_id"]==packet["run_id"]==a.run_id and p["lane"]==LANE and tuple(p["key"])==key)
        need(ir.sha((P/"component-source-private.spv").read_bytes())==p["sha256"])
    except Exception:
        print("WM01_COMPONENT_SOURCE_STAGE=INCONCLUSIVE");return 2
    print("WM01_COMPONENT_SOURCE_STAGE=PASS private_source_retained=true")
    return 0

def source_coordinate(signature):
    need(resource.stage_summary(signature)["state"]=="named_pair")
    rows=[r for r in signature["descriptors"] if r["name"]==resource.TARGET and r["kind"]=="separate_images" and r["array"]==[] and r["type"]=="texture2D"]
    need(len(rows)==1)
    return (rows[0]["set"],rows[0]["binding"])

def compiled_coordinate(table):
    rows=[(0,i-0x08000000) for i,row in table.items() if row[0]==resource.TARGET]
    need(len(rows)==1 and 0<=rows[0][1]<=255)
    return rows[0]

def inspect(a):
    o=dict(status="INCONCLUSIVE",phase="history",lane_ordinal=LANE,key_ordinal=ORDINAL,game_runtime=False,
        original_pc_instruction_equivalence_verified=False,cross_run_module_bytes_exact=False,actual_new_runtime_selection_verified=False,
        original_encoding_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:
        history();o["phase"]="same_run_integrated_gate";v=load(a.integrated_verify);s=load(a.stage)
        need(s["status"]=="PREPARED_INTEGRATED_ORIGINAL_ROUTES" and s["source_owners_rehashed"] is True)
        need(v["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" and v["decoded_pairs"]==v["source_named_graph_exact_pairs"]==v["source_compatible_pairs"]==524 and v["source_exact_io_pairs"]==484)
        packet=load(P/"input.json");b=load(P/"build.json")
        need(packet["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==ir.sha((P/"input.json").read_bytes()) and b["built"] is True and b["compiler_errors"]==0)
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records,command
        raw=(P/"bundle"/"wm01-integrated-original").read_bytes();need(ir.sha(raw)==b["bundle_sha256"] and 0<len(raw)<=128*1024**2)
        env=UnityPy.load(raw);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
        tree=assets["wm01_integrated_shader"].read_typetree();z=tree["m_ParsedForm"]
        pairs=bundle.catalog(tree,packet,a.decoder)
        need(len(pairs)==524 and all(x is not None for x in pairs.values()) and len(set(pairs.values()))==436)
        key=sorted(k for lane,k in pairs if lane==LANE)[ORDINAL]
        pair=pairs[(LANE,key)];need(sum(x==pair for x in pairs.values())==1)
        o.update(catalog_pairs=524,distinct_module_pairs=436,unique_historical_key_rebuilt=True)
        x=packet["lanes"][LANE];expected={tuple(sorted(t["keywords"])):t["modules"]["4"] for t in x["variants"]}[key]
        need(x["ordinal"]==LANE and x["compiler"]=="dxc")
        o["phase"]="source_composed_module"
        p=load(P/"component-source-private.json");source_path=P/"component-source-private.spv";source=source_path.read_bytes()
        need(p["run_id"]==a.run_id and p["lane"]==LANE and tuple(p["key"])==key and ir.sha(source)==p["sha256"])
        layer.validate(source,4);need(command(["spirv-val","--target-env","vulkan1.1",str(source_path)]))
        signature=normalized(ir.adapt.signature(source_path));need(signature==expected)
        c0=source_coordinate(signature)
        source_sites=resource.static_sample_sites(source,c0)
        o["source_sample_sites"]=source_sites
        o["source_composed"]=component.direct_component_census(source,c0)
        o["phase"]="compiled_named_metadata"
        f=P/"decoded"/(pair[1]+".spv");compiled=f.read_bytes();need(ir.sha(compiled)==pair[1])
        layer.validate(compiled,4);need(command(["spirv-val","--target-env","vulkan1.1",str(f)]))
        sig=normalized(ir.adapt.signature(f));controls=v["same_run_controls"]
        need(controls["dxc_calibration"]["image_candidates"]==controls["dxc_calibration"]["sampler_candidates"]==["tag08_set0_low8"])
        cal=controls["dxc_shared"];need(cal["shared_sentinel_calibrated"] is True and cal["shared_sentinel"]==-1)
        (platform,segments),=list(decoded_platforms(tree));need(platform==18);entries=records(segments)
        tables=ir.shadow.tables_by_key(z["m_SubShaders"][x["subshader"]]["m_Passes"][x["local_pass"]],z["m_KeywordNames"],entries)
        rows=[t for k,ts in tables.items() if tuple(sorted(ir.strip.projected(x,k)))==key for t in ts]
        need(len(rows)==3)
        checks=[resource.exact_fragment_binding(t,sig,expected,cal,compiled,ir.adapt.shared.check_table) for t in rows]
        need(all(q["binding"]=="exact_named_texture2D" and q["complete"] is True and q["target_static_sites"]==1 and q["target_site_kinds"]=={"implicit_lod":1} for q in checks))
        coords={compiled_coordinate(t) for t in rows};need(len(coords)==1)
        o["compiled"]=component.direct_component_census(compiled,next(iter(coords)))
        o["metadata_rows_exact"]=3
        o["phase"]="comparison"
        need(o["source_composed"]["status"]==o["compiled"]["status"]=="OBSERVED_DIRECT_COMPONENT_ALIASES")
        a0=o["source_composed"];a1=o["compiled"]
        o.update(direct_R_times_A_in_both=a0["direct_R_times_A_observed"] and a1["direct_R_times_A_observed"],
            exact_direct_fmul_lane_count_equality=a0["direct_same_sample_fmul_lane_counts"]==a1["direct_same_sample_fmul_lane_counts"],
            status="OBSERVED_REBUILT_NORMAL_COMPONENT_CENSUS",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_REBUILT_NORMAL_COMPONENTS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_projected_key_order(self):
        self.assertEqual(pick([(4,("Z",)),(7,("A",)),(2,("B",))],1),(2,("B",)))
        with self.assertRaises(ValueError):pick([(4,("Z",)),(7,("Z",))],0)
    def test_metadata_coordinate(self):
        self.assertEqual(compiled_coordinate({0x08000005:("_BumpMap","s"),0x08000006:("other","s")}), (0,5))
        with self.assertRaises(ValueError):compiled_coordinate({0x08000005:("_BumpMap","s"),0x08000006:("_BumpMap","s")})

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","inspect"))
    for k in ("manifest","stage","integrated-verify","decoder","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a) if a.mode=="stage" else inspect(a)
if __name__=="__main__":raise SystemExit(main())
