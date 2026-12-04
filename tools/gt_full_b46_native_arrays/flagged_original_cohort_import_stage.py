"""Stage the remaining 127 original geometry objects, excluding the exact three prior representatives.
Raw source bytes and descriptors remain in the runner's private directory.
"""
import argparse,contextlib,json,struct,unittest
from collections import defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as e
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as geo
need=e.need
def config(rec,raw,ix):
    need(rec["masked_dimension_diagnostic"] and len(rec["streams"])==1,"original_single_stream")
    st=rec["streams"][0];n=rec["vertices"];unit=2 if rec["indexFormat"]==0 else 4
    need(st["stream"]==0 and st["offset"]==0 and st["bytes"]==st["stride"]*n==len(raw)==rec["bytes"],"original_vertex_extent")
    need(len(ix)==rec["indexBytes"] and len(ix)%unit==0 and e.sha(ix)==rec["indexSha"],"original_index_identity")
    first,count,top,bv,fv,vc=rec["submesh"]
    need(top==0 and first%unit==0 and count%3==0 and first+count*unit<=len(ix),"original_triangle_extent")
    need(all(fv<=v[0]+bv<fv+vc and v[0]+bv<n for v in struct.iter_unpack("<H" if unit==2 else "<I",ix[first:first+count*unit])),"original_index_range")
    ch=[dict(attribute=i,stream=c[0],offset=c[1],format=c[2],rawDimension=c[3],dimension=c[3]&15) for i,c in enumerate(rec["channels"]) if c[3]&15]
    need(ch and ch[0]["attribute"]==0 and all(x["stream"]==0 for x in ch) and any(x["rawDimension"]!=x["dimension"] for x in ch),"original_active_channels")
    return dict(vertices=n,stride=st["stride"],channels=ch,indexFormat=rec["indexFormat"],indexStart=first//unit,indexCount=count,baseVertex=bv,firstVertex=fv,subVertexCount=vc,vertexBytes=len(raw),indexBytes=len(ix),vertexSha=e.sha(raw),indexSha=e.sha(ix))
def stage(a,o):
    p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    prior=json.loads((e.BASE/"original-array-flagged-unity-import-actual-47429352108.json").read_text())
    cohort=json.loads((e.BASE/"original-array-flagged-mesh-cohort-actual-47427710991.json").read_text())
    need(prior["actual_run"]==47429352108 and prior["observed"]["all_authored_imports_exact"] and cohort["finalize"]["full_masked_cohort_payload_verified"],"prior_actual_receipts")
    imported=json.loads((e.BASE/"original-array-flagged-original-import-actual-47432675092.json").read_text())
    need(imported["actual_run"]==47432675092 and imported["observed"]["all_reconstructed_original_geometry_imports_exact"] and imported["observed"]["flagged_exact"]==3 and imported["stage"]["meshes"]==3,"prior_actual_import")
    plan=json.loads((p/"candidate-plan.json").read_text())
    need(plan["schema"]==4 and not plan["selected"] and plan["prior_sample_meshes"]==3 and plan["budget_excluded"]==0 and len(plan["masked_meshes"])==127 and len(plan["providers"])==1 and len(plan["records"])==127,"remaining_cohort_scope")
    rows={tuple(r["key"]):{k:v for k,v in r.items() if k!="key"} for r in plan["records"]}
    keys=[tuple(k) for k in plan["masked_meshes"]]
    need(len(set(keys))==127 and set(keys)==set(rows) and 1<=len({e.masked_layout_signature(v) for v in rows.values()})<=3 and sum(v["bytes"]+v["indexBytes"] for v in rows.values())==5241130,"remaining_cohort_identity")
    proot=p/"source-providers";provider_keys=plan["providers"]
    need(zip2.manifest(a.providers)==known,"provider_manifest")
    z=zip2.stage(a.providers,proot,provider_keys,byte_budget=e.MAX_PROVIDER);need(z["files_selected"]==1,"provider_stage")
    requests=defaultdict(list)
    for k,v in rows.items():
        if v["provider"]:requests[v["provider"]].append((k,v["offset"],v["bytes"]))
    need(set(requests)==set(provider_keys),"provider_scope")
    captures={}
    for rel,ranges in requests.items():
        pin=known[rel];captures.update(e.verified_mesh_ranges(proot/"Raft"/rel,(pin[1],pin[2]),ranges))
    idx=defaultdict(dict)
    for k in keys:idx[k[0]][k[1]]="Mesh"
    configs={}
    for k,t,ext in e.objects(root,known,set(keys),idx):
        rec=rows[k];now=e.expanded_record(t,known,diagnostic_mask=True)
        need(json.loads(json.dumps(now))==rec,"descriptor_rejoin")
        inline=geo.source_byte_array(t["m_VertexData"]["m_DataSize"])
        raw=captures.pop(k) if rec["provider"] else inline
        need((not inline or raw==inline) if rec["provider"] else e.sha(raw)==rec["inlineSha"],"source_storage")
        ix=geo.source_byte_array(t["m_IndexBuffer"])
        g=geo.geometry(t,raw,ix);need(g["vertex_channels"]==tuple(tuple(c) for c in rec["channels"]),"raw_channel_identity")
        conf=config(rec,raw,ix);i=keys.index(k);conf["ordinal"]=i
        (p/("mesh-%d-v.bin"%i)).write_bytes(raw);(p/("mesh-%d-i.bin"%i)).write_bytes(ix)
        configs[i]=conf
    need(not captures and len(configs)==127 and sum(v["vertices"] for v in configs.values())==135946 and sum(v["vertexBytes"] for v in configs.values())==4378240 and sum(v["indexBytes"] for v in configs.values())==862890,"original_cohort_totals")
    need(e.direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    for rel in provider_keys:need(zip2.fingerprint(proot/"Raft"/rel)==(known[rel][1],known[rel][2]),"provider_rehash")
    (p/"mesh-plan.json").write_text(json.dumps(dict(meshes=[configs[i] for i in range(127)]),sort_keys=True))
    o.update(status="STAGED_REMAINING_ORIGINAL_FLAGGED_MESH_COHORT",phase="complete",source_unchanged=True,meshes=127,vertices=135946,vertex_bytes=4378240,index_bytes=862890,prior_representatives_excluded=3)
class Controls(unittest.TestCase):
    def test_config(self):
        v=bytes(36);i=struct.pack("<HHH",0,1,2)
        rec=dict(masked_dimension_diagnostic=True,streams=[dict(stream=0,offset=0,stride=12,bytes=36)],vertices=3,indexFormat=0,bytes=36,indexBytes=6,indexSha=e.sha(i),submesh=[0,3,0,0,0,3],channels=[[0,0,0,19]])
        self.assertEqual(config(rec,v,i)["channels"][0]["rawDimension"],19)
        with self.assertRaises(ValueError):config(rec,v,struct.pack("<HHH",0,1,3))
        with self.assertRaises(ValueError):config(rec,v[:-1],i)
def main():
    p=argparse.ArgumentParser()
    for name in ("zip2","providers","private","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();o=dict(status="INCONCLUSIVE_ORIGINAL_FLAGGED_STAGE",phase="start",original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"mesh-stage.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):stage(a,o)
    except Exception:o["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_ORIGINAL_COHORT_STAGE "+json.dumps(o,sort_keys=True));return 0 if o["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
