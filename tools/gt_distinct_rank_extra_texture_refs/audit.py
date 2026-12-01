"""Classify the fifteen additional typed texture references from the shared export.

Fresh bounded export is required because its private files were disposed.
No replay of PNG pixel comparisons, mip decoding, geometry checks, Unity,
or replacement. Typed Material references require exact source PPtr/UV
lineage; other consumers remain unresolved until their own source proof.
"""
import argparse,contextlib,hashlib,json,re
from collections import Counter
from pathlib import Path
import yaml
from tools.gt_distinct_rank_shared_texture_export import audit as shared
from tools.gt_distinct_rank_integration_scope import audit as scope
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_shader_fanout import audit as fanout
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46596632615.json")
STATUS="OBSERVED_SHARED_TEXTURE_EXTRA_TYPED_REFERENCE_AUDIT"
need=shared.need
FIELDS={"m_Texture","texture","m_Textures","textures","m_RD","m_RenderData","m_SavedProperties","m_TexEnvs",
    "m_Atlas","m_AtlasTexture","m_SpriteAtlas","m_AlphaTexture","alphaTexture","m_SecondaryTextures",
    "secondaryTextures","m_Sprite","m_Material","m_Materials","m_Objects","m_ExternalObjects","externalObjects",
    "m_Lightmap","m_Lightmaps","m_LightmapColor","m_LightmapDir","m_ShadowMask","m_Cookies","m_Cookie",
    "m_First","m_Second","m_Preview","m_PreviewTexture","m_Icon","m_Icons","m_Texture2D","m_Sprites",
    "m_AtlasTextures","m_TextureArray","m_AtlasRenderDataMap","m_AtlasData","m_RenderDataMap"}

def history():
    shared.history()
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46596632615 and h["job"]==142467261976 and
        h["head"]=="fc60a53115a71b1a8d3f1dd799427b2d9cc85230" and
        h["conclusion"]==h["plan_guard_conclusion"]==h["runner_guard_conclusion"]==h["documentation_plan_guard_conclusion"]=="success" and
        r["status"]==shared.STATUS and r["source_export_membership_exact"] is True and
        r["exact_material_traces"]==14 and r["exact_texenv_slots"]==56 and
        r["distinct_joined_targets"]==r["all_top_mips_exact"]==42 and r["sampler_field_states"]=={"exact":252} and
        len(r["incoming_reference_observations"])==42 and
        sum(x.get("other_typed_pptrs",0) for x in r["incoming_reference_observations"])==15 and
        sum(not x["all_ascii_classified"] for x in r["incoming_reference_observations"])==12 and
        r["all_ascii_target_occurrences_classified"] is False and
        r["integration_install_performed"] is False,"prior_shared_receipt")
    return r

def srgb(meta):
    """Admit explicit root or nested mipmaps sRGBTexture; no defaults/aliases."""
    doc=yaml.load(meta,Loader=fanout.UniqueLoader)
    im=doc["TextureImporter"]
    found=[]
    if "sRGBTexture" in im:found.append(("root",im["sRGBTexture"]))
    m=im.get("mipmaps")
    if type(m) is dict and "sRGBTexture" in m:found.append(("mipmaps",m["sRGBTexture"]))
    if not found:return "absent",None
    if len(found)!=1:return "ambiguous",None
    place,value=found[0]
    return (place,int(value)) if value in ("0","1") else ("invalid",None)

def walk(node,guids):
    stack=[((),node)]
    while stack:
        path,v=stack.pop()
        if type(v) is list:
            stack.extend((path+(i,),x) for i,x in enumerate(v))
        elif type(v) is dict:
            g=v.get("guid")
            if type(g) is str and g.lower() in guids:
                try:
                    kind,key=fanout.pointer(v,"0"*32)
                    if kind=="importer" and key==(g.lower(),2800000):yield path,v,g.lower()
                except Exception:pass
            stack.extend((path+(k,),x) for k,x in v.items())

def slot_nodes(doc):
    """Find only actual Material.m_SavedProperties.m_TexEnvs.m_Texture nodes."""
    props=doc.get("Material",{}).get("m_SavedProperties",{}).get("m_TexEnvs",[])
    if type(props) is dict:items=list(props.items())
    elif type(props) is list:
        items=[]
        for row in props:
            if type(row) is dict and set(row)=={"m_First","m_Second"}:items.append((row["m_First"],row["m_Second"]))
            elif type(row) is dict and len(row)==1:items.extend(row.items())
            elif type(row) is list and len(row)==2:items.append(tuple(row))
            else:return {}
    else:return {}
    out={}
    for prop,entry in items:
        if type(prop) is str and type(entry) is dict and type(entry.get("m_Texture")) is dict:
            out[id(entry["m_Texture"])]=prop
    return out

def field_category(path,slot):
    if slot is not None:return "Material.TexEnv"
    known=[x for x in path if type(x) is str and x in FIELDS]
    return ".".join(known[-3:]) if known else "other_typed_field"

def docs_with_refs(raw,guids,pattern,is_meta):
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    if is_meta:
        d=yaml.load(text,Loader=fanout.UniqueLoader)
        refs=list(walk(d,guids))
        if refs:yield 0,0,None,d,refs
        return
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text))
    for i,h in enumerate(heads):
        body=text[h.end():heads[i+1].start() if i+1<len(heads) else len(text)]
        if not pattern.search(body.encode("utf8")):continue
        m=fanout.HEAD.fullmatch(h.group());need(m is not None,"yaml_header")
        cls,fid=int(m[1]),fanout.integer(m[2])
        d=yaml.load(body,Loader=fanout.UniqueLoader)
        refs=list(walk(d,guids))
        if refs:yield cls,fid,body,d,refs

def source_texenv(src,inv,owner,fid,body,prop,g,tx,linked):
    keys=inv.get((owner,fid),[])
    if len(keys)!=1:return "material_trace_missing_or_alias"
    sk=keys[0]
    try:
        t=src.obj(sk,"Material").read_typetree();ex=candidate.typed_material(body)
        before=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
        after=normalize_texenvs(ex["m_SavedProperties"]["m_TexEnvs"],exported=True)
        need(prop in before and prop in after,"source_texenv_absent")
        q=resources.check_texture_slot(before[prop],after[prop],sk[0],owner,src.resolve,tx)
        need(q is not None and q[0] in linked and q[1]==linked[q[0]]==(g,2800000) and q[2]==3,"source_texenv_drift")
        return "source_texenv_exact"
    except Exception:return "source_texenv_unproved"

def audit_refs(files,paths,approved,shared_docs,src,mt,tx,linked):
    guids=set(paths);pattern=re.compile(b"|".join(g.encode() for g in sorted(guids)),re.I)
    tokens={}
    for g in guids:
        for t in shared.guid_tokens(g):
            need(t not in tokens or tokens[t]==g,"binary_guid_alias")
            tokens[t]=g
    binary_pattern=re.compile(b"|".join(re.escape(t) for t in sorted(tokens)))
    inv=scope.reverse_trace(mt);rows=[];shared_counts=Counter();extras=set()
    total=0;ascii_total=0;typed_total=0;meta_total=0;unknown_ascii=0;binary=Counter();snapshot={}
    for p in sorted(files):
        raw=fanout.snapshot(p,shared.FILE_CAP);total+=len(raw);need(total<=shared.SCAN_CAP,"reference_scan_budget")
        snapshot[p]=hashlib.sha256(raw).digest()
        hits=Counter(m.group().decode("ascii").lower() for m in pattern.finditer(raw))
        is_yaml=raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML");is_meta=p.suffix==".meta"
        observed=Counter()
        if hits:
            for g in list(hits):
                if p==paths[g].with_name(paths[g].name+".meta"):
                    n=len(re.findall(rb"(?m)^guid:\s*"+g.encode()+rb"[ \t]*\r?$",raw))
                    need(n==1,"texture_meta_declaration");hits[g]-=1;meta_total+=1
            if is_yaml or is_meta:
                try:
                    owner=None if is_meta else fanout.registry.meta_identity(fanout.snapshot(p.with_name(p.name+".meta"),4*1024**2).decode("utf-8-sig"))[0]
                    for cls,fid,body,d,refs in docs_with_refs(raw,guids,pattern,is_meta):
                        slots=slot_nodes(d) if cls==21 else {}
                        for path,node,g in refs:
                            observed[g]+=1;prop=slots.get(id(node))
                            if cls==21 and prop is not None:
                                status=source_texenv(src,inv,owner,fid,body,prop,g,tx,linked)
                            else:status="source_consumer_trace_not_admitted"
                            if (owner,fid) in shared_docs and prop is not None and status=="source_texenv_exact":
                                shared_counts[p,g]+=1
                                continue
                            extras.add((p,g))
                            rows.append(dict(consumer_class=cls,field_category=field_category(path,prop),
                                source_status=status,metadata_consumer=is_meta))
                except Exception:binary["typed_yaml_parse_failures"]+=1
            ascii_total+=sum(hits.values());typed_total+=sum(observed.values())
            unknown_ascii+=sum(abs(hits[g]-observed[g]) for g in set(hits)|set(observed))
        if not is_yaml and not is_meta:
            cand={tokens[m.group()] for m in binary_pattern.finditer(raw)}
            if cand:
                binary["binary_guid_candidate_files"]+=1
                binary["binary_guid_candidate_target_file_pairs"]+=len(cand)
            if shared.serialized_header(raw):
                binary["standalone_serialized_files"]+=1
                try:
                    n,c,u=shared.binary_typed(raw,tokens)
                    binary["standalone_serialized_files_parsed"]+=1
                    binary["matching_external_guid_entries"]+=n
                    binary["typed_binary_target_pptrs"]+=c["exact_target_pptrs"]
                    binary["typed_binary_other_pathid_pptrs"]+=c["other_pathid_pptrs"]
                    binary["unreadable_binary_typetrees"]+=u
                except Exception:binary["standalone_serialized_parse_failures"]+=1
            elif cand:binary["opaque_binary_candidate_files"]+=1
            if raw.startswith((b"UnityFS",b"UnityRaw",b"UnityWeb")):binary["opaque_bundle_files"]+=1
    return dict(physical_files_scanned=len(files),physical_bytes_scanned=total,own_meta_declarations=meta_total,
        ascii_reference_occurrences=ascii_total,typed_importer_pptrs=typed_total,unclassified_ascii_occurrences=unknown_ascii,
        shared_source_texenv_occurrences=sum(shared_counts.values()),shared_source_texenv_plan_exact=shared_counts==approved,
        additional_typed_occurrences=len(rows),additional_target_file_pairs=len(extras),
        additional_distinct_targets=len({g for p,g in extras}),additional_consumer_observations=rows,
        additional_consumer_classes=dict(Counter(str(x["consumer_class"]) for x in rows)),
        additional_consumer_field_categories=dict(Counter(x["field_category"] for x in rows)),
        additional_consumer_source_status=dict(Counter(x["source_status"] for x in rows)),
        binary_reference_observations=dict(binary)),snapshot

def verify(a,out):
    history();pre=json.loads(a.pre_receipt.read_text());packet=json.loads(a.plan.read_text())
    need(pre["status"]==shared.PRE and pre["source_targets"]==42,"prestage_receipt")
    src,sh,mat,tree,rows,source_docs,targets,known,plans,recomputed=shared.population(a,acquire=False)
    need(packet==recomputed,"source_stage_identity")
    out["phase"]="same_export_exact_consumer_join"
    w,b,rt=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    exp.trace_contract.check(w,b,rt);mt=graph.trace_map(w,{21,48});tx=graph.trace_map(b,{28})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    files,_=fanout.registry.physical_entries(a.project/"Assets")
    docs=scope.shader_materials(a.project,files,sg)
    need(len(docs)==14,"material_census")
    linked,approved,mats,exact,errors=shared.identities(docs,src,sh,mt,tx,known,source_docs,targets)
    need(exact,"same_export_identity_join")
    idx=resources.file_index(a.project,{v[0] for v in linked.values()})
    need(len(idx)==42 and all(p.suffix.lower()==".png" for p,meta in idx.values()),"export_texture_storage")
    out.update(source_export_membership_exact=True,material_documents=14,distinct_joined_targets=42,exact_texenv_slots=56)
    out["phase"]="explicit_srgb_importer_schema"
    colors=[]
    for k in sorted(linked):
        t=src.obj(k,"Texture2D").read_typetree(check_read=False)
        place,value=srgb(idx[linked[k][0]][1]);expected=t.get("m_ColorSpace")
        colors.append(dict(location=place,explicit_value=value,source_color_space=expected if expected in (0,1) else None,
            exact=value is not None and expected in (0,1) and value==expected))
    out.update(importer_srgb_observations=colors,importer_srgb_locations=dict(Counter(x["location"] for x in colors)),
        importer_srgb_exact=sum(x["exact"] for x in colors),importer_srgb_unresolved=sum(x["explicit_value"] is None for x in colors))
    out["phase"]="typed_extra_reference_owners"
    report,snapshot=audit_refs(files,{g:p for g,(p,_) in idx.items()},approved,docs,src,mt,tx,linked)
    out.update(report)
    f2,_=fanout.registry.physical_entries(a.project/"Assets")
    same=f2==files and all(hashlib.sha256(fanout.snapshot(p,shared.FILE_CAP)).digest()==snapshot[p] for p in files)
    need(same,"audit_assets_changed")
    # Report actual census drift rather than force prior counts.
    out.update(status=STATUS,phase="complete",export_assets_unchanged_during_reference_audit=same,
        prior_extra_population_reproduced=report["shared_source_texenv_plan_exact"] and report["typed_importer_pptrs"]==57
          and report["additional_typed_occurrences"]==15 and report["additional_distinct_targets"]==12
          and report["unclassified_ascii_occurrences"]==0 and report["own_meta_declarations"]==42,
        all_additional_source_texenv_proved=report["additional_typed_occurrences"]>0 and
          report["additional_consumer_source_status"]=={"source_texenv_exact":report["additional_typed_occurrences"]},
        native_reference_plan_admitted=False,binary_or_runtime_reference_closure_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","out"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",png_pixel_comparison_replayed=False,mip_decode_replayed=False,
        geometry_payload_comparison_replayed=False,unity_executed=False,original_payload_exported=False,
        original_identifiers_exported=False,binary_or_runtime_reference_closure_verified=False,
        integration_install_performed=False,native_reference_plan_admitted=False,white_mesh_repair_verified=False,
        android_device=False,production=False,XAPK=False)
    safe={"prior_shared_receipt","prestage_receipt","source_stage_identity","shader_identity","material_census",
        "same_export_identity_join","export_texture_storage","binary_guid_alias","reference_scan_budget",
        "texture_meta_declaration","audit_assets_changed"}
    try:
        with (a.out.parent/"gt-extra-texture-private.log").open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            verify(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_DISTINCT_RANK_EXTRA_TEXTURE_REFS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
