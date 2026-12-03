"""Isolated named imports for all 18 entries of the four multi-entry objects.
Preserve every repeated-name entry separately; no production indices or dedup.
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
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write,rename_entry,COUNTERS,FLAGS
from scripts.gt_nonfft_named_singleton_editor import named_source
from scripts.gt_zip2_payloads import fingerprint,safe

def validate_metrics(m):
    need(type(m) is list and len(m)==8 and all(type(v) is int for v in m))
    # Exact cohort proven by the source declaration and name experiments.
    need(m==[60,56,12,0,44,44,44,44])

def validate(r,run):
    extra=("uniqueAdmitted","repeatedAdmitted","uniqueExact","repeatedExact")
    need(type(r) is dict and set(r)=={"runId","unityVersion","phase",*COUNTERS,*FLAGS,*extra})
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete")
    need(all(type(r[k]) is int and 0<=r[k]<=18 for k in COUNTERS+extra))
    need(all(type(r[k]) is bool for k in FLAGS))
    need(all(r[k] for k in FLAGS[:4]) and not any(r[k] for k in FLAGS[4:]))
    need(r["admitted"]==r["sourceUnchanged"]==18)
    need(r["uniqueAdmitted"]==6 and r["repeatedAdmitted"]==12)
    need(r["uniqueExact"]<=6 and r["repeatedExact"]<=12 and r["uniqueExact"]+r["repeatedExact"]==r["workgroupExact"])
    need(r["workgroupExact"]<=r["workgroupReturned"]<=r["findIndexZero"]<=r["imported"]<=18)
    need(r["hasKernel"]<=r["imported"] and r["importerMatches"]<=r["imported"])
    return {k:r[k] for k in COUNTERS+extra}

def prepare(root,prior,private,state,scratch,run_id,helper,compiler):
    import UnityPy
    need(RUN.fullmatch(run_id) and not private.exists() and not state.exists())
    r=read(prior,65536)
    need(r["actual_run"]==47171020838 and r["conclusions"]["actual"]=="success")
    o=r["observed"]
    need(o["name_admission_counts"][1]==[12,0,44] and o["observation_counts"][1]==[[44,44]]*3 and o["phase_counts"][1]==[0,0,0,0,0,0,18])
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    private.mkdir(mode=0o700);seen=set();rows=[];metrics=[0]*8;objects=0;repeated_groups=0
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in PINS and key not in seen)
            seen.add(key);digest,num=PINS[key];raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,num)
            if key==FFT or num==1:continue
            objects+=1
            a=classify_object(tree,raw,num)
            need(tuple(a[k] for k in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            frequency=Counter(k["name"] for k in ks)
            repeated_groups+=sum(n>1 for n in frequency.values())
            for k in ks:
                binary,group=exact_program(k);need(rdef_category(binary)==0)
                d=scan(binary,helper);need(d is not None)
                points=resource_points(k);a,b=compare(points,d)
                need(all(row[0]==len(points[j]) and sum(row[1:])==0 for j,row in enumerate(a)))
                need(all(sum(row[1:])==0 for j,row in enumerate(b) if j!=4))
                t=k["variantMap"][0][1]["textures"];f,rev=sampler_census(t,d)
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                need(f[0]==[0,len(t)-b[4][2],0,b[4][2],0,0] and rev[0]==[0,b[4][2],0])
                with tempfile.TemporaryDirectory(prefix="gt-named-multi-",dir=scratch) as td:
                    source,m=named_source(binary,group,k,d,compiler,Path(td))
                metrics=[a+b for a,b in zip(metrics,m)]
                file=str(len(rows))+".compute";write(private/file,source)
                rows.append(dict(file=file,name=k["name"],x=group[0],y=group[1],z=group[2],sha=fingerprint(private/file)[1],repeated=frequency[k["name"]]>1))
        del env
    need(seen==set(PINS) and objects==4 and len(rows)==18 and repeated_groups==4)
    need(sum(r["repeated"] for r in rows)==12)
    validate_metrics(metrics)
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    write(private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(state,(json.dumps(dict(run=run_id,inputs={p.name:list(fingerprint(p)) for p in private.iterdir()},metrics=metrics),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_NAMED_MULTI_STAGE_PASS objects=4 entries=18 named_roundtrip=18",flush=True)

def verify(root,private,state,editor,run_id,outcome,output):
    saved=read(state,65536);need(saved["run"]==run_id and RUN.fullmatch(run_id))
    validate_metrics(saved["metrics"])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run_id and outcome=="success")
    need(not (editor/"Assets/Probe").exists() and not (editor/"Assets/Probe.meta").exists())
    need(not any((editor/"Assets").rglob("*.compute")))
    c=validate(read(private/"result.json",8192),run_id)
    r=dict(status="COMPLETE_NONFFT_NAMED_MULTI_ISOLATED_UNITY_IMPORT_OBSERVATION",**c,
           authenticated_multi_entry_objects=4,isolated_entry_count=18,renamed_hlsl_roundtrip_structural_match=18,
           named_descriptor_rows=60,source_name_rows=56,admitted_original_names=44,exact_name_observations=[44,44,44],
           repeated_name_groups=4,repeated_entries_preserved=12,multi_entry_object_assembly_verified=False,vulkan_editor_control_pass=True,source_rehash_verified=True,private_inputs_unchanged=True,
           original_guid_installed=False,original_resource_bindings_verified=False,original_runtime_indices_verified=False,
           semantic_or_numeric_parity=False,dispatch_executed=False,full_dependency_closure=False,
           production=False,unity=True,device=False,XAPK=False)
    write(output,(json.dumps(r,sort_keys=True)+"\n").encode());print("GT_NONFFT_NAMED_MULTI_EDITOR "+json.dumps(r,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
        else:verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_NAMED_MULTI_EDITOR_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
