"""Independent 2x2 original multi geometry metadata discriminator."""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_multi_geometry_bundle as prior
P=prior.P
def need(x):prior.need(x)
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47461719374.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47461719374 and a["job"]==145488648191 and a["head"]=="8bff5184e9d8de8ab02d10eb3c0b577bd8368a20" and a["conclusion"]=="success" and a["authored_controls"]==4 and a["artifact"]["id"]==15906931663)
    need(s["source_owners_rehashed"] is True and s["multi_geometry_provider_rehashed"] is True and s["multi_geometry_source_readable"] is False and s["multi_geometry_ordered_triangles"]==[2078,32160,1344] and q["normalized_geometry_exact"] is True and q["raw_channel_rows_exact"] is False and q["readable_diagnostic"] is True)
    from tools.white_mesh_batch.d_android_mesh_bundle_contract import authored_flag_history
    authored_flag_history()
def expected_channels(rows,flag):
    need(type(rows) is list and len(rows)>4 and rows[1][:3]==[0,12,1] and rows[1][3]>15 and rows[1][3]%16==4 and sum(c[3]>=16 for c in rows)==1)
    out=[list(c) for c in rows]
    if not flag:out[1][3]=4
    return out
def stage(manifest,out,run):
    history()
    rc=prior.stage(manifest,out,run)
    if rc:return rc
    s=json.loads(out.read_text());q=P/"direct-mesh";packet=json.loads((q/"input.json").read_text());x=prior.packet_bytes(packet,run,q)
    expected_channels(x["source_channels"],True)
    need(s["multi_geometry_source_readable"] is False)
    (q/"metadata.json").write_text(json.dumps(dict(run_id=run,normal_dimension=x["source_channels"][1][3],source_readable=False))+"\n")
    return 0
def verify(stage_path,out,run):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,full_original_mesh_serialization_exact=False,original_vertex_fetch_verified=False,original_material_binding_verified=False,original_renderer_draw_verified=False)
    try:
        import UnityPy
        from UnityPy.helpers.ResourceReader import get_resource_data
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from tools.white_mesh_batch.d_android_mesh_bundle_contract import FIELDS
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_ORIGINAL_MULTI_GEOMETRY" and s["source_owners_rehashed"] is True and s["multi_geometry_provider_rehashed"] is True and s["multi_geometry_source_readable"] is False)
        q=P/"direct-mesh";packet=json.loads((q/"input.json").read_text());x=prior.packet_bytes(packet,run,q)
        m=json.loads((q/"metadata.json").read_text());need(m==dict(run_id=run,normal_dimension=x["source_channels"][1][3],source_readable=False))
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["status"]=="BUILT" and r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["editor_rows_exact"]==4 and r["staged_copies_unchanged"] is True)
        path=P/"bundle"/"wm01-multi-geometry-metadata";need(path.is_file() and 0<path.stat().st_size<=32*1024**2)
        data=path.read_bytes();need(prior.meshes.digest(data)==r["bundle_sha256"])
        env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),{f"wm01_multi_metadata{i}":"Mesh" for i in range(4)},o)
        need(o["container_entries"]==4 and o["container_external_or_null"]==0 and sum(z.type.name=="Mesh" for z in env.objects)==4)
        rows=[];o["rows"]=rows
        for i in range(4):
            flag=bool(i&1);readable=not bool(i&2);obj=assets[f"wm01_multi_metadata{i}"];t=obj.read_typetree()
            c=prior.compare(x,t,lambda n,off,size:bytes(get_resource_data(n,obj.assets_file,off,size)))
            ch=[[a[k] for k in FIELDS] for a in t["m_VertexData"]["m_Channels"]]
            row=dict(ordinal=i,flag_requested=flag,readable_requested=readable,readability_exact=t.get("m_IsReadable") is readable,channel_variant_exact=ch==expected_channels(x["source_channels"],flag),**c)
            rows.append(row)
        o.update(bundle_bytes=len(data),editor_rows_exact=4,staged_copies_unchanged=True,original_geometry_and_readability_exact=all(rows[3][k] is True for k in ("raw_channel_rows_exact","readability_exact","normalized_geometry_exact")))
        need(all(z["channel_variant_exact"] and z["readability_exact"] and z["normalized_geometry_exact"] and z["raw_channel_rows_exact"] is z["flag_requested"] for z in rows) and o["original_geometry_and_readability_exact"] is True)
        o.update(status="OBSERVED_ORIGINAL_MULTI_GEOMETRY_METADATA",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_geometry_contract" if str(e)=="multi_geometry_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_GEOMETRY_METADATA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_MULTI_GEOMETRY_METADATA" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_only_normal_changes(self):
        rows=[[0,0,0,3],[0,12,1,20],[0,20,1,4],[0,0,0,0],[0,28,1,2]]
        self.assertEqual(expected_channels(rows,True),rows)
        want=[list(x) for x in rows];want[1][3]=4
        self.assertEqual(expected_channels(rows,False),want);self.assertEqual(rows[1][3],20)
    def test_reject_other_flags(self):
        with self.assertRaises(ValueError):expected_channels([[0,0,0,3],[0,12,1,20],[0,20,1,20],[0,0,0,0],[0,28,1,2]],False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id)
if __name__=="__main__":raise SystemExit(main())
