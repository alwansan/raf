"""Narrow observed Normal descriptor encoding equivalence (not a general mask).

Historical actual Android bundle and Unity Mesh API agree on dimension 4,
Float16, offset12, stream0, stride32 for case3. The authenticated YAML/raw
source preserves 0x34. Only low four bits represent component count in
AssetStudio's ChannelInfo parser; upper-bit purpose is not established.
Public corroboration: https://github.com/AssetRipper/AssetRipper/issues/1706
AssetStudio/Classes/Mesh.cs blob e11c637cff5ee67e848be2c250e2578da4ca50cc
No source asset is edited. Do not claim raw descriptor or PC raster parity.
"""
import unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_vertex_channel_diagnostic as diag
from scripts import gt_verify_original_mesh_export as geo
need=diag.need;load=diag.load
RAW=(0,12,1,0x34);SERIAL=(0,12,1,4)
CHANGE=dict(attribute="Normal",both_inactive=False,changed_fields=["dimension"],channel_index=1,exported=list(RAW),serialized=list(SERIAL))

def history():
    diag.history()
    a=load(Path("clients/WHITE_MESH/actual-47975632553.json"));q=a["observation"]
    need(a["run_id"]==47975632553 and a["job_id"]==147172188901 and a["head_sha"]=="b0cc8dbbab3adcbd28634685d8e980c15f7c1932" and a["conclusion"]=="success" and a["authored_controls"]==51)
    need(q["status"]=="OBSERVED_VERTEX_CHANNEL_DESCRIPTOR_DIAGNOSTIC" and q["actual_binary_scene_observations"]==q["actual_editor_scene_observations"]==12 and q["prior_scene_gate_replayed"] and q["case3_inactive_descriptor_only"] is q["factorial_gate_relaxed"] is False)
    rows=q["observations"];need([r["case_index"] for r in rows]==list(range(4)))
    for i,r in enumerate(rows):
        need(r["exact_across_three_arms"] and r["vertex_buffer_exact"] and r["index_buffer_exact"] and r["editor_matches_serialized_active"] and r["single_stream"] and r["active_channels_exported"]==r["active_channels_serialized"]==4 and r["channel_rows_exported"]==r["channel_rows_serialized"]==14 and r["signed_zero_bind_pose_only_count"]==0)
        if i<3:
            need(r["classification"]=="EXACT_ALL_GEOMETRY" and r["geometry_different_fields"]==r["changed_channels"]==[] and r["single_stream_layout_verified"] and r["stream_stride_bytes"]==48)
        else:
            need(r["classification"]=="UNRESOLVED_OR_ACTIVE_CHANGE" and r["geometry_different_fields"]==["vertex_channels"] and r["changed_channels"]==[CHANGE] and r["stream_stride_bytes"]==32 and r["active_channels_exact"] is r["editor_matches_exported_active"] is False)
    need(q["game_runtime"] is q["production_modified"] is False)

def observe(expected,actual,api,case):
    need(type(case) is int and case in range(4))
    a=diag.checked_rows(expected["vertex_channels"]);b=diag.checked_rows(actual["vertex_channels"])
    need(len(a)==len(b)==14 and len(diag.active(a))==len(diag.active(b))==4)
    diff,zeros=geo.compare_geometry(expected,actual);need(zeros==0)
    if case==3:
        # Never normalize arbitrary dimensions, formats, attributes, streams,
        # offsets, or other cases. Preserve the raw observed field delta.
        need(diff==["vertex_channels"] and a[1]==RAW and b[1]==SERIAL and (RAW[3]&15)==SERIAL[3] and a[:1]+a[2:]==b[:1]+b[2:])
        normalized=dict(expected,vertex_channels=tuple(a[:1]+[SERIAL]+a[2:]))
    else:
        need(not diff and a==b);normalized=expected
    need(geo.compare_geometry(normalized,actual)==([],0))
    z=diag.classify(normalized,actual,api)
    need(z["classification"]=="EXACT_ALL_GEOMETRY" and z["active_channels_exact"] and z["editor_matches_exported_active"] and z["editor_matches_serialized_active"] and z["single_stream"] and z["single_stream_layout_verified"] and z["vertex_buffer_exact"] and z["index_buffer_exact"] and z["stream_stride_bytes"]==(32 if case==3 else 48))
    return dict(case_index=case,different_fields=list(diff),critical_fields_exact=not diff,critical_layout_exact=True,raw_geometry_fields_exact=10-len(diff),normal_dimension_encoding_only=case==3,normal_dimension_raw_export=52 if case==3 else None,normal_dimension_serialized=4 if case==3 else None,active_channels_exact_after_observed_decode=True,editor_matches_serialized_layout=True,vertex_buffer_exact=True,index_buffer_exact=True,stream_stride_bytes=z["stream_stride_bytes"])

def extend_editor(s):
    def replace(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    replace("public class SceneObs {public string phase=","public class ChannelObs {public int attribute,stream,offset,format,dimension;}\n [Serializable] public class VertexApi {public int vertex_count,stream_count;public int[] strides;public ChannelObs[] channels;}\n [Serializable] public class SceneObs {public VertexApi vertex_api;public string phase=")
    replace("z.geometry_counts_exact=mesh.vertexCount==q.vertex_count","z.vertex_api=new VertexApi{vertex_count=mesh.vertexCount,stream_count=mesh.vertexBufferCount,strides=Enumerable.Range(0,mesh.vertexBufferCount).Select(x=>mesh.GetVertexBufferStride(x)).ToArray(),channels=mesh.GetVertexAttributes().Select(x=>new ChannelObs{attribute=(int)x.attribute,stream=x.stream,offset=mesh.GetVertexAttributeOffset(x.attribute),format=(int)x.format,dimension=x.dimension}).ToArray()};\n     z.geometry_counts_exact=mesh.vertexCount==q.vertex_count")
    return s

def receipt_rows(rows):
    need(type(rows) is list and len(rows)==4)
    for i,r in enumerate(rows):
        case3=i==3
        expected=dict(case_index=i,different_fields=["vertex_channels"] if case3 else [],critical_fields_exact=not case3,critical_layout_exact=True,raw_geometry_fields_exact=9 if case3 else 10,normal_dimension_encoding_only=case3,normal_dimension_raw_export=52 if case3 else None,normal_dimension_serialized=4 if case3 else None,active_channels_exact_after_observed_decode=True,editor_matches_serialized_layout=True,vertex_buffer_exact=True,index_buffer_exact=True,stream_stride_bytes=32 if case3 else 48)
        need(r==expected)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self,case):
        # Four nonoverlapping active attributes, 14 total rows; no original data.
        stride=32 if case==3 else 48
        a=[(0,0,0,3),RAW if case==3 else (0,12,0,3),(0,20 if case==3 else 24,1 if case==3 else 0,4)]+[(0,0,0,0)]*11
        a[4]=(0,28 if case==3 else 40,1 if case==3 else 0,2)
        b=list(a)
        if case==3:b[1]=SERIAL
        x={k:0 for k in ("vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges","compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights")}
        x.update(vertex_count=2,vertex_buffer=(stride*2,"v"),vertex_channels=tuple(a))
        y=dict(x,vertex_channels=tuple(b))
        api=dict(vertex_count=2,stream_count=1,strides=[stride],channels=[dict(attribute=i,**dict(zip(diag.FIELDS,v))) for i,v in enumerate(b) if v[3]])
        return x,y,api
    def test_observed_only(self):
        rows=[]
        for i in range(4):
            a,b,api=self.fixture(i);rows.append(observe(a,b,api,i))
        receipt_rows(rows);self.assertEqual(rows[3]["different_fields"],["vertex_channels"])
        self.assertFalse(rows[3]["critical_fields_exact"]);self.assertTrue(rows[3]["critical_layout_exact"])
        with self.assertRaises(ValueError):receipt_rows([dict(x,critical_fields_exact=True) for x in rows])
    def test_reject_unobserved_changes(self):
        a,b,api=self.fixture(3)
        for delta in (dict(b,vertex_buffer=(64,"bad")),dict(b,index_buffer=1),dict(b,vertex_channels=b["vertex_channels"][:1]+((0,12,1,3),)+b["vertex_channels"][2:]),dict(b,vertex_channels=b["vertex_channels"][:1]+((0,13,1,4),)+b["vertex_channels"][2:])):
            with self.assertRaises(ValueError):observe(a,delta,api,3)
        for altered in ((0,12,1,0x24),(0,12,1,0x44),(0,12,0,0x34)):
            x=dict(a,vertex_channels=a["vertex_channels"][:1]+(altered,)+a["vertex_channels"][2:])
            with self.assertRaises(ValueError):observe(x,b,api,3)
        with self.assertRaises(ValueError):observe(a,b,api,2)
        with self.assertRaises(ValueError):observe(a,b,dict(api,strides=[36]),3)
        with self.assertRaises(ValueError):observe(a,b,dict(api,channels=api["channels"][:1]+[dict(api["channels"][1],dimension=3)]+api["channels"][2:]),3)
    def test_preserve_raw_and_editor_source(self):
        s=extend_editor("public class SceneObs {public string phase=\n z.geometry_counts_exact=mesh.vertexCount==q.vertex_count")
        self.assertIn("GetVertexAttributes()",s);self.assertIn("GetVertexAttributeOffset",s);self.assertIn("GetVertexBufferStride",s)
        a,b,api=self.fixture(3);before=a["vertex_channels"];observe(a,b,api,3);self.assertEqual(a["vertex_channels"],before);self.assertEqual(a["vertex_channels"][1][3],52)
