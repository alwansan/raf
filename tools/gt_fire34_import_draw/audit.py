"""Import the exact same-instance exported Fire34 assets, never reconstruct their links.
Private source, GUIDs, raw pixels and file hashes remain on the disposable runner.
"""
import argparse, json, shutil, re
from pathlib import Path
from hashlib import sha256
from tools.gt_fire34_native_same_export import audit as native
from tools.gt_fire34_source_export import audit as source
from tools.gt_fire34_same_export import audit as same
from tools.gt_fire34_native_binding import audit as binding
from tools.gt_fire34_program_routes.audit import need
from scripts import b05_verify_material_texenv_bindings as b05
from scripts.w1_audit_export_material_shaders import ENGINE

STATUS="OBSERVED_FIRE34_EXACT_EXPORTED_MATERIAL_UNITY_BINDING"
PHASES=("entry","files_copied","imported","references","texture","gpu_alpha","before_draw","draw","complete")
FALSE=dict(same.FALSE,original_material_binding_verified=False)
def read(p,limit):
    return json.loads(same.bounded(p,limit))
def digest(p,limit):
    return sha256(same.bounded(p,limit)).hexdigest()
def stage(a):
    q=read(a.quality,65536)
    need(q.get("status")==native.STATUS and q.get("native_payload_bytes_matched")==1392
         and q.get("same_instance_w1_b02_verified") is True and q.get("all20_source_saved_values_preserved") is True,"export_gate")
    d=source.source_data(a.original,a.manifest)
    tex=native.capture(a.original,a.manifest)
    w1=read(a.w1,same.MAX_TRACE);b02=read(a.b02,same.MAX_TRACE)
    assets=a.export/"Assets"
    entries=list(assets.rglob("*"))
    need(len(entries)<=same.MAX_FILES and not any(p.is_symlink() for p in entries),"unsafe_export")
    prior=read(a.source_private/"prior-redirect.json",65536)
    peer=b05._trace_source({"source":prior["peer"]})
    bp=b05._trace_export({"export":prior["prior"]})
    need(bp[1] in ENGINE and bp[2]==0 and bp[0]>0,"builtin_pointer")
    need(source.check_prior(prior,d["keys"][0],read(a.source_private/"approval.json",65536),w1),"builtin_prior")
    need(a.project.name=="gt-fire34-unity-project" and a.private.name=="gt-fire34-unity-private"
         and a.project.parent.absolute()==a.private.parent.absolute()
         and all(not p.exists() and not any(x.is_symlink() for x in (p,*p.parents)) for p in (a.project,a.private)),"stage_paths")
    a.private.mkdir(mode=0o700)
    (a.project/"Assets/Editor").mkdir(parents=True)
    (a.project/"Packages").mkdir();(a.project/"ProjectSettings").mkdir()
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (a.project/"ProjectSettings/ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: Fire34Imported\n  m_ActiveColorSpace: 1\n")
    shutil.copyfile(a.editor,a.project/"Assets/Editor/Fire34ImportDraw.cs")
    shutil.copyfile(a.compute,a.project/"Assets/ReadFireAlpha.compute")
    shutil.copyfile(a.control,a.project/"Assets/Control.shader")
    items=[]
    def copy(ptr,extensions,limit):
        need(ptr is not None,"selected_pointer")
        meta=same.selected_meta(entries,ptr[1])
        need(meta is not None and meta.with_suffix("").suffix.lower() in extensions,"selected_file_kind")
        data=meta.with_suffix("")
        # Standalone files only; never import an entire scene or unrelated prefab.
        if data.suffix.lower()!=".shader":
            text=same.bounded(data,limit).decode("utf-8-sig")
            need(len(list(b05.ALL_HEADER.finditer(text)))==1,"standalone_document")
        rel="s"+str(len(items))+"/asset"+data.suffix.lower()
        dst=a.private/rel;dst.parent.mkdir()
        raw=same.bounded(data,limit);md=same.bounded(meta,256000)
        dst.write_bytes(raw);Path(str(dst)+".meta").write_bytes(md)
        items.append(dict(rel=rel,guid=ptr[1],fileId=ptr[0],sha=sha256(raw).hexdigest(),metaSha=sha256(md).hexdigest()))
    copy(same.trace_pointer(w1,48,d["keys"][0]),{".shader"},8*1024*1024)
    copy(same.trace_pointer(w1,21,d["keys"][1]),{".mat",".asset"},1024*1024)
    copy(same.trace_pointer(b02,28,d["keys"][2]),{".texture2d",".asset"},256*1024)
    # Prefer an actual exported peer material. If no standalone peer material
    # exists, observe the built-in resource by exact GUID/local ID in the editor.
    candidates=[]
    for row in w1["objects"]:
        if row.get("class_id")!=21:continue
        if same.trace_material_edge(row,peer,bp)!=(True,True):continue
        p,_,info=same.trace_observation(w1,21,b05._trace_source(row))
        if info["destination_category"]!="UNIQUE_CUSTOM":continue
        m=same.selected_meta(entries,p[1])
        if m is None or m.with_suffix("").suffix.lower()!=".mat":continue
        t=same.bounded(m.with_suffix(""),1024*1024).decode("utf-8-sig")
        if len(list(b05.ALL_HEADER.finditer(t)))==1:candidates.append(p)
    if candidates:copy(sorted(set(candidates))[0],{".mat"},1024*1024)
    raw=same.bounded(a.source_private/"native.raw",1392)
    need(len(raw)==1392 and items[0]["sha"]==digest(a.source_private/"candidate.shader",8*1024*1024),"exact_candidate")
    (a.private/"native.raw").write_bytes(raw)
    candidate=(a.private/items[0]["rel"]).read_text()
    lines=candidate.splitlines()
    mask=[x.strip() for x in lines if x.strip().startswith("ColorMask ")]
    blend=[x.strip() for x in lines if x.strip().startswith("Blend ")]
    ops=[x.strip() for x in lines if x.strip().startswith("BlendOp ")]
    am=[x.strip() for x in lines if x.strip().startswith("AlphaToMask ")]
    need(mask==["ColorMask RGB"],"original_color_mask")
    infer=(len(blend)==1 and blend[0].split(",")[0]=="Blend SrcAlpha OneMinusSrcAlpha"
           and len(ops)==1 and ops[0].split(",")[0]=="BlendOp Add" and am==["AlphaToMask Off"])
    packet=dict(runId=a.run_id,items=items,peerGuid=bp[1],peerFileId=bp[0],
        slot=d["slot"],uv=[binding.number(x) for x in d["uv"]],keywords=sorted(same.keywords(d["src"])),
        rawSha=sha256(raw).hexdigest(),srgb=tex["tree"]["m_ColorSpace"]==1,
        inferAlpha=infer,**binding.sampler(tex["tree"]))
    (a.private/"packet.json").write_text(json.dumps(packet),encoding="utf-8")
    return dict(status="FIRE34_EXACT_EXPORT_FILES_STAGED",copied_original_assets=len(items),
                peer_material_staged=len(items)==4,original_rgb_mask_verified=True,
                preblend_inference_contract_available=infer,**FALSE)

def checked_receipt(p,run_id,exit_code):
    out=dict(status="INCONCLUSIVE",phase="guard",**FALSE)
    try:
        need(same.bounded(p/"editor-output-private",512).decode().strip()==run_id,"guard_identity")
        packet=read(p/"packet.json",65536)
        need(packet["runId"]==run_id and len(packet["items"]) in (3,4),"packet_identity")
        for item in packet["items"]:
            rel=item["rel"]
            need(re.fullmatch(r"s[0-3]/asset\.(shader|mat|asset|texture2d)",rel) is not None,"packet_path")
            need(digest(p/rel,8*1024*1024)==item["sha"] and digest(Path(str(p/rel)+".meta"),256000)==item["metaSha"],"private_file_digest")
        raw=same.bounded(p/"native.raw",1392)
        need(len(raw)==1392 and sha256(raw).hexdigest()==packet["rawSha"],"private_raw_digest")
        gap=False;last=None
        for i,phase in enumerate(PHASES):
            f=p/f"checkpoint-{i:02}.json"
            if not f.exists():gap=True;continue
            need(not gap,"checkpoint_gap")
            row=read(f,131072)
            need(row.get("runId")==run_id and row.get("phase")==phase,"checkpoint_identity")
            out.update(phase=phase,checkpoint_count=i+1);last=row
        if (p/"editor-exit-code").is_file():
            code=same.bounded(p/"editor-exit-code",32).decode().strip()
            need(code.isdecimal() and 0<=int(code)<=255,"editor_exit")
            out["editor_child_exit"]=int(code)
        if last is not None:
            for k in ("unityVersion","vulkan","exactCopy","shaderIdentity","materialIdentity","textureIdentity","shaderReference","textureReference","peerBuiltin","textureDescriptor","sampler","uv","keywords","rawReadable","rawMatched","shaderClean","controlMask","originalMask","repeatDraw","originalDrawFinite","inferAlpha","drawAttempted"):
                if type(last.get(k)) is bool:out[k]=last[k]
            for k in ("changedRgbPixels","controlChangedRgbPixels","inferredPositiveAlphaPixels","metaAfterMatch"):
                if type(last.get(k)) is int and 0<=last[k]<=100000:out[k]=last[k]
        need(out.get("checkpoint_count",0)>=6,"import_incomplete")
        # The alpha read is from the actually imported Texture2D, not a reconstructed object.
        alpha=read(p/"alpha.json",131072)
        need(alpha.get("runId")==run_id,"alpha_identity")
        metrics=binding.compare_alpha(raw,alpha["levels"])
        out.update(metrics)
        needed=("unityVersion","vulkan","exactCopy","shaderIdentity","materialIdentity","textureIdentity",
                "shaderReference","textureReference","peerBuiltin","textureDescriptor","sampler","uv","keywords","shaderClean")
        need(all(out.get(k) is True for k in needed) and
             (out.get("rawReadable") is False or out.get("rawMatched") is True) and metrics["gpu_alpha_mismatches"]==0,"import_contract")
        need(exit_code==0 and out.get("editor_child_exit")==0 and out.get("checkpoint_count")==len(PHASES),"editor_not_complete")
        out.update(status=STATUS,original_material_binding_verified=True,
            imported_texture_gpu_alpha_verified=True,limited_imported_material_rgb_draw_observed=bool(
            out.get("controlMask") and out.get("controlChangedRgbPixels",0)>0 and out.get("originalMask")
            and out.get("repeatDraw") and out.get("originalDrawFinite") and out.get("changedRgbPixels",0)>0),
            conditional_preblend_alpha_inference_observed=bool(out.get("inferAlpha") and out.get("repeatDraw")
            and out.get("controlMask") and out.get("controlChangedRgbPixels",0)>0
            and out.get("originalMask") and out.get("originalDrawFinite") and out.get("inferredPositiveAlphaPixels",0)>0))
    except Exception as e:
        allowed={"guard_identity","packet_identity","packet_path","private_file_digest","private_raw_digest","checkpoint_gap",
                 "checkpoint_identity","editor_exit","import_incomplete","alpha_identity","import_contract","editor_not_complete"}
        out["failure_reason"]=str(e) if str(e) in allowed else "private_evidence_unavailable_"+type(e).__name__
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("quality","original","manifest","export","w1","b02","source-private","project","private","editor","compute","control","out"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.absolute().is_relative_to(a.private.absolute()),"unsafe_report")
    try:r=stage(a) if a.mode=="stage" else checked_receipt(a.private,a.run_id,a.exit_code)
    except Exception as e:r=dict(status="INCONCLUSIVE",phase=a.mode,failure_type=type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(json.dumps(r,sort_keys=True))
    return 0 if r["status"] in (STATUS,"FIRE34_EXACT_EXPORT_FILES_STAGED") else 2
if __name__=="__main__":raise SystemExit(main())
