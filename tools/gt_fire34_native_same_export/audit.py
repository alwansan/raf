"""Same actual export: exact Fire34 shader candidate AND original BC3 6 mips.

The full provider is sequentially hash-verified while retaining only the
selected range. No sparse fake provider and no original owner file rewrite.
All payloads and identities stay in runner private temporary paths.
"""
import argparse,json,os,re,shutil
from pathlib import Path
from tools.gt_fire34_source_export import audit as shader
from tools.gt_fire34_same_export import audit as same
from tools.gt_fire34_program_routes.audit import select_shader,need
from tools.gt_fire34_texture_payload import audit as payload
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import b05_verify_material_texenv_bindings as b05
from scripts import gt_native_texture_route_sampler as sampler
from scripts.gt_texture_route_payload import stream_fields
from scripts.gt_particle108_local_texture_document import strict_mapping

STATUS="OBSERVED_FIRE34_DISTINCT_SHADER_AND_EXACT_NATIVE_TEXTURE_EXPORT"
FIELDS=("m_Width","m_Height","m_TextureFormat","m_MipCount","m_ImageCount","m_TextureDimension","m_CompleteImageSize")
EXPECTED=(32,32,12,6,1,2,1392)
def patch(tool,source):
    dest=tool/"Source/AssetRipper.Export.UnityProjects"
    p=dest/"ProjectExporter.cs"
    a="\t\tList<IExportCollection> collections = CreateCollections(fileCollection);"
    prior="RaftGTFire34SourceExporter.Register(this, fileCollection, CreateCollection);"
    text=p.read_text(encoding="utf8")
    need(text.count(a)==1 and text.count(prior)==1 and
         text.count("RaftExportLineage.Capture(container, collections);")==1,"native_override_patch_anchor")
    c=dest/"RaftGTFire34NativeTextureExporter.cs"
    need(not c.exists(),"native_override_already_staged")
    c.write_bytes(source.read_bytes())
    p.write_text(text.replace(a,"\t\tRaftGTFire34NativeTextureExporter.Register(this, fileCollection, CreateCollection);\n"+a),
                 encoding="utf8")
def descriptor(tree):
    values=tuple(tree.get(k) for k in FIELDS)
    need(all(type(v) is int for v in values) and values==EXPECTED and
         tree.get("m_MipsStripped",0) in (0,None),"native_bc3_descriptor")
    need(tree.get("m_ColorSpace") in (0,1) and tree.get("m_LightmapFormat")==0 and
         not tree.get("m_PlatformBlob"),"native_bc3_usage")
    return values
def capture(original,manifest):
    selected={}
    def material(mat,name,uv,tree,tex):
        need(not selected,"duplicate_source_admission")
        descriptor(tree)
        rel,(kind,n,digest),off,size=payload.stream_request(tree,tex,zip2.manifest(manifest.parent))
        need((kind,n,size)==("split",1779131136,1392) and
             pixels.authenticated_provider_pins(manifest).get(rel.split("/")[-1])==(n,digest),
             "provider_identity")
        selected.update(tree=tree,request=(rel,n,digest,off,size),sampler=sampler.proof(tree))
    def identity(s,m,t,mat,name,uv):
        selected.update(key=t)
    select_shader(original,manifest,admit_material=material,admit_identity=identity)
    need("key" in selected and "request" in selected,"source_capture")
    return selected
def approval_fields(d,raw):
    rel,n,digest,off,size=d["request"];key=d["key"];tree=d["tree"]
    return dict(owner=key[0],path_id=key[1],payload_sha256=shader.sha(raw),payload_bytes=size,
        stream_path=tree["m_StreamData"]["path"],stream_offset=off,
        provider_rel=rel,provider_bytes=n,provider_sha256=digest)
def prepare(a,out):
    shader.prepare(a,out)
    d=capture(a.original,a.manifest)
    rel,n,digest,off,size=d["request"]
    out.update(status="INCONCLUSIVE",phase="source_provider")
    need(shutil.disk_usage(a.manifest.parent).free>=n+1024**3,"provider_disk_budget")
    payload.sparse_checkout.select_provider(a.manifest.parent,rel,"split")
    need(zip2.manifest(a.manifest.parent).get(rel)==("split",n,digest),"provider_identity")
    raw=payload.verified_split_range(a.manifest.parent/"Raft"/rel,n,digest,off,size)
    need(len(raw)==1392,"source_range_length")
    rows=payload.layout(32,32,6,12)
    need(sum(r[3] for r in rows)==len(raw),"source_mip_extent")
    top=payload.alpha_metrics(payload.decode_level(raw[:rows[0][3]],32,32,12))
    need((top["alpha_zero"],top["alpha_partial"],top["alpha_opaque"])==(365,542,117),"prior_alpha_population")
    packet=approval_fields(d,raw)
    (a.private/"native.raw").write_bytes(raw)
    (a.private/"texture-approval.json").write_text(json.dumps(packet),encoding="utf8")
    for name in ("native.raw","texture-approval.json"):os.chmod(a.private/name,0o600)
    out.update(status="FIRE34_PRIVATE_SHADER_AND_NATIVE_RANGE_STAGED",phase="complete",
               source_provider_sha_verified=True,source_native_bytes=1392,source_native_mips=6,
               full_provider_reconstructed=False,private_texture_packet_staged=True)
def native_body(project,ptr):
    anchor,guid,kind=ptr
    need(anchor==2800000 and kind==2,"native_texture_pointer_kind")
    entries=list((project/"Assets").rglob("*"))
    need(len(entries)<=same.MAX_FILES and not any(x.is_symlink() for x in entries),"unsafe_export_assets")
    meta=same.selected_meta(entries,guid)
    need(meta is not None and meta.with_suffix("").suffix.lower() in (".texture2d",".asset"),"native_texture_meta")
    md=strict_mapping(same.bounded(meta,256000).decode("utf-8-sig"))
    need(md.get("guid")==guid and type(md.get("NativeFormatImporter")) is dict and
         md["NativeFormatImporter"].get("mainObjectFileID")==anchor,"native_texture_importer")
    text=same.bounded(meta.with_suffix(""),256*1024).decode("utf-8-sig")
    headers=list(b05.ALL_HEADER.finditer(text))
    need(len(headers)==1,"native_texture_document_count")
    h=b05.DOCUMENT_HEADER.fullmatch(headers[0].group())
    need(h is not None and int(h[1])==28 and int(h[2])==anchor and not h[3],"native_texture_document_identity")
    doc=strict_mapping(text[headers[0].end():])
    need(set(doc)=={"Texture2D"} and type(doc["Texture2D"]) is dict,"native_texture_body")
    return doc["Texture2D"]
def verify_native(source,body,raw):
    need(descriptor(source)==descriptor(body),"native_bc3_descriptor")
    need(body["m_ColorSpace"]==source["m_ColorSpace"] and body["m_LightmapFormat"]==source["m_LightmapFormat"],
         "native_bc3_usage")
    path,off,size=stream_fields(body,exported=True)
    need(path in ("",None) and type(off) is int and off==0 and type(size) is int and size==0,
         "native_export_stream_not_cleared")
    encoded=body.get("_typelessdata")
    need(type(body.get("image data")) is int and body["image data"]==1392 and type(encoded) is str and
         len(encoded)==2784 and re.fullmatch("[0-9a-fA-F]+",encoded) is not None,"native_export_payload_shape")
    actual=bytes.fromhex(encoded)
    need(type(raw) is bytes and len(raw)==1392 and actual==raw,"native_export_payload_mismatch")
    rows=payload.layout(32,32,6,12)
    need(sum(r[3] for r in rows)==len(actual),"native_export_mip_extent")
    lengths=[]
    for w,h,off,n in rows:
        need(actual[off:off+n]==raw[off:off+n],"native_export_mip_bytes")
        lengths.append(n)
    count=sampler.compare(sampler.proof(source),sampler.proof(body,exported=True))
    return dict(native_payload_bytes_matched=1392,native_mip_levels_matched=6,native_mip_lengths=lengths,
                native_sampler_fields_matched=count,native_color_space_and_usage_matched=True,
                native_importer_meta_identity_verified=True)
def verify(a,out):
    shader.verify(a,out)
    need(out.get("status")==shader.STATUS,"distinct_shader_gate")
    out.update(status="INCONCLUSIVE",phase="native_texture")
    d=capture(a.original,a.manifest)
    raw=same.bounded(a.private/"native.raw",1392)
    packet=json.loads(same.bounded(a.private/"texture-approval.json",65536))
    need(len(raw)==1392 and packet==approval_fields(d,raw),"private_texture_approval_identity")
    b02=json.loads(same.bounded(a.b02,same.MAX_TRACE))
    ptr=same.trace_pointer(b02,28,d["key"])
    need(ptr is not None,"native_texture_trace_absent")
    body=native_body(a.project,ptr)
    out.update(verify_native(d["tree"],body,raw))
    out.update(status=STATUS,phase="complete",source_provider_sha_verified_in_preparation=True,
               full_provider_reconstructed=False,selected_native_texture_same_export_verified=True,
               full_source_texture_export_verified=True,original_material_shader_pptr_repaired_in_bounded_export=True,
               original_material_binding_verified=False,same_export_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","prepare","verify"))
    for k in ("tool","source","original","manifest","private","project","w1","b02","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="patch":patch(a.tool,a.source);return 0
    need(a.out is not None and not a.out.exists() and not any(p.is_symlink() for p in (a.out,*a.out.parents))
         and not any(a.out.resolve().is_relative_to(p.resolve()) for p in (a.original,a.project,a.private) if p is not None),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase=a.mode,bounded_export_without_large_stream=True,**same.FALSE)
    try:
        (prepare if a.mode=="prepare" else verify)(a,out)
    except Exception as e:
        safe={"native_bc3_descriptor","native_bc3_usage","provider_identity","provider_disk_budget","source_capture",
              "source_range_length","source_mip_extent","prior_alpha_population","native_texture_pointer_kind",
              "native_texture_meta","native_texture_importer","native_texture_document_count",
              "native_texture_document_identity","native_texture_body","native_export_stream_not_cleared",
              "native_export_payload_shape","native_export_payload_mismatch","native_export_mip_extent",
              "native_export_mip_bytes","distinct_shader_gate","private_texture_approval_identity","native_texture_trace_absent"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "unclassified_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,"FIRE34_PRIVATE_SHADER_AND_NATIVE_RANGE_STAGED") else 2
if __name__=="__main__":raise SystemExit(main())
