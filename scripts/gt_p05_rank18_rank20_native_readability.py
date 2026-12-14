#!/usr/bin/env python3
"""Rank18 and rank20 original Texture2D readability policy, exact native storage and final reload.
Original source GUIDs, names, payloads and sampler values stay private.
No exporter replay, player, texture sampling, or runtime binding claim.
"""
import argparse,contextlib,hashlib,json,math,re,shutil,struct,tempfile
from pathlib import Path
from unittest.mock import patch
import yaml
from scripts import gt_p05_rank18_rank20_source_mip_chains as source
from scripts import gt_p05_rank18_rank20_native_mip_persistence as prior_native
from scripts.gt_native_texture_route_sampler import proof as sampler_proof

need=source.need
PROOF=source.BASE/"p05-rank18-rank20-source-mip-chains-actual-49264253031.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20NativeReadability.cs")
FIELDS=("m_FilterMode","m_Aniso","m_MipBias","m_WrapU","m_WrapV","m_WrapW")
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,v):
    with path.open("x") as f:json.dump(v,f,sort_keys=True,indent=2);f.write("\n")
def native_receipt():
    r=json.loads((source.BASE/"p05-rank18-rank20-native-mip-persistence-actual-49269271001.json").read_text());v=r["observed"]
    need(r["run"]==49269271001 and r["head"]=="08ceadb8965e55858083ccdaad390b2328474ee7" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_native_receipt")
    need(v["status"]=="OBSERVED_P05_RANK18_RANK20_NATIVE_MIP_PERSISTENCE" and v["prior_run"]==49264253031 and v["textures"]==4 and v["mips"]==46 and v["bytes"]==11534416 and v["source_sampler_fields_exact"]==24 and v["source_color_spaces_exact"]==4 and v["all_native_serialized_bytes_and_editor_reload_exact"] and v["generated_identity_stable"] and v["generic_importer_count"]==4 and not v["source_mip_gpu_sampling_verified"],"prior_native_scope")
    return r

def previous():
    q=prior_native.previous()
    native_receipt()
    r=json.loads((source.BASE/"p05-rank19-native-readability-actual-49278133983.json").read_text());v=r["observed"]
    need(r["run"]==49278133983 and r["head"]=="760c043a0f6959ea45d3fbc0fdb6cdc0b855a1a8" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and v["textures"]==v["source_nonreadable_count"]==11 and v["source_readable_count"]==0 and v["original_readability_policy_restored"] and v["all_native_serialized_bytes_and_editor_reload_exact"],"rank19_readability_reference")
    return q

def config(tree,raw,mips,i):
    c=prior_native.config(tree,raw,mips,i)
    flag=tree.get("m_IsReadable")
    need(type(flag) in (bool,int) and flag in (0,1),"source_readability_schema")
    c["sourceReadable"]=bool(flag)
    return c

def stage(a):
    expected=previous();items=[];old=source.classify
    need(not a.project.exists() and not a.work.exists(),"paths")
    def capture(tree,first,second):
        q=old(tree,first,second);i=len(items)
        row=config(tree,first,q,i);p=a.project/"GTPrivate";p.mkdir(exist_ok=True)
        with (p/("t%d.raw"%i)).open("xb") as out:out.write(first)
        items.append(row);return q
    with patch.object(source,"classify",side_effect=capture):q=source.run(a)
    need(q==expected and len(items)==4 and sum(x["mips"] for x in items)==46 and sum(x["rawBytes"] for x in items)==11534416,"exact_mip_replay")
    root=a.project;ed=root/"Assets/Editor";ed.mkdir(parents=True)
    shutil.copyfile(EDITOR,ed/EDITOR.name)
    settings=root/"ProjectSettings";settings.mkdir()
    (settings/"ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (settings/"ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTMipPersistence\n  m_ActiveColorSpace: 1\n")
    packages=root/"Packages";packages.mkdir();dump(packages/"manifest.json",{"dependencies":{}})
    p=root/"GTPrivate";dump(p/"input.json",dict(runId=a.run_id,items=items))
    files=[ed/EDITOR.name,settings/"ProjectVersion.txt",settings/"ProjectSettings.asset",packages/"manifest.json",p/"input.json",*[p/("t%d.raw"%i) for i in range(4)]]
    # ProjectSettings and Packages may be legitimately rewritten by Unity;
    # protect only authored C# and exact input payload/config through reload.
    dump(p/"input-state.json",{str(x.relative_to(root)):sha(x.read_bytes()) for x in files if x.parent in (ed,p)})
    q=dict(status="STAGED_P05_RANK18_RANK20_NATIVE_MIPS",prior_run=49264253031,exact_mip_replay=True,textures=4,mips=46,bytes=11534416,source_sampler_fields=24,source_color_spaces=4,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)
    need(q==native_receipt()["source_stage"],"prior_stage_replay")
    q.update(status="STAGED_P05_RANK18_RANK20_NATIVE_READABILITY",prior_run=49269271001,source_readable_count=sum(x["sourceReadable"] for x in items),source_nonreadable_count=sum(not x["sourceReadable"] for x in items))
    return q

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
    fields={"m_Width":c["width"],"m_Height":c["height"],"m_TextureFormat":c["format"],"m_MipCount":c["mips"],"m_ImageCount":1,"m_TextureDimension":2,"m_CompleteImageSize":c["rawBytes"],"m_ColorSpace":int(c["srgb"]),"m_IsReadable":int(c["sourceReadable"]),"image data":len(raw)}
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
    expected={"Assets/Editor/"+EDITOR.name,"GTPrivate/input.json",*("GTPrivate/t%d.raw"%i for i in range(4))}
    need(set(state)==expected and all(sha((root/k).read_bytes())==v for k,v in state.items()),"input_drift")
    cfg=json.loads((p/"input.json").read_text());result=json.loads((p/"result.json").read_text())
    need(cfg["runId"]==result["runId"]==a.run_id and result["unityVersion"]=="2021.3.45f2" and result["complete"] is True and result["phase"]==0,"editor_result")
    need([x["ordinal"] for x in cfg["items"]]==[x["ordinal"] for x in result["rows"]]==list(range(4)),"editor_population")
    rows=[];guids=set()
    for c,r in zip(cfg["items"],result["rows"],strict=True):
        i=c["ordinal"];raw=(p/("t%d.raw"%i)).read_bytes()
        need(sha(raw)==c["rawSha"] and len(raw)==c["rawBytes"] and r["bytes"]==len(raw) and r["mips"]==c["mips"],"raw_identity")
        need(all(r[k] is True for k in ("beforeSave","afterImport","afterReload","stableGeneratedIdentity","importedDescriptor","importedColor","importedSampler","importedRaw","importedIdentity")),"editor_row")
        need(storage_identity(r),"editor_storage_identity")
        need(type(c["sourceReadable"]) is bool and r["finalReadable"] is c["sourceReadable"] and r["policyChanged"] is (not c["sourceReadable"]) and all(r[k] is True for k in ("finalPolicyExact","finalIdentity","finalDescriptor","finalSampler","finalName","metaUnchanged","assetMutationExact")),"editor_final_readability")
        path=root/"Assets/GTNative"/("t%d.asset"%i);local=r["localId"];guid=r["guid"]
        need(type(local) is int and local>0 and re.fullmatch("[0-9a-f]{32}",guid) is not None and guid not in guids,"generated_identity")
        guids.add(guid)
        m=yaml.load((Path(str(path)+".meta")).read_text(),Loader=UniqueLoader)
        need(m["guid"]==guid and int_field(m["NativeFormatImporter"],"mainObjectFileID")==local,"native_meta_identity")
        n=verify_doc(path.read_bytes(),raw,c,local)
        rows.append(dict(ordinal=i,format=c["format"],mips=c["mips"],bytes=n,native_serialized_payload_exact=True,editor_raw_reload_exact=True,source_sampler_fields_exact=6,source_color_space_exact=True,generated_guid_localid_stable=True,importer_kind=r["importerKind"],all_five_persistent_storage_fields=True,independent_native_meta_identity=True,source_readable=c["sourceReadable"],final_readable=r["finalReadable"],original_readability_exact=True,meta_unchanged=True,asset_mutation_exact=True))
    need(sum(r["mips"] for r in rows)==46 and sum(r["bytes"] for r in rows)==11534416,"verified_population")
    q=dict(status="OBSERVED_P05_RANK18_RANK20_NATIVE_MIP_PERSISTENCE",prior_run=49264253031,unity_version=result["unityVersion"],rows=rows,textures=4,mips=46,bytes=11534416,source_sampler_fields_exact=24,source_color_spaces_exact=4,prior_generic_importer_run=46370838625,generic_importer_count=sum(r["importer_kind"]=="generic_asset" for r in rows),all_native_serialized_bytes_and_editor_reload_exact=True,generated_identity_stable=True,original_export_guid_verified=False,original_usage_runtime_semantics_verified=False,source_mip_gpu_sampling_verified=False,original_material_binding_verified=False,source_identifiers_published=False,source_payloads_published=False,unity_executed=True,production=False,game=False,device=False,XAPK=False)
    base_fields=("source_readable","final_readable","original_readability_exact","meta_unchanged","asset_mutation_exact")
    prior_rows=[{k:v for k,v in r.items() if k not in base_fields} for r in rows]
    need(dict(q,rows=prior_rows)==native_receipt()["observed"],"prior_native_result_replay")
    q.update(status="OBSERVED_P05_RANK18_RANK20_NATIVE_READABILITY",prior_run=49269271001,original_readability_policy_restored=True,source_readable_count=sum(r["source_readable"] for r in rows),source_nonreadable_count=sum(not r["source_readable"] for r in rows))
    return q

def selftest():
    previous();source.selftest()
    row=dict(importerKind="generic_asset",nativeImporter=False,persistentMainAsset=True,savedPersistent=True,savedMainAsset=True,savedMainTypeTexture2D=True,savedMainObjectExact=True,savedPathExact=True)
    need(storage_identity(row) and storage_identity(dict(row,importerKind="native_format",nativeImporter=True)),"storage_fixture")
    for k in ("persistentMainAsset","savedPersistent","savedMainAsset","savedMainTypeTexture2D","savedMainObjectExact","savedPathExact"):need(not storage_identity(dict(row,**{k:False})),"storage_fixture")
    need(not storage_identity(dict(row,importerKind="other")) and not storage_identity(dict(row,nativeImporter=True)),"storage_fixture")
    c=dict(width=4,height=4,format=10,mips=1,rawBytes=8,srgb=True,sourceReadable=True,filterMode=0,aniso=1,biasBits=0,wrapU=1,wrapV=1,wrapW=1)
    raw=bytes.fromhex("00f8000000000000")
    d=b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!28 &2800000\nTexture2D:\n  m_Width: 4\n  m_Height: 4\n  m_TextureFormat: 10\n  m_MipCount: 1\n  m_ImageCount: 1\n  m_TextureDimension: 2\n  m_CompleteImageSize: 8\n  m_ColorSpace: 1\n  m_IsReadable: 1\n  image data: 8\n  _typelessdata: 00f8000000000000\n  m_StreamData: {offset: 0, size: 0, path: ''}\n  m_TextureSettings: {m_FilterMode: 0, m_Aniso: 1, m_MipBias: 0, m_WrapU: 1, m_WrapV: 1, m_WrapW: 1}\n"
    need(verify_doc(d,raw,c,2800000)==8,"native_control")
    off=d.replace(b"m_IsReadable: 1",b"m_IsReadable: 0")
    need(verify_doc(off,raw,dict(c,sourceReadable=False),2800000)==8,"readability_positive")
    for altered,config0 in ((off,c),(d,dict(c,sourceReadable=False))):
        try:verify_doc(altered,raw,config0,2800000)
        except ValueError:pass
        else:raise AssertionError("wrong readability accepted")
    for altered in (d.replace(b"00f800",b"00f900"),d.replace(b"m_MipCount: 1",b"m_MipCount: 2"),d.replace(b"m_WrapU: 1",b"m_WrapU: 2"),d.replace(b"m_ColorSpace: 1",b"m_ColorSpace: 0"),d.replace(b"m_Width: 4",b"m_Width: 4\n  m_Width: 4")):
        try:verify_doc(altered,raw,c,2800000)
        except ValueError:pass
        else:raise AssertionError("native drift accepted")
    print("GT_P05_RANK18_RANK20_NATIVE_READABILITY_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_NATIVE_READABILITY_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"prior_native_receipt","prior_native_scope","rank19_readability_reference","source_readability_schema","prior_stage_replay","prior_native_result_replay","editor_final_readability","prior_receipt","prior_scope","source_config","color_usage_schema","paths","exact_mip_replay","duplicate_yaml_key","yaml_integer","native_doc_budget","native_document_header","native_document_type","native_local_id","native_descriptor","native_stripped","native_serialized_payload","native_stream","native_sampler","native_sampler_bias","input_drift","editor_result","editor_population","raw_identity","editor_row","generated_identity","native_meta_identity","verified_population"}
        print("GT_P05_RANK18_RANK20_NATIVE_READABILITY_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
