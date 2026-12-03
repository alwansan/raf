"""Named explicit map A singleton Unity import experiment, same four source objects.
No name substitution for invalid original identifiers or unproved sampler names.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import subprocess
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,reflection_schema
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_explicit_bindings import expected,partition
from scripts.gt_nonfft_original_names import rename,original_names,reflection,observed_names,run,MAX
from scripts.gt_nonfft_resource_names import hlsl_tokens
from scripts.gt_nonfft_resource_index_fields import rdef_category
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write,rename_entry,validate
from scripts.gt_zip2_payloads import fingerprint,safe

def named_source(raw,group,k,d,compiler,tmp):
    want=expected(d,"A")
    p=subprocess.run([str(compiler),"A"],input=raw,capture_output=True,timeout=35,check=False)
    need(p.returncode==0 and 20<=len(p.stdout)<=MAX)
    orig=tmp/"orig.spv";orig.write_bytes(p.stdout)
    need(run(["spirv-val","--target-env","vulkan1.1",str(orig)]).returncode==0)
    baseline=reflection(orig)
    need(is_compute(module(orig),group) and partition(want,baseline)==[len(d),0,0,0])
    names=original_names(k,d);data,cat=rename(p.stdout,names)
    a=Counter(cat.values());admitted={s:n for s,n in names.items() if cat[s]==2}
    named=tmp/"named.spv";named.write_bytes(data)
    need(run(["spirv-val","--target-env","vulkan1.1",str(named)]).returncode==0)
    direct=reflection(named)
    need(is_compute(module(named),group) and reflection_schema(direct)==reflection_schema(baseline))
    out=tmp/"named.comp.hlsl"
    need(run(["spirv-cross",str(named),"--hlsl","--shader-model","50","--output",str(out)]).returncode==0)
    need(out.is_file() and 0<out.stat().st_size<=1024*1024)
    hlsl=rename_entry(out.read_text(encoding="utf-8"),k["name"])
    src=tmp/"entry.comp.hlsl";src.write_text(hlsl,encoding="utf-8")
    rt=tmp/"rt.spv"
    need(run(["glslangValidator","-V","-D","-S","comp","-e",k["name"],"-o",str(rt),str(src)]).returncode==0)
    need(run(["spirv-val","--target-env","vulkan1.1",str(rt)]).returncode==0)
    final=reflection(rt);need(is_compute(module(rt),group) and reflection_schema(final)==reflection_schema(baseline))
    tok=hlsl_tokens(hlsl)
    metrics=[len(d),len(names),a[0],a[1],a[2],observed_names(direct,admitted),
             sum(tok[n]>0 for n in admitted.values()),observed_names(final,admitted)]
    return ("#pragma kernel "+k["name"]+"\n#pragma only_renderers vulkan\n#pragma target 5.0\n"+hlsl).encode(),metrics

def validate_metrics(m):
    need(type(m) is list and len(m)==8 and all(type(v) is int for v in m))
    # Exact cohort proven by the source declaration and name experiments.
    need(m[:5]==[20,17,3,0,14] and m[5:]==[13,13,13])

def prepare(root,prior,private,state,scratch,run_id,helper,compiler):
    import UnityPy
    need(RUN.fullmatch(run_id) and not private.exists() and not state.exists())
    r=read(prior,65536)
    need(r["actual_run"]==47171020838 and r["conclusions"]["actual"]=="success")
    o=r["observed"]
    need(o["name_admission_counts"][0]==[3,0,14] and o["observation_counts"][0]==[[14,13]]*3 and o["phase_counts"][0]==[0,0,0,0,0,0,4])
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    private.mkdir(mode=0o700);seen=set();rows=[];metrics=[0]*8
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in PINS and key not in seen)
            seen.add(key);digest,num=PINS[key];raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,num)
            if key==FFT or num!=1:continue
            a=classify_object(tree,raw,num)
            need(tuple(a[k] for k in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(1,1,1,0,0))
            k=ks[0];binary,group=exact_program(k);need(rdef_category(binary)==0)
            d=scan(binary,helper);need(d is not None)
            points=resource_points(k);a,b=compare(points,d)
            need(all(row[0]==len(points[j]) and sum(row[1:])==0 for j,row in enumerate(a)))
            need(all(sum(row[1:])==0 for j,row in enumerate(b) if j!=4))
            t=k["variantMap"][0][1]["textures"];f,rev=sampler_census(t,d)
            need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
            need(f[0]==[0,len(t)-b[4][2],0,b[4][2],0,0] and rev[0]==[0,b[4][2],0])
            with tempfile.TemporaryDirectory(prefix="gt-named-singleton-",dir=scratch) as td:
                source,m=named_source(binary,group,k,d,compiler,Path(td))
            metrics=[a+b for a,b in zip(metrics,m)]
            file=str(len(rows))+".compute";write(private/file,source)
            rows.append(dict(file=file,name=k["name"],x=group[0],y=group[1],z=group[2],sha=fingerprint(private/file)[1]))
        del env
    need(seen==set(PINS) and len(rows)==4)
    validate_metrics(metrics)
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    write(private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(state,(json.dumps(dict(run=run_id,inputs={p.name:list(fingerprint(p)) for p in private.iterdir()},metrics=metrics),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_NAMED_SINGLETON_STAGE_PASS objects=4 named_roundtrip=4",flush=True)

def verify(root,private,state,editor,run_id,outcome,output):
    saved=read(state,65536);need(saved["run"]==run_id and RUN.fullmatch(run_id))
    validate_metrics(saved["metrics"])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run_id and outcome=="success")
    need(not (editor/"Assets/Probe").exists() and not (editor/"Assets/Probe.meta").exists())
    need(not any((editor/"Assets").rglob("*.compute")))
    c=validate(read(private/"result.json",8192),run_id)
    r=dict(status="COMPLETE_NONFFT_NAMED_SINGLETON_UNITY_IMPORT_OBSERVATION",**c,
           authenticated_single_entry_objects=4,renamed_hlsl_roundtrip_structural_match=4,
           named_descriptor_rows=20,source_name_rows=17,admitted_original_names=14,exact_name_observations=[13,13,13],
           historical_unnamed_workgroup_exact=3,vulkan_editor_control_pass=True,source_rehash_verified=True,private_inputs_unchanged=True,
           original_guid_installed=False,original_resource_bindings_verified=False,original_runtime_indices_verified=False,
           semantic_or_numeric_parity=False,dispatch_executed=False,full_dependency_closure=False,
           production=False,unity=True,device=False,XAPK=False)
    write(output,(json.dumps(r,sort_keys=True)+"\n").encode());print("GT_NONFFT_NAMED_SINGLETON_EDITOR "+json.dumps(r,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
        else:verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_NAMED_SINGLETON_EDITOR_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
