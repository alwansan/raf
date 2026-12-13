#!/usr/bin/env python3
"""Audit real exported Material TexEnv slots after Unity import, without shader substitution."""
import argparse
import contextlib
import json
import math
import re
import shutil
import struct
import sys
from collections import Counter
from pathlib import Path
import yaml
from scripts import gt_p03_private_unity_array_probe as native
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b05_verify_material_texenv_bindings import exported_texenvs,_slot,_export_pointer

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
PRIOR=ROOT/"p03-unity-original-array-material-load-actual-49048914238.json"
GUID=re.compile(r"(?m)^guid: ([0-9a-fA-F]{32})[ \t]*$")
HEADER=re.compile(r"(?m)^--- !u!([0-9]+) &(-?[0-9]+)(?: stripped)?[ \t]*$")
MAX=1024**2
def need(v,k):
    if not v:raise ValueError(k)
def read(p,n=MAX):
    return json.loads(pixels.bounded_snapshot(p,n))
def admission():
    r=read(PRIOR)
    q=r["observed"]
    need(r["run"]==49048914238 and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"] and native.canonical(q)==r["canonical_observed_json_digest"],"slots_prior")
    need(q["editor"]["arrays"]==9 and q["editor"]["v2GuardPassed"] and q["repeated_a_bit_exact"] and q["all_b_sentinel_samples_exact"] and not q["original_material_runtime_binding"],"slots_prior")
    return r
def fingerprint(p):
    n,d=zip2.fingerprint(p)
    return [n,d]
def copy_pair(src,dst,root,files):
    need(src.is_file() and not src.is_symlink() and src.stat().st_size<=32*MAX,"slots_asset_extent")
    for a,b in ((src,dst),(src.with_name(src.name+".meta"),dst.with_name(dst.name+".meta"))):
        need(a.is_file() and not a.is_symlink() and not b.exists(),"slots_copy")
        b.parent.mkdir(parents=True,exist_ok=True);zip2.safe(b)
        before=fingerprint(a)
        shutil.copyfile(a,b)
        need(fingerprint(a)==fingerprint(b)==before,"slots_copy")
        rel=b.relative_to(root).as_posix()
        need(rel not in files,"slots_copy_collision")
        files[rel]=before
def index(project,wanted):
    out={}
    for p in (project/"Assets").rglob("*.meta"):
        if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX:
            continue
        m=GUID.findall(p.read_text(encoding="utf-8-sig"))
        if len(m)!=1 or m[0].lower() not in wanted:continue
        guid=m[0].lower()
        need(guid not in out,"slots_duplicate_guid")
        target=p.with_suffix("")
        need(target.is_file() and not target.is_symlink(),"slots_missing_asset")
        out[guid]=target
    return out
def material_shader(path,fid):
    raw=pixels.bounded_snapshot(path,MAX).decode("utf-8-sig").replace("\r\n","\n")
    heads=list(HEADER.finditer(raw))
    need(len(heads)==1 and heads[0][1]=="21" and int(heads[0][2])==fid,"slots_material_document")
    body=yaml.safe_load(raw[heads[0].end():])
    need(type(body) is dict and set(body)=={"Material"} and type(body["Material"]) is dict,"slots_material_document")
    return _export_pointer(body["Material"]["m_Shader"])
def f32(x):
    need(type(x) in (int,float) and math.isfinite(x),"slots_uv")
    y=struct.unpack("<f",struct.pack("<f",x))[0]
    need(math.isfinite(y),"slots_uv")
    return y
def rows(exported,arrays,trace_materials):
    result=[]
    trace_keys={p[:2] for p in trace_materials.values()}
    for (fid,guid),props in sorted(exported.items()):
        selected=[]
        for name,value in sorted(props.items()):
            ptr,uv=_slot(value)
            if ptr[1] not in arrays:continue
            need(ptr[0]==18700000 and ptr[2]==2 and type(name) is str and 0<len(name)<=512 and uv is not None and len(uv)==4,"slots_pointer_uv")
            selected.append(dict(name=name,textureGuid=ptr[1],textureFileId=ptr[0],scaleX=f32(uv[0]),scaleY=f32(uv[1]),offsetX=f32(uv[2]),offsetY=f32(uv[3])))
        if selected:
            need((fid,guid) in trace_keys and fid>0 and re.fullmatch("[0-9a-f]{32}",guid),"slots_trace")
            result.append(dict(materialGuid=guid,materialFileId=fid,slots=selected))
    need(0<len(result)<=28 and sum(len(x["slots"]) for x in result)==28 and
         {s["textureGuid"] for m in result for s in m["slots"]}==arrays and len({x["materialGuid"] for x in result})==len(result),"slots_population")
    return result
def stage(a):
    r=admission();project=a.work/"project/ExportedProject"
    # Same replay's independently verified source/export aggregate, exact prior projection.
    prior=r["canonical_member_digests"]
    for name in ("gt-p03-native-stage-safe.json","gt-p03-native-safe.json","gt-p03-contract-produce-safe.json","gt-p03-contract-stage-safe.json"):
        need(native.canonical(read(a.work.parent/name))==prior[name],"slots_replay")
    native_result=read(a.work.parent/"gt-p03-native-safe.json")
    need(native_result["exact_source_material_refs"]==28 and native_result["native_arrays"]==9,"slots_source")
    contract=read(a.probe/"private-array-probe-contract.json")
    arrays={x["guid"] for x in contract["arrays"]}
    need(len(arrays)==9 and len(contract["arrays"])==9,"slots_arrays")
    trace=read(a.work/"private-trace.json",64*MAX)
    mats,targets=native.native.links.trace_targets(trace)
    need({p[1] for cls,p in targets.values() if cls==187}==arrays,"slots_trace_arrays")
    material_rows=rows(exported_texenvs(project),arrays,mats)
    paths=index(project,{m["materialGuid"] for m in material_rows})
    need(len(paths)==len(material_rows),"slots_material_paths")
    shaders={}
    for m in material_rows:
        p=paths[m["materialGuid"]]
        need(p.suffix in (".mat",".asset"),"slots_material_file")
        fid,guid,typ=material_shader(p,m["materialFileId"])
        m.update(shaderGuid=guid,shaderFileId=fid,shaderPointerType=typ)
        if typ in (2,3) and fid>0 and guid!="0"*32:shaders[guid]=None
    shader_paths=index(project,set(shaders))
    files={};copied={}
    for guid,p in sorted(shader_paths.items()):
        # Only direct exported ShaderLab documents; no fabricated includes,
        # no replacement shader, no claim the whole dependency graph is staged.
        if p.suffix.lower()!=".shader":continue
        rel=p.relative_to(project)
        dst=a.probe/rel
        copy_pair(p,dst,a.probe,files)
        copied[guid]=rel.as_posix()
    for i,m in enumerate(material_rows):
        p=paths[m["materialGuid"]]
        rel=f"Assets/GTOriginalMaterials/material-{i:02d}{p.suffix}"
        copy_pair(p,a.probe/rel,a.probe,files)
        m["assetPath"]=rel
        m["directShaderCopied"]=m["shaderGuid"] in copied
    data=dict(schema="GT_PRIVATE_P03_REAL_MATERIAL_SLOT_IMPORT",materials=material_rows,files=files)
    with (a.probe/"private-material-slot-contract.json").open("x") as f:json.dump(data,f,sort_keys=True)
    q=dict(status="STAGED_P03_REAL_MATERIAL_SLOT_IMPORT",materials=len(material_rows),slots=28,arrays=9,
           direct_shader_files=len(copied),materials_with_direct_shader=sum(m["directShaderCopied"] for m in material_rows),
           exact_source_export_replay=True,exact_material_asset_meta_copies=True,exact_direct_shader_copies=True,
           shader_dependencies_complete=False,original_identifiers_published=False,original_payloads_published=False,game=False,device=False,production=False,XAPK=False)
    return q
def verify(a):
    admission()
    d=read(a.probe/"private-material-slot-contract.json")
    need(d["schema"]=="GT_PRIVATE_P03_REAL_MATERIAL_SLOT_IMPORT" and sum(len(m["slots"]) for m in d["materials"])==28,"slots_contract")
    for rel,fp in d["files"].items():
        p=a.probe/rel;zip2.safe(p);need(p.is_relative_to(a.probe) and fingerprint(p)==fp,"slots_asset_drift")
    q=read(a.probe/"ProbeResults/gt-p03-real-material-slot-import.json")
    need(q["status"]=="OBSERVED_P03_REAL_MATERIAL_SLOT_IMPORT" and q["unityVersion"]=="2021.3.45f2" and q["v2GuardPassed"] and q["linear"],"slots_editor")
    n=len(d["materials"])
    need(q["materials"]==q["materialIdentities"]==n and q["slots"]==28 and q["directShaderMaterials"]==sum(m["directShaderCopied"] for m in d["materials"]),"slots_population")
    need(q["serializedSlotMissing"]+q["serializedSlotDuplicate"]+q["serializedSlotUnique"]==28,"slots_serialized_partition")
    need(q["serializedPointerExact"]<=q["serializedSlotUnique"] and q["serializedUVExact"]<=q["serializedSlotUnique"] and q["serializedExact"]<=min(q["serializedPointerExact"],q["serializedUVExact"]),"slots_serialized_counts")
    need(q["shaderIdentityExact"]+q["shaderIdentityMissingOrDifferent"]==n and q["shaderIdentityExactSlots"]<=28,"slots_shader_partition")
    need(q["apiTextureArrayDeclared"]+q["apiPropertyAbsentOrWrongType"]==q["shaderIdentityExactSlots"] and q["apiPointerExact"]<=q["apiTextureArrayDeclared"] and q["apiUVExact"]<=q["apiTextureArrayDeclared"] and q["apiExact"]<=min(q["apiPointerExact"],q["apiUVExact"]),"slots_api_partition")
    need(all(type(v) is int and v>=0 for k,v in q.items() if k not in ("status","unityVersion","phase","failureType","v2GuardPassed","linear","playerBuilt","gameRender")) and not q["playerBuilt"] and not q["gameRender"],"slots_scope")
    return dict(status="OBSERVED_P03_ORIGINAL_MATERIAL_TEXENV_UNITY_IMPORT",editor=q,
                original_materials_imported=True,original_exported_assets_unchanged=True,
                all_serialized_slots_exact=q["serializedExact"]==28,all_shader_api_slots_exact=q["apiExact"]==28,
                shader_dependencies_complete=False,original_shader_execution_verified=False,original_material_draw_verified=False,
                original_payloads_published=False,original_identifiers_published=False,device=False,game=False,production=False,XAPK=False)
def selftest():
    need(f32(.125)==.125 and f32(0.1)==struct.unpack("<f",struct.pack("<f",0.1))[0],"slots_control_float")
    arrays={f"{i:032x}" for i in range(1,10)}
    g="f"*32
    props={f"_Synthetic{i}":((18700000,f"{i%9+1:032x}",2),(1.,1.,0.,0.)) for i in range(28)}
    ex={(2100000,g):props};trace={(1,2):(2100000,g,2)}
    need(len(rows(ex,arrays,trace)[0]["slots"])==28,"slots_control_population")
    for bad in ({(2100000,g):dict(list(props.items())[:-1])},{(2100000,g):{**props,"_Synthetic0":((2800000,f"{1:032x}",2),(1.,1.,0.,0.))}}):
        try:rows(bad,arrays,trace)
        except ValueError:pass
        else:raise AssertionError("slots invalid input")
    try:rows(ex,arrays,{})
    except ValueError:pass
    else:raise AssertionError("slots missing trace")
    admission()
    print("GT_P03_REAL_MATERIAL_SLOT_CONTROLS_PASS=6")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--phase",choices=("stage","verify"))
    for k in ("work","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(a.phase is not None and all(x is not None and x.is_absolute() for x in (a.work,a.probe,a.out)) and not a.out.is_relative_to(a.probe),"slots_path")
        with (a.out.parent/("gt-p03-material-slots-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=(stage if a.phase=="stage" else verify)(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_REAL_MATERIAL_SLOT_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_P03_REAL_MATERIAL_SLOT_FAILURE "+(s if re.fullmatch("slots_[a-z_]+",s) else type(e).__name__),file=sys.stderr);raise SystemExit(2)
if __name__=="__main__":main()
