"""Read-only full-export consumer census for seven admitted nonFFT compute targets."""
import argparse,hashlib,json,re,shutil,tempfile
from collections import Counter
from pathlib import Path,PurePosixPath
from scripts.gt_install_original_compute_resources import (
    ALL,OWNERS,source_candidates,full_trace,identify,snapshot,layout_index,classify,KINDS,
    fingerprint,safe,text_file,
)
from scripts.gt_compute_typed_program_census import PINS,FFT,entries
from scripts.gt_compute_resource_layout import resource_keys

def need(ok,code="contract"):
    if not ok:raise ValueError(code)

def admit(r,c):
    need(r["actual_run"]==47228378735 and r["conclusions"]["actual"]=="success" and r["independent_verifier_passed"] is True and r["private_cleanup_success"] is True,"prior")
    o=r["observed"]
    need(o["isolated_guid_importer_exact"] is True and o["private_transaction_rollback_exact"] is True and o["converted_type2"]==o["reference_files"]==0,"prior")
    need(all(o[k]==7 for k in ("guidMatches","localFileIdMatches","metaByteMatches","originalNameMatches","non_importer_root_metadata_preserved")) and o["workgroupExact"]==10,"prior")
    need(c["actual_run"]==47148563344 and c["conclusions"]["actual"]=="success" and c["independent_verifier_passed"] is True and c["private_cleanup_success"] is True,"prior_case")
    a=c["aggregate"]
    need(a["same_export_exact_identities"]==9 and a["source_and_export_spelling_same_object"]==6 and a["full_export_unchanged"] is True,"prior_case")

def target_classes(core):
    import UnityPy
    groups={};entries_total=0
    for owner,pin in OWNERS.items():
        need(fingerprint(core/owner)==pin,"owner")
        env=UnityPy.load(str(core/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            k=(owner,int(obj.path_id));need(k in PINS and k not in groups,"object")
            sha,n=PINS[k];need(hashlib.sha256(obj.get_raw_data()).hexdigest()==sha,"object")
            ks=entries(obj.read_typetree(),n)
            freq=Counter(x["name"] for x in ks)
            category=2 if k==FFT else 1 if any(v>1 for v in freq.values()) else 0
            groups[k]=category
            if category==0:entries_total+=n
        del env
    need(set(groups)==set(PINS) and Counter(groups.values())==Counter({0:7,1:1,2:1}) and entries_total==10,"groups")
    return groups

def patterns(guids):
    need(len(guids)>0 and all(re.fullmatch("[0-9a-f]{32}",g) is not None for g in guids),"guid_shape")
    token=b"|".join(g.encode() for g in sorted(guids))
    return (re.compile(rb"\b("+token+rb")\b",re.I),
            re.compile(rb"\{fileID:[ \t]*7200000,[ \t]*guid:[ \t]*("+token+rb"),[ \t]*type:[ \t]*([23])[ \t]*\}",re.I),
            re.compile(rb"^guid:[ \t]*("+token+rb")[ \t]*\r?\n?$",re.I))

def read_bounded_line(f,long_probe,limit=8*1024*1024):
    """Keep normal line parsing; reject targets in any long line."""
    part=f.readline(limit+1)
    if len(part)<=limit:return part,0
    total=len(part);carry=b""
    while True:
        window=carry+part
        need(long_probe.search(window) is None,"long_line_target_guid")
        carry=window[-31:]
        if part.endswith(b"\n"):break
        part=f.readline(limit+1)
        if not part:break
        total+=len(part)
    return None,total

def line_counts(line,pats,own=None):
    raw,ptr,identity=pats
    hits=Counter(m.group(1).decode().lower() for m in raw.finditer(line))
    rows=Counter()
    for m in ptr.finditer(line):
        g=m.group(1).decode().lower();rows[(g,0 if m.group(2)==b"2" else 1)]+=1
    m=identity.fullmatch(line)
    if own is not None and m and m.group(1).decode().lower()==own:
        rows[(own,2)]+=1
    for g,n in hits.items():
        classified=sum(rows[(g,i)] for i in range(3));need(classified<=n,"reference_partition")
        rows[(g,3)]+=n-classified
    return +rows

def file_scope(rel):
    p=PurePosixPath(rel)
    if p.parts[0]!="Assets":return 4
    if p.suffix==".unity":return 0
    if p.suffix==".prefab":return 1
    if p.suffix==".asset":return 2
    return 3

def project_plan(paths,groups,before):
    files,dirs=before;occupied={p.casefold() for p in set(files)|dirs};planned=set()
    collisions=0;keys_preserved=0;filename_ok=0
    for k,rel in paths.items():
        if groups[k]!=0:continue
        src=PurePosixPath(rel);dst=src.with_suffix(".compute")
        need(src.suffix==".asset" and "Assets/"+rel in files and "Assets/"+rel+".meta" in files,"path")
        names=("Assets/"+dst.as_posix(),"Assets/"+dst.as_posix()+".meta")
        if any(n.casefold() in occupied or n.casefold() in planned for n in names):collisions+=1
        for n in names:planned.add(n.casefold())
        if resource_keys(rel)==resource_keys(dst.as_posix()):keys_preserved+=1
        if re.fullmatch(r"[A-Za-z0-9_ .()+-]{1,200}\.compute",dst.name) and dst.name==dst.name.strip():filename_ok+=1
    return collisions,keys_preserved,filename_ok

def census(project,before,gids,paths,groups):
    files,_=before;by_guid={v:groups[k] for k,v in gids.items()};pats=patterns(by_guid)
    own={"Assets/"+paths[k]+".meta":g for k,g in gids.items()}
    long_probe=re.compile(rb"|".join(g.encode() for g in sorted(by_guid)),re.I)
    removed={"Assets/"+paths[k] for k in paths if groups[k]==0}
    protected={"Assets/"+paths[k] for k in paths if groups[k]!=0}
    long_lines=long_bytes=long_files=max_long_line=0
    oversized_yaml=protected_type2=0;removed_refs=[0,0]
    counts=[[0]*4 for _ in range(3)];refs_by_scope=[[0]*5 for _ in range(3)]
    meta_refs=[[0]*4 for _ in range(3)];target_file_counts=[0]*3;target_hits=set()
    yaml_files=meta_files=non_yaml=0
    for rel in files:
        p=project/rel;safe(p)
        with p.open("rb") as f:
            header=f.read(16);f.seek(0);is_meta=rel.endswith(".meta")
            if not is_meta and not header.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"):
                non_yaml+=1;continue
            if is_meta:meta_files+=1
            else:
                yaml_files+=1
                if rel not in removed and files[rel][0]>64*1024*1024:oversized_yaml+=1
            present=set();file_long=False
            while True:
                line,long_size=read_bounded_line(f,long_probe)
                if long_size:
                    long_lines+=1;long_bytes+=long_size;file_long=True
                    max_long_line=max(max_long_line,long_size)
                    continue
                if not line:break
                if line.startswith(b"\xef\xbb\xbf"):line=line[3:]
                for (g,kind),n in line_counts(line,pats,own.get(rel)).items():
                    c=by_guid[g];(meta_refs if is_meta else counts)[c][kind]+=n
                    if kind!=2:
                        present.add(c);target_hits.add(g)
                        if not is_meta:
                            refs_by_scope[c][file_scope(rel)]+=n
                            if c==0 and kind in (0,1):
                                if rel in removed:removed_refs[kind]+=n
                                if rel in protected and kind==0:protected_type2+=n
            long_files+=int(file_long)
            for c in present:target_file_counts[c]+=1
    need(yaml_files+meta_files+non_yaml==len(files),"file_partition")
    need([x[2] for x in meta_refs]==[7,1,1] and all(x[2]==0 for x in counts),"meta_identity")
    return dict(yaml_files_scanned=yaml_files,meta_files_scanned=meta_files,non_yaml_non_meta_files_not_scanned=non_yaml,
        yaml_reference_categories=counts,meta_reference_categories=meta_refs,yaml_reference_scope_counts=refs_by_scope,
        target_reference_file_counts=target_file_counts,distinct_targets_with_nonidentity_mentions=[sum(by_guid[g]==i for g in target_hits) for i in range(3)],
        long_lines_without_target_guid=long_lines,long_line_bytes=long_bytes,long_line_files=long_files,max_long_line_bytes=max_long_line,
        transaction_eligible_yaml_over_64mib=oversized_yaml,transaction_protected_admitted_type2=protected_type2,
        transaction_removed_admitted_type2=removed_refs[0],transaction_removed_admitted_type3=removed_refs[1])

def report(source,project,trace_path,prior,case_prior,output):
    admit(json.loads(text_file(prior,65536)),json.loads(text_file(case_prior,65536)))
    for p in (source,project,trace_path,output):safe(p)
    need(not output.exists() and not output.is_relative_to(project) and not output.is_relative_to(source),"output_scope")
    with tempfile.TemporaryDirectory(prefix="gt-full-consumer-source-",dir=output.parent) as tmp:
        core=Path(tmp)/"core";extra=Path(tmp)/"extra";core.mkdir();extra.mkdir()
        for n,pin in ALL.items():
            p=source/n;need(fingerprint(p)==pin,"source_pin")
            d=(core if n in OWNERS else extra)/n;shutil.copyfile(p,d);need(fingerprint(d)==pin,"source_copy")
        names,candidates=source_candidates(core,extra);groups=target_classes(core)
        gids,trace_rows,total72,foreign=full_trace(json.loads(text_file(trace_path,256*1024*1024)),names)
        paths=identify(project/"Assets",names,gids)
        print("GT_FULL_NONFFT_CONSUMER_PHASE identity_pass",flush=True)
        before=snapshot(project)
        idx=layout_index(before[0]);layouts=[[0]*len(KINDS) for _ in range(3)]
        for k,key in candidates.items():layouts[groups[k]][KINDS.index(classify(key,paths[k],idx))]+=1
        need(sum(sum(row) for row in layouts)==6,"layout_population")
        collisions,keys,filenames=project_plan(paths,groups,before)
        print("GT_FULL_NONFFT_CONSUMER_PHASE scan",flush=True)
        r=census(project,before,gids,paths,groups)
        need(snapshot(project)==before,"snapshot")
        need(all(fingerprint(source/n)==pin for n,pin in ALL.items()),"source_rehash")
        need(all(fingerprint((core if n in OWNERS else extra)/n)==pin for n,pin in ALL.items()),"source_rehash")
        y,m=r["yaml_reference_categories"][0],r["meta_reference_categories"][0]
        ready=(collisions==0 and keys==filenames==7 and y[3]==0 and m[0]==m[1]==m[3]==0 and all(row[0]==row[1]==row[2]==row[5]==0 for row in layouts))
        r.update(status="COMPLETE_FULL_NONFFT_CONSUMER_CENSUS",category_order=["seven_admitted","conflict_object","FFT"],
            reference_category_order=["canonical_type2","canonical_type3","own_meta_identity","other_or_noncanonical"],
            yaml_scope_order=["scene","prefab","asset","other_assets","outside_assets"],layout_category_counts=layouts,
            full_source_files=134,full_source_bytes=7532909297,source_owners_rehashed=5,authenticated_source_objects=9,
            trace_rows=trace_rows,trace_class72_rows=total72,unadmitted_class72_rows=foreign,project_files=len(before[0]),
            project_dirs=len(before[1]),project_bytes=sum(n for n,_ in before[0].values()),projected_path_collisions=collisions,
            projected_resource_keys_unchanged=keys,projected_filename_admitted=filenames,static_reference_and_path_admission=ready,
            transaction_preflight_compatible=ready and r["transaction_eligible_yaml_over_64mib"]==0 and r["transaction_protected_admitted_type2"]==0,
            full_export_unchanged=True,source_rehash_verified=True,all_class_guid_unique=True,translation_replayed=False,
            original_runtime_indices_verified=False,original_resource_bindings_verified=False,full_dependency_closure=False,
            transaction_executed=False,dispatch_executed=False,production=False,unity=False,device=False,XAPK=False)
    return r

def main():
    p=argparse.ArgumentParser()
    for n in ("source","project","trace","prior","case_prior","output"):p.add_argument(n,type=Path)
    a=p.parse_args()
    try:
        r=report(a.source,a.project,a.trace,a.prior,a.case_prior,a.output)
        text=json.dumps(r,sort_keys=True);a.output.write_text(text+"\n",encoding="utf-8")
        print("GT_FULL_NONFFT_CONSUMER_CENSUS "+text,flush=True)
    except Exception as e:
        allowed={"contract","prior","prior_case","owner","object","groups","guid_shape","reference_partition","path","line_bound","long_line_target_guid","file_partition","meta_identity","output_scope","source_pin","source_copy","layout_population","snapshot","source_rehash"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allowed else type(e).__name__
        print("GT_FULL_NONFFT_CONSUMER_INCONCLUSIVE "+code,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
