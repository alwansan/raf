#!/usr/bin/env python3
"""P03/P05: source-only shader dependency graph and exact original array roots.

No ShaderLab name guesses promoted to object identity. Only aggregate counts.
"""
import argparse,contextlib,gc,hashlib,json,shutil,subprocess,unittest,uuid
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.gt_external_original_texture_links import exact_owner
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs,_original_pointer
from tools.gt_full_b46_native_arrays import shader_program_census as programs
from tools.gt_full_b46_native_arrays.shader_consumers import property_kind

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/full-array-source-shader-program-census-actual-47353196505.json")
GRAPH_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-original-shader-dependency-graph-actual-49064482203.json")
SUPPLEMENTAL=("Resources/unity default resources","Resources/unity_builtin_extra","globalgamemanagers")
SUPPLEMENTAL_BYTES=7683792
EXPANDED_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-original-shader-supplemental-provider-boundary-actual-49066220336.json")
def need(ok,reason):
    if not ok:raise ValueError(reason)
def typed_pointer(value):
    need(type(value) is dict and set(value)=={"m_FileID","m_PathID"},"shader_pointer_schema")
    f,p=value["m_FileID"],value["m_PathID"]
    need(type(f) is int and type(p) is int and 0<=f<2**31 and -2**63<=p<2**63 and (p!=0 or f==0),"shader_pointer_schema")
    return f,p
def resolve(owner,ptr,tables):
    f,p=ptr
    if p==0:return None,"null"
    if f==0:return (owner,p),"local"
    if f>len(tables[owner]):return None,"external_index_out_of_range"
    name=exact_owner(tables[owner][f-1])
    return ((name,p),"external_owner") if name is not None else (None,"external_owner_unresolved")
def named_pair(value):
    if isinstance(value,(list,tuple)) and len(value)==2:return value
    if isinstance(value,dict) and set(value)=={"first","second"}:return value["first"],value["second"]
    if isinstance(value,dict) and set(value)=={"m_First","m_Second"}:return value["m_First"],value["m_Second"]
    if isinstance(value,dict) and set(value)=={"from","to"}:return value["from"],value["to"]
    return None
def shader_meta(tree):
    p=tree.get("m_ParsedForm")
    need(isinstance(p,dict) and isinstance(p.get("m_Name"),str),"parsed_shader_name")
    counts=Counter();ptrs=[];named=[];pass_names=[]
    deps=tree.get("m_Dependencies")
    if deps is None:counts["pointer_dependency_field_absent"]+=1
    elif not isinstance(deps,list):counts["pointer_dependency_field_unsupported"]+=1
    else:
        counts["pointer_dependency_field_present"]+=1
        for d in deps:
            try:ptrs.append(typed_pointer(d))
            except ValueError:counts["pointer_dependency_row_unsupported"]+=1
    fallback=p.get("m_FallbackName")
    if fallback is None:counts["fallback_field_absent"]+=1
    elif not isinstance(fallback,str):counts["fallback_field_unsupported"]+=1
    elif fallback:named.append(("fallback",fallback))
    d=p.get("m_Dependencies")
    if d is None:counts["named_dependency_field_absent"]+=1
    elif not isinstance(d,list):counts["named_dependency_field_unsupported"]+=1
    else:
        for row in d:
            pair=named_pair(row)
            if pair is not None and all(isinstance(x,str) for x in pair) and pair[1]:named.append(("named_dependency",pair[1]))
            else:counts["named_dependency_row_unsupported"]+=1
    for sub in p.get("m_SubShaders",[]):
        for pas in sub.get("m_Passes",[]):
            n=pas.get("m_Name")
            if isinstance(n,str) and n:pass_names.append(n)
            use=pas.get("m_UseName")
            if isinstance(use,str) and use:named.append(("usepass",use))
            elif use is not None and not isinstance(use,str):counts["usepass_field_unsupported"]+=1
    nonmod=tree.get("m_NonModifiableTextures")
    textures=[]
    if nonmod is None:counts["nonmodifiable_texture_field_absent"]+=1
    elif not isinstance(nonmod,list):counts["nonmodifiable_texture_field_unsupported"]+=1
    else:
        for row in nonmod:
            pair=named_pair(row)
            try:
                need(pair is not None and isinstance(pair[0],str),"nonmodifiable_texture_row")
                textures.append(typed_pointer(pair[1]))
            except ValueError:counts["nonmodifiable_texture_row_unsupported"]+=1
    return dict(name=p["m_Name"],ptrs=ptrs,named=named,pass_names=pass_names,textures=textures,schema=dict(counts))
def closure(roots,edges):
    seen=set(roots);work=list(roots)
    while work:
        u=work.pop()
        for v in edges.get(u,()):
            if v not in seen:seen.add(v);work.append(v)
    return seen
def classify(shaders,tables,texture_ids,roots):
    byname=defaultdict(list)
    for k,s in shaders.items():byname[s["name"]].append(k)
    confirmed=defaultdict(set);candidate=defaultdict(set)
    rows={}
    for k,s in shaders.items():
        c=Counter(s["schema"])
        for ptr in s["ptrs"]:
            target,how=resolve(k[0],ptr,tables)
            if target in shaders:
                confirmed[k].add(target);c["shader_pointer_exact_"+how]+=1
            else:c["shader_pointer_"+(how if target is None else "target_not_shader")]+=1
        for ptr in s["textures"]:
            target,how=resolve(k[0],ptr,tables)
            c["nonmodifiable_texture_"+("exact_"+how if target in texture_ids else how if target is None else "target_not_texture")]+=1
        for kind,name in s["named"]:
            if kind=="usepass":
                shader,sep,pas=name.rpartition("/")
                matches=[x for x in byname.get(shader,()) if pas in shaders[x]["pass_names"]] if sep else []
            else:matches=byname.get(name,())
            c[kind+("_unique_name_candidate" if len(matches)==1 else "_ambiguous_name" if matches else "_name_unresolved")]+=1
            if len(matches)==1:candidate[k].add(matches[0])
        rows[k]=c
    exact=closure(roots,confirmed)
    both={k:confirmed[k]|candidate[k] for k in shaders}
    possible=closure(roots,both)
    def aggregate(keys):
        c=Counter()
        for k in keys:c.update(rows[k])
        return dict(c)
    return dict(root_shaders=len(roots),all_original_shaders=len(shaders),unique_shader_names=len(byname),
        duplicate_name_groups=sum(len(v)>1 for v in byname.values()),
        pointer_closure_shaders=len(exact),pointer_plus_unique_name_candidate_closure_shaders=len(possible),
        extra_name_only_candidate_shaders=len(possible-exact),all_shader_edges=aggregate(shaders),
        root_shader_edges=aggregate(roots),exact_closure_edges=aggregate(exact),candidate_closure_edges=aggregate(possible),
        unique_pointer_edges=sum(map(len,confirmed.values())),unique_name_candidate_edges=sum(map(len,candidate.values())),
        root_pointer_self_edges=sum(k in confirmed[k] for k in roots),
        named_identity_promoted_to_exact=False,shader_dependency_runtime_verified=False)
def supplemental_pointer(owner,ptr,tables,provider_types):
    # Never treat a basename/engine alias as a proven object identity.
    target,how=resolve(owner,ptr,tables)
    if how!="external_owner_unresolved":
        return "outside_unresolved_external_scope_"+how
    raw=tables[owner][ptr[0]-1]
    if not isinstance(raw,str) or not raw or "\x00" in raw:
        return "invalid_external_path"
    value=raw.replace("\\","/")
    if value.startswith("/") or any(x in ("",".","..") for x in value.split("/")):
        return "invalid_external_path"
    exact=[p for p in SUPPLEMENTAL if value in (p,"Raft_Data/"+p)]
    aliases=[p for p in SUPPLEMENTAL if value.rsplit("/",1)[-1].casefold()==p.rsplit("/",1)[-1].casefold()]
    matches=exact or aliases
    if not matches:return "other_unresolved_owner"
    if len(matches)!=1:return "ambiguous_supplemental_owner"
    mode="exact_path" if exact else "name_only_candidate"
    typ=provider_types[matches[0]].get(ptr[1])
    return mode+("_missing_path_id" if typ is None else "_shader_object" if typ=="Shader" else "_nonshader_object")
def supplemental_boundary(shaders,materials,tables,provider_types,roots):
    confirmed={k:{t for ptr in s["ptrs"] if (t:=resolve(k[0],ptr,tables)[0]) in shaders} for k,s in shaders.items()}
    exact=closure(roots,confirmed)
    def dep(keys):
        c=Counter()
        for k in keys:
            for ptr in shaders[k]["ptrs"]:
                if resolve(k[0],ptr,tables)[1]=="external_owner_unresolved":
                    c[supplemental_pointer(k[0],ptr,tables,provider_types)]+=1
        return dict(c)
    m=Counter()
    for k,(ptr,_) in materials.items():
        if resolve(k[0],ptr,tables)[0] not in shaders:
            m[supplemental_pointer(k[0],ptr,tables,provider_types)]+=1
    return dict(provider_count=len(provider_types),provider_bytes=SUPPLEMENTAL_BYTES,
        provider_object_counts=sorted(len(v) for v in provider_types.values()),
        provider_shader_counts=sorted(sum(t=="Shader" for t in v.values()) for v in provider_types.values()),
        all_dependency_rows=dep(shaders),root_dependency_rows=dep(roots),closure_dependency_rows=dep(exact),
        unresolved_material_shader_rows=dict(m),aliases_promoted_to_exact=False,
        supplemental_edges_added_to_prior_closure=False,native_runtime_resolution_verified=False)
def external_metadata(ref):
    # FileIdentifier GUID/type metadata is observational only; no native
    # engine alias contract is inferred from a zero GUID or a matching basename.
    g=getattr(ref,"guid",None)
    if isinstance(g,uuid.UUID):g=g.bytes
    elif isinstance(g,str):
        try:g=uuid.UUID(g).bytes
        except (ValueError,AttributeError):g=None
    elif isinstance(g,bytearray):g=bytes(g)
    if not isinstance(g,bytes) or len(g)!=16:g=None
    typ=getattr(ref,"type",None)
    if type(typ) is not int:typ=getattr(typ,"value",None)
    if type(typ) is not int or not 0<=typ<2**31:typ=None
    return g,typ
def exact_supplemental(owner,ptr,tables,provider_types):
    if supplemental_pointer(owner,ptr,tables,provider_types)!="exact_path_shader_object":return None
    raw=tables[owner][ptr[0]-1].replace("\\","/")
    matches=[p for p in SUPPLEMENTAL if raw in (p,"Raft_Data/"+p)]
    need(len(matches)==1,"expanded_provider_identity")
    return matches[0],ptr[1]
def expanded_graph(shaders,extra,materials,tables,metadata,provider_types,roots):
    known={**shaders,**extra}
    need(len(known)==len(shaders)+len(extra),"expanded_collision")
    confirmed={k:set() for k in known};rows={};exact_provider_metadata=defaultdict(set)
    def remember(owner,ptr,target):
        if ptr[0]>0 and target[0] in SUPPLEMENTAL:
            exact_provider_metadata[target[0]].add(metadata[owner][ptr[0]-1])
    def admit(owner,ptr):
        target,how=resolve(owner,ptr,tables)
        if target in known:return target,"local" if how=="local" else "prior_external_owner"
        target=exact_supplemental(owner,ptr,tables,provider_types)
        if target is not None:
            need(target in extra,"expanded_provider_identity")
            remember(owner,ptr,target)
            return target,"supplemental_exact_path"
        if how=="external_owner_unresolved":return None,supplemental_pointer(owner,ptr,tables,provider_types)
        return None,how if how=="null" or target is None and how=="external_index_out_of_range" else "target_not_shader"
    for k,meta in known.items():
        c=Counter()
        if meta is None:c["shader_metadata_unavailable"]=1
        else:
            c.update(meta["schema"])
            for ptr in meta["ptrs"]:
                target,how=admit(k[0],ptr)
                c["dependency_"+how]+=1
                if target is not None:confirmed[k].add(target)
        rows[k]=c
    root_set=set(roots);exact=closure(root_set,confirmed)
    # Independent monotone fixed-point traversal over the same admitted edges.
    fixed=set(root_set)
    while True:
        nxt=fixed|{v for k in fixed for v in confirmed[k]}
        if nxt==fixed:break
        fixed=nxt
    need(fixed==exact and exact<=known.keys(),"expanded_closure_replay")
    old_edges={k:{t for ptr in m["ptrs"] if (t:=resolve(k[0],ptr,tables)[0]) in shaders} for k,m in shaders.items()}
    old=closure(root_set,old_edges);need(old<=exact,"expanded_prior_closure")
    material_rows=Counter();pending=[]
    for k,(ptr,_) in materials.items():
        target,how=admit(k[0],ptr)
        if target is not None:material_rows["resolved_"+how]+=1
        else:
            material_rows["unresolved_"+how]+=1
            if how=="name_only_candidate_shader_object":pending.append((k[0],ptr))
    # The exact-path cohort above supplies a private comparison, not permission
    # to identify aliases. Keep aliases unresolved even on nonzero GUID/type equality.
    aliases=Counter()
    for owner,ptr in pending:
        raw=tables[owner][ptr[0]-1].replace("\\","/")
        candidates=[p for p in SUPPLEMENTAL if raw.rsplit("/",1)[-1].casefold()==p.rsplit("/",1)[-1].casefold()]
        need(len(candidates)==1,"expanded_alias_partition")
        g,typ=metadata[owner][ptr[0]-1]
        witness=exact_provider_metadata[candidates[0]]
        if g is None or typ is None:code="metadata_unavailable"
        elif not any(g):code="zero_guid_not_identity"
        elif (g,typ) in witness:code="nonzero_guid_type_exact_path_cohort_match_candidate"
        elif any(x==g for x,_ in witness):code="nonzero_guid_type_disagrees"
        else:code="nonzero_guid_without_exact_path_cohort_match"
        aliases[code]+=1
    def aggregate(keys):
        c=Counter()
        for k in keys:c.update(rows[k])
        return dict(c)
    missing={k for k,v in known.items() if v is None}
    return dict(known_shader_objects=len(known),original_owner_shaders=len(shaders),supplemental_shader_objects=len(extra),
        supplemental_metadata_readable=len(extra)-len(missing),supplemental_metadata_unavailable=len(missing),
        prior_pointer_closure_shaders=len(old),expanded_pointer_closure_shaders=len(exact),
        added_supplemental_closure_shaders=len(exact&extra.keys()),added_original_owner_closure_shaders=len((exact-old)&shaders.keys()),
        closure_metadata_unavailable=len(exact&missing),closure_fixed_point_exact=True,
        all_original_owner_rows=aggregate(shaders),all_supplemental_rows=aggregate(extra),expanded_closure_rows=aggregate(exact),
        expanded_unique_pointer_edges=sum(map(len,confirmed.values())),material_pointer_rows=dict(material_rows),
        material_alias_metadata_rows=dict(aliases),alias_rows_promoted=0,shaderlab_name_edges_admitted=0,
        native_engine_binding_verified=False)
def expanded_controls():
    from types import SimpleNamespace
    p=SUPPLEMENTAL[0];a=("level0",1);b=("level0",2);x=(p,8);y=(p,9);z=(p,10)
    def row(ptrs):return dict(ptrs=ptrs,schema={})
    shaders={a:row([(1,8),(2,10),(3,8),(1,999)]),b:row([])}
    extra={x:row([(0,9)]),y:row([(1,2),(0,8),(0,10)]),z:None}
    tables={"level0":[p,"library/unity default resources","Resources/../unity default resources"],p:["level0"]}
    good=b"\x01"*16;zero=b"\x00"*16
    metadata={"level0":[(good,0),(good,0),(zero,0)],p:[(zero,0)]}
    types={k:{} for k in SUPPLEMENTAL};types[p]={8:"Shader",9:"Shader",10:"Shader",999:"Texture2D"}
    materials={("level0",11):((1,8),{}),("level0",12):((2,10),{}),("level0",13):((0,2),{})}
    q=expanded_graph(shaders,extra,materials,tables,metadata,types,{a})
    assert q["expanded_pointer_closure_shaders"]==5 and q["prior_pointer_closure_shaders"]==1
    assert q["added_supplemental_closure_shaders"]==3 and q["added_original_owner_closure_shaders"]==1
    assert q["closure_metadata_unavailable"]==1 and q["closure_fixed_point_exact"]
    assert q["material_pointer_rows"]=={"resolved_supplemental_exact_path":1,"unresolved_name_only_candidate_shader_object":1,"resolved_local":1}
    assert q["material_alias_metadata_rows"]=={"nonzero_guid_type_exact_path_cohort_match_candidate":1} and not q["alias_rows_promoted"]
    assert q["all_original_owner_rows"]["dependency_invalid_external_path"]==1 and q["all_original_owner_rows"]["dependency_exact_path_nonshader_object"]==1
    assert external_metadata(SimpleNamespace(guid=uuid.UUID(bytes=good),type=0))==(good,0)
    assert external_metadata(SimpleNamespace(guid=good.hex(),type=1))==(good,1)
    assert external_metadata(SimpleNamespace(guid="bad",type=True))==(None,None)
    metadata["level0"][1]=(zero,0)
    assert expanded_graph(shaders,extra,materials,tables,metadata,types,{a})["material_alias_metadata_rows"]=={"zero_guid_not_identity":1}
    metadata["level0"][1]=(good,2)
    assert expanded_graph(shaders,extra,materials,tables,metadata,types,{a})["material_alias_metadata_rows"]=={"nonzero_guid_type_disagrees":1}
    metadata["level0"][1]=(None,None)
    assert expanded_graph(shaders,extra,materials,tables,metadata,types,{a})["material_alias_metadata_rows"]=={"metadata_unavailable":1}
    print("GT_P03_EXPANDED_SHADER_CLOSURE_CONTROLS_PASS")
def selftest():
    def row(name,ptrs=(),named=(),passes=(),textures=()):
        return dict(name=name,ptrs=ptrs,named=named,pass_names=passes,textures=textures,schema={})
    k=("a",1);b=("b",2);c=("a",3);d=("b",4);e=("b",5)
    s={k:row("root",[(1,2),(2,1),(0,0),(0,999)], [("fallback","same"),("usepass","only/P"),("named_dependency","missing")],textures=[(0,10)]),
       b:row("same",[(0,4)]),c:row("same"),d:row("cycle",[(1,1)]),e:row("only",passes=["P"])}
    # Use the real exact-owner recognizer in production; fixture table uses real-shaped owner names.
    remap={"a":"level0","b":"sharedassets0.assets"}
    s={(remap[o],i):v for (o,i),v in s.items()}
    tables={"level0":["sharedassets0.assets"],"sharedassets0.assets":["level0"]}
    q=classify(s,tables,{("level0",10)},{("level0",1)})
    assert q["pointer_closure_shaders"]==3 and q["pointer_plus_unique_name_candidate_closure_shaders"]==4 and q["extra_name_only_candidate_shaders"]==1
    r=q["root_shader_edges"]
    for k in ("shader_pointer_exact_external_owner","shader_pointer_external_index_out_of_range","shader_pointer_null","shader_pointer_target_not_shader","fallback_ambiguous_name","usepass_unique_name_candidate","named_dependency_name_unresolved","nonmodifiable_texture_exact_local"):assert r[k]==1
    assert not q["named_identity_promoted_to_exact"]
    assert q["unique_shader_names"]==4 and q["duplicate_name_groups"]==1
    m=shader_meta({"m_ParsedForm":{"m_Name":"x","m_FallbackName":"f","m_Dependencies":[("a","b"),{"from":"a","to":"c"},{}],"m_SubShaders":[{"m_Passes":[{"m_UseName":"u/P","m_Name":"P"}]}]},"m_Dependencies":[{"m_FileID":0,"m_PathID":1},{}],"m_NonModifiableTextures":[("x",{"m_FileID":0,"m_PathID":2})]})
    assert len(m["named"])==4 and len(m["ptrs"])==len(m["textures"])==1 and m["schema"]["pointer_dependency_row_unsupported"]==m["schema"]["named_dependency_row_unsupported"]==1
    assert typed_pointer({"m_FileID":1,"m_PathID":-9})==(1,-9)
    for bad in ({"m_FileID":1,"m_PathID":0},{"m_FileID":True,"m_PathID":1},{"m_FileID":0,"m_PathID":2**63}):
        try:typed_pointer(bad)
        except ValueError:pass
        else:raise AssertionError("invalid typed pointer admitted")
    # Missing names cannot increase actual shader name count; supplemental
    # exact path and alias classifications must remain independently distinct.
    ps={p:{} for p in SUPPLEMENTAL}
    ps[SUPPLEMENTAL[0]]={9:"Shader",10:"Texture2D"}
    pt={"level0":["Resources/unity default resources","library/unity default resources","Resources/UNITY DEFAULT RESOURCES","Resources/../unity default resources","unrelated","Raft_Data/Resources/unity default resources"]}
    for ptr,want in [((1,9),"exact_path_shader_object"),((1,10),"exact_path_nonshader_object"),((1,11),"exact_path_missing_path_id"),((2,9),"name_only_candidate_shader_object"),((3,9),"name_only_candidate_shader_object"),((4,9),"invalid_external_path"),((5,9),"other_unresolved_owner"),((6,9),"exact_path_shader_object"),((7,9),"outside_unresolved_external_scope_external_index_out_of_range"),((0,0),"outside_unresolved_external_scope_null")]:
        assert supplemental_pointer("level0",ptr,pt,ps)==want
    for raw,want in [("Resources\\unity default resources","exact_path_shader_object"),("Resources/\x00unity default resources","invalid_external_path")]:
        assert supplemental_pointer("level0",(1,9),{"level0":[raw]},ps)==want
    print("GT_P03_SHADER_DEPENDENCY_AUTHORED_CONTROLS_PASS")
    print("GT_P03_SUPPLEMENTAL_PROVIDER_CONTROLS_PASS")
    expanded_controls()
def actual(a,out):
    import UnityPy
    h=json.loads(PRIOR.read_text());q=h["observed"]
    need(h["actual_run"]==47353196505 and h["conclusion"]=="success" and q["distinct_original_shaders"]==5 and q["source_array_slots_exact"]==28 and q["source_stage_slots"]==874,"prior_shader_census")
    pins=zip2.manifest(a.checkout);rels=sorted("Raft_Data/"+o for o in OWNERS)
    size=sum(pins[x][1] for x in rels)
    need(len(rels)==82 and size==819595355 and shutil.disk_usage(a.work.parent).free>4*1024**3+2*size,"owners_budget")
    extras=["Raft_Data/"+p for p in SUPPLEMENTAL]
    need(all(p in pins and pins[p][0]=="plain" for p in extras) and sum(pins[p][1] for p in extras)==SUPPLEMENTAL_BYTES,"supplemental_provider_pins")
    a.work.mkdir()
    # Fixed manifest-admitted paths; no raw external table string can become a checkout selector.
    patterns=["/RAFT_FILE_MANIFEST.tsv"]+["/Raft/"+p+("/*" if pins[p][0]=="split" else "") for p in rels+extras]
    cp=subprocess.run(["git","-C",str(a.checkout),"sparse-checkout","set","--no-cone","--",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
    need(cp.returncode==0,"supplemental_sparse_checkout")
    st=zip2.stage(a.checkout,a.work/"owners",rels+extras,byte_budget=1024**3)
    need(st["files_selected"]==85 and st["original_bytes_verified"]==size+SUPPLEMENTAL_BYTES,"owners_stage")
    root=a.work/"owners/Raft/Raft_Data"
    shaders={};materials={};tables={};metadata={};textures=set();arrays=set()
    out["phase"]="source_graph_scan"
    for owner in sorted(OWNERS):
        path=root/owner
        need(zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[owner]=[r.path for r in env.file.externals]
        metadata[owner]=[external_metadata(r) for r in env.file.externals]
        for pid,obj in env.file.objects.items():
            k=(owner,pid);typ=obj.type.name
            if typ=="Shader":
                need(k not in shaders,"duplicate_shader")
                shaders[k]=shader_meta(obj.read_typetree())
            elif typ=="Material":
                t=obj.read_typetree(check_read=False)
                materials[k]=(typed_pointer(t["m_Shader"]),normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
            elif typ in ("Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","RenderTexture"):
                textures.add(k)
                if typ=="Texture2DArray":arrays.add(k)
        del env;gc.collect()
    need(len(shaders)==165 and len(materials)==1556 and len(arrays)==9,"source_population")
    roots=Counter();selected=0;mat_count=0;used=set();weights=Counter();unresolved=0
    for k,(shader,slots) in materials.items():
        sk,_=resolve(k[0],shader,tables)
        if sk in shaders:weights[sk]+=1
        else:unresolved+=1
        chosen=[]
        for name,(ptr,uv) in slots.items():
            target,_=resolve(k[0],ptr,tables)
            if target in arrays:chosen.append((name,target))
        if not chosen:continue
        need(sk in shaders,"array_root_shader_missing")
        mat_count+=1;roots[sk]+=len(chosen);selected+=len(chosen)
        used.update(t for _,t in chosen)
    need(len(roots)==5 and selected==28 and mat_count==24 and used==arrays,"root_population")
    out["phase"]="root_program_replay"
    nsub=npass=0;stages=Counter();links=Counter();routes=Counter();unique=set()
    for owner in sorted({k[0] for k in roots}):
        env=UnityPy.load(str(root/owner))
        for k in sorted(x for x in roots if x[0]==owner):
            t=env.file.objects[k[1]].read_typetree()
            # Check the source declarations for every exact source material slot.
            for mk,(shader,slots) in materials.items():
                if resolve(mk[0],shader,tables)[0]!=k:continue
                for name,(ptr,uv) in slots.items():
                    if resolve(mk[0],ptr,tables)[0] in arrays:need(property_kind(t["m_ParsedForm"],name)=="exact_2darray_property","source_property")
            row,u=programs.observe(t);unique.update(u);nsub+=row["subshaders"];npass+=row["passes"]
            stages.update(row["stage_counts"]);links.update(row["link_states"]);routes.update(row["route_states"])
        del env;gc.collect()
    need(nsub==q["source_subshaders"] and npass==q["source_passes"] and dict(stages)==q["source_stage_counts"] and dict(links)==q["stage_link_states"] and dict(routes)==q["variant_pair_states"] and len(unique)==q["distinct_linked_stage_programs"],"root_program_replay")
    out["phase"]="dependency_graph"
    graph=classify(shaders,tables,textures,set(roots))
    prior=json.loads(GRAPH_PRIOR.read_text())
    need(prior["actual_run"]==49064482203 and prior["actual_head"]=="c1ed854dc8c83df4d9b8435182596390710e897e" and prior["observed"]["graph"]["unique_shader_names"]==168,"prior_graph_receipt")
    old_graph=prior["observed"]["graph"]
    need({k:v for k,v in graph.items() if k!="unique_shader_names"}=={k:v for k,v in old_graph.items() if k!="unique_shader_names"} and 1<=graph["unique_shader_names"]<=165,"prior_graph_replay")
    out["phase"]="supplemental_provider_boundary"
    provider_types={};extra={};extra_tables={};extra_metadata={};extra_read=Counter()
    for p in SUPPLEMENTAL:
        path=root/p
        need(zip2.fingerprint(path)==pins["Raft_Data/"+p][1:],"supplemental_provider_pins")
        env=UnityPy.load(str(path))
        need(env.file is not None and isinstance(env.file.objects,dict),"supplemental_provider_schema")
        provider_types[p]={pid:obj.type.name for pid,obj in env.file.objects.items()}
        extra_tables[p]=[r.path for r in env.file.externals]
        extra_metadata[p]=[external_metadata(r) for r in env.file.externals]
        for pid,obj in env.file.objects.items():
            if obj.type.name!="Shader":continue
            k=(p,pid)
            try:tree=obj.read_typetree()
            except Exception:
                extra[k]=None;extra_read["typetree_unavailable"]+=1;continue
            try:extra[k]=shader_meta(tree);extra_read["parsed"]+=1
            except (ValueError,TypeError,KeyError,AttributeError):
                extra[k]=None;extra_read["shader_schema_unavailable"]+=1
        del env;gc.collect()
    boundary=supplemental_boundary(shaders,materials,tables,provider_types,set(roots))
    need([sum(boundary[k].values()) for k in ("all_dependency_rows","root_dependency_rows","closure_dependency_rows","unresolved_material_shader_rows")]==[88,6,10,16],"supplemental_partition")
    need(all(zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in tuple(OWNERS)+SUPPLEMENTAL),"source_mutation")
    out.update(status="OBSERVED_P03_ORIGINAL_SHADER_DEPENDENCY_GRAPH",phase="complete",authenticated_owners=82,authenticated_owner_bytes=size,
        source_materials=1556,source_arrays=9,source_array_materials=mat_count,source_array_slots=selected,source_array_shader_roots=5,
        material_shader_pointer_resolved=sum(weights.values()),material_shader_pointer_unresolved=unresolved,source_shader_roots_program_census_exact=True,
        source_root_stage_slots=sum(stages.values()),source_root_unique_programs=len(unique),source_root_passes=npass,graph=graph,
        prior_graph_replay_except_invalid_name_count=True,supplemental_provider_boundary=boundary,
        original_source_unchanged=True,source_only=True,full_export_executed=False,original_identifiers_published=False,original_payloads_published=False,
        unity_executed=False,game=False,device=False,production=False,XAPK=False)
    old=prior["observed"];need({k:v for k,v in out.items() if k not in ("graph","prior_graph_replay_except_invalid_name_count","supplemental_provider_boundary")}=={k:v for k,v in old.items() if k!="graph"},"prior_graph_replay")
    fresh=json.loads(EXPANDED_PRIOR.read_text())
    canonical=lambda q:"sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
    need(fresh["run"]==49066220336 and fresh["conclusion"]=="success" and fresh["artifact_digest_locally_verified"] and fresh["artifact_crc_verified"] and canonical(out)==fresh["canonical_observed_json_digest"] and out==fresh["observed"],"expanded_prior_replay")
    out["phase"]="expanded_shader_closure"
    need(len(extra)==60 and sum(extra_read.values())==60,"expanded_population")
    result=expanded_graph(shaders,extra,materials,{**tables,**extra_tables},{**metadata,**extra_metadata},provider_types,set(roots))
    need(result["all_original_owner_rows"]["dependency_supplemental_exact_path"]==88 and result["material_pointer_rows"]["resolved_supplemental_exact_path"]==2 and result["material_pointer_rows"]["unresolved_name_only_candidate_shader_object"]==14 and sum(result["material_pointer_rows"].values())==1556 and sum(result["material_alias_metadata_rows"].values())==14,"expanded_partition")
    need(result["supplemental_metadata_readable"]==extra_read["parsed"],"expanded_population")
    result["supplemental_read_states"]=dict(extra_read)
    out["expanded_shader_graph"]=result;out["phase"]="complete"
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    out={"status":"INCONCLUSIVE","phase":"admission"}
    try:
        with (a.out.parent/"gt-p03-shader-dependency-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
        with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_SHADER_DEPENDENCY_SAFE "+json.dumps(out,sort_keys=True))
    except Exception as e:
        safe={"prior_shader_census","owners_budget","owners_stage","owner_pin","duplicate_shader","parsed_shader_name","shader_pointer_schema","source_population","array_root_shader_missing","root_population","source_property","root_program_replay","source_mutation","supplemental_provider_pins","supplemental_sparse_checkout","prior_graph_receipt","prior_graph_replay","supplemental_provider_schema","supplemental_partition","expanded_provider_identity","expanded_collision","expanded_closure_replay","expanded_prior_closure","expanded_alias_partition","expanded_prior_replay","expanded_population","expanded_partition"}
        code=str(e) if str(e) in safe else "unclassified"
        print("GT_P03_SHADER_DEPENDENCY_BLOCKED phase="+out["phase"]+" type="+type(e).__name__+" code="+code)
        raise SystemExit(2)
if __name__=="__main__":main()
