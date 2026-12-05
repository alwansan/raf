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
def failed_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47462773616.json").read_text());q=a["observation"];s=a["stage"]
    need(a["run"]==47462773616 and a["job"]==145492097157 and a["head"]=="5622781822ade829df29bc66a91c4df3c65dbf7d" and a["conclusion"]=="failure" and a["authored_controls"]==7 and a["artifact"]["id"]==15907559890)
    need(s["source_owners_rehashed"] is True and s["multi_geometry_provider_rehashed"] is True and q["status"]=="INCONCLUSIVE" and q["editor_rows_exact"]==4 and q["staged_copies_unchanged"] is True and len(q["rows"])==4)
    for i,r in enumerate(q["rows"]):
        need(r["ordinal"]==i and r["normalized_geometry_exact"] is True and r["readability_exact"] is True and r["channel_variant_exact"] is (i!=3) and r["raw_channel_rows_exact"] is (i==1))
    need(q["original_geometry_and_readability_exact"] is False and q["original_vertex_fetch_verified"] is False)
def channel_delta(expected,actual):
    fields=("stream","offset","format","dimension")
    need(type(expected) is list and type(actual) is list and len(expected)<=32 and len(actual)<=32 and all(type(r) is list and len(r)==4 and all(type(n) is int and 0<=n<=255 for n in r) for r in expected+actual))
    differences=[]
    for i,(a,b) in enumerate(zip(expected,actual)):
        for j,(x,y) in enumerate(zip(a,b)):
            if x==y:continue
            category="value_changed"
            if j==3 and x%16==y%16:
                category="high_nibble_removed" if x>=16 and y<16 else "high_nibble_added" if y>=16 and x<16 else "high_nibble_changed"
            differences.append(dict(attribute=i,field=fields[j],category=category))
    return dict(expected_rows=len(expected),actual_rows=len(actual),differences=differences,exact=expected==actual)
def exact_solo(row):
    return all(row[k] is True for k in ("normalized_geometry_exact","raw_channel_rows_exact","channel_variant_exact","readability_exact"))
def expected_channels(rows,flag):
    need(type(rows) is list and len(rows)>4 and rows[1][:3]==[0,12,1] and rows[1][3]>15 and rows[1][3]%16==4 and sum(c[3]>=16 for c in rows)==1)
    out=[list(c) for c in rows]
    if not flag:out[1][3]=4
    return out
def stage(manifest,out,run):
    history();failed_history()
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
            row["channel_delta"]=channel_delta(expected_channels(x["source_channels"],flag),ch)
            rows.append(row)
        solo=[];o["solo_rows"]=solo
        for label,key in (("solo-first","solo_first_sha256"),("solo-last","solo_last_sha256")):
            p=P/label/"wm01-multi-geometry-solo"
            need(p.is_file() and 0<p.stat().st_size<=16*1024**2)
            raw=p.read_bytes();need(prior.meshes.digest(raw)==r[key])
            e=UnityPy.load(raw);own=[z for z in e.objects if z.type.name=="AssetBundle"];need(len(own)==1)
            detail={};a=serialized_container(own[0],own[0].read_typetree(),{"wm01_multi_metadata3":"Mesh"},detail)
            need(detail["container_entries"]==1 and detail["container_external_or_null"]==0 and sum(z.type.name=="Mesh" for z in e.objects)==1)
            obj=a["wm01_multi_metadata3"];t=obj.read_typetree()
            c=prior.compare(x,t,lambda n,off,size:bytes(get_resource_data(n,obj.assets_file,off,size)))
            ch=[[a[k] for k in FIELDS] for a in t["m_VertexData"]["m_Channels"]]
            delta=channel_delta(expected_channels(x["source_channels"],True),ch)
            solo.append(dict(order=label,readability_exact=t.get("m_IsReadable") is False,channel_variant_exact=delta["exact"],channel_delta=delta,**c))
        o.update(bundle_bytes=len(data),editor_rows_exact=4,staged_copies_unchanged=True,original_geometry_and_readability_exact=all(rows[3][k] is True for k in ("raw_channel_rows_exact","readability_exact","normalized_geometry_exact")))
        controls=all(z["channel_variant_exact"] and z["readability_exact"] and z["normalized_geometry_exact"] and z["raw_channel_rows_exact"] is z["flag_requested"] for z in rows[:3])
        solo_exact=all(exact_solo(z) for z in solo)
        o.update(joint_controls_exact=controls,isolated_geometry_and_readability_exact=solo_exact,
            isolation_measurement_complete=len(solo)==2,isolated_repeat_observation_exact={k:v for k,v in solo[0].items() if k!="order"}=={k:v for k,v in solo[1].items() if k!="order"})
        need(controls and all(z["normalized_geometry_exact"] and z["readability_exact"] for z in rows+solo))
        # A standalone pass does not waive the original joint admission.
        if o["original_geometry_and_readability_exact"] and solo_exact:
            o.update(status="OBSERVED_ORIGINAL_MULTI_GEOMETRY_METADATA",phase="complete")
        elif solo_exact:
            o.update(status="OBSERVED_ISOLATED_GEOMETRY_METADATA_ONLY",phase="complete")
        else:
            o.update(status="OBSERVED_GEOMETRY_METADATA_DRIFT",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_geometry_contract" if str(e)=="multi_geometry_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_GEOMETRY_METADATA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_MULTI_GEOMETRY_METADATA" else 2
class Controls(unittest.TestCase):
    def test_history(self):history();failed_history()
    def test_delta_normal_flag(self):
        a=[[0,0,0,3],[0,12,1,20]];b=[[0,0,0,3],[0,12,1,4]]
        self.assertEqual(channel_delta(a,b)["differences"],[dict(attribute=1,field="dimension",category="high_nibble_removed")])
    def test_delta_extent(self):
        a=[[0,0,0,3]];self.assertFalse(channel_delta(a,[])["exact"])
    def test_delta_other(self):
        a=[[0,12,1,20]];b=[[0,12,0,20]]
        self.assertEqual(channel_delta(a,b)["differences"],[dict(attribute=0,field="format",category="value_changed")])
    def test_solo_gate(self):
        q=dict(normalized_geometry_exact=True,raw_channel_rows_exact=True,channel_variant_exact=True,readability_exact=True)
        self.assertTrue(exact_solo(q));q["raw_channel_rows_exact"]=False;self.assertFalse(exact_solo(q))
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
