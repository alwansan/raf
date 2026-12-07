"""Exact saved skybox root registry routes, not runtime instantiation proof.

Join only explicit authenticated AssetBundle/ResourceManager PPtrs to the
previously proven two script and hierarchy identities. All registry names,
owner identities, paths, pointer values and source contents remain private.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_root_hierarchy as hierarchy

need=hierarchy.need
targets=hierarchy.targets
KINDS=("AssetBundle","ResourceManager")
ROLES=("script","attached_game_object","hierarchy_root_game_object","hierarchy_root_transform")
ROUTES=("bundle_container","bundle_preload","bundle_main_asset","resource_container")
MAX_REGISTRIES=128
MAX_ENTRIES=65536

def history():
    hierarchy.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47904763514.json").read_text());q=r["observation"]
    need(r["run_id"]==47904763514 and r["job_id"]==146926383769
        and r["head_sha"]=="f158ccbb6cf4d9da2589d563f16dfb763fbcf094" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SAVED_ROOT_HIERARCHY" and q["exact_saved_hierarchies"]==2
        and q["same_hierarchy_root"] is False and q["script_instances_in_selected_scene_table"]==0)
    need(all(x["saved_enabled_and_active"] and not x["top_transform_in_selected_scene_table"] for x in q["root_rows"]))
    return q

def pair_values(container):
    if isinstance(container,dict):
        need(all(type(k) is str for k in container));rows=list(container.items())
    else:
        need(isinstance(container,list));rows=[]
        for row in container:
            if isinstance(row,(list,tuple)):
                need(len(row)==2);k,v=row
            else:
                need(type(row) is dict and set(row)=={"first","second"});k,v=row["first"],row["second"]
            need(type(k) is str);rows.append((k,v))
    need(len(rows)<=MAX_ENTRIES)
    return [v for _,v in rows]

def asset_pointer(v):
    need(type(v) is dict and "asset" in v and targets.operand.ownership.ptr(v["asset"]))
    return v["asset"]

def pointers(typ,d):
    need(typ in KINDS)
    out=[]
    if typ=="AssetBundle":
        for v in pair_values(d["m_Container"]):
            out.append(("bundle_container",asset_pointer(v)))
        p=d["m_PreloadTable"];need(isinstance(p,list) and len(p)<=MAX_ENTRIES)
        out.extend(("bundle_preload",v) for v in p)
        if "m_MainAsset" in d:out.append(("bundle_main_asset",asset_pointer(d["m_MainAsset"])))
    else:
        out.extend(("resource_container",v) for v in pair_values(d["m_Container"]))
    need(len(out)<=2*MAX_ENTRIES+1 and all(targets.operand.ownership.ptr(p) for _,p in out))
    return out

def registry_rows(resolver,roots,scene_owner,scene_ids):
    need(set(roots)=={6552,6604} and all(set(x)==set(ROLES) for x in roots.values()))
    index={}
    for n,roles in roots.items():
        for role,key in roles.items():index.setdefault(key,[]).append((n,role))
    census=Counter();coverage=Counter();route_states=Counter();hits={n:Counter() for n in roots}
    owner_hits={n:set() for n in roots};registry_hits={n:set() for n in roots}
    direct={n:Counter() for n in roots}
    registries=[]
    for owner in sorted(resolver.owners):
        for obj in resolver.file(owner).objects.values():
            typ=obj.type.name
            if typ in KINDS:
                census[typ]+=1
                if len(registries)<MAX_REGISTRIES:registries.append((owner,obj))
    for owner,obj in registries:
        typ=obj.type.name
        try:
            d=hierarchy.full_builtin(obj);pp=pointers(typ,d)
        except Exception:
            coverage[typ+"_unproved"]+=1;continue
        coverage[typ+"_exact"]+=1
        for route,p in pp:
            k,other,state=resolver.resolve(owner,p)
            route_states[route+"_"+state]+=1
            if state!="resolved" or k not in index:continue
            need(resolver.owner(other)==k[0])
            for n,role in index[k]:
                hits[n][route+"_"+role]+=1
                owner_hits[n].add(owner);registry_hits[n].add((owner,obj.path_id))
                if owner==scene_owner and obj.path_id in scene_ids:direct[n][route+"_"+role]+=1
    rows=[]
    for n in sorted(roots):
        roles=roots[n]
        rows.append(dict(body_bytes=n,script_owner_is_selected_scene_owner=roles["script"][0]==scene_owner,
            hierarchy_owner_is_selected_scene_owner=roles["hierarchy_root_transform"][0]==scene_owner,
            script_and_hierarchy_share_owner=roles["script"][0]==roles["hierarchy_root_transform"][0],
            attached_game_object_is_hierarchy_root=roles["attached_game_object"]==roles["hierarchy_root_game_object"],
            exact_registry_route_counts=dict(hits[n]),selected_scene_registry_route_counts=dict(direct[n]),
            distinct_registry_owners=len(owner_hits[n]),distinct_matching_registries=len(registry_hits[n])))
    return dict(registry_class_census=dict(census),registry_decode_census=dict(coverage),
        registry_scan_limit_reached=sum(census.values())>MAX_REGISTRIES,
        pointer_resolution_census=dict(route_states),root_rows=rows,
        both_script_roots_share_serialized_owner=roots[6552]["script"][0]==roots[6604]["script"][0],
        complete_registry_scan=(sum(census.values())==sum(v for k,v in coverage.items() if k.endswith("_exact"))),
        live_resource_load_verified=False,prefab_instantiation_verified=False)

def verify(a,o):
    expected=history();roots={};box={};old=hierarchy.inspect
    def inspect(resolver,obj,x,y,scene_owner,scene_ids,q):
        result=old(resolver,obj,x,y,scene_owner,scene_ids,q)
        n=obj.byte_size;need(n not in roots and n in (6552,6604))
        script,go,transform=result
        attached,_=hierarchy.resolved(resolver,script[0],x["m_GameObject"],("GameObject",))
        roots[n]=dict(script=script,attached_game_object=attached,
            hierarchy_root_game_object=go,hierarchy_root_transform=transform)
        if len(roots)==2:
            box["report"]=registry_rows(resolver,roots,scene_owner,scene_ids)
        return result
    hierarchy.inspect=inspect
    try:q=targets.report_seed();hierarchy.verify(a,q)
    finally:hierarchy.inspect=old;roots.clear()
    o["phase"]="compare_original_hierarchy_receipt"
    need(q==expected and "report" in box)
    o.update(status="OBSERVED_SAVED_ROOT_REGISTRY_ROUTES",phase="complete",measurement_complete=True,
        original_hierarchy_receipt_reproduced=True,registry_route_provenance=box["report"],
        original_scene_selected=False,actual_script_execution_verified=False,
        original_runtime_numeric_value_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_ROOT_REGISTRY_ROUTES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SAVED_ROOT_REGISTRY_ROUTES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_registry_pointer_roles(self):
        p={"m_FileID":0,"m_PathID":12};q={"m_FileID":1,"m_PathID":13}
        d={"m_Container":[("private-name",{"asset":p})],"m_PreloadTable":[q],"m_MainAsset":{"asset":p}}
        self.assertEqual(pointers("AssetBundle",d),[("bundle_container",p),("bundle_preload",q),("bundle_main_asset",p)])
        self.assertEqual(pointers("ResourceManager",{"m_Container":[{"first":"private-name","second":q}]}),[("resource_container",q)])
    def test_reject_noncanonical_registry_schema(self):
        with self.assertRaises(Exception):pointers("ResourceManager",{"m_Container":[("private",{"asset":{}})]})
        with self.assertRaises(Exception):pair_values([{"first":"private","second":{},"extra":True}])
    def test_exact_pointer_join_and_anonymous_census(self):
        from types import SimpleNamespace
        p={"m_FileID":1,"m_PathID":12}
        obj=SimpleNamespace(type=SimpleNamespace(name="ResourceManager"),path_id=9)
        a=SimpleNamespace(objects={9:obj});b=SimpleNamespace(objects={})
        class R:
            owners={"scene","private-owner"}
            def file(self,n):return a if n=="scene" else b
            def resolve(self,n,v):return ("private-owner",12),object(),"resolved"
            def owner(self,obj):return "private-owner"
        roots={6552:dict(zip(ROLES,[("private-owner",12),("private-owner",13),("private-owner",13),("private-owner",14)])),
            6604:dict(zip(ROLES,[("private-owner",15),("private-owner",16),("private-owner",17),("private-owner",18)]))}
        old=hierarchy.full_builtin;hierarchy.full_builtin=lambda _:{"m_Container":[("private-name",p)]}
        try:q=registry_rows(R(),roots,"scene",{9})
        finally:hierarchy.full_builtin=old
        self.assertEqual(q["root_rows"][0]["selected_scene_registry_route_counts"],{"resource_container_script":1})
        self.assertEqual(q["root_rows"][1]["exact_registry_route_counts"],{})
        self.assertNotIn("private-owner",json.dumps(q));self.assertTrue(q["complete_registry_scan"])
if __name__=="__main__":raise SystemExit(main())
