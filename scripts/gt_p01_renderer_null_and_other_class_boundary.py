#!/usr/bin/env python3
"""Close the source coverage boundary, not the runtime null-material issue.

Reconcile the previous six-class renderer inventory, classify its original
null slots and one unresolved source shader alias, and inspect the previously
excluded *Renderer class headers for actual serialized Material fields.
Only numeric states and engine class names leave the runner.
"""
import argparse,contextlib,gc,json,re
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_p05_original_renderer_shader_fanout as fan
from scripts import gt_p05_full_original_shader_program_census as census
from scripts import gt_p03_shader_dependency_graph as dep

FAN=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-all-original-renderer-shader-fanout-actual-49074567054.json")
def need(ok,code):
    if not ok:raise ValueError(code)
def admission():
    q=fan.admitted(FAN,49074567054)
    need(q["other_renderer_class_headers_outside_scope"]=={"scene":4439,"non_scene":1533},"prior_other_scope")
    need(q["scopes"]["all_40_scenes"]["slot_states"]=={"linked_direct_and_pointer_closure":191116,"null_material":729},"prior_scene_scope")
    need(q["scopes"]["all_original_owners"]["slot_states"]=={"linked_direct_and_pointer_closure":194292,"null_material":881,"unresolved_material_shader":1},"prior_all_scope")
    return q
def flag(v):
    if type(v) in (bool,int) and v in (0,1):return "true" if v else "false"
    return "not_observed"
def fields(t):
    if type(t) is not dict:return "unreadable",[]
    a="m_Materials" in t;b="m_Material" in t
    if a and b:return "both_fields_ambiguous",[]
    if a:
        v=t["m_Materials"]
        if type(v) is not list or len(v)>4096:return "array_schema_unproven",[]
        return "array",v
    if b:
        v=t["m_Material"]
        if type(v) is not dict:return "single_schema_unproven",[]
        return "single",[v]
    return "no_serialized_material_field",[]
def nulls(v):
    n=0
    for raw in v:
        try:f,p=dep.typed_pointer(raw)
        except (ValueError,TypeError,KeyError):continue
        if (f,p)==(0,0):n+=1
    return n
def active_context(t,env):
    try:f,p=dep.typed_pointer(t["m_GameObject"])
    except (KeyError,ValueError,TypeError):return "owner_pointer_unproven","not_observed"
    if f or not p:return "nonlocal_or_null_owner","not_observed"
    obj=env.file.objects.get(p)
    if obj is None or obj.type.name!="GameObject":return "local_owner_missing_or_wrong_class","not_observed"
    try:v=obj.read_typetree(check_read=False)
    except Exception:return "local_owner_unreadable","not_observed"
    return "local_gameobject",flag(v.get("m_IsActive")) if type(v) is dict else "not_observed"
def selftest():
    admission()
    def p(f,x):return {"m_FileID":f,"m_PathID":x}
    assert fields({})==("no_serialized_material_field",[])
    assert fields({"m_Materials":[]})==("array",[])
    assert fields({"m_Material":p(0,0)})==("single",[p(0,0)])
    assert fields({"m_Materials":[],"m_Material":p(0,0)})==("both_fields_ambiguous",[])
    assert fields({"m_Materials":{}})==("array_schema_unproven",[])
    assert nulls([p(0,0),p(1,0),p(0,3),p(True,0)])==1
    assert (flag(1),flag(False),flag("1"),flag(None))==("true","false","not_observed","not_observed")
    print("GT_P01_RENDERER_BOUNDARY_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior=admission()
    replay={"status":"INCONCLUSIVE","phase":"admission"}
    dep.actual(a,replay)
    need(replay==census.admission(),"source_graph_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    tables={};types={};materials={};extra=set();known=set();six={};other={};contexts={}
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    for o in owners:
        path=root/o;need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[o]=[r.path for r in env.file.externals]
        if o in dep.SUPPLEMENTAL:types[o]={pid:obj.type.name for pid,obj in env.file.objects.items()}
        for pid,obj in env.file.objects.items():
            k=(o,pid);kind=obj.type.name
            if kind=="Shader":known.add(k)
            elif kind=="Material":
                if o in dep.OWNERS:materials[k]=dep.typed_pointer(obj.read_typetree(check_read=False)["m_Shader"])
                else:extra.add(k)
            elif o in dep.OWNERS and kind.endswith("Renderer"):
                need(re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,63}Renderer",kind) is not None,"renderer_class")
                try:t=obj.read_typetree(check_read=False)
                except Exception:t=None
                mode,v=fields(t)
                if kind in fan.RENDERER_CLASSES:
                    # Match the admitted six-class interpretation, not a
                    # permissive interpretation of additional field shapes.
                    need(mode=="array","six_class_material_schema")
                    six[k]=(kind,v)
                    n=nulls(v)
                    if n:
                        owner,active=active_context(t,env)
                        contexts[k]=(n,"all_null" if n==len(v) else "mixed",flag(t.get("m_Enabled")),owner,active)
                else:
                    other[k]=(kind,mode,v)
        del env;gc.collect()
    need((len(known),len(materials),len(extra),len(six),len(other))==(225,1556,2,178982,5972),"source_population")
    shader_of={k:census.source_target(k[0],p,tables,types,known) for k,p in materials.items()}
    need(sum(v is not None for v in shader_of.values())==1542,"shader_links")
    def target(k,raw):
        mk,code=fan.material_target(k[0],raw,tables,materials,extra)
        if code!="original_material":return code
        return "exact_shader_pointer" if shader_of[mk] is not None else "unresolved_material_shader"
    out={}
    for label,select in (("all_original_owners",lambda o:True),("all_40_scenes",lambda o:o in fan.SCENES),("non_scene_owners",lambda o:o not in fan.SCENES)):
        c=Counter();classes=Counter();null_roles=defaultdict(Counter);null_renderers=Counter();alias_classes=Counter()
        for k,(kind,v) in six.items():
            if not select(k[0]):continue
            classes[kind]+=1
            for raw in v:
                state=target(k,raw);c[state]+=1
                if state=="unresolved_material_shader":
                    mk,_=fan.material_target(k[0],raw,tables,materials,extra)
                    alias=dep.supplemental_pointer(mk[0],materials[mk],tables,types)
                    alias_classes[kind+"/"+alias]+=1
            if k in contexts:
                n,shape,enabled,owner,active=contexts[k]
                null_roles[kind][shape+"/"+enabled+"/"+owner+"/"+active]+=n
                null_renderers[kind]+=1
        old=prior["scopes"][label];expected=Counter(old["slot_states"])
        expected["exact_shader_pointer"]=expected.pop("linked_direct_and_pointer_closure")
        need(c==expected and classes==old["renderer_classes"] and sum(c.values())==old["material_slots"],"six_class_replay")
        need(sum(sum(x.values()) for x in null_roles.values())==c.get("null_material",0),"null_partition")
        need(sum(alias_classes.values())==c.get("unresolved_material_shader",0),"alias_partition")
        oh=defaultdict(Counter);oslots=defaultdict(Counter)
        for k,(kind,mode,v) in other.items():
            if not select(k[0]):continue
            oh[kind][mode]+=1
            for raw in v:oslots[kind][target(k,raw)]+=1
        out[label]=dict(six_class_slot_states=dict(c),six_class_renderer_classes=dict(classes),
            source_null_slot_roles_by_class={k:dict(v) for k,v in null_roles.items()},source_renderers_with_null_slots_by_class=dict(null_renderers),
            unresolved_shader_slot_classes=dict(alias_classes),other_renderer_field_states={k:dict(v) for k,v in oh.items()},other_renderer_slot_states={k:dict(v) for k,v in oslots.items()},
            other_renderer_headers=sum(sum(v.values()) for v in oh.values()))
    need(out["all_40_scenes"]["other_renderer_headers"]==4439 and out["non_scene_owners"]["other_renderer_headers"]==1533,"other_scope")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P01_RENDERER_NULL_AND_OTHER_CLASS_BOUNDARY",source_graph_replay_exact=True,prior_six_class_slot_replay_exact=True,
        source_owner_files=85,original_owner_scope=82,original_scene_scope=40,scopes=out,original_source_unchanged=True,
        source_only=True,source_nulls_classified_as_defects=False,active_in_hierarchy_or_runtime_draw_verified=False,export_pointer_retention_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p01-renderer-boundary-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P01_RENDERER_BOUNDARY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"prior_other_scope","prior_scene_scope","prior_all_scope","source_graph_replay","owner_pin","renderer_class","six_class_material_schema","source_population","shader_links","six_class_replay","null_partition","alias_partition","other_scope","source_mutation","paths"}
        print("GT_P01_RENDERER_BOUNDARY_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
