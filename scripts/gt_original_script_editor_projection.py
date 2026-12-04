"""Private source-assembly projection for actual Unity MonoScript identity.
All emitted C# and its metadata stay byte-exact. Dependency DLLs are original,
manifest-authenticated compilation inputs. No scene, compute dispatch or player.
"""
import argparse,contextlib,hashlib,io,json,re,shutil
from collections import Counter
from pathlib import Path,PurePosixPath
from scripts.gt_full_nonfft_consumer_census import snapshot,fingerprint,safe,text_file
from scripts.gt_nonfft_script_engine_type_resolution import expected_path
from scripts.gt_nonfft_script_redirect_destination import candidate
from scripts.gt_nonfft_original_script_declared_fields import provider_name

NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}\Z")
RUN=re.compile(r"[0-9]+-[0-9]+-[0-9a-f]{40}\Z")
PACKAGES={"UnityEngine.UI":"com.unity.ugui","Unity.TextMeshPro":"com.unity.textmeshpro",
          "Unity.InputSystem":"com.unity.inputsystem","Unity.InputSystem.ForUI":"com.unity.inputsystem"}
VERSIONS={"com.unity.ugui":"1.0.0","com.unity.textmeshpro":"3.0.6","com.unity.inputsystem":"1.7.0"}
PREDEFINED={"Assembly-CSharp","Assembly-CSharp-firstpass"}
MODULES=("ai","androidjni","animation","assetbundle","audio","cloth","director","imageconversion",
         "imgui","jsonserialize","particlesystem","physics","physics2d","screencapture","terrain",
         "terrainphysics","tilemap","ui","uielements","umbra","unityanalytics","unitywebrequest",
         "unitywebrequestassetbundle","unitywebrequestaudio","unitywebrequesttexture","unitywebrequestwww",
         "vehicles","video","vr","wind","xr")
FLAGS=("guardVerified","sourceBytesExact","metaBytesExact","monoImporter","scriptAssetLoaded",
       "guidExact","localFileIdExact","compiledClassFound","fullNameExact","assemblyExact",
       "monoBehaviourClass","sourceUnchanged","metaUnchanged")
COUNTS=("rows","uniqueDeclaredFields","exactComputeShaderTypeRows","serializablePublicInstanceRows")
PHASES=("guard","query","imported_identity","compiled_type","declared_fields","complete")
ERROR_CODES=("0246","0234","0012","0101","0111","0104","0122","1703","1704","0433","0518","0579","1519","1002","1513","1525","8370","8400","8773","1061","1503","0117")

def need(ok,code):
    if not ok:raise ValueError(code)
def digest(snapshot_value):
    files,dirs=snapshot_value
    return hashlib.sha256(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()).hexdigest()
def assembly_name(asm):
    filename=provider_name(asm)
    need(filename is not None and NAME.fullmatch(filename[:-4]) is not None,"assembly")
    return filename[:-4]
def assembly_root(asm):
    name=assembly_name(asm)
    return "Assets/"+("Plugins" if name=="Assembly-CSharp-firstpass" else "Scripts")+"/"+name
def provided(name):
    return (name in PACKAGES or name in {"mscorlib","netstandard","System","Mono.Security","UnityEngine","UnityEditor"} or
            name.startswith("System.") or name.startswith("UnityEditor.") or
            name.startswith("UnityEngine.") and name.endswith("Module"))
def read_refs(p,expected):
    import dnfile
    pe=dnfile.dnPE(str(p))
    try:
        t=pe.net.mdtables if pe.net else None
        need(t is not None and t.Assembly is not None and len(t.Assembly.rows)==1 and
             str(t.Assembly.rows[0].Name)==expected,"assembly_identity")
        return sorted({str(x.Name) for x in t.AssemblyRef.rows}) if t.AssemblyRef else []
    finally:pe.close()
def dependency_plan(target,managed,records,reader=read_refs):
    queue=[target];seen=set();pins={};external=set()
    while queue:
        name=queue.pop(0)
        need(NAME.fullmatch(name) is not None and name!="PlayFab_o","dependency_name")
        if name in seen:continue
        seen.add(name);need(len(seen)<=200,"dependency_bound")
        if name!=target and provided(name):
            external.add(name);continue
        # An additional predefined gameplay assembly cannot be silently loaded
        # under a conflicting Unity predefined compilation name.
        need(name==target or name not in PREDEFINED,"predefined_dependency")
        p=managed/(name+".dll");safe(p);key="Raft_Data/Managed/"+p.name
        need(key in records and p.is_file(),"dependency_absent")
        _,size,sha=records[key];need(0<size<=128*1024*1024 and fingerprint(p)==(size,sha),"dependency_digest")
        pins[name]=(size,sha)
        refs=reader(p,name)
        need(type(refs) is list and len(refs)<=200 and all(type(n) is str and NAME.fullmatch(n) for n in refs),"dependency_refs")
        queue.extend(refs)
    need(sum(v[0] for v in pins.values())<=512*1024*1024,"dependency_bound")
    return pins,external
def copy_exact(src,dst,pin):
    safe(src);safe(dst);need(not dst.exists() and fingerprint(src)==tuple(pin),"copy_digest")
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
    need(fingerprint(dst)==tuple(pin),"copy_digest")
def write_json(path,obj):
    safe(path)
    with path.open("x",encoding="utf-8") as f:json.dump(obj,f,sort_keys=True);f.write("\n")
def read_json(path,limit=4*1024*1024):
    safe(path);need(path.is_file() and 0<path.stat().st_size<=limit,"json_bound")
    return json.loads(path.read_text(encoding="utf-8"))
def classify(log):
    # Never publish log lines, compiler paths, type names or arbitrary codes.
    found=set(re.findall(r"\berror\s+CS([0-9]{4})\b",log,re.I))
    lower=log.lower()
    return dict(compiler_error_categories=[int(k in found) for k in ERROR_CODES],
        other_compiler_code_count=len(found-set(ERROR_CODES)),
        compiler_error_observed=bool(found),
        package_error_observed=any(x in lower for x in ("error resolving packages","failed to resolve packages","an error occurred while resolving packages")),
        license_error_observed=any(x in lower for x in ("no valid unity editor license","license activation failed","failed to activate license")),
        compilation_failed_observed=any(x in lower for x in ("scripts have compiler errors","compilation failed","compilation errors")))

# CS0246 is a simple-name clue, not a resolved reference. Keep all names private.
CS0246=re.compile(r"\berror\s+CS0246:\s*The type or namespace name ['\u2018]([A-Za-z_][A-Za-z0-9_]{0,255})['\u2019] could not be found\b",re.I)
def missing_symbols(log):
    lines=[l for l in log.splitlines() if re.search(r"\berror\s+CS0246\b",l,re.I)]
    need(len(lines)<=100000,"compiler_line_bound")
    names=set();unparsed=0
    for line in lines:
        match=CS0246.search(line)
        if match:names.add(match.group(1))
        else:unparsed+=1
    need(len(names)<=10000,"compiler_symbol_bound")
    return names,len(lines),unparsed


# Exact compiler locations are private; never accept a basename or fuzzy path.
LOCATION=re.compile(r"(?<![A-Za-z0-9_./\\])((?:/github/workspace/gt-compute-editor-project/)?Assets/[^:\r\n()\\]{1,1024}\.cs)\(([1-9][0-9]{0,6}),([1-9][0-9]{0,6})\):\s*$")
def error_locations(log):
    sites=set();unlocated=0;parsed=0
    for line in log.splitlines():
        m=CS0246.search(line)
        if not m:continue
        parsed+=1
        loc=LOCATION.search(line[:m.start()])
        if loc is None:
            unlocated+=1;continue
        path=loc[1].removeprefix("/github/workspace/gt-compute-editor-project/")
        if any(x in ("",".","..") for x in path.split("/")):
            unlocated+=1;continue
        sites.add((path,int(loc[2]),int(loc[3]),m[1]))
    need(parsed<=100000 and len(sites)<=10000,"compiler_location_bound")
    return sites,parsed,unlocated

def token_at(source_line,column,name):
    # Roslyn reports a 1-based UTF-16 column. Do not search nearby text.
    raw=source_line.encode("utf-16-le")
    start=(column-1)*2
    if start<0 or start>=len(raw):return False
    try:
        prefix=raw[:start].decode("utf-16-le")
        rest=raw[start:].decode("utf-16-le")
    except UnicodeError:return False
    if prefix and (prefix[-1].isalnum() or prefix[-1]=="_"):return False
    return re.match(r"@?"+re.escape(name)+r"(?![\w])",rest) is not None

def location_diagnosis(log,stage,project,s):
    sites,parsed,unlocated=error_locations(log)
    counts=[0]*6
    tokens=0;using_clues=0;attribute_clues=0
    root=assembly_root(s["target_assembly"])+"/"
    for path,line,col,name in sites:
        pin=s["inputs"].get(path)
        if pin is None:
            counts[0]+=1;continue
        src=stage/path;safe(src)
        if not src.is_file() or fingerprint(src)!=tuple(pin):
            counts[1]+=1;continue
        if path.startswith(root):
            orig=project/path;safe(orig)
            if not orig.is_file() or fingerprint(orig)!=tuple(pin):
                counts[2]+=1;continue
            counts[3 if path==s["target_rel"] else 4]+=1
        else:
            counts[5]+=1
        need(0<pin[0]<=8*1024*1024,"compiler_source_bound")
        try:lines=src.read_text(encoding="utf-8-sig").splitlines()
        except UnicodeError:continue
        if line>len(lines):continue
        row=lines[line-1]
        if not token_at(row,col,name):continue
        tokens+=1
        if re.match(r"^\s*(?:global\s+)?using\b",row):using_clues+=1
        if re.match(r"^\s*\[",row):attribute_clues+=1
    need(sum(counts)==len(sites) and tokens<=sum(counts[3:]),"compiler_location_partition")
    return dict(cs0246_location_parsed_log_lines=parsed-unlocated,cs0246_location_unparsed_log_lines=unlocated,
        cs0246_distinct_location_rows=len(sites),cs0246_location_categories=counts,
        cs0246_exact_column_token_rows=tokens,cs0246_using_line_clue_rows=using_clues,
        cs0246_attribute_line_clue_rows=attribute_clues,cs0246_location_scope_only=True)

def metadata_clues(names,typedefs,typerefs,exported):
    # Attribute suffix is a candidate only, not an admitted C# binding.
    return ({n for n in names if n+"Attribute" in typedefs},
            names & typerefs,names & exported)

def original_metadata_pins(managed,records):
    paths=sorted(managed.glob("*.dll"))
    need(len(paths)==151,"diagnostic_provider_population")
    result={};total=0
    for p in paths:
        safe(p);key="Raft_Data/Managed/"+p.name
        need(key in records and p.is_file(),"diagnostic_provider_manifest")
        _,size,sha=records[key];total+=size
        need(0<size<=128*1024*1024 and total<=512*1024*1024 and fingerprint(p)==(size,sha),"diagnostic_provider_digest")
        result[p.name]=[size,sha]
    return result

def symbol_categories(names,exact,other,target,inputs,staged):
    # 0 none; 1 unique target path present; 2 target path not established;
    # 3 staged DLL; 4 external provider; 5 outside closure; 6 multiple
    # exact TypeDefs; 7 generic/namespace-only clues; 8 exact + other clues.
    counts=[0]*9
    for name in names:
        hits=exact.get(name,[])
        if not hits:
            counts[7 if other.get(name,False) else 0]+=1
        elif len(hits)!=1:
            counts[6]+=1
        elif other.get(name,False):
            counts[8]+=1
        else:
            asm,ns,cls=hits[0]
            if asm==target:
                path=expected_path((asm,ns,cls))
                counts[1 if path and path in inputs else 2]+=1
            elif asm in staged:counts[3]+=1
            elif provided(asm):counts[4]+=1
            else:counts[5]+=1
    return counts

def missing_type_diagnosis(log,managed,s):
    import dnfile
    names,line_count,unparsed=missing_symbols(log)
    exact={};other={};readable=0;unreadable=0;checked=0
    attrs=set();refs=set();target_refs=set();forwarded=set()
    if names:
        pins=s["diagnostic_managed_pins"]
        paths=sorted(managed.glob("*.dll"))
        need(len(pins)==151 and set(pins)=={p.name for p in paths},"diagnostic_provider_population")
        for p in paths:
            safe(p);pin=tuple(pins[p.name]);need(fingerprint(p)==pin,"diagnostic_provider_digest")
            checked+=1;pe=None
            try:
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    pe=dnfile.dnPE(str(p))
                    t=pe.net.mdtables if pe.net else None
                    need(t is not None and t.Assembly is not None and len(t.Assembly.rows)==1 and str(t.Assembly.rows[0].Name)==p.stem,"diagnostic_assembly")
                    rows=t.TypeDef.rows if t.TypeDef else []
                    need(0<len(rows)<=50000,"diagnostic_typedef_bound")
                    local=[];clues=set()
                    tr=t.TypeRef.rows if t.TypeRef else []
                    et=t.ExportedType.rows if t.ExportedType else []
                    need(len(tr)<=100000 and len(et)<=50000,"diagnostic_metadata_bound")
                    aa,rr,ee=metadata_clues(names,{str(r.TypeName) for r in rows},
                        {str(r.TypeName) for r in tr},{str(r.TypeName) for r in et})
                    for r in rows:
                        cls=str(r.TypeName);ns=str(r.TypeNamespace or "")
                        if cls in names:local.append((cls,(p.stem,ns,cls)))
                        if "\x60" in cls and cls.split("\x60",1)[0] in names:clues.add(cls.split("\x60",1)[0])
                        clues.update(set(ns.split("."))&names)
                    for n,value in local:exact.setdefault(n,[]).append(value)
                    for n in clues:other[n]=True
                    attrs.update(aa);refs.update(rr);forwarded.update(ee)
                    if p.stem==s["target_assembly"]:target_refs.update(rr)
                    readable+=1
            except Exception:
                unreadable+=1
            finally:
                if pe is not None:pe.close()
                need(fingerprint(p)==pin,"diagnostic_provider_digest")
    cats=symbol_categories(names,exact,other,s["target_assembly"],s["inputs"],set(s["managed_pins"])-{s["target_assembly"]})
    need(sum(cats)==len(names) and readable+unreadable==checked,"diagnostic_partition")
    return dict(cs0246_log_lines=line_count,cs0246_unparsed_lines=unparsed,cs0246_distinct_simple_names=len(names),
        cs0246_candidate_categories=cats,cs0246_original_providers_rehashed=checked,
        cs0246_metadata_readable_providers=readable,cs0246_metadata_unreadable_providers=unreadable,
        cs0246_simple_name_candidates_only=True,cs0246_full_provider_census=checked==readable==151,
        cs0246_attribute_suffix_candidate_names=len(attrs),cs0246_typeref_candidate_names=len(refs),
        cs0246_target_assembly_typeref_candidate_names=len(target_refs),cs0246_exported_type_candidate_names=len(forwarded))

def prepare(project,before,source,records,rows,metadata,stage,private,run,probe):
    need(RUN.fullmatch(run) and not stage.exists() and not private.exists(),"stage_scope")
    for p in (project,source,stage,private,probe):safe(p)
    need(not stage.resolve().is_relative_to(project.resolve()) and not private.resolve().is_relative_to(project.resolve()) and
         not stage.resolve().is_relative_to(source.resolve()) and not private.resolve().is_relative_to(source.resolve()),"stage_scope")
    asm,ns,cls=metadata;target=assembly_name(asm);root=assembly_root(asm);rel=expected_path(metadata)
    need(rel is not None and rel.startswith(root+"/") and rel in before[0] and rel+".meta" in before[0],"script_path")
    need(len(rows)==9 and len({r["script_pointer"] for r in rows})==1,"script_rows")
    pointer=rows[0]["script_pointer"];need(pointer[1:]==(11500000,3),"script_pointer")
    need(candidate((project/(rel+".meta")).read_bytes(),rel+".meta",*before,pointer)=="source_script_candidate","script_meta")
    names=[r["field"] for r in rows];need(all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,255}",n) for n in names),"field_names")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        pins,external=dependency_plan(target,source/"Managed",records)
        diagnostic_pins=original_metadata_pins(source/"Managed",records)
    private.mkdir(mode=0o700);stage.mkdir(mode=0o700)
    (stage/"Assets/Editor").mkdir(parents=True);(stage/"Packages").mkdir();(stage/"ProjectSettings").mkdir()
    inputs={};csharp=[]
    # Copy the entire actual emitted assembly source cohort, never only a fabricated target type.
    for name,pin in sorted(before[0].items()):
        if not name.startswith(root+"/"):continue
        if name.endswith(".cs"):csharp.append(name)
        if not name.endswith((".cs",".cs.meta")):continue
        need(len(name)<=1024 and not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts and pin[0]<=8*1024*1024,"source_path")
        copy_exact(project/name,stage/name,pin);inputs[name]=list(pin)
    need(rel in csharp and 1<=len(csharp)<=10000 and len(inputs)<=20000 and sum(v[0] for v in inputs.values())<=256*1024*1024,"source_cohort")
    need(all(x[:-5] in csharp for x in inputs if x.endswith(".cs.meta")),"source_meta")
    if target in PREDEFINED:
        need(not any(n.startswith(root+"/") and n.endswith(".asmdef") for n in before[0]),"predefined_asmdef")
    else:
        # Projection-only assembly definition: retain actual assembly identity;
        # original DLL references are precompiled auto-references, packages are asmdefs.
        definition={"name":target,"references":sorted(x for x in external if x in PACKAGES),
                    "allowUnsafeCode":True,"autoReferenced":True,"overrideReferences":False}
        path=stage/root/"GTOriginalProjection.asmdef"
        write_json(path,definition);inputs[path.relative_to(stage).as_posix()]=list(fingerprint(path))
    if target in PREDEFINED:
        # C# /unsafe is a compilation setting only. No source edits.
        path=stage/"Assets/csc.rsp";path.write_text("-unsafe\n",encoding="utf-8");inputs["Assets/csc.rsp"]=list(fingerprint(path))
    for name,pin in sorted(pins.items()):
        if name==target:continue
        dest="Assets/Plugins/GTOriginalDependencies/"+name+".dll"
        copy_exact(source/"Managed"/(name+".dll"),stage/dest,pin);inputs[dest]=list(pin)
    deps={**{("com.unity.modules."+n):"1.0.0" for n in MODULES},**VERSIONS}
    write_json(stage/"Packages/manifest.json",{"dependencies":deps})
    (stage/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n",encoding="utf-8")
    for name in ("Packages/manifest.json","ProjectSettings/ProjectVersion.txt"):
        inputs[name]=list(fingerprint(stage/name))
    dest="Assets/Editor/OriginalScriptIdentityValidation.cs"
    copy_exact(probe,stage/dest,fingerprint(probe));inputs[dest]=list(fingerprint(stage/dest))
    query=dict(runId=run,path=rel,sha=before[0][rel][1],metaSha=before[0][rel+".meta"][1],
               guid=pointer[0],assembly=target,fullName=ns+"."+cls if ns else cls,fields=names)
    write_json(private/"query.json",query)
    state=dict(run=run,export_digest=digest(before),export_files=len(before[0]),inputs=inputs,
               managed_pins={k:list(v) for k,v in pins.items()},query_pin=list(fingerprint(private/"query.json")),
               diagnostic_managed_pins=diagnostic_pins,target_assembly=target,
               source_files=len(csharp),source_metas=sum(n.endswith(".cs.meta") for n in inputs),
               dependency_dlls=len(pins)-1,external_dependencies=len(external),
               projection_asmdef=target not in PREDEFINED,target_rel=rel)
    write_json(private/"stage-state.json",state)
    need(snapshot(project)==before and all(fingerprint(source/"Managed"/(k+".dll"))==tuple(v) for k,v in pins.items()),"source_drift")
    return dict(projected_source_files=state["source_files"],projected_source_metas=state["source_metas"],
                projected_dependency_dlls=state["dependency_dlls"],projected_external_dependencies=state["external_dependencies"],
                projected_assembly_definition=state["projection_asmdef"])

def verify(source,project,stage,private,run,outcome,output):
    need(RUN.fullmatch(run) and outcome in ("success","failure","cancelled","skipped"),"scope")
    s=read_json(private/"stage-state.json",16*1024*1024)
    need(s["run"]==run and s["export_files"]==41177 and digest(snapshot(project))==s["export_digest"],"export_drift")
    need(fingerprint(private/"query.json")==tuple(s["query_pin"]),"query_drift")
    need(all(fingerprint(source/"Managed"/(k+".dll"))==tuple(v) for k,v in s["managed_pins"].items()),"managed_drift")
    # Unity can legitimately rewrite package manifest/settings; record separately.
    # Authored source, source .meta and DLL payloads must never change.
    changed=[]
    for name,pin in s["inputs"].items():
        if not (stage/name).is_file() or fingerprint(stage/name)!=tuple(pin):changed.append(name)
    code_drift=sum(not n.startswith(("Packages/","ProjectSettings/")) for n in changed)
    p=private/"script-identity-result.json";r=None
    if p.exists():
        r=read_json(p,16384)
        need(set(r)=={"runId","unityVersion","phase",*FLAGS,*COUNTS} and r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"] in PHASES,"editor_schema")
        need(all(type(r[k]) is bool for k in FLAGS) and all(type(r[k]) is int and 0<=r[k]<=9 for k in COUNTS),"editor_schema")
        need(r["exactComputeShaderTypeRows"]<=r["uniqueDeclaredFields"]<=r["rows"] and r["serializablePublicInstanceRows"]<=r["exactComputeShaderTypeRows"],"editor_counts")
    guard=private/"editor-output-private"
    guard_ok=guard.is_file() and guard.stat().st_size<=256 and guard.read_text().strip()==run
    log=""
    for name in ("editor.log","editor-stdout.log"):
        p=private/name
        if p.is_file():
            safe(p);need(p.stat().st_size<=64*1024*1024,"editor_log_bound")
            log+=p.read_text(errors="replace")
    diagnosis=classify(log)
    diagnosis.update(missing_type_diagnosis(log,source/"Managed",s))
    diagnosis.update(location_diagnosis(log,stage,project,s))
    from scripts.gt_original_script_error_owner import diagnose as owner_diagnose
    diagnosis.update(owner_diagnose(log,stage,project,source/"Managed",s,error_locations,token_at))
    exact=bool(outcome=="success" and guard_ok and r is not None and r["phase"]=="complete" and
               all(r[k] for k in FLAGS) and all(r[k]==9 for k in COUNTS) and code_drift==0)
    result=dict(status="PASS_ORIGINAL_SCRIPT_EDITOR_IDENTITY" if exact else "BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY",
        editor_action_outcome=outcome,editor_guard_observed=guard_ok,editor_result_present=r is not None,
        editor_phase=r["phase"] if r is not None else "not_reached",
        editor_flags=[r[k] for k in FLAGS] if r is not None else [False]*len(FLAGS),
        editor_counts=[r[k] for k in COUNTS] if r is not None else [0]*len(COUNTS),
        projected_source_files=s["source_files"],projected_source_metas=s["source_metas"],
        projected_dependency_dlls=s["dependency_dlls"],projected_external_dependencies=s["external_dependencies"],
        projected_assembly_definition=s["projection_asmdef"],projected_code_drift_files=code_drift,
        projected_settings_drift_files=len(changed)-code_drift,full_export_unchanged=True,project_files=s["export_files"],
        managed_providers_rehashed=len(s["managed_pins"]),original_source_named_pointer_roundtrip_rows=9,
        original_destination_script_identity_verified=exact,original_destination_declared_compute_fields_verified=exact,
        projected_editor_only=True,full_export_editor_import_verified=False,scene_loaded=False,dispatch_executed=False,
        original_runtime_binding_verified=False,unity=bool(r is not None and guard_ok),production=False,device=False,XAPK=False,**diagnosis)
    write_json(output,result);print("GT_ORIGINAL_SCRIPT_EDITOR_IDENTITY "+json.dumps(result,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","output"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome",required=True);a=p.parse_args()
    try:verify(a.source,a.project,a.stage,a.private,a.run,a.outcome,a.output)
    except Exception:
        print("GT_ORIGINAL_SCRIPT_EDITOR_IDENTITY_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
