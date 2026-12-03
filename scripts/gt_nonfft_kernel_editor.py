"""Read-only source-authenticated nonFFT kernel API witness in isolated Unity.
Private staging only; never publish names, indices, bytecode or paths.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_kernel_identity import entry_row,partition
from scripts.gt_install_original_compute_resources import full_trace,identify,snapshot
from scripts.gt_compute_resource_editor import RUN,need,load,write,jsonwrite
from scripts.gt_zip2_payloads import fingerprint,safe

def queries(root):
    import UnityPy
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    names={}; kernels={}; counts=Counter()
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in PINS and key not in names)
            digest,num=PINS[key];raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,num);name=tree.get("m_Name")
            need(type(name) is str and 0<len(name)<=256);names[key]=name
            if key==FFT:continue
            r=classify_object(tree,raw,num)
            need(tuple(r[x] for x in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            rows=[entry_row(k) for k in ks]
            p=partition(rows)
            counts.update({k:p[k] for k in ("entries","distinct_name_groups","repeated_name_entries","same_selector_conflict_groups")})
            kernels[key]=[dict(name=n,x=g[0],y=g[1],z=g[2]) for n,_,g,_ in rows]
        del env
    need(set(names)==set(PINS) and len(kernels)==8)
    need(tuple(counts[k] for k in ("entries","distinct_name_groups","repeated_name_entries","same_selector_conflict_groups"))==(22,14,12,4))
    return names,kernels

def prepare(root,project,trace,prior,private,state,run):
    need(RUN.fullmatch(run) and not private.exists() and not state.exists())
    r=load(prior,65536)
    need(r["actual_run"]==47153524093 and r["conclusions"]["actual"]=="success")
    need(r["observed"]["all_distinct_workgroups"]==4 and r["observed"]["metadata_namespace_group_counts"]==[[0,0,4,0,0]]*4)
    names,kernels=queries(root)
    gids,_,total,foreign=full_trace(load(trace,128*1024*1024),names)
    need((total,foreign)==(13,4))
    paths=identify(project/"Assets",names,gids)
    before=snapshot(project)
    private.mkdir(mode=0o700)
    rows=[]
    for i,key in enumerate(sorted(kernels)):
        file=str(i)+".asset";src="Assets/"+paths[key]
        for old,new in ((src,file),(src+".meta",file+".meta")):
            p=project/old;fp=fingerprint(p)
            need(fp==before[0][old] and 0<fp[0]<=32*1024*1024)
            write(private/new,p.read_bytes());need(fingerprint(private/new)==fp)
        rows.append(dict(file=file,guid=gids[key],assetSha=before[0][src][1],
                         metaSha=before[0][src+".meta"][1],kernels=kernels[key]))
    need(len({x["guid"] for x in rows})==8)
    jsonwrite(private/"query.json",{"rows":rows})
    jsonwrite(state,dict(run=run,files=before[0],dirs=sorted(before[1]),
                         inputs={p.name:list(fingerprint(p)) for p in private.iterdir()}))
    need(snapshot(project)==before and all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    print("GT_NONFFT_KERNEL_EDITOR_STAGE_PASS objects=8 entries=22 names=14",flush=True)

BOUNDS={"admitted":8,"imported":8,"guidMatches":8,"localIdMatches":8,"pairBytesUnchanged":8,
        "objectsQueried":8,"indexQueries":22,"indexReturned":22,"indexExactWorkgroup":22,
        "nameQueries":14,"hasTrue":14,"findReturned":14,"findInExpectedGroup":14,
        "findGroupWorkgroupMatch":14,"singletonFindQueries":10,"singletonFindExact":10,
        "repeatedFindQueries":4,"repeatedFindInExpectedGroup":4}
FLAGS=("guardVerified","targetsRemoved","dispatchExecuted","gamePlayerBuilt","deviceTested")

def validate(r,run):
    need(type(r) is dict and set(r)=={"runId","unityVersion","phase",*BOUNDS,*FLAGS})
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete")
    need(all(type(r[k]) is int and 0<=r[k]<=v for k,v in BOUNDS.items()))
    need(all(type(r[k]) is bool for k in FLAGS))
    need(r["guardVerified"] and r["targetsRemoved"] and not any(r[k] for k in FLAGS[2:]))
    need(all(r[k]==BOUNDS[k] for k in ("admitted","imported","guidMatches","localIdMatches","pairBytesUnchanged","objectsQueried","indexQueries","nameQueries","singletonFindQueries","repeatedFindQueries")))
    need(r["indexExactWorkgroup"]<=r["indexReturned"]<=r["indexQueries"])
    need(r["findGroupWorkgroupMatch"]<=r["findInExpectedGroup"]<=r["findReturned"]<=r["nameQueries"])
    need(r["singletonFindExact"]+r["repeatedFindInExpectedGroup"]==r["findInExpectedGroup"])
    return {k:r[k] for k in BOUNDS}

def verify(root,project,private,state,editor,run,outcome,output):
    saved=load(state,32*1024*1024);need(saved["run"]==run and RUN.fullmatch(run))
    files,dirs=snapshot(project)
    need({k:list(v) for k,v in files.items()}==saved["files"] and sorted(dirs)==saved["dirs"])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run)
    need(outcome=="success")
    need(not (editor/"Assets/Probe").exists() and not (editor/"Assets/Probe.meta").exists())
    need(not any((editor/"Assets").rglob("*.asset")) and not any((editor/"Assets").rglob("*.asset.meta")))
    r=validate(load(private/"result.json",8192),run)
    row=dict(status="COMPLETE_NONFFT_ISOLATED_KERNEL_API_OBSERVATION",**r,source_rehash_verified=True,
             private_export_unchanged=True,private_inputs_unchanged=True,protected_export_files=len(files),
             original_runtime_indices_verified=False,selector_semantics_verified=False,
             semantic_or_numeric_parity=False,full_dependency_closure=False,dispatch_executed=False,
             unity=True,production=False,device=False,XAPK=False)
    jsonwrite(output,row);print("GT_NONFFT_KERNEL_EDITOR "+json.dumps(row,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","project","private","state"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("trace","prior","editor","output"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome")
    a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.root,a.project,a.trace,a.prior,a.private,a.state,a.run)
        else:verify(a.root,a.project,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_KERNEL_EDITOR_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
