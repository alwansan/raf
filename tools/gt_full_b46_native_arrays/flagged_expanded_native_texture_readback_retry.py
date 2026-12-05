"""Private expanded native Texture2D admission, not a material/scene integration claim."""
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

def stage(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["source_targets"]==839 and prior["prior_selected_630_graph_exact"] is True,"expanded_native_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"];need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"expanded_native_instance")
    out["phase"]="shader_census"
    out["shader"]=shader.audit(root,known,plan,project,rt,mt,tt)
    out["phase"]="texture_source_plan"
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="texture"}
    need(len(keys)==507 and all(k[0]==28 for k in keys),"expanded_native_texture_scope")
    rows,ranges,sc=texture.source_metadata(root,known,plan,keys)
    need(len(rows)==507 and sc["source_declared_bytes"]==699028728,"expanded_native_texture_extent")
    maps,bad,aliases=link.target_maps(((tt,{28}),),keys)
    kinds=texture.trace_types(tt,keys,maps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases})
    configs={};exceptions=[];states=Counter()
    for key,t,ext in payload.source_trees(root,known,keys):
        row=rows[key]
        if t is None:states["source_tree_unproved"]+=1;continue
        if row["rec"] is None:
            states["source_layout_unproved"]+=1
            exceptions.append((key,exceptional_descriptor(t)))
            continue
        if key not in maps or key in aliases or key in bad:states["source_trace_unproved"]+=1;continue
        g,fid=maps[key]
        try:
            path,meta=paths[g]
            need(fid==2800000 and kinds[key]==3 and path.suffix.lower()==".png" and meta.count("\nTextureImporter:")==1,"expanded_native_identity")
            q=draw.texture_config(t,row["rec"],0)
            q.update(guid=g,fileId=fid,name=t["m_Name"],sourceUsage=t.get("m_LightmapFormat"))
            configs[key]=q;states["native_candidate"]+=1
        except (KeyError,ValueError,TypeError,OverflowError,AttributeError):states["sampler_or_identity_unproved"]+=1
    need(sum(states.values())==507 and 0<len(configs)<=506 and len(exceptions)<=8,"expanded_native_candidate_partition")
    need(len({q["guid"] for q in configs.values()})==len(configs),"expanded_native_guid_alias")
    folder=p/"expanded-native-join";folder.mkdir(mode=0o700)
    order={k:i for i,k in enumerate(sorted(configs))}
    special={k:d for k,d in exceptions};special_results=[]
    out["phase"]="authenticated_native_packet"
    for rel,rs in sorted(ranges.items()):
        rec=known[rel]
        with tempfile.TemporaryDirectory(prefix="expanded-native-spool-",dir=p) as tmp:
            files=texture.spool_ranges(root/rel,(rec[1],rec[2]),rs,Path(tmp))
            for key,off,n in rs:
                if key in configs:
                    q=configs[key];i=order[key];dst=folder/("texture-%02d.raw"%i)
                    need(n==q["rawBytes"] and not dst.exists(),"expanded_native_raw_extent")
                    shutil.copyfile(files[key],dst)
                    count,digest=zip2.fingerprint(dst);need(count==n,"expanded_native_raw_extent")
                    q.update(index=i,rawSha=digest)
                elif key in special:
                    d=special[key];c=Counter()
                    try:
                        g,fid=maps[key];path,meta=paths[g]
                        raw=texture.pixels.bounded_snapshot(files[key],texture.pixels.MAX_PAYLOAD)
                        s=texture.observe_one(key,rows[key],raw,path,meta,fid,kinds[key],c)
                    except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError,NotImplementedError,RuntimeError):s="export_comparison_unproved"
                    special_results.append(dict(descriptor=d,declared_stream_bytes=n,top_mip_state=s))
    cfg=sorted(configs.values(),key=lambda q:q["index"])
    need(len(cfg)==len(configs) and all("rawSha" in q for q in cfg),"expanded_native_raw_population")
    total=sum(q["rawBytes"] for q in cfg);ext=sum(q["mips"] for q in cfg)
    need(0<total<=texture.MAX_TOTAL and 0<ext<=5468,"expanded_native_packet_budget")
    packet=dict(schema=1,textures=cfg,rawBytes=total,mipExtents=ext)
    (folder/"texture-join-plan.json").write_text(json.dumps(packet,allow_nan=False,separators=(",",":")),encoding="utf-8")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"expanded_native_source_hash")
    out.update(status="STAGED_EXPANDED_NATIVE_TEXTURE_PACKET",phase="complete",source_unchanged=True,source_texture_count=507,source_texture_states=dict(states),native_candidate_count=len(cfg),native_candidate_bytes=total,native_candidate_mip_extents=ext,exceptional_layout_observations=special_results,source_usage_equivalence_verified=False,actual_native_import_verified=False)

def audit(a,out):
    stage=json.loads(a.receipt.read_text())
    need(stage["phase"]=="complete" and stage["source_unchanged"] is True,"expanded_native_stage_receipt")
    folder=a.private/"native-join";pp=folder/"texture-join-plan.json"
    plan=json.loads(pp.read_text());r=json.loads((a.private/"expanded-native-result.json").read_text())
    need(r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["vulkan"] is True,"expanded_native_editor_guard")
    need(r["planSha"]==zip2.fingerprint(pp)[1] and all(zip2.fingerprint(folder/("texture-%02d.raw"%q["index"]))==(q["rawBytes"],q["rawSha"]) for q in plan["textures"]),"expanded_native_packet_drift")
    need(len(plan["textures"])==stage["native_candidate_count"] and plan["rawBytes"]==stage["native_candidate_bytes"] and plan["mipExtents"]==stage["native_candidate_mip_extents"],"expanded_native_plan_drift")
    fields=("attempted","textureAssets","textureReadbacks","textureIdentityReadbacks","samplerReadbacks","textureBytes","mipExtents","nameReadbacks","createFailures","importFailures","readbackFailures","nameAfterCreate","nameRepairAttempted","nameAfterSave","loadedReadbacks","guidPathReadbacks","payloadReadbacks","payloadBytes","payloadMipExtents","independentSamplerReadbacks")
    for k in fields:
        need(type(r[k]) is int and r[k]>=0,"expanded_native_editor_counts");out[k]=r[k]
    need(r["attempted"]==r["textureReadbacks"]+r["createFailures"]+r["importFailures"]+r["readbackFailures"] and r["attempted"]<=len(plan["textures"]),"expanded_native_editor_partition")
    need(independent_counts(r,plan),"expanded_native_editor_partition")
    full=r["phase"]=="complete" and r["attempted"]==r["textureAssets"]==r["textureReadbacks"]==r["textureIdentityReadbacks"]==r["samplerReadbacks"]==r["nameReadbacks"]==r["loadedReadbacks"]==r["guidPathReadbacks"]==r["payloadReadbacks"]==r["independentSamplerReadbacks"]==len(plan["textures"]) and r["textureBytes"]==r["payloadBytes"]==plan["rawBytes"] and r["mipExtents"]==r["payloadMipExtents"]==plan["mipExtents"]
    out.update(status="OBSERVED_EXPANDED_NATIVE_TEXTURE_READBACK_RETRY",phase="complete",all_candidate_payloads_exact=r["phase"]=="complete" and r["payloadReadbacks"]==len(plan["textures"]) and r["payloadBytes"]==plan["rawBytes"] and r["payloadMipExtents"]==plan["mipExtents"],editor_phase=r["phase"],source_packet_unchanged=True,native_candidate_count=len(plan["textures"]),all_candidate_native_mips_sampler_identity_exact=full,all_507_original_textures_admitted=full and len(plan["textures"])==507,actual_material_texture_links_verified=False,source_usage_equivalence_verified=False,actual_android_rendering_verified=False)

def independent_counts(r,plan):
    # Strict admissions are a subset of independently observed properties;
    # preserve name and GUID failures rather than labelling raw bytes failed.
    strict=r["textureReadbacks"];loaded=r["loadedReadbacks"];n=len(plan["textures"])
    return (0<=strict<=loaded<=r["textureAssets"]<=r["attempted"]<=n
            and strict<=r["guidPathReadbacks"]<=r["textureAssets"]
            and all(strict<=r[k]<=loaded for k in ("textureIdentityReadbacks","nameReadbacks","payloadReadbacks","independentSamplerReadbacks"))
            and r["samplerReadbacks"]==strict
            and r["nameAfterCreate"]+r["nameRepairAttempted"]<=r["attempted"]
            and r["nameAfterSave"]<=r["attempted"]
            and r["textureBytes"]<=r["payloadBytes"]<=plan["rawBytes"]
            and r["mipExtents"]<=r["payloadMipExtents"]<=plan["mipExtents"]
            and (r["payloadReadbacks"]!=0 or r["payloadBytes"]==r["payloadMipExtents"]==0)
            and (r["payloadReadbacks"]!=n or (r["payloadBytes"]==plan["rawBytes"] and r["payloadMipExtents"]==plan["mipExtents"])))

class Controls(unittest.TestCase):
    def test_independent_name_failure(self):
        r=dict(textureReadbacks=0,loadedReadbacks=2,textureAssets=2,attempted=2,guidPathReadbacks=2,textureIdentityReadbacks=2,nameReadbacks=0,payloadReadbacks=2,independentSamplerReadbacks=2,samplerReadbacks=0,nameAfterCreate=0,nameRepairAttempted=2,nameAfterSave=2,textureBytes=0,payloadBytes=32,mipExtents=0,payloadMipExtents=2)
        p=dict(textures=[{},{}],rawBytes=32,mipExtents=2)
        self.assertTrue(independent_counts(r,p))
        self.assertFalse(independent_counts(dict(r,payloadBytes=31),p))
        self.assertFalse(independent_counts(dict(r,textureReadbacks=1),p))
        self.assertFalse(independent_counts(dict(r,textureIdentityReadbacks=3),p))
    def test_descriptor_no_identifiers(self):
        q=exceptional_descriptor({"m_Name":"private","m_TextureFormat":20,"m_Width":4,"m_Height":True})
        self.assertNotIn("m_Name",q);self.assertEqual(q["m_TextureFormat"],20);self.assertIsNone(q["m_Height"])

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--run-id")
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_NATIVE_TEXTURE_ADMISSION",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/("expanded-native-"+a.mode+"-private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):{"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("expanded_native_prior","expanded_native_instance","expanded_native_texture_scope","expanded_native_texture_extent","expanded_native_candidate_partition","expanded_native_guid_alias","expanded_native_raw_extent","expanded_native_raw_population","expanded_native_packet_budget","expanded_native_source_hash","expanded_native_stage_receipt","expanded_native_editor_guard","expanded_native_packet_drift","expanded_native_plan_drift","expanded_native_editor_counts","expanded_native_editor_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_EXPANDED_NATIVE_TEXTURE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
