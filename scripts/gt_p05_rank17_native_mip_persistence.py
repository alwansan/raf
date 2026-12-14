#!/usr/bin/env python3
"""Five exact rank17 source BC mip chains: disposable native asset storage/reload.
Original source GUIDs, names, payloads and sampler values stay private.
No exporter replay, player, texture sampling, or runtime binding claim.
"""
import argparse,contextlib,hashlib,json,math,re,shutil,struct,tempfile
from pathlib import Path
from unittest.mock import patch
import yaml
from scripts import gt_p05_rank17_source_mip_chains as source
from types import SimpleNamespace
from scripts.gt_native_texture_route_sampler import proof as sampler_proof

need=source.need
PROOF=source.BASE/"p05-rank17-source-mip-chains-actual-49352991248.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank17NativeMipPersistence.cs")
FIELDS=("m_FilterMode","m_Aniso","m_MipBias","m_WrapU","m_WrapV","m_WrapW")
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,v):
    with path.open("x") as f:json.dump(v,f,sort_keys=True,indent=2);f.write("\n")
def previous():
    source.previous()
    failed=json.loads((source.BASE/"p05-rank19-native-mip-persistence-blocked-49274882010.json").read_text())
    need(failed["run"]==49274882010 and failed["head"]=="9985a563f98d434300ec58e05ae6abf6fe99c18a" and failed["failed_step"]==3 and failed["error_code"]=="generic_importer_prior" and failed["expected_historical_run"]==46370838625 and failed["erroneous_authored_literal"]==127370838625 and not failed["source_checkout_reached"] and not failed["unity_executed"] and failed["cleanup_pass"],"reference_repair_prior")
    old=json.loads((source.BASE/"actual-46370838625.json").read_text())
    need(old["run"]==46370838625 and old["conclusion"]=="success" and old["artifact_digest_independently_verified"] and old["all_four_generic_importer_with_native_storage_proof"] and old["native_storage_identity_verified"] and old["all_four_native_transactions_accepted"] and all(x["importer_kind"]=="generic_asset" and x["all_five_snapshot_checks"] and x["all_five_storage_fields"] for x in old["routes"]),"generic_importer_prior")
    blocked=json.loads((source.BASE/"p05-rank18-rank20-native-mip-persistence-blocked-49266016438.json").read_text())
    need(blocked["run"]==49266016438 and blocked["head"]=="f351c46dd14962c78979f648567d7bc21e1b9e2d" and blocked["editor_phase"]==4 and blocked["source_stage_step_pass"] and not blocked["exact_failing_predicate_verified"] and blocked["cleanup_pass"],"post_import_block")
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49352991248 and r["job"]==151879058559 and r["head"]=="fe47e43c855a4e67831d938757838a67fba7d819" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["strict_payload_gate_pass"],"prior_receipt")
    need(q["verified_texture_slots"]==7 and q["distinct_verified_textures"]==5 and q["source_null_slots"]==5 and q["total_payload_bytes"]==22413432 and q["total_mips"]==q["decoded_mips"]==57 and q["decoded_lower_mips"]==52 and len(q["texture_observations"])==5 and all(x["complete_image_size_state"]=="exact" for x in q["texture_observations"]) and q["independent_range_mip_hashes_verified"] and q["all_source_mip_dds_decodes_verified"] and q["all_source_mip_extents_verified"],"prior_scope")
    need(not q["unity_import_verified"] and not q["export_mip_parity_verified"],"prior_scope")
    return q

def config(tree,raw,mips,i):
    need(i in range(5) and mips["complete_image_size_state"]=="exact" and len(raw)==mips["payload_bytes"] and mips["decoded_mips"]==mips["mips"],"source_config")
    color=tree.get("m_ColorSpace");usage=tree.get("m_LightmapFormat")
    need(type(color) is int and color in (0,1) and type(usage) is int and 0<=usage<=255,"color_usage_schema")
    vals=sampler_proof(tree).values
    # Exact source binary32 representation, transported as signed int for C#.
    bias=struct.unpack("<i",struct.pack("<I",vals[2]))[0]
    return dict(ordinal=i,width=mips["width"],height=mips["height"],format=mips["format"],mips=mips["mips"],rawBytes=len(raw),rawSha=sha(raw),srgb=bool(color),usage=usage,filterMode=vals[0],aniso=vals[1],biasBits=bias,wrapU=vals[3],wrapV=vals[4],wrapW=vals[5])

def stage(a):
    expected=previous();items=[];old=source.mip.classify
    replay=a.work.parent/(a.work.name+"-replay-project")
    need(not a.project.exists() and not a.work.exists() and not replay.exists(),"paths")
    a.project.mkdir()
    def capture(tree,first,second):
        q=old(tree,first,second);i=len(items)
        row=config(tree,first,q,i);p=a.project/"GTPrivate";p.mkdir(exist_ok=True)
        with (p/("t%d.raw"%i)).open("xb") as out:out.write(first)
        items.append(row);return q
    with patch.object(source.mip,"classify",side_effect=capture):
        q=source.actual(SimpleNamespace(checkout=a.checkout,work=a.work,project=replay,out=a.out))
    shutil.rmtree(replay)
    need(q==expected and len(items)==5 and sum(x["mips"] for x in items)==57 and sum(x["rawBytes"] for x in items)==22413432,"exact_mip_replay")
    root=a.project;ed=root/"Assets/Editor";ed.mkdir(parents=True)
    shutil.copyfile(EDITOR,ed/EDITOR.name)
    settings=root/"ProjectSettings";settings.mkdir()
    (settings/"ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (settings/"ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTMipPersistence\n  m_ActiveColorSpace: 1\n")
    packages=root/"Packages";packages.mkdir();dump(packages/"manifest.json",{"dependencies":{}})
    p=root/"GTPrivate";dump(p/"input.json",dict(runId=a.run_id,items=items))
    files=[ed/EDITOR.name,settings/"ProjectVersion.txt",settings/"ProjectSettings.asset",packages/"manifest.json",p/"input.json",*[p/("t%d.raw"%i) for i in range(5)]]
    # ProjectSettings and Packages may be legitimately rewritten by Unity;
    # protect only authored C# and exact input payload/config through reload.
    dump(p/"input-state.json",{str(x.relative_to(root)):sha(x.read_bytes()) for x in files if x.parent in (ed,p)})
    return dict(status="STAGED_P05_RANK17_NATIVE_MIPS",prior_run=49352991248,exact_mip_replay=True,textures=5,mips=57,bytes=22413432,source_sampler_fields=30,source_color_spaces=5,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

class UniqueLoader(yaml.BaseLoader):
    pass
def mapping(loader,node):
    result={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=True)
        need(type(key) is str and key not in result,"duplicate_yaml_key")
        result[key]=loader.construct_object(v,deep=True)
    return result
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
def int_field(d,k):
    v=d[k];need(type(v) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]*)",v) is not None,"yaml_integer")
    return int(v)
def native_doc(data):
    need(len(data)<=32*1024**2,"native_doc_budget")
    text=data.decode("utf-8")
    h=re.match(r"%YAML 1\.1\r?\n%TAG !u! tag:unity3d\.com,2011:\r?\n--- !u!28 &([1-9][0-9]*)\r?\n",text)
    need(h is not None and not re.search(r"(?m)^---",text[h.end():]),"native_document_header")
    d=yaml.load(text[h.end():],Loader=UniqueLoader)
    need(type(d) is dict and set(d)=={"Texture2D"} and type(d["Texture2D"]) is dict,"native_document_type")
    return int(h.group(1)),d["Texture2D"]
def verify_doc(data,raw,c,localid):
    ident,d=native_doc(data)
    need(ident==localid,"native_local_id")
    fields={"m_Width":c["width"],"m_Height":c["height"],"m_TextureFormat":c["format"],"m_MipCount":c["mips"],"m_ImageCount":1,"m_TextureDimension":2,"m_CompleteImageSize":c["rawBytes"],"m_ColorSpace":int(c["srgb"]),"m_IsReadable":1,"image data":len(raw)}
    need(all(int_field(d,k)==v for k,v in fields.items()),"native_descriptor")
    if "m_MipsStripped" in d:need(int_field(d,"m_MipsStripped")==0,"native_stripped")
    encoded=d["_typelessdata"];need(type(encoded) is str and len(encoded)==2*len(raw) and re.fullmatch("[0-9a-fA-F]+",encoded) is not None and bytes.fromhex(encoded)==raw,"native_serialized_payload")
    stream=d["m_StreamData"];need(int_field(stream,"offset")==int_field(stream,"size")==0 and stream["path"] in ("","null","~"),"native_stream")
    t=d["m_TextureSettings"]
    need([int_field(t,k) for k in (FIELDS[0],FIELDS[1],*FIELDS[3:])]==[c[k] for k in ("filterMode","aniso","wrapU","wrapV","wrapW")],"native_sampler")
    bias=float(t["m_MipBias"]);need(math.isfinite(bias) and struct.unpack("<i",struct.pack("<f",bias))[0]==c["biasBits"],"native_sampler_bias")
    return len(raw)

def storage_identity(r):
    kind=r.get("importerKind")
    return ((kind=="native_format" and r.get("nativeImporter") is True) or (kind=="generic_asset" and r.get("nativeImporter") is False)) and all(r.get(k) is True for k in ("persistentMainAsset","savedPersistent","savedMainAsset","savedMainTypeTexture2D","savedMainObjectExact","savedPathExact"))

def verify(a):
    previous();root=a.project;p=root/"GTPrivate"
    state=json.loads((p/"input-state.json").read_text())
    expected={"Assets/Editor/"+EDITOR.name,"GTPrivate/input.json",*("GTPrivate/t%d.raw"%i for i in range(5))}
    need(set(state)==expected and all(sha((root/k).read_bytes())==v for k,v in state.items()),"input_drift")
    cfg=json.loads((p/"input.json").read_text());result=json.loads((p/"result.json").read_text())
    need(cfg["runId"]==result["runId"]==a.run_id and result["unityVersion"]=="2021.3.45f2" and result["complete"] is True and result["phase"]==0,"editor_result")
    need([x["ordinal"] for x in cfg["items"]]==[x["ordinal"] for x in result["rows"]]==list(range(5)),"editor_population")
    rows=[];guids=set()
    for c,r in zip(cfg["items"],result["rows"],strict=True):
        i=c["ordinal"];raw=(p/("t%d.raw"%i)).read_bytes()
        need(sha(raw)==c["rawSha"] and len(raw)==c["rawBytes"] and r["bytes"]==len(raw) and r["mips"]==c["mips"],"raw_identity")
        need(all(r[k] is True for k in ("beforeSave","afterImport","afterReload","stableGeneratedIdentity","importedDescriptor","importedColor","importedSampler","importedRaw","importedIdentity")),"editor_row")
        need(storage_identity(r),"editor_storage_identity")
        path=root/"Assets/GTNative"/("t%d.asset"%i);local=r["localId"];guid=r["guid"]
        need(type(local) is int and local>0 and re.fullmatch("[0-9a-f]{32}",guid) is not None and guid not in guids,"generated_identity")
        guids.add(guid)
        m=yaml.load((Path(str(path)+".meta")).read_text(),Loader=UniqueLoader)
        need(m["guid"]==guid and int_field(m["NativeFormatImporter"],"mainObjectFileID")==local,"native_meta_identity")
        n=verify_doc(path.read_bytes(),raw,c,local)
        rows.append(dict(ordinal=i,format=c["format"],mips=c["mips"],bytes=n,native_serialized_payload_exact=True,editor_raw_reload_exact=True,source_sampler_fields_exact=6,source_color_space_exact=True,generated_guid_localid_stable=True,importer_kind=r["importerKind"],all_five_persistent_storage_fields=True,independent_native_meta_identity=True))
    need(sum(r["mips"] for r in rows)==57 and sum(r["bytes"] for r in rows)==22413432,"verified_population")
    return dict(status="OBSERVED_P05_RANK17_NATIVE_MIP_PERSISTENCE",prior_run=49352991248,unity_version=result["unityVersion"],rows=rows,textures=5,mips=57,bytes=22413432,source_sampler_fields_exact=30,source_color_spaces_exact=5,prior_generic_importer_run=46370838625,generic_importer_count=sum(r["importer_kind"]=="generic_asset" for r in rows),all_native_serialized_bytes_and_editor_reload_exact=True,generated_identity_stable=True,original_export_guid_verified=False,original_usage_runtime_semantics_verified=False,source_mip_gpu_sampling_verified=False,original_material_binding_verified=False,source_identifiers_published=False,source_payloads_published=False,unity_executed=True,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();source.selftest()
    row=dict(importerKind="generic_asset",nativeImporter=False,persistentMainAsset=True,savedPersistent=True,savedMainAsset=True,savedMainTypeTexture2D=True,savedMainObjectExact=True,savedPathExact=True)
    need(storage_identity(row) and storage_identity(dict(row,importerKind="native_format",nativeImporter=True)),"storage_fixture")
    for k in ("persistentMainAsset","savedPersistent","savedMainAsset","savedMainTypeTexture2D","savedMainObjectExact","savedPathExact"):need(not storage_identity(dict(row,**{k:False})),"storage_fixture")
    need(not storage_identity(dict(row,importerKind="other")) and not storage_identity(dict(row,nativeImporter=True)),"storage_fixture")
    c=dict(width=4,height=4,format=10,mips=1,rawBytes=8,srgb=True,filterMode=0,aniso=1,biasBits=0,wrapU=1,wrapV=1,wrapW=1)
    raw=bytes.fromhex("00f8000000000000")
    d=b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!28 &2800000\nTexture2D:\n  m_Width: 4\n  m_Height: 4\n  m_TextureFormat: 10\n  m_MipCount: 1\n  m_ImageCount: 1\n  m_TextureDimension: 2\n  m_CompleteImageSize: 8\n  m_ColorSpace: 1\n  m_IsReadable: 1\n  image data: 8\n  _typelessdata: 00f8000000000000\n  m_StreamData: {offset: 0, size: 0, path: ''}\n  m_TextureSettings: {m_FilterMode: 0, m_Aniso: 1, m_MipBias: 0, m_WrapU: 1, m_WrapV: 1, m_WrapW: 1}\n"
    need(verify_doc(d,raw,c,2800000)==8,"native_control")
    for altered in (d.replace(b"00f800",b"00f900"),d.replace(b"m_MipCount: 1",b"m_MipCount: 2"),d.replace(b"m_WrapU: 1",b"m_WrapU: 2"),d.replace(b"m_ColorSpace: 1",b"m_ColorSpace: 0"),d.replace(b"m_Width: 4",b"m_Width: 4\n  m_Width: 4")):
        try:verify_doc(altered,raw,c,2800000)
        except ValueError:pass
        else:raise AssertionError("native drift accepted")
    print("GT_P05_NATIVE_MIP_PERSISTENCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_NATIVE_MIP_PERSISTENCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"prior_receipt","prior_scope","source_config","color_usage_schema","paths","exact_mip_replay","duplicate_yaml_key","yaml_integer","native_doc_budget","native_document_header","native_document_type","native_local_id","native_descriptor","native_stripped","native_serialized_payload","native_stream","native_sampler","native_sampler_bias","input_drift","editor_result","editor_population","raw_identity","editor_row","generated_identity","native_meta_identity","verified_population"}
        print("GT_P05_NATIVE_MIP_PERSISTENCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
