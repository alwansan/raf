#!/usr/bin/env python3
"""Private source TexEnv -> exact native Texture2D -> disposable Material shell.
No original exported GUID, original shader execution, Android or game proof.
"""
import argparse,contextlib,json,math,re,struct
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import yaml
from scripts import gt_p05_rank17_native_readability as native
from scripts import gt_p05_rank17_texture_source_closure as rank

BASE=rank.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank17NativeTexEnvBinding.cs")
need=native.need
sha=native.sha
dump=native.dump
SHADER="Assets/GTSourceTexEnv.shader"
GPU=BASE/"p05-rank17-native-gpu-actual-49363252922.json"
READ=BASE/"p05-rank17-native-readability-actual-49361183187.json"

def previous():
    native.previous()
    r=json.loads(READ.read_text());q=r["observed"]
    need(r["run"]==49361183187 and r["head"]=="8834228e708b79906e0d76251c59aaef85b96d43" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"] and q["textures"]==q["source_nonreadable_count"]==5 and q["mips"]==57 and q["bytes"]==22413432 and q["original_readability_policy_restored"],"readability_receipt")
    g=json.loads(GPU.read_text());v=g["observed"]
    need(g["run"]==49363252922 and g["head"]=="511230619de40e0b9611cd2fad91fbfc25b5b04a" and g["conclusion"]=="success" and g["actual_observed"] and g["independent_aggregate_pass"] and g["strict_gpu_gate_pass"] and g["cleanup_pass"] and g["artifact_api_and_upload_log_digest_agree"] and v["source_mip_gpu_sampling_verified"] and v["exact_before_after_levels"]==57 and v["total_source_sample_observations"]==5586 and not any(v["oracle_before_bad_channels"]+v["oracle_after_bad_channels"]) and not v["original_material_binding_verified"],"gpu_receipt")
    return r

def bits(v):
    need(type(v) in (float,int) and math.isfinite(v),"uv_finite")
    return struct.unpack("<i",struct.pack("<f",v))[0]

def populations(materials):
    need([m["ordinal"] for m in materials]==[0,1],"material_population")
    names=[{s["name"] for s in m["slots"]} for m in materials]
    need(len(names[0])==6 and names[0]==names[1] and all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) for n in names[0]),"source_names")
    slots=[s for m in materials for s in m["slots"]]
    need(all(len(m["slots"])==6 and sum(s["target"]==-1 for s in m["slots"])==(1,4)[i] for i,m in enumerate(materials)),"source_nulls")
    targets=Counter(s["target"] for s in slots if s["target"]>=0)
    need(len(slots)==12 and sum(targets.values())==7 and set(targets)==set(range(5)) and Counter(s["resolution"] for s in slots)=={"null":5,"local":7},"source_pointers")
    need(all((s["target"]==-1)==(s["resolution"]=="null") and len(s["bits"])==4 and all(type(b) is int and -2**31<=b<2**31 for b in s["bits"]) for s in slots),"source_uv")
    return sorted(names[0]),targets

def shader_text(names):
    # Deliberately authored diagnostic shell. No source shader code or defaults.
    props="\n".join('    '+n+' ("GT slot", 2D) = "" {}' for n in names)
    return 'Shader "Hidden/GT/P05Rank17SourceTexEnvShell" {\n Properties {\n'+props+'\n }\n SubShader { Pass {\n HLSLPROGRAM\n #pragma vertex vert\n #pragma fragment frag\n float4 vert(float4 p:POSITION):SV_POSITION { return p; }\n float4 frag():SV_Target { return float4(0,0,0,1); }\n ENDHLSL\n } }\n}\n'

def stage(a):
    old=previous()
    original_actual=rank.prop.actual
    original_normalize=rank.prop.normalize_texenvs
    original_resolve=rank.dep.resolve
    original_config=native.config
    active=False;materials=[];target_ord={};captured=[];queue=[];pending=None
    def actual(*args,**kwargs):
        nonlocal active
        need(not active,"replay_phase")
        q=original_actual(*args,**kwargs);active=True
        return q
    def normalize(*args,**kwargs):
        q=original_normalize(*args,**kwargs)
        if active:
            need(len(materials)<2 and not queue and pending is None and len(q)==6,"material_capture")
            materials.append(dict(ordinal=len(materials),slots=[]))
            queue.extend(q.items())
        return q
    def resolve(owner,ptr,tables):
        nonlocal pending
        t,how=original_resolve(owner,ptr,tables)
        if active and queue:
            name,(expected,uv)=queue.pop(0)
            need(expected==ptr and uv is not None and len(uv)==4 and pending is None,"slot_capture")
            if t is None:
                need(ptr[1]==0 and how=="null","slot_null")
                i=-1
            else:
                need(how in ("local","external_owner"),"slot_target")
                if t not in target_ord:
                    target_ord[t]=len(target_ord);pending=target_ord[t]
                i=target_ord[t]
            materials[-1]["slots"].append(dict(name=name,target=i,bits=[bits(v) for v in uv],resolution=how))
        return t,how
    def config(tree,raw,mips,i):
        nonlocal pending
        need(active and pending==i==len(captured),"payload_target_order")
        c=original_config(tree,raw,mips,i)
        captured.append(dict(ordinal=i,rawSha=c["rawSha"],rawBytes=c["rawBytes"]))
        pending=None
        return c
    with patch.object(native,"EDITOR",EDITOR),patch.object(rank.prop,"actual",side_effect=actual),patch.object(rank.prop,"normalize_texenvs",side_effect=normalize),patch.object(rank.dep,"resolve",side_effect=resolve),patch.object(native,"config",side_effect=config):
        q=native.stage(a)
    need(q==old["source_stage"] and not queue and pending is None and len(target_ord)==len(captured)==5,"source_replay")
    names,targets=populations(materials)
    root=a.project;p=root/"GTPrivate"
    cfg=json.loads((p/"input.json").read_text())
    need(captured==[{k:c[k] for k in ("ordinal","rawSha","rawBytes")} for c in cfg["items"]],"payload_order")
    need(sum(cfg["items"][i]["rawBytes"]*n for i,n in targets.items())==33598296,"slot_bytes")
    shader=root/SHADER;need(not shader.exists(),"shader_path");shader.write_text(shader_text(names))
    dump(p/"texenv-input.json",dict(runId=a.run_id,materials=materials))
    dump(p/"texenv-input-state.json",{SHADER:sha(shader.read_bytes()),"GTPrivate/texenv-input.json":sha((p/"texenv-input.json").read_bytes())})
    return dict(status="STAGED_P05_RANK17_NATIVE_TEXENV_BINDING",prior_readability_run=49361183187,prior_gpu_run=49363252922,exact_source_readability_replay=True,materials=2,texture_names=6,texture_slots=12,bound_slots=7,null_slots=5,distinct_targets=5,local_slots=7,external_slots=0,source_uv_components=48,slot_weighted_bytes=33598296,distinct_bytes=22413432,authored_shell_only=True,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def yaml_material(data):
    need(len(data)<1024*1024,"material_doc_budget")
    s=data.decode("utf-8");h=re.match(r"%YAML 1\.1\r?\n%TAG !u! tag:unity3d\.com,2011:\r?\n--- !u!21 &([1-9][0-9]*)\r?\n",s)
    need(h is not None and not re.search(r"(?m)^---",s[h.end():]),"material_doc_header")
    d=yaml.load(s[h.end():],Loader=native.UniqueLoader)
    need(type(d) is dict and set(d)=={"Material"},"material_doc_type")
    return int(h.group(1)),d["Material"]

def pptr(v,expected):
    need(type(v) is dict and "fileID" in v and set(v)<={"fileID","guid","type"},"material_pointer_schema")
    fid=native.int_field(v,"fileID")
    guid=v.get("guid","0"*32)
    if expected is None:
        return fid==0 and guid=="0"*32
    return fid==expected["localId"] and guid==expected["guid"] and native.int_field(v,"type")==2

def texenvs(d):
    entries=d["m_SavedProperties"]["m_TexEnvs"]
    if type(entries) is dict:return entries
    need(type(entries) is list,"material_texenv_schema")
    out={}
    for x in entries:
        need(type(x) is dict and len(x)==1,"material_texenv_schema")
        k,v=next(iter(x.items()));need(k not in out,"material_texenv_duplicate");out[k]=v
    return out

def verify_slot(v,s,targets):
    need(type(v) is dict and {"m_Texture","m_Scale","m_Offset"}<=set(v),"material_texenv_schema")
    t=s["target"];need(pptr(v["m_Texture"],None if t==-1 else targets[t]),"material_pointer_exact")
    values=[]
    for k in ("m_Scale","m_Offset"):
        x=v[k];need(type(x) is dict and set(x)=={"x","y"},"material_uv_schema")
        values.extend(bits(float(x[a])) for a in ("x","y"))
    need(values==s["bits"],"material_uv_exact")

def verify(a):
    old=previous()
    with patch.object(native,"EDITOR",EDITOR):q=native.verify(a)
    need(q==old["observed"],"native_result_replay")
    root=a.project;p=root/"GTPrivate"
    state=json.loads((p/"texenv-input-state.json").read_text())
    need(set(state)=={SHADER,"GTPrivate/texenv-input.json"} and all(sha((root/k).read_bytes())==v for k,v in state.items()),"texenv_input_drift")
    cfg=json.loads((p/"texenv-input.json").read_text());materials=cfg["materials"];names,targets=populations(materials)
    need(cfg["runId"]==a.run_id and (root/SHADER).read_text()==shader_text(names),"shader_shell_replay")
    r=json.loads((p/"result.json").read_text())
    need(r["runId"]==a.run_id and r["privateGuard"] and r["materialShaderNamesExact"] and r["materialShaderIdentity"] and r["texturesUnchangedDuringBinding"] and r["materialsComplete"],"editor_material_receipt")
    marker=a.guard/"editor-output-private";driver=a.guard/"unity-driver.tsv"
    need(marker.is_file() and marker.read_text().strip()==a.run_id and driver.is_file() and len(driver.read_text().splitlines())==3,"private_guard")
    shmeta=yaml.load((root/(SHADER+".meta")).read_text(),Loader=native.UniqueLoader)
    shader=dict(guid=r["materialShaderGuid"],localId=r["materialShaderLocalId"])
    need(re.fullmatch("[0-9a-f]{32}",shader["guid"]) is not None and shmeta["guid"]==shader["guid"] and "ShaderImporter" in shmeta and type(shader["localId"]) is int and shader["localId"]>0,"shader_meta")
    tex=r["rows"];obs=r["materials"]
    need([x["ordinal"] for x in obs]==[0,1],"editor_material_population")
    guids={x["guid"] for x in tex}|{shader["guid"]};rows=[]
    for m,o in zip(materials,obs,strict=True):
        need(all(o[k] is True for k in ("beforeSave","afterReload","shaderExact","identityStable","metaUnchanged")) and o["slots"]==6 and o["bound"]==(5,2)[m["ordinal"]] and o["nulls"]==(1,4)[m["ordinal"]] and o["uvComponents"]==24,"editor_material_row")
        path=root/"Assets/GTNative"/("m%d.mat"%m["ordinal"]);ident,d=yaml_material(path.read_bytes())
        meta=yaml.load(Path(str(path)+".meta").read_text(),Loader=native.UniqueLoader)
        need(ident==o["localId"] and re.fullmatch("[0-9a-f]{32}",o["guid"]) is not None and o["guid"] not in guids and meta["guid"]==o["guid"] and native.int_field(meta["NativeFormatImporter"],"mainObjectFileID")==ident,"material_identity")
        guids.add(o["guid"])
        # Shader assets may use a type-3 external PPtr. Its GUID/fileID must be exact.
        sp=d["m_Shader"]
        need(type(sp) is dict and set(sp)=={"fileID","guid","type"} and native.int_field(sp,"fileID")==shader["localId"] and sp["guid"]==shader["guid"] and native.int_field(sp,"type") in (2,3),"material_shader_pptr")
        slots=texenvs(d);need(set(slots)==set(names),"material_names_exact")
        for x in m["slots"]:verify_slot(slots[x["name"]],x,tex)
        rows.append(dict(ordinal=m["ordinal"],texture_slots=6,bound_slots=(5,2)[m["ordinal"]],null_slots=(1,4)[m["ordinal"]],uv_components=24,editor_api_exact=True,independent_yaml_exact=True,generated_identity_stable=True,shader_shell_identity_exact=True))
    return dict(status="OBSERVED_P05_RANK17_NATIVE_TEXENV_BINDING",prior_readability_run=49361183187,prior_gpu_run=49363252922,unity_version=q["unity_version"],materials=2,texture_names=6,texture_slots=12,bound_slots=7,null_slots=5,distinct_targets=5,local_source_slots=7,external_source_slots=0,source_uv_components=48,shared_slot_references=2,rows=rows,exact_native_readability_replay=True,all_source_texenv_shell_bindings_exact=True,authored_shell_only=True,source_shader_execution_verified=False,original_material_binding_verified=False,original_export_guid_verified=False,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();native.selftest()
    s=dict(name="fixture",target=0,bits=[bits(x) for x in (1,-2,.25,-.5)])
    t=[dict(guid="a"*32,localId=2800000)]
    v=dict(m_Texture=dict(fileID="2800000",guid="a"*32,type="2"),m_Scale=dict(x="1",y="-2"),m_Offset=dict(x=".25",y="-.5"))
    verify_slot(v,s,t)
    verify_slot(dict(v,m_Texture=dict(fileID="0")),dict(s,target=-1),t)
    for x in (dict(v,m_Texture=dict(fileID="2800001",guid="a"*32,type="2")),dict(v,m_Texture=dict(fileID="2800000",guid="b"*32,type="2")),dict(v,m_Offset=dict(x=".25",y="-.4")),dict(v,m_Texture=dict(fileID="0"))):
        try:verify_slot(x,s,t)
        except ValueError:pass
        else:raise AssertionError("bad pointer or UV accepted")
    print("GT_P05_RANK17_NATIVE_TEXENV_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK17_NATIVE_TEXENV_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"readability_receipt","gpu_receipt","uv_finite","material_population","source_names","source_nulls","source_pointers","source_uv","replay_phase","material_capture","slot_capture","slot_null","slot_target","payload_target_order","source_replay","payload_order","slot_bytes","shader_path","material_doc_budget","material_doc_header","material_doc_type","material_pointer_schema","material_texenv_schema","material_texenv_duplicate","material_pointer_exact","material_uv_schema","material_uv_exact","native_result_replay","texenv_input_drift","shader_shell_replay","editor_material_receipt","private_guard","shader_meta","editor_material_population","editor_material_row","material_identity","material_shader_pptr","material_names_exact","paths"}
        print("GT_P05_RANK17_NATIVE_TEXENV_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
