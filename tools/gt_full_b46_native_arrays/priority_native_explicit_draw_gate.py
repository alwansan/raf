"""Private explicit original paired Pass0 draw on three authenticated native mesh/material witnesses."""
import argparse,contextlib,json,re,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.gt_full_b46_native_arrays import priority_native_draw_geometry_join as geometry
from tools.gt_full_b46_native_arrays import joint_priority_shader_native_material_gate as joint
from tools.gt_full_b46_native_arrays import flagged_expanded_material_pointer_repair as repair
from tools.gt_full_b46_native_arrays.flagged_export_genuine_mesh_material_admission import read_mesh_geometry
from tools.gt_full_b46_native_arrays.flagged_export_mesh_closure import compare_record
from scripts import gt_verify_original_mesh_export as mesh
from scripts import gt_zip2_payloads as zip2

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=geometry.need
def digest(path):return zip2.fingerprint(path)[1]
def read(name):return json.loads((BASE/name).read_text())

def admitted_masks(q):
    need(q["all_engine_routes_compiler_and_interface_verified"] is True and q["whole_combined_container_byte_equal"]==16 and q["common_exact_paired_routes"]==8 and q["common_exact_projected_candidates"]==8,"draw_prior_compiler")
    arms=q["arms"];need(len(arms)==2 and [a["arm"] for a in arms]==["explicit_selector","engine_pragma"],"draw_prior_compiler")
    rows=[]
    for a in arms:
        need(a["shader_imported"] and not a["import_has_error"] and a["states"]=={"unity_pair_exact_source_interface":16},"draw_prior_compiler")
        rr=a["route_observations"]
        need(len(rr)==16 and all(r["combined_marker_exact"] and r["combined_compile"] and r["combined_module_state"]=="unity_pair_exact_source_interface" for r in rr),"draw_prior_compiler")
        rows.append([r["mask"] for r in rr if r["partition"]=="paired"])
    need(rows[0]==rows[1] and len(rows[0])==8 and set(rows[0])=={1,3,5,7,17,19,21,23},"draw_prior_mask_scope")
    return rows[0]

def stage(a,out):
    prior=read("priority-public-engine-route-probe-actual-47516486589.json")
    g=read("priority-native-draw-geometry-join-actual-47515758984.json")
    j=read("joint-priority-shader-native-material-actual-47506514615.json")
    need(prior["actual_run"]==47516486589 and prior["full_gate_pass"] is True and g["actual_run"]==47515758984 and g["full_gate_pass"] is True and g["observed"]["exact_geometry_material_witnesses"]==3 and j["actual_run"]==47506514615 and j["observed"]["joint_import_and_compiler_verified"] is True,"draw_prior_evidence")
    masks=admitted_masks(prior["observed"])
    out["phase"]="geometry_packet";gs={}
    geometry.run(SimpleNamespace(zip2=a.zip2,private=a.private,receipt=a.receipt,prepare_draw_packet=True),gs)
    need(gs["source_native_graphs_exact"]==5883 and gs["exact_geometry_material_witnesses"]==gs["private_draw_packet_staged_count"]==3 and gs["fresh_selected_geometry_counts"]["source_vertex_bytes"]==37064 and gs["fresh_selected_geometry_counts"]["source_index_bytes"]==4440 and gs["source_unchanged"] is True,"draw_geometry_replay")
    dp=a.private/"priority-native-draw-private";gp=dp/"draw-geometry-plan.json"
    packet=json.loads(gp.read_text());need(packet["schema"]==1 and packet["pairedMasks"]==masks,"draw_fresh_mask_order")
    need(len(packet["meshes"])==3 and len({(x["materialGuid"],x["materialFileId"]) for x in packet["meshes"]})==3,"draw_geometry_material_population")
    out["phase"]="native_joint_packet";js={};joint.stage(a,js)
    need(js["status"]=="STAGED_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS" and js["joint_source_pair_routes"]==33 and js["joint_material_count"]==3 and js["joint_slot_count"]==15 and js["joint_nonnull_count"]==8 and js["source_unchanged"] is True,"draw_joint_stage")
    folder=a.private/"expanded-native-join";plan=json.loads((folder/"texture-join-plan.json").read_text())
    idx=plan["jointShaderIndex"];sh=plan["shaders"][idx];bound={(m["guid"],m["fileId"]):m for m in plan["materials"] if (m["shaderGuid"],m["shaderFileId"])==(sh["guid"],sh["fileId"])}
    need(len(bound)==3 and set(bound)=={(x["materialGuid"],x["materialFileId"]) for x in packet["meshes"]},"draw_material_join")
    used={x["guid"] for k in ("textures","materials","shaders") for x in plan[k]}
    need(not used&{m["meshGuid"] for m in packet["meshes"]},"draw_mesh_guid_collision")
    for m in packet["meshes"]:
        m["materialIndex"]=bound[(m["materialGuid"],m["materialFileId"])]["index"]
        name="mesh-%02d.asset"%m["index"]
        need(digest(dp/name)==m["assetSha"] and digest(dp/(name+".meta"))==m["metaSha"],"draw_mesh_packet")
    packet.update(mask=3,routeOrdinal=masks.index(3),shaderGuid=sh["guid"],shaderFileId=sh["fileId"],shaderIndex=idx)
    gp.write_text(json.dumps(packet,allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(js);out.update(status="STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW",phase="complete",draw_geometry_exact=3,draw_material_join_exact=3,draw_pass=0,draw_mask=3,draw_route_ordinal=masks.index(3),source_renderer_slots=5883,geometry_packet_staged=True,actual_draw_verified=False)

def row_counts(row):
    need(type(row["view"]) is int and 0<=row["view"]<6 and type(row["frames"]) is int and 0<=row["frames"]<=4,"draw_view_scope")
    fields=("geometryPixels","sourcePixels","sourceCoveredPixels","rgbChangedPixels","chromaticPixels","repeatDifferences","magentaPixels")
    need(all(type(row[k]) is int and 0<=row[k]<=4096 for k in fields) and type(row["nonfiniteChannels"]) is int and 0<=row["nonfiniteChannels"]<=4096*16,"draw_view_counts")
    need(row["sourceCoveredPixels"]<=min(row["geometryPixels"],row["sourcePixels"]) and row["chromaticPixels"]<=row["rgbChangedPixels"]<=row["sourcePixels"] and row["magentaPixels"]<=row["sourcePixels"],"draw_view_counts")
    return row["frames"]==4 and row["geometryPixels"]>0 and row["sourceCoveredPixels"]>0 and row["rgbChangedPixels"]>0 and row["repeatDifferences"]==row["magentaPixels"]==row["nonfiniteChannels"]==0

def audit(a,out):
    s=json.loads(a.receipt.read_text());need(s["status"]=="STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW" and s["geometry_packet_staged"] is True,"draw_stage_receipt")
    repair.audit(a,out)
    native_ok=all(out.get(k) is True for k in ("actual_material_texture_links_verified","all_507_source_usage_metadata_exact","actual_all_material_shader_identities_exact","post_text_saved_numeric_and_keyword_values_exact"))
    out["phase"]="draw_audit"
    dp=a.private/"priority-native-draw-private"
    plan=json.loads((dp/"draw-geometry-plan.json").read_text());raw=json.loads((a.private/"priority-native-draw-result.json").read_text())
    need(raw["runId"]==a.run_id and raw["planSha"]==digest(dp/"draw-geometry-plan.json") and raw["guardVerified"] is True and raw["vulkan"] is True and raw["mask"]==plan["mask"]==3 and raw["routeOrdinal"]==plan["routeOrdinal"]==s["draw_route_ordinal"],"draw_editor_guard")
    need(len(raw["rows"])<=3 and len(plan["meshes"])==3,"draw_mesh_scope")
    counts=Counter();rows=[]
    flags=("meshIdentity","meshMeta","liveLayout","liveVertexBytes","liveIndexBytes","materialIdentity","materialPropertiesExact","selectorExact","shaderSupported","shaderNoErrors","assetUnchanged")
    for i,(q,m) in enumerate(zip(raw["rows"],plan["meshes"])):
        need(q["index"]==i==m["index"] and all(type(q[k]) is bool for k in flags+("meshText","exception")),"draw_mesh_identity")
        name="mesh-%02d.asset"%i;src=dp/name;meta=dp/(name+".meta");post=dp/"post-text"/name
        need(digest(src)==m["assetSha"] and digest(meta)==m["metaSha"],"draw_mesh_packet")
        post_exact=False
        if q["meshText"]:
            before,vb,ib=read_mesh_geometry(src.read_bytes(),m["meshFileId"])
            after,vba,iba=read_mesh_geometry(post.read_bytes(),m["meshFileId"])
            diff,z=compare_record(before,after,mesh.compare_geometry)
            post_exact=not diff and vb==vba==m["vertexBytes"] and ib==iba==m["indexBytes"] and digest(dp/"post-text"/(name+".meta"))==m["metaSha"]
        counts["post_text_geometry_exact"]+=int(post_exact)
        for k in flags:counts[k]+=int(q[k])
        views=q["views"];need(len(views)<=6 and [v["view"] for v in views]==list(range(len(views))),"draw_view_scope")
        good=[v["view"] for v in views if row_counts(v)]
        admitted=post_exact and all(q[k] for k in flags) and not q["exception"] and len(views)==6 and bool(good)
        counts["math_draw_witnesses"]+=int(admitted)
        rows.append(dict(witness=i,post_text_geometry_exact=post_exact,flags={k:q[k] for k in flags},exception=q["exception"],passing_views=good,views=views,admitted=admitted))
    complete=native_ok and raw["phase"]=="complete" and raw["settingsRestored"] is True and raw["publicKeywordsUnchanged"] is True and counts["math_draw_witnesses"]==3
    out.update(status="OBSERVED_PRIORITY_NATIVE_EXPLICIT_DRAW",phase="complete",native_material_gate_exact=native_ok,draw_mask=3,draw_pass=0,draw_route_ordinal=plan["routeOrdinal"],draw_counts=dict(counts),draw_rows=rows,settings_restored=raw["settingsRestored"],public_keywords_unchanged=raw["publicKeywordsUnchanged"],all_three_isolated_explicit_math_draw_witnesses_exact=complete,original_runtime_keyword_route_verified=False,original_scene_transform_verified=False,original_fragment_identity_proven=False,actual_android_rendering_verified=False)

class Controls(unittest.TestCase):
    def test_view(self):
        v=dict(view=0,frames=4,geometryPixels=10,sourcePixels=5,sourceCoveredPixels=5,rgbChangedPixels=5,chromaticPixels=1,repeatDifferences=0,magentaPixels=0,nonfiniteChannels=0)
        self.assertTrue(row_counts(v))
        v["repeatDifferences"]=1;self.assertFalse(row_counts(v))
    def test_no_draw(self):
        v=dict(view=0,frames=4,geometryPixels=10,sourcePixels=0,sourceCoveredPixels=0,rgbChangedPixels=0,chromaticPixels=0,repeatDifferences=0,magentaPixels=0,nonfiniteChannels=0)
        self.assertFalse(row_counts(v));v["sourceCoveredPixels"]=1
        with self.assertRaises(ValueError):row_counts(v)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    for k in ("zip2","project","decoder"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run-id");a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_EXPLICIT_DRAW",phase="start",original_payload_exported=False,original_identifiers_exported=False,production=False,device=False,XAPK=False,original_runtime_keyword_route_verified=False)
    try:
        with (a.private/("priority-native-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["status"]="INCONCLUSIVE_PRIORITY_NATIVE_EXPLICIT_DRAW";out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"draw_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_PRIORITY_NATIVE_EXPLICIT_DRAW "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
