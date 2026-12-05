"""Recover only the remaining exact BC7 source texture, never repeat admitted BC1/BC3 imports."""
import argparse,contextlib,hashlib,json,shutil,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_texture_audit as texture
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import original_array_single_pass_stage as draw
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_top_resource_closure import probe
from scripts import gt_zip2_payloads as zip2

def need(ok,code):gate.need(ok,code)

def exceptional_descriptor(tree):
    # Fixed numeric field names, bounded public Unity enum/shape values only.
    result={}
    for name in ("m_TextureFormat","m_ColorSpace","m_LightmapFormat","m_TextureDimension","m_ImageCount","m_MipsStripped","m_Width","m_Height","m_MipCount","m_CompleteImageSize"):
        v=tree.get(name)
        result[name]=v if type(v) is int and -1<=v<=2**31-1 else None
    return result

from tools.gt_full_b46_native_arrays import stage as native
from tools.gt_full_b46_native_arrays.flagged_expanded_native_texture_readback_retry import independent_counts
EXPECTED={"m_TextureFormat":25,"m_ColorSpace":0,"m_LightmapFormat":3,"m_TextureDimension":2,"m_ImageCount":1,"m_MipsStripped":0,"m_Width":1024,"m_Height":1024,"m_MipCount":11,"m_CompleteImageSize":1398128}
def bc7_layout(desc):
    need(desc==EXPECTED,"bc7_source_descriptor")
    sizes=[((max(1,desc["m_Width"]>>i)+3)//4)*((max(1,desc["m_Height"]>>i)+3)//4)*16 for i in range(desc["m_MipCount"])]
    need(len(sizes)==11 and sum(sizes)==desc["m_CompleteImageSize"],"bc7_chain_extent")
    return sizes

def stage(a,out):
    old506=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-native-texture-readback-retry-actual-47492710300.json").read_text())
    old7=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/native-bc7-format25-probe-actual-47493578955.json").read_text())
    q=old506["observed"];b=old7["observed"]
    need(old506["actual_run"]==47492710300 and q["textureReadbacks"]==q["payloadReadbacks"]==506 and q["payloadBytes"]==697630600 and q["payloadMipExtents"]==5468 and q["source_packet_unchanged"] is True and old7["actual_run"]==47493578955 and b["synthetic_native_layout_verified"] is True and b["synthetic_gpu_colors_verified"] is True and b["gpuExpectedColor"]==22 and b["usageExact"]==2,"bc7_prior_receipts")
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["source_targets"]==839 and prior["prior_selected_630_graph_exact"] is True,"expanded_native_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"];need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"expanded_native_instance")
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="texture"}
    need(len(keys)==507 and all(k[0]==28 for k in keys),"expanded_native_texture_scope")
    rows,ranges,sc=texture.source_metadata(root,known,plan,keys)
    need(len(rows)==507 and sc["source_declared_bytes"]==699028728 and sc["source_layout_exact"]==506,"expanded_native_texture_extent")
    missing={k for k,r in rows.items() if r["rec"] is None}
    need(len(missing)==1,"bc7_unique_exception")
    key=next(iter(missing));row=rows[key]
    out["phase"]="exact_bc7_identity"
    trees=list(payload.source_trees(root,known,missing))
    need(len(trees)==1 and trees[0][0]==key and trees[0][1] is not None,"bc7_source_tree")
    t=trees[0][1];desc=exceptional_descriptor(t);sizes=bc7_layout(desc)
    need(row["bytes"]==sum(sizes) and row["semantic"]=={"m_TextureFormat":25,"m_ColorSpace":0,"m_LightmapFormat":3},"bc7_chain_extent")
    maps,bad,aliases=link.target_maps(((tt,{28}),),keys)
    kinds=texture.trace_types(tt,keys,maps)
    need(key in maps and key not in bad and key not in aliases,"bc7_source_trace")
    g,fid=maps[key]
    paths=probe.file_index(project,{g});path,meta=paths[g]
    need(fid==2800000 and kinds[key]==3 and path.suffix.lower()==".png" and meta.count("\nTextureImporter:")==1,"bc7_source_trace")
    q=native.sampler(t);q.update(index=0,width=1024,height=1024,depth=1,mips=11,format=25,srgb=False,isArray=False,rawBytes=sum(sizes),sourceUsage=3,guid=g,fileId=fid)
    folder=p/"expanded-native-join";folder.mkdir(mode=0o700)
    rel=row["provider"];rs=[(key,row["offset"],row["bytes"])];rec=known[rel]
    out["phase"]="authenticated_bc7_packet"
    with tempfile.TemporaryDirectory(prefix="bc7-private-spool-",dir=p) as tmp:
        files=texture.spool_ranges(root/rel,(rec[1],rec[2]),rs,Path(tmp))
        dst=folder/"texture-00.raw";shutil.copyfile(files[key],dst)
        count,digest=zip2.fingerprint(dst);need(count==sum(sizes),"bc7_chain_extent")
        q["rawSha"]=digest
    (folder/"texture-join-plan.json").write_text(json.dumps(dict(schema=1,textures=[q],rawBytes=sum(sizes),mipExtents=len(sizes)),allow_nan=False,separators=(",",":")),encoding="utf-8")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"expanded_native_source_hash")
    out.update(status="STAGED_ORIGINAL_BC7_NATIVE_PACKET",phase="complete",source_unchanged=True,source_texture_count=507,prior_qualified_textures_not_reimported=506,native_candidate_count=1,native_candidate_bytes=sum(sizes),native_candidate_mip_extents=len(sizes),descriptor=desc,actual_native_import_verified=False)

def audit(a,out):
    stage=json.loads(a.receipt.read_text())
    need(stage["phase"]=="complete" and stage["source_unchanged"] is True,"expanded_native_stage_receipt")
    folder=a.private/"native-join";pp=folder/"texture-join-plan.json"
    plan=json.loads(pp.read_text());r=json.loads((a.private/"expanded-native-result.json").read_text())
    need(r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["vulkan"] is True,"expanded_native_editor_guard")
    need(r["planSha"]==zip2.fingerprint(pp)[1] and all(zip2.fingerprint(folder/("texture-%02d.raw"%q["index"]))==(q["rawBytes"],q["rawSha"]) for q in plan["textures"]),"expanded_native_packet_drift")
    need(len(plan["textures"])==stage["native_candidate_count"] and plan["rawBytes"]==stage["native_candidate_bytes"] and plan["mipExtents"]==stage["native_candidate_mip_extents"],"expanded_native_plan_drift")
    fields=("attempted","textureAssets","textureReadbacks","textureIdentityReadbacks","samplerReadbacks","textureBytes","mipExtents","nameReadbacks","createFailures","importFailures","readbackFailures","nameAfterCreate","nameRepairAttempted","nameAfterSave","loadedReadbacks","guidPathReadbacks","payloadReadbacks","payloadBytes","payloadMipExtents","independentSamplerReadbacks","usageSetAttempted","usageAfterSave","usageReadbacks")
    for k in fields:
        need(type(r[k]) is int and r[k]>=0,"expanded_native_editor_counts");out[k]=r[k]
    need(r["attempted"]==r["textureReadbacks"]+r["createFailures"]+r["importFailures"]+r["readbackFailures"] and r["attempted"]<=len(plan["textures"]),"expanded_native_editor_partition")
    need(independent_counts(r,plan) and r["textureReadbacks"]<=r["usageReadbacks"]<=r["loadedReadbacks"] and r["usageAfterSave"]<=r["usageSetAttempted"]<=r["attempted"],"expanded_native_editor_partition")
    need(type(r["enumExact"]) is bool and type(r["formatSupported"]) is bool,"bc7_editor_format")
    full=r["phase"]=="complete" and r["attempted"]==r["textureAssets"]==r["textureReadbacks"]==r["textureIdentityReadbacks"]==r["samplerReadbacks"]==r["nameReadbacks"]==r["loadedReadbacks"]==r["guidPathReadbacks"]==r["payloadReadbacks"]==r["independentSamplerReadbacks"]==r["usageReadbacks"]==len(plan["textures"]) and r["enumExact"] and r["formatSupported"] and r["textureBytes"]==r["payloadBytes"]==plan["rawBytes"] and r["mipExtents"]==r["payloadMipExtents"]==plan["mipExtents"]
    out.update(status="OBSERVED_ORIGINAL_BC7_NATIVE_ADMISSION",phase="complete",editor_phase=r["phase"],source_packet_unchanged=True,native_candidate_count=1,enum_exact=r["enumExact"],format_supported=r["formatSupported"],original_bc7_native_mips_sampler_identity_usage_exact=full,original_bc7_usage_metadata_exact=r["usageReadbacks"]==1,prior_506_native_import_receipt_preserved=True,all_507_same_instance_import_verified=False,actual_material_texture_links_verified=False,actual_android_rendering_verified=False)

class Controls(unittest.TestCase):
    def test_exact_bc7_extent(self):
        s=bc7_layout(dict(EXPECTED));self.assertEqual(len(s),11);self.assertEqual(sum(s),1398128);self.assertEqual(s[-3:],[16,16,16])
        for k,v in (("m_TextureFormat",12),("m_MipCount",10),("m_LightmapFormat",0),("m_CompleteImageSize",1398127)):
            with self.assertRaises(ValueError):bc7_layout(dict(EXPECTED,**{k:v}))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--run-id")
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_ORIGINAL_BC7_NATIVE_ADMISSION",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/("original-bc7-"+a.mode+"-private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):{"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("expanded_native_prior","expanded_native_instance","expanded_native_texture_scope","expanded_native_texture_extent","expanded_native_candidate_partition","expanded_native_guid_alias","expanded_native_raw_extent","expanded_native_raw_population","expanded_native_packet_budget","expanded_native_source_hash","expanded_native_stage_receipt","expanded_native_editor_guard","expanded_native_packet_drift","expanded_native_plan_drift","expanded_native_editor_counts","expanded_native_editor_partition","bc7_source_descriptor","bc7_chain_extent","bc7_prior_receipts","bc7_unique_exception","bc7_source_tree","bc7_source_trace","bc7_editor_format"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_BC7_NATIVE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
