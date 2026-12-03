"""Same-instance private seven-object importer transition and byte-exact rollback.

Original data and private export never leave the runner; only fixed counters.
No claim of original consumer closure, runtime dispatch or production install.
"""
import argparse,hashlib,json,re,tempfile
from collections import Counter
from pathlib import Path
import yaml
from scripts.gt_compute_same_export_identity import source_names,audit,CATEGORIES,trace_index,target,metas,raw_guid,text_file
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_distinct_object_editor import prepare as stage,layout
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write
from scripts.gt_zip2_payloads import fingerprint,safe

def digest(data):return len(data),hashlib.sha256(data).hexdigest()
def snapshot(root):
    safe(root);need(root.is_dir())
    files={};dirs=set();total=0
    for i,p in enumerate(root.rglob("*"),1):
        need(i<=100000);safe(p);rel=p.relative_to(root).as_posix()
        if p.is_dir():dirs.add(rel)
        else:
            need(p.is_file());v=fingerprint(p);files[rel]=v;total+=v[0];need(total<=8*1024**3)
    return files,dirs

def snapshot_digest(root):
    files,dirs=snapshot(root)
    return hashlib.sha256(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()).hexdigest()

# Fixed diagnostics only. All actual extra root names and values stay private.
SAFE_CODES=frozenset(("contract","meta_size","meta_encoding","meta_yaml","meta_alias_or_tag","meta_duplicate_key","meta_node_bound","meta_root","meta_identity","meta_competing_importer","meta_native_mapping","meta_native_fields","meta_main_id","meta_external_objects","meta_scalar","meta_layout","meta_preservation","meta_corrected_identity","identity_join","foreign_rows","guid_unique","assembly_population","assembly_join","target_meta","target_filename","candidate_digest","protected_pairs","reference_shape","reference_postcondition","transaction_collision","transaction_protected","transaction_snapshot","rollback_snapshot","diagnostic_receipt"))
def need(ok,code="contract"):
    if not ok:raise ValueError(code)

def strict_yaml(text):
    try:
        toks=list(yaml.scan(text,Loader=yaml.SafeLoader))
        need(not any(isinstance(t,(yaml.tokens.AnchorToken,yaml.tokens.AliasToken,yaml.tokens.TagToken,yaml.tokens.DirectiveToken)) for t in toks),"meta_alias_or_tag")
        root=yaml.compose(text,Loader=yaml.SafeLoader)
        need(isinstance(root,yaml.nodes.MappingNode) and root.flow_style is False,"meta_root")
        count=0
        def walk(n,depth=0):
            nonlocal count
            count+=1;need(count<=10000 and depth<=16,"meta_node_bound")
            if isinstance(n,yaml.nodes.MappingNode):
                keys=set()
                for k,v in n.value:
                    need(isinstance(k,yaml.nodes.ScalarNode) and k.tag=="tag:yaml.org,2002:str" and k.value not in keys,"meta_duplicate_key")
                    keys.add(k.value);walk(v,depth+1)
            elif isinstance(n,yaml.nodes.SequenceNode):
                for v in n.value:walk(v,depth+1)
            else:need(isinstance(n,yaml.nodes.ScalarNode),"meta_yaml")
        walk(root)
        q=yaml.safe_load(text);need(type(q) is dict,"meta_root")
        return root,q
    except yaml.YAMLError:raise ValueError("meta_yaml") from None

def importer_meta(data,guid):
    need(type(data) is bytes and 0<len(data)<=1024*1024,"meta_size")
    need(re.fullmatch("[0-9a-f]{32}",guid) is not None,"meta_identity")
    try:text=data.decode("utf-8-sig")
    except UnicodeError:raise ValueError("meta_encoding") from None
    need("\0" not in text and "\r" not in text.replace("\r\n",""),"meta_encoding")
    newline="\r\n" if "\r\n" in text else "\n"
    need(not ("\n" in text.replace("\r\n","") and newline=="\r\n"),"meta_layout")
    root,q=strict_yaml(text)
    required={"fileFormatVersion","guid","NativeFormatImporter"}
    need(required<=set(q) and type(q["fileFormatVersion"]) is int and q["fileFormatVersion"]==2 and q["guid"]==guid,"meta_identity")
    # Do not admit a second importer, or ambiguous case variant of a required key.
    extra=set(q)-required
    need(not any(k.casefold().endswith("importer") or k.casefold() in {v.casefold() for v in required} for k in extra),"meta_competing_importer")
    n=q["NativeFormatImporter"]
    need(type(n) is dict,"meta_native_mapping")
    need(type(n.get("mainObjectFileID")) is int and n["mainObjectFileID"]==7200000,"meta_main_id")
    need(n.get("externalObjects",{})=={},"meta_external_objects")
    need(set(n)<={"mainObjectFileID","externalObjects","userData","assetBundleName","assetBundleVariant"},"meta_native_fields")
    vals={k:n.get(k) for k in ("userData","assetBundleName","assetBundleVariant")}
    need(all(v is None or (type(v) is str and len(v)<=4096 and not any(c in v for c in ("\0","\r","\n"))) for v in vals.values()),"meta_scalar")
    # Exact lexical splice: every non-importer root field remains byte-for-byte,
    # including unknown but unambiguous metadata, nested sequences, and ordering.
    keys=[k for k,v in root.value];i=next(i for i,k in enumerate(keys) if k.value=="NativeFormatImporter")
    key,value=root.value[i];lines=text.splitlines(keepends=True)
    lo=key.start_mark.line;hi=keys[i+1].start_mark.line if i+1<len(keys) else len(lines)
    need(all(k.start_mark.column==0 for k in keys) and 0<=lo<hi<=len(lines),"meta_layout")
    need(lines[lo].rstrip("\r\n")=="NativeFormatImporter:" and isinstance(value,yaml.nodes.MappingNode) and value.flow_style is False,"meta_layout")
    # Leave root-level comments, blank lines, and document terminator after importer intact.
    while hi>lo+1 and (not lines[hi-1].strip() or lines[hi-1].startswith("#") or lines[hi-1].rstrip("\r\n")=="..."):hi-=1
    need(all(not line.strip() or line.startswith((" ","\t")) for line in lines[lo+1:hi]),"meta_layout")
    before="".join(lines[:lo]);after="".join(lines[hi:])
    replacement=newline.join(["ComputeShaderImporter:","  externalObjects: {}","  currentAPIMask: 4"]+["  "+k+": "+(json.dumps(v,ensure_ascii=True) if v is not None else "") for k,v in vals.items()])+newline
    out=(before+replacement+after).encode("utf-8")
    if data.startswith(b"\xef\xbb\xbf"):out=b"\xef\xbb\xbf"+out
    _,new=strict_yaml(out.decode("utf-8-sig"))
    expected={k:v for k,v in q.items() if k!="NativeFormatImporter"}
    expected["ComputeShaderImporter"]={"externalObjects":{},"currentAPIMask":4,**vals}
    need(new==expected and new["guid"]==guid and "NativeFormatImporter" not in new,"meta_preservation")
    # Roundtrip original lexical data independent of serialization.
    need((before+"".join(lines[lo:hi])+after)==text,"meta_preservation")
    return out

def reference_patch(data,guids):
    if not data.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"):return data,0,0
    # All target GUID occurrences in YAML must be admitted canonical PPtrs;
    # fail closed on unknown localIDs, type values, or alternate structures.
    token=b"|".join(g.encode() for g in sorted(guids))
    raw=re.compile(rb"(?i)\b(?:"+token+rb")\b")
    pat=re.compile(rb"(\{fileID:\s*7200000,\s*guid:\s*(?:"+token+rb"),\s*type:\s*)([23])(\s*\})",re.I)
    found=list(pat.finditer(data))
    need(len(found)==len(raw.findall(data)),"reference_shape")
    patched=pat.sub(lambda m:m.group(1)+b"3"+m.group(3),data)
    n=sum(m.group(2)==b"2" for m in found)
    need(len(patched)==len(data) and len(list(pat.finditer(patched)))==len(found),"reference_postcondition")
    need(all(m.group(2)==b"3" for m in pat.finditer(patched)))
    return patched,n,len(found)-n

def plan(project,source_rows,candidates,private):
    assets=project/"Assets";names={r["key"]:r["name"] for r in source_rows}
    need(len(names)==9)
    # source_rows retain exact owner/path and typed order; not basename guesses.
    trace=json.loads(text_file(candidates,128*1024*1024))
    ids,extra=audit(assets,trace,names,diagnostic=True)
    need(len(ids)==9 and all(v==CATEGORIES[10] for v in ids.values()),"identity_join")
    need(extra["trace_unadmitted_rows"]==4 and extra["candidate_guids_shared_with_unadmitted_rows"]==0,"foreign_rows")
    idx,_,_=trace_index(trace,names,diagnostic=True)
    gs={k:target(idx[k][0]) for k in names}
    need(len(set(gs.values()))==9)
    full=Counter(g for r in trace["objects"] if (g:=raw_guid(r)) is not None)
    need(all(full[g]==1 for g in gs.values()),"guid_unique")
    print("GT_NONFFT_SAME_EXPORT_PHASE identity_pass",flush=True)
    ix=metas(assets,set(gs.values()))
    query=read(private/"query.json",65536);objects=query["objects"]
    admitted=[r for r in source_rows if r["key"]!=FFT and not r["repeated"]]
    need(len(admitted)==len(objects)==7,"assembly_population")
    pairs=[];qrows=[];extra_roots=0
    for i,(r,obj) in enumerate(zip(admitted,objects)):
        need(obj["file"]==str(i)+".compute" and obj["kernels"]==r["kernels"],"assembly_join")
        guid=gs[r["key"]];need(len(ix[guid])==1,"target_meta")
        old=ix[guid][0].with_suffix("");new=old.with_suffix(".compute")
        need(old.suffix==".asset" and new.name not in (".compute","..compute"),"target_filename")
        need(re.fullmatch(r"[A-Za-z0-9_ .()+-]{1,200}\.compute",new.name) is not None and new.name==new.name.strip(),"target_filename")
        data=(private/obj["file"]).read_bytes();need(fingerprint(private/obj["file"])[1]==obj["sha"],"candidate_digest")
        raw_meta=old.with_suffix(".asset.meta").read_bytes()
        mt=importer_meta(raw_meta,guid)
        _,root_fields=strict_yaml(raw_meta.decode("utf-8-sig"));extra_roots+=int(len(root_fields)>3)
        write(private/(obj["file"]+".meta"),mt)
        row=dict(obj,guid=guid,metaSha=fingerprint(private/(obj["file"]+".meta"))[1],target=new.name,originalName=r["name"])
        qrows.append(row)
        pairs.append((old,new,data,mt))
    need(len({r["guid"] for r in qrows})==7 and extra_roots==7,"meta_corrected_identity")
    excluded=[ix[gs[r["key"]]][0] for r in source_rows if r["key"]==FFT or r["repeated"]]
    need(len(excluded)==2)
    protected={p.relative_to(project).as_posix() for m in excluded for p in (m,m.with_suffix(""))}
    need(len(protected)==4)
    print("GT_NONFFT_SAME_EXPORT_PHASE metadata_preserved objects=7",flush=True)
    return pairs,qrows,extra,protected

def source_rows(root):
    import UnityPy
    names=source_names(root);rows=[];seen=set()
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in names and key not in seen);seen.add(key)
            digest0,n=PINS[key];need(hashlib.sha256(obj.get_raw_data()).hexdigest()==digest0)
            ks=entries(obj.read_typetree(),n);freq=Counter(e["name"] for e in ks)
            kernels=[]
            if key!=FFT:
                for e in ks:
                    _,g=exact_program(e);kernels.append(dict(name=e["name"],x=g[0],y=g[1],z=g[2]))
            rows.append(dict(key=key,name=names[key],repeated=any(x>1 for x in freq.values()),kernels=kernels))
        del env
    need(seen==set(PINS) and sum(r["key"]!=FFT and not r["repeated"] for r in rows)==7)
    return rows

def transaction(project,pairs,guids,backup,protected=frozenset()):
    before=snapshot(project);files,dirs=before
    need(backup.is_dir() and not backup.is_relative_to(project) and not any(backup.iterdir()))
    occupied={s.casefold() for s in set(files)|dirs};remove={};add={};edits={}
    for old,new,code,meta in pairs:
        for a,b,payload in ((old,new,code),(old.with_suffix(".asset.meta"),new.with_suffix(".compute.meta"),meta)):
            safe(a);safe(b);src=a.relative_to(project).as_posix();dst=b.relative_to(project).as_posix()
            need(src in files and src not in remove and dst.casefold() not in occupied,"transaction_collision")
            occupied.add(dst.casefold());remove[src]=a.read_bytes();add[dst]=payload
    need(len(remove)==len(add)==2*len(pairs))
    converted=already=0
    for rel in files:
        if rel in remove or rel.endswith(".meta"):continue
        p=project/rel
        with p.open("rb") as f:
            if not f.read(16).lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"):continue
            need(files[rel][0]<=64*1024*1024);f.seek(0);data=f.read()
        changed,n,a=reference_patch(data,guids);converted+=n;already+=a
        if n:edits[rel]=(data,changed)
    need(set(protected)<=set(files) and not set(protected)&(set(remove)|set(edits)|set(add)),"transaction_protected")
    original={**remove,**{k:v[0] for k,v in edits.items()}}
    for rel,data in original.items():
        need(digest(data)==files[rel])
        p=backup/rel;safe(p);p.parent.mkdir(parents=True,exist_ok=True);write(p,data);need(fingerprint(p)==files[rel])
    need(snapshot(project)==before,"rollback_snapshot")
    expected=dict(files)
    for rel in remove:del expected[rel]
    for rel,data in add.items():expected[rel]=digest(data)
    for rel,(_,data) in edits.items():expected[rel]=digest(data)
    created=[];changed=[]
    try:
        for rel in add:
            p=project/rel;safe(p)
            with p.open("xb") as f:
                created.append(rel);f.write(add[rel])
        for rel,(_,data) in edits.items():
            changed.append(rel);(project/rel).write_bytes(data)
        for rel in remove:
            changed.append(rel);(project/rel).unlink()
        need(snapshot(project)==(expected,dirs),"transaction_snapshot")
        # Recheck each imported identity and strict reference category in B.
        for old,new,code,meta in pairs:
            need(not old.exists() and not old.with_suffix(".asset.meta").exists())
            need(new.read_bytes()==code and new.with_suffix(".compute.meta").read_bytes()==meta)
        for rel,(_,data) in edits.items():need(reference_patch(data,guids)[1]==0)
        need(snapshot(project)==(expected,dirs))
    finally:
        for rel in reversed(changed):
            p=project/rel;safe(p);p.write_bytes((backup/rel).read_bytes())
        for rel in reversed(created):(project/rel).unlink()
        need(snapshot(project)==before)
    return dict(protected_files=len(files)-len(remove)-len(edits),project_files=len(files),project_dirs=len(dirs),original_pairs=len(pairs),reference_files=len(edits),converted_type2=converted,already_type3=already,private_transaction_rollback_exact=True)

def admit(r):
    need(r["actual_run"]==47223420188 and r["conclusions"]["actual"]=="success" and r["independent_verifier_passed"] is True)
    o=r["observed"];need(o["repeated_names_with_exact_typed_name_call"]==0 and o["original_selector_semantics_verified"] is False)
    need(o["api_counts"][:4]==[6,0,19,5] and o["find_has_literal_categories"][0]==[2,0,0,4,0,0])

def admit_diagnostic(r):
    need(r["actual_run"]==47226488302 and r["conclusions"]["actual"]=="success" and r["independent_verifier_passed"] is True and r["private_cleanup_success"] is True,"diagnostic_receipt")
    o=r["observed"];need(o["identity_exact"]==o["all_class_guid_unique"]==9 and o["filename_exact"]==o["targets_examined"]==7 and o["meta_categories"]==[0,7,0,0,0,0,0,0,0,0,0],"diagnostic_receipt")
    need(o["meta_shape_counts"]==[7,7,7,7,7,7,7,7,0,0,7,7,0,0,7,7] and o["previous_static_join_conditions_pass"] is False and o["private_export_mutated"] is False,"diagnostic_receipt")

def prepare(a):
    admit(read(a.managed,65536));admit_diagnostic(read(a.diagnostic,65536));stage(a)
    print("GT_NONFFT_SAME_EXPORT_PHASE join",flush=True)
    rows=source_rows(a.root);pairs,qrows,extra,protected=plan(a.project,rows,a.trace,a.private)
    baseline=snapshot_digest(a.project)
    print("GT_NONFFT_SAME_EXPORT_PHASE transaction",flush=True)
    with tempfile.TemporaryDirectory(prefix="gt-importer-backup-",dir=a.scratch) as td:
        result=transaction(a.project,pairs,{r["guid"] for r in qrows},Path(td),protected)
    need(snapshot_digest(a.project)==baseline)
    query=a.private/"query.json";query.write_text(json.dumps(dict(objects=qrows),sort_keys=True)+"\n",encoding="utf-8")
    saved=read(a.state,65536);saved["inputs"]={p.name:list(fingerprint(p)) for p in a.private.iterdir()}
    saved["transaction"]=result;saved["identity_counts"]=[9,7,extra["trace_unadmitted_rows"]];saved["baseline_digest"]=baseline
    a.state.write_text(json.dumps(saved,sort_keys=True)+"\n",encoding="utf-8")
    print("GT_NONFFT_SAME_EXPORT_TRANSACTION "+json.dumps(result,sort_keys=True),flush=True)

def verify(a):
    saved=read(a.state,65536);need(saved["run"]==a.run and RUN.fullmatch(a.run) and saved["identity_counts"]==[9,7,4])
    need(saved["transaction"]["private_transaction_rollback_exact"] is True and saved["transaction"]["original_pairs"]==7)
    need(snapshot_digest(a.project)==saved["baseline_digest"])
    need(all(fingerprint(a.root/k)==v for k,v in OWNERS.items()) and all(list(fingerprint(a.private/k))==v for k,v in saved["inputs"].items()))
    need((a.private/"editor-output-private").read_text().strip()==a.run and a.outcome=="success")
    need(not (a.editor/"Assets/Probe").exists() and not (a.editor/"Assets/Probe.meta").exists() and not any((a.editor/"Assets").rglob("*.compute")))
    r=read(a.private/"result.json",8192)
    yes=("guardVerified","vulkan","controlPass","targetsRemoved");counts=("objects","importedObjects","importerMatches","entries","hasKernel","indexExact","workgroupReturned","workgroupExact","sourceUnchanged","singletonExact","multiExact","guidMatches","localFileIdMatches","metaByteMatches","originalNameMatches")
    need(set(r)=={"runId","unityVersion","phase",*yes,*counts} and r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete" and all(r[k] is True for k in yes))
    need(all(type(r[k]) is int and 0<=r[k]<=10 for k in counts))
    need(r["objects"]==r["sourceUnchanged"]==7 and r["entries"]==10 and r["guidMatches"]<=r["importedObjects"]<=7 and r["localFileIdMatches"]<=r["guidMatches"] and r["metaByteMatches"]<=7 and r["originalNameMatches"]<=7)
    need(r["workgroupExact"]<=r["workgroupReturned"]<=r["indexExact"]<=r["hasKernel"]<=10 and r["singletonExact"]+r["multiExact"]==r["workgroupExact"])
    exact=all(r[k]==7 for k in ("importedObjects","importerMatches","guidMatches","localFileIdMatches")) and r["workgroupExact"]==r["indexExact"]==r["hasKernel"]==10
    out=dict(status="COMPLETE_NONFFT_SAME_EXPORT_IMPORTER",**{k:r[k] for k in counts},**saved["transaction"],authenticated_source_objects=9,unadmitted_trace_rows=4,non_importer_root_metadata_preserved=7,isolated_guid_importer_exact=exact,source_rehash_verified=True,private_inputs_unchanged=True,conflict_object_unchanged=True,fft_object_unchanged=True,export_unchanged_after_editor=True,original_runtime_indices_verified=False,original_resource_bindings_verified=False,full_dependency_closure=False,dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    write(a.output,(json.dumps(out,sort_keys=True)+"\n").encode());print("GT_NONFFT_SAME_EXPORT_IMPORTER "+json.dumps(out,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","managed","diagnostic","project","trace","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a)
        else:verify(a)
    except Exception as e:
        k=type(e).__name__;code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in SAFE_CODES else (k if k in ("ValueError","TypeError","KeyError","OSError","RuntimeError","SourceFailure") else "Other");print("GT_NONFFT_SAME_EXPORT_IMPORTER_INCONCLUSIVE mode="+a.mode+" code="+code,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
