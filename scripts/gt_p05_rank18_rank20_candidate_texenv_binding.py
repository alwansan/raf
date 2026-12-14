#!/usr/bin/env python3
"""Join exact rank18/rank20 source TexEnv slots and native Texture2D assets to
the previously compiled original-name shader candidates. No authored shell,
original exported GUID restoration, executed variant or game proof.
"""
import argparse, contextlib, json, math, re, struct
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import yaml
from scripts import gt_p05_rank18_rank20_native_gpu as gpu

native = gpu.native
source = native.source
p18, p20 = source.stream.old.prop, source.rank20.prop
BASE, need, sha, dump = gpu.BASE, gpu.need, gpu.sha, gpu.dump
EDITOR = Path("android-port/Experiments/GT/Editor/P05Rank18Rank20CandidateTexEnvBinding.cs")
GPU = BASE / "p05-rank18-rank20-native-gpu-actual-49286827391.json"
RANKS = (18,20)
COUNTS = {18:(4,3,1),20:(1,1,0)}
SHADERS = ("Assets/GTSourceRank18.shader","Assets/GTSourceRank20.shader")

def previous():
    r = gpu.previous()
    g = json.loads(GPU.read_text())
    q = g["observed"]
    need(g["run"] == 49286827391 and g["head"] == "8e539d635ada7854f85b4a8c9ffa36e8293a7272" and g["conclusion"] == "success"
         and g["actual_observed"] and g["artifact_api_and_upload_log_digest_agree"]
         and g["independent_aggregate_pass"] and g["strict_gpu_gate_pass"] and g["cleanup_pass"],
         "gpu_receipt")
    need(q["source_mip_gpu_sampling_verified"] and q["exact_before_after_levels"] == 46
         and q["total_source_sample_observations"] == 4520 and q["textures"] == 4
         and q["bytes"] == 11534416 and not any(q["oracle_before_bad_channels"] + q["oracle_after_bad_channels"])
         and not q["original_material_binding_verified"], "gpu_scope")
    return r,{18:p18.previous(),20:p20.previous()}

def bits(v):
    need(type(v) in (int,float) and math.isfinite(v),"uv_finite")
    return struct.unpack("<i",struct.pack("<f",v))[0]

def candidate(data, expected, arm):
    need(type(data) is bytes and 0 < len(data) <= 64*1024*1024
         and sha(data) == expected["shader_sha256"][arm],"candidate_bytes")
    return data

def population(rows):
    need([r["rank"] for r in rows] == list(RANKS) and [r["ordinal"] for r in rows] == [0,1],"material_order")
    seen=[]
    for r in rows:
        n,b,z=COUNTS[r["rank"]]
        slots=r["slots"]
        need(len(slots)==n and len({s["name"] for s in slots})==n
             and sum(s["target"]==-1 for s in slots)==z,"slot_population")
        need(all(type(s["name"]) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",s["name"])
                 and len(s["bits"])==4 and all(type(v) is int and -2**31<=v<2**31 for v in s["bits"])
                 and ((s["target"]==-1 and s["resolution"]=="null") or
                      (type(s["target"]) is int and 0<=s["target"]<4 and s["resolution"]=="local")) for s in slots),"slot_schema")
        seen.extend(s["target"] for s in slots if s["target"]>=0)
        need(len([s for s in slots if s["target"]>=0])==b,"bound_count")
    need(seen==list(range(4)),"texture_capture_order")

def stage(a):
    r, expected = previous()
    dep = source.stream.old.dep
    need(dep is source.rank20.dep,"resolver_identity")
    rows, targets, payloads, shaders = [], [], [], []
    queue = []
    pending = None
    active = None
    original_resolve = dep.resolve
    original_config = native.config

    def property_wrapper(fn,rank):
        def run(sub):
            nonlocal active
            need(not queue and pending is None,"previous_slot_closure")
            active=None
            q=fn(sub)
            need(len(shaders)==RANKS.index(rank),"candidate_order")
            shaders.append(candidate((sub.project/"Assets/GTNative0.shader").read_bytes(),expected[rank],0))
            candidate((sub.project/"Assets/GTNative1.shader").read_bytes(),expected[rank],1)
            active=rank
            return q
        return run

    def slot_wrapper(fn,rank):
        def normalize(*args,**kwargs):
            q=fn(*args,**kwargs)
            if active==rank:
                need(not queue and pending is None and len(rows)==RANKS.index(rank)
                     and len(q)==COUNTS[rank][0],"material_capture")
                rows.append(dict(ordinal=len(rows),rank=rank,slots=[]))
                queue.extend(q.items())
            return q
        return normalize

    def resolve(owner,ptr,tables):
        nonlocal pending
        t,how=original_resolve(owner,ptr,tables)
        if queue:
            name,(wanted,uv)=queue.pop(0)
            need(wanted==ptr and uv is not None and len(uv)==4 and pending is None,"slot_order")
            if t is None:
                need(ptr==(0,0) and how=="null","null_slot")
                i=-1
            else:
                need(how=="local" and t not in targets,"target_identity")
                i=len(targets)
                targets.append(t)
                pending=i
            rows[-1]["slots"].append(dict(name=name,target=i,bits=[bits(v) for v in uv],resolution=how))
        return t,how

    def config(tree,raw,mips,i):
        nonlocal pending
        need(pending==i==len(payloads),"payload_order")
        c=original_config(tree,raw,mips,i)
        payloads.append(dict(ordinal=i,rawSha=c["rawSha"],rawBytes=c["rawBytes"]))
        pending=None
        return c

    with ExitStack() as stack:
        for rank,p in ((18,p18),(20,p20)):
            stack.enter_context(patch.object(p,"actual",side_effect=property_wrapper(p.actual,rank)))
            stack.enter_context(patch.object(p,"normalize_texenvs",side_effect=slot_wrapper(p.normalize_texenvs,rank)))
        stack.enter_context(patch.object(dep,"resolve",side_effect=resolve))
        stack.enter_context(patch.object(native,"config",side_effect=config))
        stack.enter_context(patch.object(native,"EDITOR",EDITOR))
        q=native.stage(a)
    need(q==r["source_stage"] and not queue and pending is None and len(targets)==len(payloads)==4
         and len(shaders)==2,"exact_source_replay")
    population(rows)
    p=a.project/"GTPrivate"
    cfg=json.loads((p/"input.json").read_text())
    need(payloads==[{k:c[k] for k in ("ordinal","rawSha","rawBytes")} for c in cfg["items"]],"payload_rejoin")
    for path,data in zip(SHADERS,shaders,strict=True):
        with (a.project/path).open("xb") as f:f.write(data)
    dump(p/"texenv-input.json",dict(runId=a.run_id,materials=rows))
    paths=(*SHADERS,"GTPrivate/texenv-input.json")
    dump(p/"texenv-input-state.json",{k:sha((a.project/k).read_bytes()) for k in paths})
    return dict(status="STAGED_P05_RANK18_RANK20_CANDIDATE_TEXENV",
                prior_readability_run=49285128324,prior_gpu_run=49286827391,
                prior_candidate_runs=[49218779716,49221474672],
                exact_readability_source_replay=True,exact_source_derived_candidate_bytes=True,
                materials=2,texture_slots=5,bound_slots=4,null_slots=1,distinct_targets=4,source_uv_components=20,
                source_properties=[8,9],source_passes=[2,2],previously_compiled_routes=[21,13],
                previously_compared_module_sets=[42,26],source_identifiers_published=False,
                source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def yaml_material(data):
    need(len(data)<1024*1024,"material_budget")
    text=data.decode("utf-8")
    h=re.match(r"%YAML 1\.1\r?\n%TAG !u! tag:unity3d\.com,2011:\r?\n--- !u!21 &([1-9][0-9]*)\r?\n",text)
    need(h is not None and not re.search(r"(?m)^---",text[h.end():]),"material_header")
    d=yaml.load(text[h.end():],Loader=native.UniqueLoader)
    need(type(d) is dict and set(d)=={"Material"},"material_type")
    return int(h.group(1)),d["Material"]

def entries(v):
    if type(v) is dict:return v
    need(type(v) is list,"texenv_schema")
    result={}
    for x in v:
        need(type(x) is dict and len(x)==1,"texenv_schema")
        k,y=next(iter(x.items()))
        need(k not in result,"duplicate_texenv")
        result[k]=y
    return result

def pointer(v,expected,shader=False):
    need(type(v) is dict and "fileID" in v and set(v)<={"fileID","guid","type"},"pointer_schema")
    fid=native.int_field(v,"fileID")
    if expected is None:return fid==0 and v.get("guid","0"*32)=="0"*32
    return fid==expected["localId"] and v.get("guid")==expected["guid"] and native.int_field(v,"type") in ((2,3) if shader else (2,))

def verify_slot(v,s,targets):
    need(type(v) is dict and {"m_Texture","m_Scale","m_Offset"}<=set(v),"texenv_schema")
    t=s["target"]
    need(pointer(v["m_Texture"],None if t==-1 else targets[t]),"texture_pointer")
    uv=[]
    for k in ("m_Scale","m_Offset"):
        z=v[k];need(type(z) is dict and set(z)=={"x","y"},"uv_schema")
        uv.extend(bits(float(z[a])) for a in ("x","y"))
    need(uv==s["bits"],"uv_exact")

def verify(a):
    r,expected=previous()
    with patch.object(native,"EDITOR",EDITOR):q=native.verify(a)
    need(q==r["observed"],"readability_result_replay")
    p=a.project/"GTPrivate"
    state=json.loads((p/"texenv-input-state.json").read_text())
    need(set(state)==set((*SHADERS,"GTPrivate/texenv-input.json")) and all(sha((a.project/k).read_bytes())==v for k,v in state.items()),"texenv_input_drift")
    cfg=json.loads((p/"texenv-input.json").read_text())
    v=json.loads((p/"result.json").read_text())
    need(cfg["runId"]==v["runId"]==a.run_id and v["privateGuard"] and v["materialsComplete"] and v["texturesUnchangedDuringBinding"],"editor_receipt")
    marker=a.guard/"editor-output-private";driver=a.guard/"unity-driver.tsv"
    need(marker.is_file() and marker.read_text().strip()==a.run_id and driver.is_file() and len(driver.read_text().splitlines())==3,"private_guard")
    population(cfg["materials"])
    need([x["ordinal"] for x in v["materials"]]==[0,1],"editor_material_order")
    targets=v["rows"]
    guids={x["guid"] for x in targets}
    result=[]
    for m,o,sp in zip(cfg["materials"],v["materials"],SHADERS,strict=True):
        i=m["ordinal"];rank=m["rank"];n,b,z=COUNTS[rank]
        candidate((a.project/sp).read_bytes(),expected[rank],0)
        shmeta=yaml.load((a.project/(sp+".meta")).read_text(),Loader=native.UniqueLoader)
        sg=o["shaderGuid"];sid=o["shaderLocalId"]
        need(re.fullmatch("[0-9a-f]{32}",sg) is not None and sg not in guids and shmeta["guid"]==sg
             and "ShaderImporter" in shmeta and type(sid) is int and sid>0,"shader_meta")
        guids.add(sg)
        need(o["rank"]==rank and o["slots"]==n and o["bound"]==b and o["nulls"]==z and o["uvComponents"]==4*n
             and o["candidatePropertyCount"]==(8 if rank==18 else 9) and o["candidatePassCount"]==2
             and o["candidateTextureCount"]==n and o["candidateSupported"] and
             all(o[k] is True for k in ("beforeSave","afterReload","shaderExact","identityStable","metaUnchanged","materialShaderNamesExact")),"editor_material_row")
        path=a.project/"Assets/GTNative"/("m%d.mat"%i)
        ident,d=yaml_material(path.read_bytes())
        meta=yaml.load(Path(str(path)+".meta").read_text(),Loader=native.UniqueLoader)
        mg=o["guid"]
        need(re.fullmatch("[0-9a-f]{32}",mg) is not None and mg not in guids and ident==o["localId"]
             and meta["guid"]==mg and native.int_field(meta["NativeFormatImporter"],"mainObjectFileID")==ident,"material_meta")
        guids.add(mg)
        need(pointer(d["m_Shader"],dict(guid=sg,localId=sid),True),"shader_pointer")
        slots=entries(d["m_SavedProperties"]["m_TexEnvs"])
        need(set(slots)=={s["name"] for s in m["slots"]},"slot_names")
        for s in m["slots"]:verify_slot(slots[s["name"]],s,targets)
        result.append(dict(rank=rank,ordinal=i,texture_slots=n,bound_slots=b,null_slots=z,uv_components=4*n,
                           source_candidate_identity_exact=True,editor_api_exact=True,independent_yaml_exact=True,
                           generated_identity_stable=True,source_candidate_supported=True))
    return dict(status="OBSERVED_P05_RANK18_RANK20_CANDIDATE_TEXENV",
                prior_readability_run=49285128324,prior_gpu_run=49286827391,prior_candidate_runs=[49218779716,49221474672],
                unity_version=q["unity_version"],materials=2,texture_slots=5,bound_slots=4,null_slots=1,distinct_targets=4,
                source_uv_components=20,textures=4,mips=46,bytes=11534416,source_sampler_fields_exact=24,source_color_spaces_exact=4,
                source_properties=[8,9],source_passes=[2,2],previously_compiled_routes=[21,13],previously_compared_module_sets=[42,26],
                exact_source_derived_candidate_bytes=True,exact_native_readability_replay=True,textures_unchanged_during_binding=True,
                all_source_texenv_candidate_bindings_exact=True,rows=result,source_saved_numeric_properties_restored=False,
                source_serialized_keywords_restored=False,source_variant_execution_verified=False,original_export_guid_verified=False,
                original_material_binding_verified=False,source_identifiers_published=False,source_payloads_published=False,
                production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    native.selftest()
    data=b"authored candidate"
    need(candidate(data,{"shader_sha256":[sha(data)]},0)==data,"candidate_fixture")
    t=[dict(guid="a"*32,localId=2800000)]
    s=dict(name="fixture",target=0,bits=[bits(x) for x in (1,-2,.25,-.5)])
    d=dict(m_Texture=dict(fileID="2800000",guid="a"*32,type="2"),m_Scale=dict(x="1",y="-2"),m_Offset=dict(x=".25",y="-.5"))
    verify_slot(d,s,t)
    verify_slot(dict(d,m_Texture=dict(fileID="0")),dict(s,target=-1),t)
    for bad in (dict(d,m_Texture=dict(fileID="2800001",guid="a"*32,type="2")),dict(d,m_Offset=dict(x=".25",y="-.4")),dict(d,m_Texture=dict(fileID="0"))):
        try:verify_slot(bad,s,t)
        except ValueError:pass
        else:raise AssertionError("bad TexEnv accepted")
    try:candidate(data+b"x",{"shader_sha256":[sha(data)]},0)
    except ValueError:pass
    else:raise AssertionError("candidate mutation accepted")
    print("GT_P05_RANK18_RANK20_CANDIDATE_TEXENV_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id")
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q)
        print("GT_P05_RANK18_RANK20_CANDIDATE_TEXENV_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"gpu_receipt","gpu_scope","uv_finite","candidate_bytes","material_order","slot_population","slot_schema","bound_count","texture_capture_order","resolver_identity","previous_slot_closure","candidate_order","material_capture","slot_order","null_slot","target_identity","payload_order","exact_source_replay","payload_rejoin","material_budget","material_header","material_type","texenv_schema","duplicate_texenv","pointer_schema","texture_pointer","uv_schema","uv_exact","readability_result_replay","texenv_input_drift","editor_receipt","private_guard","editor_material_order","shader_meta","editor_material_row","material_meta","shader_pointer","slot_names","paths"}
        print("GT_P05_RANK18_RANK20_CANDIDATE_TEXENV_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
