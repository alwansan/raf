"""Bounded diagnosis of the previously observed case3 vertex_channels delta.

Do not relax the factorial geometry gate. Replay the proven baseline ASTC
scene import and classify exported vs serialized descriptors with an
independent Unity Mesh API observation. No vertex payload is published.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_scene_import as base
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from scripts import gt_verify_original_mesh_export as geo
need=base.need;load=base.load;sha=base.sha
ROOT=base.ROOT
FIELDS=("stream","offset","format","dimension")
FORMAT_BYTES=(4,2,1,1,2,2,1,1,2,2,4,4)
ATTRIBUTE_NAMES=("Position","Normal","Tangent","Color",*(f"TexCoord{i}" for i in range(8)),"BlendWeight","BlendIndices")

def history():
    base.history()
    a=load(Path("clients/WHITE_MESH/actual-47972848075.json"));q=a["observation"];s=a["shader_observation"]
    need(a["run_id"]==47972848075 and a["job_id"]==147162960902 and a["head_sha"]=="599c83e4ca88c50378480c9f46b18e1c478fcc75" and a["conclusion"]=="failure" and a["authored_controls"]==61)
    need(q["status"]=="INCONCLUSIVE" and q["phase"]=="scene_A" and q["case_index"]==3 and q["completed_scene_bundles"]==3 and q["editor_status"]=="OBSERVED" and q["editor_phase"]=="complete" and q["editor_scene_rows"]==[4]*7)
    need(q["last_geometry_observation"]==dict(arm="A",case_index=3,different_fields=["vertex_channels"],signed_zero_bind_pose_only_count=0))
    need(s["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" and s["decoded_pairs"]==s["source_named_graph_exact_pairs"]==524 and s["source_exact_io_pairs"]==484)
    need(q["game_runtime"] is q["production_modified"] is False)

def checked_rows(channels):
    need(isinstance(channels,(tuple,list)) and 1<=len(channels)<=32)
    rows=[]
    for c in channels:
        need(isinstance(c,(tuple,list)) and len(c)==4 and all(type(x) is int and 0<=x<=255 for x in c))
        rows.append(tuple(c))
    return rows

def active(rows):
    return {i:v for i,v in enumerate(rows) if v[3]!=0}

def classify(expected,actual,api):
    a=checked_rows(expected["vertex_channels"]);b=checked_rows(actual["vertex_channels"])
    diff,zeros=geo.compare_geometry(expected,actual)
    n=expected["vertex_count"];size=expected["vertex_buffer"][0]
    need(type(n) is int and n>0 and type(size) is int and size>0)
    am,bm=active(a),active(b)
    changes=[]
    for i in range(max(len(a),len(b))):
        x=a[i] if i<len(a) else None;y=b[i] if i<len(b) else None
        if x!=y:
            changes.append(dict(channel_index=i,attribute=ATTRIBUTE_NAMES[i] if i<len(ATTRIBUTE_NAMES) else "unknown",exported=list(x) if x is not None else None,serialized=list(y) if y is not None else None,changed_fields=[k for k,u,v in zip(FIELDS,x,y) if u!=v] if x is not None and y is not None else ["row_presence"],both_inactive=(x is None or x[3]==0) and (y is None or y[3]==0)))
    need(type(api) is dict and set(api)=={"vertex_count","stream_count","strides","channels"})
    need(type(api["vertex_count"]) is int and type(api["stream_count"]) is int and 1<=api["stream_count"]<=16 and len(api["strides"])==api["stream_count"] and all(type(x) is int and 0<x<=4096 for x in api["strides"]))
    need(type(api["channels"]) is list and 1<=len(api["channels"])<=32)
    cm={}
    for r in api["channels"]:
        need(set(r)=={"attribute","stream","offset","format","dimension"} and type(r["attribute"]) is int and 0<=r["attribute"]<32 and r["attribute"] not in cm)
        cm[r["attribute"]]=checked_rows([tuple(r[k] for k in FIELDS)])[0]
        need(cm[r["attribute"]][3]>0)
    api_matches_export=cm==am;api_matches_serialized=cm==bm
    active_exact=am==bm
    layout=False;single=api["stream_count"]==1 and all(v[0]==0 for v in am.values()) and all(v[0]==0 for v in bm.values())
    stride=api["strides"][0] if single else None
    if single and api["vertex_count"]==n and size==n*stride:
        ranges=[];layout=bool(am)
        for i,(stream,offset,fmt,dim) in am.items():
            if i>=len(ATTRIBUTE_NAMES) or fmt>=len(FORMAT_BYTES) or not 1<=dim<=4 or offset+dim*FORMAT_BYTES[fmt]>stride:
                layout=False;break
            ranges.append((offset,offset+dim*FORMAT_BYTES[fmt]))
        if layout:
            ranges.sort();layout=all(x[1]<=y[0] for x,y in zip(ranges,ranges[1:]))
    inactive_only=bool(changes) and all(r["both_inactive"] for r in changes) and diff==["vertex_channels"] and active_exact and api_matches_export and api_matches_serialized and single and layout and expected["vertex_buffer"]==actual["vertex_buffer"]
    classification="EXACT_ALL_GEOMETRY" if not diff and api_matches_export and api_matches_serialized and layout else "INACTIVE_DESCRIPTOR_ONLY" if inactive_only else "UNRESOLVED_OR_ACTIVE_CHANGE"
    return dict(classification=classification,geometry_different_fields=sorted(diff),channel_rows_exported=len(a),channel_rows_serialized=len(b),active_channels_exported=len(am),active_channels_serialized=len(bm),active_channels_exact=active_exact,editor_matches_exported_active=api_matches_export,editor_matches_serialized_active=api_matches_serialized,vertex_buffer_exact=expected["vertex_buffer"]==actual["vertex_buffer"],index_buffer_exact=expected["index_buffer"]==actual["index_buffer"],single_stream=single,single_stream_layout_verified=layout,stream_stride_bytes=stride,changed_channels=changes,signed_zero_bind_pose_only_count=zeros)

def editor_source():
    s=base.editor_source()
    def replace(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    replace("public class SceneObs {public string phase=","public class ChannelObs {public int attribute,stream,offset,format,dimension;}\n [Serializable] public class VertexApi {public int vertex_count,stream_count;public int[] strides;public ChannelObs[] channels;}\n [Serializable] public class SceneObs {public VertexApi vertex_api;public string phase=")
    replace("z.geometry_counts_exact=mesh.vertexCount==q.vertex_count","z.vertex_api=new VertexApi{vertex_count=mesh.vertexCount,stream_count=mesh.vertexBufferCount,strides=Enumerable.Range(0,mesh.vertexBufferCount).Select(x=>mesh.GetVertexBufferStride(x)).ToArray(),channels=mesh.GetVertexAttributes().Select(x=>new ChannelObs{attribute=(int)x.attribute,stream=x.stream,offset=mesh.GetVertexAttributeOffset(x.attribute),format=(int)x.format,dimension=x.dimension}).ToArray()};\n     z.geometry_counts_exact=mesh.vertexCount==q.vertex_count")
    return s

def stage(a,o):
    history();base.stage(a,o)
    a.editor.write_text(editor_source())
    o["status"]="PREPARED_VERTEX_CHANNEL_DIAGNOSTIC"

def verify(a,o):
    history()
    gate={};base.verify(a,gate)
    need(gate["status"]=="OBSERVED_SAME_EXPORT_ASTC_SCENE_IMPORT_ANDROID_BUNDLE_ABA" and gate["source_export_geometry_field_matches"]==[10,10,10,9] and gate["binary_mesh_and_chain_aba_exact"] and gate["rollback_bytes_exact"])
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json");need(r["run_id"]==p["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    o.update(phase="vertex_descriptors",prior_scene_gate_replayed=True,observations=[])
    for i,q in enumerate(p["scenes"]):
        expected=geo.export_geometry(ROOT/"payload"/q["mesh"]["path"],q["mesh"]["file_id"]);rows=[]
        for arm in r["arms"]:
            z=arm["scenes"][i];need(z["case_index"]==i and z["phase"]=="complete")
            path=ROOT/"scene-bundles"/f"case{i}"/arm["name"]/"wm01-astc-scene"
            import UnityPy
            raw=path.read_bytes();need(0<len(raw)==z["bundle_bytes"]<=256*1024**2 and sha(raw)==z["bundle_sha256"])
            objects=list(UnityPy.load(raw).objects);res=binary.Resolver(objects);ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(ff)==1)
            mesh=res.ptr(ff[0],ff[0].read_typetree()["m_Mesh"],"Mesh");actual=binary.mesh_geometry(mesh)
            obs=classify(expected,actual,z["vertex_api"]);rows.append(obs)
        need(rows[0]==rows[1]==rows[2])
        o["observations"].append(dict(case_index=i,**rows[0],exact_across_three_arms=True))
    need(len(o["observations"])==4 and o["observations"][3]["geometry_different_fields"]==["vertex_channels"])
    o.update(status="OBSERVED_VERTEX_CHANNEL_DESCRIPTOR_DIAGNOSTIC",phase="complete",actual_editor_scene_observations=12,actual_binary_scene_observations=12,case3_inactive_descriptor_only=o["observations"][3]["classification"]=="INACTIVE_DESCRIPTOR_ONLY",factorial_gate_relaxed=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        e={k:0 for k in ("vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges","compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights")}
        e.update(vertex_count=2,vertex_buffer=(24,"x"),vertex_channels=((0,0,0,3),(0,12,2,0)))
        a=dict(e,vertex_channels=((0,0,0,3),(0,0,0,0)))
        api=dict(vertex_count=2,stream_count=1,strides=[12],channels=[dict(attribute=0,stream=0,offset=0,format=0,dimension=3)])
        return e,a,api
    def test_inactive_only(self):
        e,a,api=self.fixture();z=classify(e,a,api);self.assertEqual(z["classification"],"INACTIVE_DESCRIPTOR_ONLY");self.assertEqual(z["changed_channels"][0]["changed_fields"],["offset","format"])
        self.assertEqual(classify(e,dict(a,vertex_channels=a["vertex_channels"][:1]),api)["classification"],"INACTIVE_DESCRIPTOR_ONLY")
    def test_active_or_buffer_change_rejected(self):
        e,a,api=self.fixture()
        for b in (dict(a,vertex_channels=((0,0,0,2),(0,0,0,0))),dict(a,vertex_buffer=(24,"y")),dict(a,index_buffer=1)):
            self.assertEqual(classify(e,b,api)["classification"],"UNRESOLVED_OR_ACTIVE_CHANGE")
        self.assertEqual(classify(e,a,dict(api,strides=[16]))["classification"],"UNRESOLVED_OR_ACTIVE_CHANGE")
        self.assertEqual(classify(e,a,dict(api,channels=[dict(api["channels"][0],dimension=2)]))["classification"],"UNRESOLVED_OR_ACTIVE_CHANGE")
    def test_editor_api_source(self):
        s=editor_source()
        for v in ("GetVertexAttributes()","GetVertexAttributeOffset","GetVertexBufferStride","z.vertex_api=new VertexApi","Wm01AstcSceneImport"):self.assertIn(v,s)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("join","editor","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,production_modified=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_VERTEX_CHANNEL_DIAGNOSTIC "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
