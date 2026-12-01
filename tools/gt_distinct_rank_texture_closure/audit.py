"""Exact three linked textures of the already admitted distinct active rank.

Acquire only actual referenced stream providers before one genuine export.
Authenticate typed inline/stream bytes, no UnityPy implicit resource lookup.
Keep source payload extent, source BC mip layout/decode and export top-mip
parity separate. This does not repeat recovered shader assembly or install.
"""
from __future__ import annotations
import argparse,contextlib,hashlib,json,os,re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_active_rank_recovery import audit as prior
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_top_resource_closure import probe as resources,prestage,texture_observation as semantics
from tools.gt_top_engine_cohort_payload import mip_census
from tools.gt_original_light_hierarchy.audit import Graph,Unresolved
from scripts import t3_original_renderer_shader_impact as original
from scripts import gt_original_921_all_variants as variants
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_particle108_local_texture_document as native
from scripts import gt_zip2_payloads as zip2
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.b21_scene_lightmap_links import PIN
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_stage_zip2_owners import fingerprint

STATUS_PRE="OBSERVED_DISTINCT_RANK_THREE_SOURCE_TEXTURE_DEPENDENCIES"
STATUS_POST="OBSERVED_DISTINCT_RANK_SOURCE_TEXTURE_AND_EXPORT_TOP_MIP_CONTRACT"
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46540511981.json")
need=active.need
FALSE=dict(prior.FALSE,texture_full_mip_import_or_gpu_verified=False,
           original_shader_program_installed=False,white_mesh_repair_verified=False,
           native_source_payload_published=False)
SAFE={"prior_candidate_receipt","source_shader_profile","source_slot_population","source_owner_outside_stage","source_owner_SHA",
      "source_graph_population","source_material_population","texture_slot_population","texture_target_class","texture_target_alias",
      "inline_payload_type","inline_payload_extent","invalid_typed_resource_descriptor","invalid_resource_extent",
      "ambiguous_empty_resource_extent","invalid_resource_path","invalid_resource_basename","invalid_source_texture_metadata",
      "source_complete_image_size_mismatch","source_mip_chain_extent_mismatch","unsupported_source_mip_descriptor",
      "source_mip_extent_budget","selected_dependency_not_in_pinned_manifest","selected_dependency_budget_exceeded",
      "insufficient_private_disk_for_selected_dependency","existing_selected_dependency_not_original",
      "selected_dependency_sparse_checkout_cli_error","selected_dependency_sparse_checkout_auth_error",
      "selected_dependency_sparse_checkout_disk_error","selected_dependency_sparse_checkout_fetch_error",
      "selected_dependency_sparse_checkout_other_error","private_dependency_checkout_cleanup_failed",
      "staged_dependency_not_original","zip2_reconstructed_file_sha256_mismatch","zip2_plain_file_missing_or_wrong_size",
      "zip2_split_parts_missing_duplicate_or_extra","zip2_split_part_size_mismatch","texture_stream_provider_not_pinned",
      "missing_or_oversize_inline_texture","ambiguous_inline_stream_texture","unsupported_texture_stream_path",
      "invalid_texture_stream_descriptor","unsupported_inline_texture_payload","invalid_pinned_pixel_byte_range",
      "pinned_pixel_provider_size_mismatch","pinned_pixel_provider_SHA_mismatch","pinned_pixel_provider_truncated",
      "pinned_pixel_range_capture_mismatch","pixel_manifest_git_blob_mismatch","pixel_manifest_schema_mismatch",
      "pixel_manifest_provider_ambiguous","pixel_manifest_provider_pin_invalid","pixel_manifest_provider_missing",
      "texture_decoder_version_mismatch","unproven_original_texture_top_mip","unsupported_decoded_texture_image",
      "decoded_original_top_mip_size_mismatch","texture_importer_identity_unproved","unsupported_export_texture_storage",
      "local_texture_unsupported_usage","local_texture_unsupported_platform_blob","local_texture_unsupported_format",
      "local_texture_invalid_descriptor","local_export_payload_length_mismatch","local_export_payload_hex_mismatch",
      "local_export_stream_not_authenticated","source_texture_payload_changed","source_selected_graph_drift",
      "source_selected_target_drift","source_selected_material_values_drift","texture_pointer_drift",
      "texture_source_trace_unavailable","texture_UV_transform_drift","null_texture_pointer_drift","local_texture_pointer_drift",
      "export_texture_missing","private_plan_population","private_plan_scope","no_decoded_source_top_mip"}
def classify(e):return str(e) if str(e) in SAFE else "private_"+type(e).__name__
def history():
    d=json.loads(HISTORY.read_text());r=d["actual_report"]
    need(d["run"]==46540511981 and d["head"]=="c11837d934d790ff46adf7ba02e18aee77453688"
         and r["status"]==candidate.STATUS and r["private_export_rollback_exact"] is True
         and r["material_values_exact"] is True and r["texture_observations"]["all_saved_texture_edges_and_uv_exact"] is True
         and r["texture_observations"]["unique_linked_texture2d"]==3
         and all(t["status"]=="UNPROVEN" for t in r["texture_observations"]["top_mip_observations"])
         and r["offline_exact_source_keyword_entries_compiled"]==66,"prior_candidate_receipt")
    return r

class SelectedSource(prestage.Source):
    # No new serialized owner may be introduced to the admitted graph.
    # Only authenticated original stream acquisition through reviewed helper.
    def file(self,owner):return resources.Source.file(self,owner)

def source_choice(a):
    import UnityPy
    p={};counts={}
    report=original.load_original(a.original,a.manifest,private_slot_counts=counts,private_source_graph=p)
    shader=variants.select_scene_shader(counts,report,"vegetation",get_tree=variants.authenticated_shader_reader(a.original))
    pins=dict(PIN);pins.update({k:SHADER_OWNERS[k] for k in (*original.SHADER_OWNERS_SELECTED,"globalgamemanagers.assets")})
    cache={}
    def load(owner):
        # Match the source-admission boundary used by the prior exact gate.
        need(owner in pins,"mesh_owner_not_in_authenticated_stage")
        if owner not in cache:
            path=a.original/"Raft_Data"/owner
            need(path.is_file() and not path.is_symlink() and fingerprint(path)==pins[owner],"source_owner_SHA")
            cache[owner]=UnityPy.load(str(path)).file
        return cache[owner]
    selected=[];activity=Counter();blocked=Counter()
    edges=[e for e in p["edges"] if p["materials"].get(e[3])==shader]
    need(len(edges)==121,"source_slot_population")
    for scene in PIN:
        rows=[e for e in edges if e[0]==scene]
        if not rows:continue
        file=load(scene);g=Graph(list(file.objects.values()));ext=[x.path for x in file.externals]
        for _,rid,cls,mat in rows:
            status,owner=active.context(g,rid);activity[status]+=1
            if status!="active" or cls!="MeshRenderer":continue
            try:keys=active.mesh_source(g,scene,owner,rid,mat,ext,load)
            except (Unresolved,ValueError,TypeError,KeyError,AttributeError,IndexError) as e:
                blocked[str(e) if str(e)=="mesh_owner_not_in_authenticated_stage" else "other"]+=1;continue
            selected.append(keys)
        cache.pop(scene,None)
    need(activity=={"active":92,"hierarchy_inactive":29} and blocked=={"mesh_owner_not_in_authenticated_stage":90}
         and len(selected)==2 and len({k[2] for k in selected})==len({k[3] for k in selected})==1,"source_graph_population")
    mat=selected[0][2][1:];return shader,selected,mat,p["material_trees"][mat]

def texture_targets(source,mat,tree):
    slots=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);targets={}
    need(len(slots)==4 and sum(v[0][1]==0 for v in slots.values())==1,"texture_slot_population")
    for name,((fid,pid),uv) in sorted(slots.items()):
        if not pid:continue
        key=source.resolve(mat[0],dict(m_FileID=fid,m_PathID=pid))
        need(key is not None and key not in targets,"texture_target_alias")
        source.obj(key,"Texture2D")
        targets[key]=name
    need(len(targets)==3,"texture_target_class")
    return targets

def source_adapter(tree,reader):
    # The typetree, not a UnityPy texture that can resolve external files,
    # provides the exact inline bytes and explicit serialized descriptor.
    raw=tree.get("image data")
    need(type(raw) in (bytes,bytearray,list,tuple),"inline_payload_type")
    need(len(raw)<=pixels.MAX_PAYLOAD and (type(raw) not in (list,tuple) or all(type(v) is int and 0<=v<=255 for v in raw)),"inline_payload_extent")
    stream=tree.get("m_StreamData")
    if stream is None:
        stream=dict(path="",offset=0,size=0)
    need(type(stream) is dict,"invalid_typed_resource_descriptor")
    name=prestage.stream_name(stream.get("path"),stream.get("offset"),stream.get("size"))
    fields=("m_Width","m_Height","m_TextureDimension","m_ImageCount","m_MipCount","m_TextureFormat")
    need(all(type(tree.get(k)) is int for k in fields),"invalid_source_texture_metadata")
    obj=SimpleNamespace(**{k:tree[k] for k in fields},m_MipsStripped=tree.get("m_MipsStripped",0),
                       m_PlatformBlob=tree.get("m_PlatformBlob"),object_reader=reader,
                       image_data=bytes(raw),m_StreamData=SimpleNamespace(**{k:stream[k] for k in ("path","offset","size")}))
    return obj,name

def payload(a,source,key,*,acquire=False):
    obj=source.obj(key,"Texture2D")
    tree=obj.read_typetree(check_read=False);tex,name=source_adapter(tree,obj)
    if name:
        rec=source.records.get(prestage.exact_rel(name))
        need(rec is not None and tex.m_StreamData.offset+tex.m_StreamData.size<=rec[1],"invalid_pinned_pixel_byte_range")
        if acquire:source.acquire(name)
    raw,kind=pixels.exact_payload(tex,a.original/"Raft_Data",a.manifest)
    need(tree.get("m_CompleteImageSize")==len(raw),"source_complete_image_size_mismatch")
    return tree,tex,raw,kind

def source_mip_observation(tree,raw):
    fmt=tree["m_TextureFormat"];w=tree["m_Width"];h=tree["m_Height"];m=tree["m_MipCount"]
    if fmt not in mip_census.FORMATS:return dict(status="codec_layout_not_admitted")
    if tree.get("m_MipsStripped",0) not in (0,None):return dict(status="stripped_mips_not_admitted")
    rows=mip_census.layout(w,h,m,fmt)
    return dict(status="OBSERVED_BC_CHAIN",**mip_census.observe(raw,rows,fmt))

def private_scope(a):
    need(not a.plan.exists() and not any(p.is_symlink() for p in (a.plan,*a.plan.parents))
         and not a.plan.resolve().is_relative_to(a.original.resolve()) and a.plan!=a.out,"private_plan_scope")

def prepare(a,out):
    history();private_scope(a)
    out["phase"]="authenticate_source_only_selected_graphs"
    sh,selected,mat,tree=source_choice(a);source=SelectedSource(a)
    targets=texture_targets(source,mat,tree)
    plan=[];obs=[]
    out.update(source_selected_graphs=2,source_distinct_meshes=1,source_distinct_materials=1,source_texture_targets=3)
    out["phase"]="exact_referenced_source_payload_acquisition"
    for i,key in enumerate(sorted(targets)):
        r=dict(target_index=i,status="UNPROVEN",phase="source_payload_acquisition")
        item=dict(key=list(key),index=i,payload_sha256=None,decoded=False)
        try:
            tree,tex,raw,kind=payload(a,source,key,acquire=True)
            item["payload_sha256"]=hashlib.sha256(raw).hexdigest()
            r.update(source_payload_bytes=len(raw),source_storage=kind,source_payload_authenticated=True,
                     source_format=tree["m_TextureFormat"],source_declared_mip_count=tree["m_MipCount"])
            r["phase"]="source_mip_chain"
            try:r["mip_chain"]=source_mip_observation(tree,raw)
            except Exception as e:r["mip_chain"]=dict(status="UNPROVEN",reason=classify(e))
            r["phase"]="source_top_mip_decode"
            img=pixels.decode_payload(tex,raw)
            need(img.width*img.height>0,"no_decoded_source_top_mip")
            r.update(status="SOURCE_TOP_MIP_DECODED",decoded_top_mip_pixels=img.width*img.height,phase="complete")
            item["decoded"]=True
        except Exception as e:r["reason"]=classify(e)
        plan.append(item);obs.append(r)
    out.update(source_texture_observations=obs,source_payloads_authenticated=sum(x["payload_sha256"] is not None for x in plan),
               source_top_mips_decoded=sum(x["decoded"] for x in plan),additional_provider_count=len(source.staged),
               additional_provider_bytes=source.total,source_only_acquisition=True)
    packet=dict(schema=1,shader=list(sh),selected=[[list(v) for v in row] for row in selected],
                material=list(mat),targets=plan)
    with a.plan.open("x",encoding="utf8") as f:json.dump(packet,f)
    out.update(status=STATUS_PRE,phase="complete")

def verify(a,out):
    history()
    pre=json.loads(a.pre_receipt.read_text());plan=json.loads(a.plan.read_text())
    need(pre["status"]==STATUS_PRE and plan["schema"]==1 and len(plan["targets"])==3
         and len({tuple(r["key"]) for r in plan["targets"]})==3,"private_plan_population")
    out["phase"]="reauthenticate_same_export_two_active_graphs"
    sh,selected,load,tx=prior.selected_graphs(a,prior.history(),out)
    expected={tuple(tuple(v) for v in row) for row in plan["selected"]}
    need(tuple(plan["shader"])==sh and {c["source_keys"] for c in selected}==expected,"source_selected_graph_drift")
    # New source streams must not alter the original selected graph.
    c=selected[0];mk=c["export_keys"][2];mat=c["source_keys"][2][1:];tree=c["material"]
    need(tuple(plan["material"])==mat,"source_selected_graph_drift")
    source=SelectedSource(a);targets=texture_targets(source,mat,tree)
    need(set(targets)=={tuple(r["key"]) for r in plan["targets"]},"source_selected_target_drift")
    idx=resources.file_index(a.project,{mk[0]})
    exp=candidate.typed_material(resources.document(idx[mk[0]][0],mk[1],21))
    values=candidate.value_observations(tree,exp)
    need(all(v["status"]=="MATCH" for v in values.values()),"source_selected_material_values_drift")
    before=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);after=normalize_texenvs(exp["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(set(before)==set(after) and len(before)==4,"texture_slot_population")
    linked={}
    for name in sorted(before):
        target=resources.check_texture_slot(before[name],after[name],mat[0],mk[0],source.resolve,tx)
        if target is None:continue
        key,ptr,kind=target;need(key not in linked,"texture_target_alias");linked[key]=(ptr,kind)
    need(set(linked)==set(targets),"source_selected_target_drift")
    files=resources.file_index(a.project,{v[0][0] for v in linked.values()})
    rows=[]
    out.update(typed_material_values_exact=True,texture_edges_and_uv_exact=4,source_preexport_dependency_receipt_verified=True)
    out["phase"]="source_to_same_export_texture_payload"
    for item in plan["targets"]:
        key=tuple(item["key"]);r=dict(target_index=item["index"],status="UNPROVEN",phase="source_payload_reauthentication")
        try:
            need(item["payload_sha256"] is not None,"no_decoded_source_top_mip")
            tree,tex,raw,storage=payload(a,source,key,acquire=False)
            need(hashlib.sha256(raw).hexdigest()==item["payload_sha256"],"source_texture_payload_changed")
            r.update(source_payload_reauthenticated=True,source_payload_bytes=len(raw),source_storage=storage)
            r["phase"]="source_top_mip_decode";before_image=pixels.decode_payload(tex,raw)
            ptr,kind=linked[key];need(ptr[0] in files,"export_texture_missing")
            path,meta=files[ptr[0]]
            r["phase"]="same_export_texture_decode"
            if kind==3 and path.suffix.lower()==".png":
                need(ptr[1]==2800000 and len(re.findall(r"(?m)^TextureImporter:[ \t]*$",meta))==1,"texture_importer_identity_unproved")
                after_image=pixels.read_export_png(path);r["export_storage"]="png"
            elif kind in (0,2,3) and path.suffix.lower() in (".asset",".mat",".unity",".prefab"):
                after_image,_=native.decode_export_body(resources.document(path,ptr[1],28));r["export_storage"]="native"
            else:raise ValueError("unsupported_export_texture_storage")
            r["phase"]="coordinate_pixel_comparison";p=pixels.compare_pixels(before_image,after_image)
            sem=semantics.semantic_observation(tree,before_image,after_image,p)
            r.update(status="RAW_MATCH" if p["rgba8_samples_equal"] else "DECLARED_TRANSFORM_MATCH" if sem["source_declared_transform_match"] else "MISMATCH",
                     phase="complete",pixels_compared=p["pixel_coordinates_compared"],dimensions_match=p["dimensions_match"],
                     rgb_mismatch_pixels=p["rgb_mismatch_pixels"],alpha_mismatch_pixels=p["alpha_mismatch_pixels"],
                     declared_transform_tested=sem["source_declared_transform_tested"],declared_transform_match=sem["source_declared_transform_match"])
        except Exception as e:r["reason"]=classify(e)
        rows.append(r)
    out.update(status=STATUS_POST,phase="complete",texture_observations=rows,
               original_texture_source_payloads_reauthenticated=sum(r.get("source_payload_reauthenticated") is True for r in rows),
               exact_or_source_declared_top_mips=sum(r["status"] in ("RAW_MATCH","DECLARED_TRANSFORM_MATCH") for r in rows),
               all_three_top_mips_match=all(r["status"] in ("RAW_MATCH","DECLARED_TRANSFORM_MATCH") for r in rows),
               extra_providers_after_export=0,source_texture_full_mip_chain_import_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("prepare","verify"))
    for k in ("original","manifest","plan","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("project","w1","b02","renderer-trace","pre-receipt"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()) and (a.project is None or not a.out.resolve().is_relative_to(a.project.resolve())),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="start",**FALSE)
    try:
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            if a.mode=="prepare":prepare(a,out)
            else:verify(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_reason=classify(e))
    with a.out.open("x",encoding="utf8") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print(("GT_DISTINCT_RANK_TEXTURE_PRESTAGE " if a.mode=="prepare" else "GT_DISTINCT_RANK_TEXTURE_CLOSURE ")+json.dumps(out,sort_keys=True))
    if a.mode=="prepare":return 0 if out["status"]==STATUS_PRE and out["source_top_mips_decoded"]>0 else 2
    return 0 if out["status"]==STATUS_POST else 2
if __name__=="__main__":raise SystemExit(main())
