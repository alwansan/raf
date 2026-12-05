"""Private original three-slot mesh diagnostic; no material/shader substitution.
Preserve ordered submesh ranges and raw geometry; measure normalized layout
separately from exact source serialization and readiness for original draw.
"""
import argparse,contextlib,json,re,tempfile,unittest,hashlib
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_mesh_bundle as meshes
P=Path("wm01-multi-layout-private")
PROJECT=Path("wm01-multi-layout-project")
def need(ok):direct.need(ok,"multi_geometry_contract")
def history():
    from tools.white_mesh_batch.wm01_direct_multi_vertex_contract import history as vertex_history
    vertex_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47458354612.json").read_text());o=a["observation"];t=o["multi_vertex_contract"]["totals"]
    need(a["run"]==47458354612 and a["head"]=="144aded8f5bcc23f07808090cb32e466060dff7b" and a["conclusion"]=="success" and o["source_owners_rehashed"] is True and t["pairs"]==215 and t["distinct_pair_input_profiles"]==1 and t["missing_channel_records"]==t["component_fill_required_records"]==215 and t["unmapped_records"]==0)
    b=json.loads(Path("clients/WHITE_MESH/actual-47460588967.json").read_text());q=b["observation"]
    need(b["run"]==47460588967 and b["head"]=="e768a0685f1536b853c8c68681951e87fe8f4716" and b["conclusion"]=="success" and b["authored_controls"]==12 and q["authored_default_admitted"] is True and q["a"]["observed"]==q["a2"]["observed"]==[1.,.25,.75] and q["b"]["observed"]==[1.,.375,-.625] and q["backend"]=="Vulkan" and q["device_family"]=="lavapipe" and q["original_vertex_fetch_verified"] is False)
def packet_gate(packet,run):
    need(packet["run_id"]==run and len(packet["meshes"])==1 and re.fullmatch(r"[0-9a-f]{64}",packet["candidate_sha256"]) is not None)
    x=packet["meshes"][0]
    need((x["vertex_count"],x["vertex_stride"],x["vertex_bytes"],x["index_bytes"])==(26310,32,841920,213492) and x["vertex_file"]=="mesh0.vertex" and x["index_file"]=="mesh0.index" and x["index_format"]==0)
    need(len(x["source_ranges"])==len(x["submeshes"])==3 and [s[1] for s in x["source_ranges"]]==[6234,96480,4032] and [s["index_count"] for s in x["submeshes"]]==[6234,96480,4032])
    a,stride=meshes.layout(x["source_channels"],x["vertex_count"],x["vertex_bytes"])
    need(a==x["attributes"] and stride==32 and [(r["attribute"],r["offset"],r["format"],r["dimension"]) for r in a]==[(0,0,0,3),(1,12,1,4),(2,20,1,4),(4,28,1,2)] and sum(c[3]>=16 for c in x["source_channels"])==1)
    for r,s in zip(x["source_ranges"],x["submeshes"],strict=True):
        need(r==[2*s["index_start"],s["index_count"],s["topology"],s["base_vertex"],s["first_vertex"],s["vertex_count"]])
    return x
def packet_bytes(packet,run,root):
    x=packet_gate(packet,run)
    raw=(root/x["vertex_file"]).read_bytes();ix=(root/x["index_file"]).read_bytes()
    need(len(raw)==x["vertex_bytes"] and len(ix)==x["index_bytes"] and meshes.digest(raw)==x["vertex_sha256"] and meshes.digest(ix)==x["index_sha256"] and meshes.digest(raw+ix)==packet["candidate_sha256"])
    q=direct.index_observation(x["vertex_count"],x["index_format"],ix,x["source_ranges"])
    need(q["triangles"]==35582 and q["repeated_index_triangles"]==q["out_of_vertex_range_indices"]==0)
    return x
def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts import gt_verify_original_mesh_export as geo
    from scripts.gt_zip2_payloads import fingerprint
    need(out["multi_metadata_closure_complete"] is True and out["multi_material_slots"]==3)
    row=closure.select_multi(rows,materials);key=tuple(row["mesh"])
    f=UnityPy.load(str(paths[key[0]])).file;obj=f.objects[key[1]];need(obj.type.name=="Mesh")
    t=obj.read_typetree();v=t["m_VertexData"];name,off,size=geo.source_stream_descriptor(t["m_StreamData"])
    need(size==841920 and records["Raft_Data/"+name][1]==545736336)
    out["phase"]="multi_geometry_authenticate_provider"
    src=direct.acquire_streams(a,root,records,{name},out)
    raw=geo.verified_range(src/name,tuple(records["Raft_Data/"+name][1:]),off,size);inline=geo.source_byte_array(v["m_DataSize"]);ix=geo.source_byte_array(t["m_IndexBuffer"])
    need(not inline or inline==raw)
    need(fingerprint(src/name)==tuple(records["Raft_Data/"+name][1:]))
    out["phase"]="multi_geometry_private_packet"
    q=P/"direct-mesh";q.mkdir(mode=0o700,parents=True)
    x=meshes.capture_mesh(q,0,t,raw,ix);packet=dict(run_id=a.run_id,candidate_sha256=meshes.digest(raw+ix),meshes=[x])
    packet_bytes(packet,a.run_id,q)
    (q/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n");(q/"candidate.sha256").write_text(packet["candidate_sha256"]+"\n")
    out.update(multi_geometry_packet_ready=True,multi_geometry_provider_rehashed=True,multi_geometry_source_vertices=26310,multi_geometry_source_vertex_bytes=841920,multi_geometry_source_index_bytes=213492,multi_geometry_ordered_triangles=[2078,32160,1344],multi_geometry_source_readable=t.get("m_IsReadable") is True)
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None)
    need(not P.exists() and not PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,run_id=run,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            direct.run(a,o,multi_geometry_hook=capture)
            need(o["source_owners_rehashed"] is True and o["multi_geometry_packet_ready"] is True)
            o["status"]="PREPARED_ORIGINAL_MULTI_GEOMETRY"
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="multi_geometry_contract" if str(e)=="multi_geometry_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_GEOMETRY_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_ORIGINAL_MULTI_GEOMETRY" else 2
def compare(x,t,stream):
    q=meshes.compare(x,t,stream)
    return q|{"normalized_geometry_exact":all(v for k,v in q.items() if k!="raw_channel_rows_exact")}
def verify(stage_path,out,run):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,original_material_binding_verified=False,original_vertex_fetch_verified=False,original_renderer_draw_verified=False,full_original_mesh_serialization_exact=False)
    try:
        import UnityPy
        from UnityPy.helpers.ResourceReader import get_resource_data
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_ORIGINAL_MULTI_GEOMETRY" and s["source_owners_rehashed"] is True and s["multi_geometry_provider_rehashed"] is True)
        q=P/"direct-mesh";packet=json.loads((q/"input.json").read_text());x=packet_bytes(packet,run,q)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["status"]=="BUILT" and r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True)
        path=P/"bundle"/"wm01-multi-geometry";need(path.is_file() and 0<path.stat().st_size<=16*1024**2)
        data=path.read_bytes();env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_multi_geometry":"Mesh"},o)
        need(o["container_entries"]==1 and o["container_external_or_null"]==0 and sum(z.type.name=="Mesh" for z in env.objects)==1)
        obj=assets["wm01_multi_geometry"];t=obj.read_typetree()
        c=compare(x,t,lambda n,off,size:bytes(get_resource_data(n,obj.assets_file,off,size)))
        o.update(c,readable_diagnostic=t.get("m_IsReadable") is True,bundle_bytes=len(data),submeshes=len(t["m_SubMeshes"]),ordered_triangles=[z["indexCount"]//3 for z in t["m_SubMeshes"]])
        need(c["normalized_geometry_exact"] is True and o["readable_diagnostic"] is True and o["ordered_triangles"]==[2078,32160,1344])
        o.update(status="OBSERVED_ORIGINAL_MULTI_NORMALIZED_GEOMETRY_BUNDLE",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_geometry_contract" if str(e)=="multi_geometry_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_GEOMETRY_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_MULTI_NORMALIZED_GEOMETRY_BUNDLE" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_order(self):
        # Existing index oracle rejects overlapping submesh ranges.
        with self.assertRaises(ValueError):direct.index_observation(4,0,b"\x00\x00\x01\x00\x02\x00"*2,[(0,3,0,0,0,4),(0,3,0,0,0,4)])
    def test_layout(self):
        rows=[[0,0,0,3],[0,12,1,20],[0,20,1,4],[0,0,0,0],[0,28,1,2]]
        a,stride=meshes.layout(rows,1,32);self.assertEqual(stride,32);self.assertEqual([x["attribute"] for x in a],[0,1,2,4])
    def test_uv1_not_added(self):
        rows=[[0,0,0,3],[0,12,1,20],[0,20,1,4],[0,0,0,0],[0,28,1,2],[0,32,1,2]]
        with self.assertRaises(ValueError):meshes.layout(rows,1,32)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id)
if __name__=="__main__":raise SystemExit(main())
