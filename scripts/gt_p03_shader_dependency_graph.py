#!/usr/bin/env python3
"""P03/P05: source-only shader dependency graph and exact original array roots.

No ShaderLab name guesses promoted to object identity. Only aggregate counts.
"""
import argparse,contextlib,gc,json,shutil,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.gt_recover_original_array_storage_v2 import sparse
from scripts.gt_external_original_texture_links import exact_owner
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs,_original_pointer
from tools.gt_full_b46_native_arrays import shader_program_census as programs
from tools.gt_full_b46_native_arrays.shader_consumers import property_kind

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/full-array-source-shader-program-census-actual-47353196505.json")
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
                matches=[x for x in byname[shader] if pas in shaders[x]["pass_names"]] if sep else []
            else:matches=byname[name]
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
    m=shader_meta({"m_ParsedForm":{"m_Name":"x","m_FallbackName":"f","m_Dependencies":[("a","b"),{"from":"a","to":"c"},{}],"m_SubShaders":[{"m_Passes":[{"m_UseName":"u/P","m_Name":"P"}]}]},"m_Dependencies":[{"m_FileID":0,"m_PathID":1},{}],"m_NonModifiableTextures":[("x",{"m_FileID":0,"m_PathID":2})]})
    assert len(m["named"])==4 and len(m["ptrs"])==len(m["textures"])==1 and m["schema"]["pointer_dependency_row_unsupported"]==m["schema"]["named_dependency_row_unsupported"]==1
    assert typed_pointer({"m_FileID":1,"m_PathID":-9})==(1,-9)
    for bad in ({"m_FileID":1,"m_PathID":0},{"m_FileID":True,"m_PathID":1},{"m_FileID":0,"m_PathID":2**63}):
        try:typed_pointer(bad)
        except ValueError:pass
        else:raise AssertionError("invalid typed pointer admitted")
    print("GT_P03_SHADER_DEPENDENCY_AUTHORED_CONTROLS_PASS")
def actual(a,out):
    import UnityPy
    h=json.loads(PRIOR.read_text());q=h["observed"]
    need(h["actual_run"]==47353196505 and h["conclusion"]=="success" and q["distinct_original_shaders"]==5 and q["source_array_slots_exact"]==28 and q["source_stage_slots"]==874,"prior_shader_census")
    pins=zip2.manifest(a.checkout);rels=sorted("Raft_Data/"+o for o in OWNERS)
    size=sum(pins[x][1] for x in rels)
    need(len(rels)==82 and size==819595355 and shutil.disk_usage(a.work.parent).free>4*1024**3+2*size,"owners_budget")
    a.work.mkdir();sparse(a.checkout,rels,pins)
    st=zip2.stage(a.checkout,a.work/"owners",rels,byte_budget=1024**3)
    need(st["files_selected"]==82 and st["original_bytes_verified"]==size,"owners_stage")
    root=a.work/"owners/Raft/Raft_Data"
    shaders={};materials={};tables={};textures=set();arrays=set()
    out["phase"]="source_graph_scan"
    for owner in sorted(OWNERS):
        path=root/owner
        need(zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[owner]=[r.path for r in env.file.externals]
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
    need(all(zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in OWNERS),"source_mutation")
    out.update(status="OBSERVED_P03_ORIGINAL_SHADER_DEPENDENCY_GRAPH",phase="complete",authenticated_owners=82,authenticated_owner_bytes=size,
        source_materials=1556,source_arrays=9,source_array_materials=mat_count,source_array_slots=selected,source_array_shader_roots=5,
        material_shader_pointer_resolved=sum(weights.values()),material_shader_pointer_unresolved=unresolved,source_shader_roots_program_census_exact=True,
        source_root_stage_slots=sum(stages.values()),source_root_unique_programs=len(unique),source_root_passes=npass,graph=graph,
        original_source_unchanged=True,source_only=True,full_export_executed=False,original_identifiers_published=False,original_payloads_published=False,
        unity_executed=False,game=False,device=False,production=False,XAPK=False)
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
        safe={"prior_shader_census","owners_budget","owners_stage","owner_pin","duplicate_shader","parsed_shader_name","shader_pointer_schema","source_population","array_root_shader_missing","root_population","source_property","root_program_replay","source_mutation"}
        code=str(e) if str(e) in safe else "unclassified"
        print("GT_P03_SHADER_DEPENDENCY_BLOCKED phase="+out["phase"]+" type="+type(e).__name__+" code="+code)
        raise SystemExit(2)
if __name__=="__main__":main()
