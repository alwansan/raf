"""Private same-instance native textures and original Material saved texture link admission."""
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

import math,re
from tools.gt_full_b46_native_arrays import stage as native
from tools.gt_full_b46_native_arrays.flagged_original_bc7_admission import bc7_layout
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.gt_particle108_local_texture_document import strict_mapping
from tools.gt_full_b46_native_arrays.flagged_export_material_closure import classify_slot

def pin_file(folder,kind,i,path,suffix):
    result={}
    for ext,field in ((suffix,"assetSha"),(suffix+".meta","metaSha")):
        source=path if ext==suffix else Path(str(path)+".meta")
        dest=folder/("%s-%03d%s"%(kind,i,ext))
        need(source.is_file() and not source.is_symlink() and not dest.exists() and 0<source.stat().st_size<=4*1024**2,"material_packet_file")
        shutil.copyfile(source,dest);result[field]=zip2.fingerprint(dest)[1]
    return result

from tools.gt_full_b46_native_arrays.flagged_export_empty_keyword_repair import keyword_state
from scripts.gt_material_route_values import normalize as normalize_numeric
from tools.gt_full_b46_native_arrays.flagged_expanded_texture_builtin_run import builtin_maps,builtin_yaml

PTR=re.compile(rb"(?m)^[ \t]*m_Texture:[ \t]*\{fileID: ([0-9]+), guid: ([0-9a-f]{32}), type: ([23])\}[ \t]*\r?$")
def only_pointer_kind_changes(before,after,expected):
    need(len(before)==len(after),"repair_extent")
    ms=list(PTR.finditer(before));ns=list(PTR.finditer(after))
    need(len(ms)==len(ns)==sum(expected.values()),"repair_pointer_population")
    out=Counter();rebuilt=bytearray(before);changed=0
    for a,b in zip(ms,ns,strict=True):
        need(a.groups()[:2]==b.groups()[:2] and a.start(3)==b.start(3),"repair_pointer_identity")
        key=(a[2].decode(),int(a[1]),int(a[3]));out[key]+=1
        rebuilt[a.start(3)]=b[3][0];changed+=a[3]!=b[3]
    need(out==expected and bytes(rebuilt)==after,"repair_only_type")
    return changed

def material_packet(root,known,plan,project,mt,tt,configs,folder):
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    shaders={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(shaders)==11,"material_scope")
    maps,bad,aliases=link.target_maps(((mt,{21,48}),(tt,{28})),mats|shaders|set(configs))
    paths=probe.file_index(project,{maps[k][0] for k in mats|shaders if k in maps and k not in bad and k not in aliases})
    texmaps={k[1:]:(v["guid"],v["fileId"]) for k,v in configs.items()}
    sh=[];ms=[];counts=Counter();builtin,_=builtin_maps(mt,{k for k in shaders if k not in maps or k in bad})
    for key in sorted(shaders):
        if key not in maps or key in bad or key in aliases:counts["shader_non_native_trace"]+=1;continue
        g,fid=maps[key];path,meta=paths[g]
        need(fid==4800000 and path.suffix.lower()==".shader" and meta.count("\nShaderImporter:")==1,"material_shader_native_identity")
        q=dict(index=len(sh),guid=g,fileId=fid);q.update(pin_file(folder,"shader",q["index"],path,".shader"));sh.append(q)
    need(len(sh)==8,"material_shader_scope")
    linked=set()
    for key,t,ext in payload.source_trees(root,known,mats):
        if key not in maps or key in bad or key in aliases:counts["material_non_native_trace"]+=1;continue
        need(t is not None,"material_source_tree")
        g,fid=maps[key];path,meta=paths[g]
        need(fid==2100000 and path.suffix.lower()==".mat" and meta.count("\nNativeFormatImporter:")==1,"material_native_identity")
        doc=strict_mapping(probe.document(path,fid,21));need(set(doc)=={"Material"},"material_native_document")
        before=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);after=normalize_texenvs(doc["Material"]["m_SavedProperties"]["m_TexEnvs"],exported=True)
        slots=[];same=set(before)==set(after)
        for name,((fileid,pathid),uv) in sorted(before.items()):
            need(uv is not None and len(uv)==4 and all(math.isfinite(x) for x in uv),"material_source_uv")
            if pathid==0:
                need(fileid==0,"material_source_null");index=-1;counts["null_slots"]+=1
            else:
                target=resolve_pointer(key[1],ext,dict(m_FileID=fileid,m_PathID=pathid))
                need(target is not None and (28,*target) in configs,"material_source_texture")
                index=configs[(28,*target)]["index"];linked.add(index);counts["nonnull_slots"]+=1
            if name not in after:same=False
            else:
                state,_=classify_slot(before[name],after[name],key[1],g,lambda owner,p:resolve_pointer(owner,ext,p),texmaps,probe.uv_equal)
                same=same and state in ("exact_null","exact_nonnull")
            need(name in after and state in ("exact_null","exact_nonnull"),"repair_exact_source_slot")
            kind=after[name][0][2]
            need(kind==0 if index<0 else kind in (2,3),"repair_pointer_type")
            counts["source_pointer_type_"+str(kind)]+=1
            slots.append(dict(name=name,textureIndex=index,uv=list(uv),pointerType=kind))
        counts["slots"]+=len(slots);counts["export_slots_exact_materials"]+=int(same)
        need(same,"repair_exact_export_slots")
        sp=doc["Material"]["m_Shader"];sk=resolve_pointer(key[1],ext,t["m_Shader"])
        typed=(48,*sk) if sk else None
        need(typed in shaders,"repair_shader_source")
        if typed in maps and typed not in aliases and typed not in bad:
            sg,sf=maps[typed];need(sp["guid"]==sg and sp["fileID"]==sf,"repair_shader_pointer")
        else:
            v=builtin.get(typed);need(v is not None and builtin_yaml(sp)==v,"repair_shader_builtin")
            sg,sf,_=v
        q=dict(index=len(ms),guid=g,fileId=fid,exportSlotsExact=same,slots=slots,shaderGuid=sg,shaderFileId=sf)
        q.update(pin_file(folder,"material",q["index"],path,".mat"));ms.append(q)
    need(len(ms)==201 and counts["material_non_native_trace"]==2 and len(linked)==507 and counts["slots"]==counts["nonnull_slots"]+counts["null_slots"],"material_scope_partition")
    need(len({q["guid"] for q in [*sh,*ms,*configs.values()]})==len(sh)+len(ms)+len(configs),"material_guid_alias")
    return ms,sh,dict(counts)

def stage(a,out):
    j=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-native-texture-material-join-actual-47496972298.json").read_text())["observed"]
    t=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-export-native-material-fresh-type2-actual-47474495643.json").read_text())
    k=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-export-native-material-invalid-keyword-actual-47476326404.json").read_text())
    need(j["all_507_same_instance_native_mips_sampler_identity_exact"] is True and j["materialNonNullExact"]==0 and j["materialNonNullExpected"]==602 and t["private_type_only_candidate_links_exact"] is True and t["repairNonnullMatches"]==64 and k["full_post_import_saved_numeric_and_keyword_gate_verified"] is True,"repair_prior")
    n=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-native-texture-readback-retry-actual-47492710300.json").read_text())["observed"]
    b=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-original-bc7-admission-actual-47495317555.json").read_text())["observed"]
    need(n["textureReadbacks"]==506 and n["payloadBytes"]==697630600 and n["payloadMipExtents"]==5468 and b["original_bc7_native_mips_sampler_identity_usage_exact"] is True and b["payloadBytes"]==1398128 and b["payloadMipExtents"]==11,"material_prior_receipts")
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["source_targets"]==839 and prior["prior_selected_630_graph_exact"] is True,"expanded_native_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"];need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"expanded_native_instance")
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
        if key not in maps or key in aliases or key in bad:states["source_trace_unproved"]+=1;continue
        g,fid=maps[key]
        try:
            path,meta=paths[g]
            need(fid==2800000 and kinds[key]==3 and path.suffix.lower()==".png" and meta.count("\nTextureImporter:")==1,"expanded_native_identity")
            if row["rec"] is None:
                sizes=bc7_layout(exceptional_descriptor(t));need(row["bytes"]==sum(sizes),"bc7_chain_extent")
                q=native.sampler(t);q.update(index=0,width=1024,height=1024,depth=1,mips=11,format=25,srgb=False,isArray=False,rawBytes=sum(sizes))
                exceptions.append(key)
            else:q=draw.texture_config(t,row["rec"],0)
            q.update(guid=g,fileId=fid,name=t["m_Name"],sourceUsage=t.get("m_LightmapFormat"))
            need(type(q["sourceUsage"]) is int and 0<=q["sourceUsage"]<=255,"material_usage_field")
            configs[key]=q;states["native_candidate"]+=1
        except (KeyError,ValueError,TypeError,OverflowError,AttributeError):states["sampler_or_identity_unproved"]+=1
    need(sum(states.values())==507 and len(configs)==507 and len(exceptions)==1,"expanded_native_candidate_partition")
    need(len({q["guid"] for q in configs.values()})==len(configs),"expanded_native_guid_alias")
    folder=p/"expanded-native-join";folder.mkdir(mode=0o700)
    order={k:i for i,k in enumerate(sorted(configs))}
    need(len(exceptions)==1,"bc7_unique_exception")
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
    cfg=sorted(configs.values(),key=lambda q:q["index"])
    need(len(cfg)==len(configs) and all("rawSha" in q for q in cfg),"expanded_native_raw_population")
    total=sum(q["rawBytes"] for q in cfg);ext=sum(q["mips"] for q in cfg)
    need(total==699028728 and ext==5479,"expanded_native_packet_budget")
    out["phase"]="material_source_link_packet"
    ms,sh,mc=material_packet(root,known,plan,project,mt,tt,configs,folder)
    packet=dict(schema=1,textures=cfg,rawBytes=total,mipExtents=ext,materials=ms,shaders=sh,sourceMaterialCount=203,materialSlotCount=mc["slots"])
    (folder/"texture-join-plan.json").write_text(json.dumps(packet,allow_nan=False,separators=(",",":")),encoding="utf-8")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"expanded_native_source_hash")
    out.update(status="STAGED_EXPANDED_MATERIAL_POINTER_REPAIR",phase="complete",source_unchanged=True,source_texture_count=507,source_texture_states=dict(states),native_candidate_count=len(cfg),native_candidate_bytes=total,native_candidate_mip_extents=ext,source_usage_counts=dict(Counter(str(q["sourceUsage"]) for q in cfg)),material_count=len(ms),shader_identity_files=len(sh),material_counts=mc,source_usage_equivalence_verified=False,actual_native_import_verified=False)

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
    need(independent_counts(r,plan) and 0<=r["usageReadbacks"]<=r["loadedReadbacks"] and 0<=r["usageAfterSave"]<=r["usageSetAttempted"]<=r["attempted"],"expanded_native_editor_partition")
    full=r["phase"]=="complete" and r["attempted"]==r["textureAssets"]==r["textureReadbacks"]==r["textureIdentityReadbacks"]==r["samplerReadbacks"]==r["nameReadbacks"]==r["loadedReadbacks"]==r["guidPathReadbacks"]==r["payloadReadbacks"]==r["independentSamplerReadbacks"]==len(plan["textures"]) and r["textureBytes"]==r["payloadBytes"]==plan["rawBytes"] and r["mipExtents"]==r["payloadMipExtents"]==plan["mipExtents"]
    need(len(plan["materials"])==stage["material_count"]==201 and len(plan["shaders"])==stage["shader_identity_files"]==8 and plan["materialSlotCount"]==stage["material_counts"]["slots"],"material_plan_partition")
    for kind,suffix,rows in (("shader",".shader",plan["shaders"]),("material",".mat",plan["materials"])):
        for q in rows:
            for ext,field in ((suffix,"assetSha"),(suffix+".meta","metaSha")):
                need(zip2.fingerprint(folder/("%s-%03d%s"%(kind,q["index"],ext)))[1]==q[field],"material_packet_drift")
    mfields="shaderFilesImported shaderFileFailures materialAttempted materialLoaded materialIdentityExact materialAllSlotsExact materialAllSlotsAndIdentityExact materialExportSlotsExact materialFailed materialSlotsExpected materialSlotsObserved materialSlotsMissing materialSlotsExtra materialSlotsDuplicate materialPointerExact materialUvExact materialBothExact materialNonNullExpected materialNonNullExact materialNullExpected materialNullExact materialNonNullAdmittedTargetExact".split()
    for k in mfields:
        need(type(r[k]) is int and r[k]>=0,"material_editor_counts");out[k]=r[k]
    need(0<=r["materialAllSlotsAndIdentityExact"]<=r["materialAllSlotsExact"]<=r["materialLoaded"]<=r["materialAttempted"]<=201 and r["materialIdentityExact"]<=r["materialLoaded"] and r["materialFailed"]<=r["materialAttempted"] and r["materialExportSlotsExact"]<=r["materialAttempted"] and r["shaderFilesImported"]+r["shaderFileFailures"]<=8,"material_editor_counts")
    need(r["materialNonNullExpected"]+r["materialNullExpected"]==r["materialSlotsExpected"]<=plan["materialSlotCount"] and r["materialNonNullExact"]<=r["materialNonNullExpected"] and r["materialNullExact"]<=r["materialNullExpected"] and r["materialNonNullAdmittedTargetExact"]<=r["materialNonNullExact"] and r["materialPointerExact"]==r["materialNonNullExact"]+r["materialNullExact"] and r["materialBothExact"]<=min(r["materialPointerExact"],r["materialUvExact"])<=r["materialSlotsExpected"],"material_editor_slot_counts")
    for k in "canonicalTextures canonicalType2 canonicalType3 canonicalFailures sourceType2 sourceType3 repairPatchedSlots repairInputsWritten repairFreshPaths materialMetaExact materialShaderExact materialPostTextDocuments".split():
        need(type(r[k]) is int and r[k]>=0,"repair_editor_count");out[k]=r[k]
    need(r["canonicalTextures"]==r["canonicalType2"]+r["canonicalType3"]<=507 and r["repairInputsWritten"]<=r["repairFreshPaths"]<=201 and r["materialMetaExact"]<=r["materialLoaded"] and r["materialShaderExact"]<=r["materialLoaded"],"repair_editor_count")
    changes=0;inputs=0;post=Counter()
    for m in plan["materials"]:
        src=folder/("material-%03d.mat"%m["index"]);dst=folder/"repaired-input"/src.name
        if not dst.is_file():continue
        expected=Counter((plan["textures"][s["textureIndex"]]["guid"],plan["textures"][s["textureIndex"]]["fileId"],s["pointerType"]) for s in m["slots"] if s["textureIndex"]>=0)
        changes+=only_pointer_kind_changes(src.read_bytes(),dst.read_bytes(),expected);inputs+=1
        snap=folder/"post-text"/src.name
        if not snap.is_file():continue
        post["documents"]+=1
        # Compare exported source-authenticated saved values against actual
        # editor reserialized values. Keep keyword drift separately classified.
        try:
            before=strict_mapping(probe.document(src,m["fileId"],21))["Material"]
            after=strict_mapping(probe.document(snap,m["fileId"],21))["Material"]
            post["numeric_exact"]+=int(normalize_numeric(before,exported=True)==normalize_numeric(after,exported=True))
            _,_,bv,bi=keyword_state(before);_,_,av,ai=keyword_state(after)
            post["valid_exact"]+=int(bv==av);post["invalid_exact"]+=int(bi==ai)
            post["invalid_missing"]+=len(set(bi)-set(ai));post["invalid_extra"]+=len(set(ai)-set(bi))
            repaired=strict_mapping(probe.document(dst,m["fileId"],21))["Material"]
            bs=normalize_texenvs(repaired["m_SavedProperties"]["m_TexEnvs"],exported=True);az=normalize_texenvs(after["m_SavedProperties"]["m_TexEnvs"],exported=True)
            post["texenv_expected"]+=len(bs)
            exact=set(bs)==set(az)
            for n,(ptr,uv) in bs.items():
                ok=n in az and az[n][0]==ptr and probe.uv_equal(uv,az[n][1])
                post["texenv_exact"]+=int(ok);exact=exact and ok
            post["texenv_materials_exact"]+=int(exact)
        except (ValueError,KeyError,TypeError,OverflowError):post["values_unproved"]+=1
    need(inputs==r["repairInputsWritten"]==201 and changes==r["repairPatchedSlots"] and r["repairInputOnlyTypeChanged"] is True and r["canonicalTextures"]==507,"repair_packet_partition")
    need(post["documents"]==r["materialPostTextDocuments"],"repair_packet_partition")
    out.update(repair_input_only_type_changed=True,post_text_counts=dict(post),post_text_saved_texture_links_exact=post["texenv_materials_exact"]==201 and post["texenv_exact"]==1428,post_text_saved_numeric_and_keyword_values_exact=post["numeric_exact"]==post["valid_exact"]==post["invalid_exact"]==201,actual_all_material_shader_identities_exact=r["materialShaderExact"]==201)
    usage_full=r["usageReadbacks"]==507
    links_full=r["phase"]=="complete" and r["materialAttempted"]==r["materialAllSlotsAndIdentityExact"]==201 and r["materialBothExact"]==plan["materialSlotCount"] and r["materialNonNullAdmittedTargetExact"]==stage["material_counts"]["nonnull_slots"] and r["materialFailed"]==r["materialSlotsMissing"]==r["materialSlotsExtra"]==r["materialSlotsDuplicate"]==0
    out.update(status="OBSERVED_EXPANDED_MATERIAL_POINTER_REPAIR",phase="complete",editor_phase=r["phase"],source_packet_unchanged=True,native_candidate_count=507,all_507_same_instance_native_mips_sampler_identity_exact=full,all_507_source_usage_metadata_exact=usage_full,material_packet_unchanged=r["materialPacketUnchanged"] is True,all_201_native_material_saved_texture_links_and_uv_exact=links_full,actual_material_texture_links_verified=links_full and full,actual_original_shader_program_equivalence_verified=False,builtin_materials_not_admitted=2,actual_android_rendering_verified=False)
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
    def test_exact_type_change(self):
        g="a"*32
        a=("  m_Texture: {fileID: 2800000, guid: "+g+", type: 3}\n  value: 3\n").encode()
        b=a.replace(b"type: 3",b"type: 2")
        self.assertEqual(only_pointer_kind_changes(a,b,Counter({(g,2800000,3):1})),1)
        with self.assertRaises(ValueError):only_pointer_kind_changes(a,b.replace(b"value: 3",b"value: 2"),Counter({(g,2800000,3):1}))

    def test_slot_partition(self):
        self.assertEqual(sum(bc7_layout(dict(m_TextureFormat=25,m_ColorSpace=0,m_LightmapFormat=3,m_TextureDimension=2,m_ImageCount=1,m_MipsStripped=0,m_Width=1024,m_Height=1024,m_MipCount=11,m_CompleteImageSize=1398128))),1398128)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"input.mat";src.write_bytes(b"synthetic");Path(str(src)+".meta").write_bytes(b"meta")
            q=pin_file(p,"material",0,src,".mat")
            self.assertEqual(q["assetSha"],hashlib.sha256(b"synthetic").hexdigest())
            with self.assertRaises(ValueError):pin_file(p,"material",0,src,".mat")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--zip2",type=Path);ap.add_argument("--run-id")
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_NATIVE_TEXTURE_ADMISSION",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/("native-material-"+a.mode+"-private.log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):{"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("expanded_native_prior","expanded_native_instance","expanded_native_texture_scope","expanded_native_texture_extent","expanded_native_candidate_partition","expanded_native_guid_alias","expanded_native_raw_extent","expanded_native_raw_population","expanded_native_packet_budget","expanded_native_source_hash","expanded_native_stage_receipt","expanded_native_editor_guard","expanded_native_packet_drift","expanded_native_plan_drift","expanded_native_editor_counts","expanded_native_editor_partition","material_prior_receipts","material_scope","material_scope_partition","material_shader_scope","material_shader_native_identity","material_native_identity","material_native_document","material_packet_file","material_source_tree","material_source_uv","material_source_null","material_source_texture","material_usage_field","material_guid_alias","material_plan_partition","material_packet_drift","material_editor_counts","material_editor_slot_counts","repair_prior","repair_exact_source_slot","repair_pointer_type","repair_exact_export_slots","repair_shader_source","repair_shader_pointer","repair_shader_builtin","repair_extent","repair_pointer_population","repair_pointer_identity","repair_only_type","repair_editor_count","repair_packet_partition","bc7_chain_extent","bc7_unique_exception"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_EXPANDED_MATERIAL_POINTER_REPAIR "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
