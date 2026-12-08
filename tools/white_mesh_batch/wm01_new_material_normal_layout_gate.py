"""Separate diagnostic-only gate for the measured Normal 0x34 -> 0x04 encoding.

No generic dimension masking, raw descriptor equality, full-game admission,
or production repair. All private layout/stream hashes stay on runner/guest.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_new_material_shader_transaction as aba
from tools.white_mesh_batch import wm01_vertex_dimension_baseline as baseline
from tools.white_mesh_batch import wm01_vertex_layout_contract as layout
from tools.white_mesh_batch import wm01_vertex_layout_observation as observer
from tools.white_mesh_batch import wm01_vertex_channel_semantic_contract as historical
from scripts import gt_verify_original_mesh_export as geo

need=aba.need;load=aba.load;sha=aba.sha
STATUS="OBSERVED_WM01_NORMAL_ENCODING_DIAGNOSTIC_ABA"
FIELDS={"vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges","compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights"}

def history():
    baseline.history();historical.history()
    p=load(Path("clients/WHITE_MESH/actual-48164001186.json"));s=p["stage"];q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48164001186,147823818879,"b89dfffc841f80eb76e601e0804900c241404869","success",87))
    need(s["source_rehash_gate_passed"] and s["source_export_geometry_exact"] and not s["candidate_shader_rebuilt"])
    need(q["status"]=="OBSERVED_WM01_DIMENSION_ONLY_MATERIAL_CONTROL_UNPROVED" and q["binary_cases_complete"]==0 and q["geometry_diagnostics_complete"]==q["editor_reports_corroborating_both"]==3)
    need(q["source_rehash_gate_passed"] and q["private_payload_unchanged"] and q["original_geometry_admitted"] is False)
    need([x["case_index"] for x in q["cases"]]==[0,1,2])
    for x in q["cases"]:
        need(x["classification"]=="UPPER_NIBBLE_ONLY" and x["semantic_ordinal"]==1 and x["source_dimension_byte"]==52 and x["bundle_dimension_byte"]==4 and x["low_nibble_changes"]==0 and x["upper_nibble_changes"]==1 and x["source_upper_nibble_rows"]==1)
        need(x["raw_buffer_exact"] and x["editor_corroborates_both"] and x["editor_mesh_binding_verified"] and x["geometry_diagnostic_complete"])
    need(q["editor_control_phase"]=="asset_addresses" and q["editor_control_checks"]["material_control_slots_exact"]==9)

def editor_source(s):
    s=aba.editor_source(s)
    for a,b in (
        ('public string phase="entry";public bool scene_loaded','public Wm01VertexLayoutReadOnly.Observation vertex_layout;public string phase="entry";public bool scene_loaded'),
        ("Need(z.geometry_counts_exact);","Need(z.geometry_counts_exact);z.vertex_layout=Wm01VertexLayoutReadOnly.Read(mesh);"),
    ):
        need(s.count(a)==1);s=s.replace(a,b)
    return s

def geometry(expected,actual,raw,other,report):
    need(set(expected)==set(actual)==FIELDS)
    need(geo.compare_geometry(expected,actual)==(["vertex_channels"],0))
    a=expected["vertex_channels"];b=actual["vertex_channels"]
    q,aa,bb=baseline.dimension_pair(a,b)
    need(q["semantic_ordinal"]==1 and q["source_dimension_byte"]==52 and q["bundle_dimension_byte"]==4 and q["classification"]=="UPPER_NIBBLE_ONLY")
    # Only the historically observed Normal tuple may differ.
    need(a[1]==historical.RAW and b[1]==historical.SERIAL and aa==bb==b)
    need(sum(x[3]!=0 for x in a)==sum(x[3]!=0 for x in b)==4)
    need(sum(x[3]>>4!=0 for x in a)==1 and all(x[3]>>4==0 for x in b))
    need(type(raw) is bytes and type(other) is bytes and raw==other and geo.digest(raw)==expected["vertex_buffer"]==actual["vertex_buffer"])
    p=layout.projection(expected["vertex_count"],b,raw)
    need(type(report) is dict and report.get("acquisition")=="editor_mesh_utility")
    need(observer.compare_private_report(p,report)["reported_mesh_layout_exact"])
    return p,dict(normal_dimension_encoding_only=True,normal_semantic_ordinal=1,raw_source_dimension=52,bundle_dimension=4,raw_geometry_fields_exact=9,raw_descriptor_exact=False,vertex_buffer_exact=True,index_buffer_exact=True,editor_meshdata_exact=True,active_layout_exact=True,active_channels=4,original_geometry_admitted=False)

def private_scene(p,q,z,arm):
    # Same-run private input and exact built bundle are already checked by aba.scene.
    path=aba.ROOT/"arms"/arm["name"]/"scenes"/f'case{q["case_index"]}'/"wm01-fifth-scene"
    need(z["case_index"]==q["case_index"] and z["mesh_exact"] and z["anchors_exact"] and z["geometry_counts_exact"] and z["built"] and z["phase"]=="complete")
    objects,res=aba.baseline.open_bundle(path,z)
    ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(ff)==1)
    mf=ff[0];mesh=res.ptr(mf,mf.read_typetree()["m_Mesh"],"Mesh")
    src=aba.ROOT/"payload"/q["mesh"]["path"];fid=q["mesh"]["file_id"]
    expected=geo.export_geometry(src,fid);actual=aba.binary.mesh_geometry(mesh)
    raw,other=baseline.vertex_buffers(src,fid,mesh,expected,actual)
    return geometry(expected,actual,raw,other,z["vertex_layout"])

def scene(p,q,z,arm,packet,ref,decoder,oracle,*,progress):
    row=aba.scene(p,q,z,arm,packet,ref,decoder,oracle,progress=progress)
    # Do not modify the strict result or the original geometry comparator.
    need(row["geometry_exact"] is False)
    _,proof=private_scene(p,q,z,arm)
    progress["normal_layout_diagnostic"]=proof
    return row

def gate(q,run):
    need(q["status"]==STATUS and q["phase"]=="complete" and q["run_id"]==run)
    need(q["diagnostically_read_scene_bundles"]==9 and q["independently_verified_scene_bundles"]==q["independently_exact_aba_cases"]==0 and q["admitted_case_indices"]==[])
    need(q["complete_aba_suite_verified"] is False and q["all_material_control_bundles_invariant"] is True and q["private_payload_unchanged"] is True)
    need(q["same_run_semantic_layout_cases"]==3 and q["same_run_semantic_layout_bundles"]==9 and q["strict_original_geometry_admitted"] is False)
    for k in ("game_runtime","physical_phone","production_modified","original_payload_exported","preserved_consumer_admitted_for_repair","XAPK","actual_draw_capture_observed","actual_engine_selected_route_verified"):
        need(q[k] is False)
    need([(x["arm"],x["case_index"]) for x in q["scene_checks"]]==[(n,i) for n in aba.NAMES for i in range(3)])
    for x in q["scene_checks"]:
        need(x["complete"] is False and x["other_binary_checks_complete"] is True and x["geometry_fields_exact"]==9 and x["geometry_differing_fields"]==["vertex_channels"])
        need(x["shader_control_exact"] is True and x["texture_payload_signatures_exact"]==x["texture_payload_signatures_expected"]==3)
        need(x["local_vectors_exact"]==x["local_vectors_expected"])
        z=x["normal_layout_diagnostic"]
        need(z==dict(normal_dimension_encoding_only=True,normal_semantic_ordinal=1,raw_source_dimension=52,bundle_dimension=4,raw_geometry_fields_exact=9,raw_descriptor_exact=False,vertex_buffer_exact=True,index_buffer_exact=True,editor_meshdata_exact=True,active_layout_exact=True,active_channels=4,original_geometry_admitted=False))
    need([x["case_index"] for x in q["case_checks"]]==[0,1,2])
    need(all(x["diagnostic_arms"]==3 and x["complete_arms"]==0 and x["exact_aba"] is False and x["binary_mesh_identical_across_arms"] and x["diagnostic_shader_only_invariance"] for x in q["case_checks"]))
    need([x["arm"] for x in q["control_checks"]]==list(aba.NAMES) and all(x["complete"] and x["texture_count"]==3 for x in q["control_checks"]))

def verify(a,o):
    history();aba.verify(a,o,scene_hook=scene)
    need(o["status"]=="INCONCLUSIVE" and o["phase"]=="casewise_aba_admission")
    # Preserve strict zero-admission result, and only authorize a bounded draw
    # experiment on these nine independently observed equivalent layouts.
    o.update(status=STATUS,phase="complete",same_run_semantic_layout_cases=3,same_run_semantic_layout_bundles=9,strict_original_geometry_admitted=False)
    try:gate(o,a.run_id)
    except Exception:
        o.update(status="INCONCLUSIVE",phase="normal_layout_diagnostic_gate");raise

def guest_spec(p):
    return dict(vertex_count=p["vertex_count"],channels=[dict(zip(("semantic","stream","offset","format","dimension"),row)) for row in p["channels"]],strides=[row[1] for row in p["streams"]])

def check_guest(spec,actual):
    need(type(actual) is dict and set(actual)=={"vertex_count","channels","strides"})
    need(type(actual["vertex_count"]) is int and type(actual["strides"]) is list and all(type(x) is int for x in actual["strides"]))
    need(type(actual["channels"]) is list and all(type(row) is dict and set(row)=={"semantic","stream","offset","format","dimension"} and all(type(v) is int for v in row.values()) for row in actual["channels"]))
    need(actual==spec)

def extend_player(s):
    need(all(x not in s for x in ('class LayoutObs','class LayoutChannel','ObserveLayout(mesh)','LayoutObs ObserveLayout')))
    for a,b in (
        (' [Serializable] class Arm {',' [Serializable] class LayoutChannel {public int semantic,stream,offset,format,dimension;}\n [Serializable] class LayoutObs {public int vertex_count;public int[] strides;public LayoutChannel[] channels;}\n [Serializable] class Arm {public LayoutObs layout_before,layout_after;'),
        ('   var mesh=mf.sharedMesh;var mats=mr.sharedMaterials;','   var mesh=mf.sharedMesh;var mats=mr.sharedMaterials;arm.layout_before=ObserveLayout(mesh);'),
        ('     Need(arm.bindings_stable);','     Need(arm.bindings_stable);arm.layout_after=ObserveLayout(mesh);'),
        (' static void MatObserve(Input q,ArmInput input,Arm arm,Material[] mats){',' static LayoutObs ObserveLayout(Mesh m){Need(m!=null&&m.vertexBufferCount>0&&m.vertexBufferCount<=4);return new LayoutObs{vertex_count=m.vertexCount,strides=Enumerable.Range(0,m.vertexBufferCount).Select(i=>m.GetVertexBufferStride(i)).ToArray(),channels=m.GetVertexAttributes().OrderBy(x=>(int)x.attribute).Select(x=>new LayoutChannel{semantic=(int)x.attribute,stream=x.stream,offset=m.GetVertexAttributeOffset(x.attribute),format=(int)x.format,dimension=x.dimension}).ToArray()};}\n static void MatObserve(Input q,ArmInput input,Arm arm,Material[] mats){'),
    ):
        need(s.count(a)==1);s=s.replace(a,b)
    return s

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        a=[(0,0,0,3),historical.RAW,(0,20,1,4)]+[(0,0,0,0)]*11;a[4]=(0,28,1,2);b=list(a);b[1]=historical.SERIAL
        raw=bytes(range(64))
        e={k:0 for k in FIELDS};e.update(vertex_count=2,vertex_buffer=geo.digest(raw),vertex_channels=tuple(a),bind_pose_matrices=())
        z=dict(e,vertex_channels=tuple(b));p=layout.projection(2,tuple(b),raw)
        report=dict(schema="wm01_vertex_layout_readonly_v1",unity_version="2021.3.45f2",acquisition="editor_mesh_utility",readable=False,vertex_count=2,channels=guest_spec(p)["channels"],streams=[dict(zip(("stream","stride","length","sha256"),x)) for x in p["streams"]])
        return e,z,raw,report
    def test_narrow_normal_encoding(self):
        a,b,raw,r=self.fixture();p,q=geometry(a,b,raw,raw,r)
        self.assertFalse(q["raw_descriptor_exact"]);self.assertFalse(q["original_geometry_admitted"]);self.assertTrue(q["editor_meshdata_exact"])
        for bad in (dict(b,index_buffer=1),dict(b,vertex_channels=b["vertex_channels"][:1]+((0,12,1,3),)+b["vertex_channels"][2:]),dict(a,vertex_channels=a["vertex_channels"][:1]+((0,12,1,36),)+a["vertex_channels"][2:])):
            with self.assertRaises(ValueError):geometry(a,bad,raw,raw,r)
        with self.assertRaises(ValueError):geometry(a,b,raw,raw[:-1]+b"\0",r)
        r["streams"][0]["sha256"]="0"*64
        with self.assertRaises(ValueError):geometry(a,b,raw,raw,r)
    def test_guest_layout_exact(self):
        a,b,raw,r=self.fixture();p,_=geometry(a,b,raw,raw,r);s=guest_spec(p)
        check_guest(s,json.loads(json.dumps(s)))
        for bad in (dict(s,strides=[36]),dict(s,vertex_count=True),dict(s,channels=s["channels"][:-1])):
            with self.assertRaises(ValueError):check_guest(s,bad)
    def test_diagnostic_gate_cannot_claim_strict_admission(self):
        # Synthetic positive receipt from previously observed binary checks
        # plus a fixture proof. Never written as an actual CI receipt.
        p=load(Path("clients/WHITE_MESH/actual-48154557066.json"))["observation"]
        a,b,raw,r=self.fixture();_,proof=geometry(a,b,raw,raw,r)
        p.update(status=STATUS,phase="complete",same_run_semantic_layout_cases=3,same_run_semantic_layout_bundles=9,strict_original_geometry_admitted=False)
        for x in p["scene_checks"]:x["normal_layout_diagnostic"]=dict(proof)
        gate(p,p["run_id"])
        for bad in (dict(p,independently_exact_aba_cases=3),dict(p,complete_aba_suite_verified=True),dict(p,game_runtime=True),dict(p,same_run_semantic_layout_bundles=8),dict(p,scene_checks=p["scene_checks"][:-1])):
            with self.assertRaises(ValueError):gate(bad,p["run_id"])
        with self.assertRaises(ValueError):gate(p,"other-run")
        p["scene_checks"][0]["normal_layout_diagnostic"]["raw_descriptor_exact"]=True
        with self.assertRaises(ValueError):gate(p,p["run_id"])
    def test_generated_editor_and_player(self):
        from tools.white_mesh_batch import wm01_fifth_route_capture_contract as c
        src=editor_source(Path("tools/white_mesh_batch/Wm01FifthShaderTransaction.cs").read_text())
        self.assertIn("z.vertex_layout=Wm01VertexLayoutReadOnly.Read(mesh)",src)
        player=extend_player(c.player_source())
        self.assertIn("arm.layout_before=ObserveLayout(mesh)",player);self.assertIn("arm.layout_after=ObserveLayout(mesh)",player)
        with self.assertRaises(ValueError):extend_player(player)

def main():
    p=argparse.ArgumentParser();p.add_argument("--prepare",type=Path,required=True);p.add_argument("--decoder",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,preserved_consumer_admitted_for_repair=False)
    try:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NORMAL_ENCODING_DIAGNOSTIC_ABA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
