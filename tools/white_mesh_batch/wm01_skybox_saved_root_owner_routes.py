"""Audit exact saved-root owner categories and declared external-owner routes.

Authenticated serialized-file dependency headers are not object references
or loaded-scene evidence. No names, file identities, paths or private values
leave the runner. No additional source providers are acquired.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter,deque
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_root_registry_routes as registry

hierarchy=registry.hierarchy
targets=hierarchy.targets
need=registry.need
KINDS=("GameObject","Transform","RectTransform","MonoBehaviour","RenderSettings",
       "LightmapSettings","NavMeshSettings","OcclusionCullingSettings","SceneAsset",
       "PreloadData","AssetBundle","ResourceManager")

def history():
    registry.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47910019070.json").read_text());q=r["observation"]
    need(r["run_id"]==47910019070 and r["job_id"]==146944641157
        and r["head_sha"]=="bf905bb03e33d78201a0a22c65af3fe3e0c67bda" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SAVED_ROOT_REGISTRY_ROUTES")
    p=q["registry_route_provenance"]
    need(p["complete_registry_scan"] and not p["registry_class_census"] and not p["both_script_roots_share_serialized_owner"])
    return q

def category(owner):
    name=owner.lower()
    if re.fullmatch(r"level[0-9]+(?:\.assets)?",name):return "level_serialized_file"
    if re.fullmatch(r"sharedassets[0-9]+\.assets",name):return "shared_assets_file"
    if name=="resources.assets":return "resources_file"
    if name in ("globalgamemanagers","globalgamemanagers.assets"):return "global_managers_file"
    return "other_serialized_file"

def shortest(graph,start,target):
    need(start in graph and target in graph)
    q=deque([(start,0)]);seen={start}
    while q:
        v,n=q.popleft()
        if v==target:return n
        for j in graph[v]:
            if j not in seen:seen.add(j);q.append((j,n+1))
    return None

def graph_report(resolver,roots,scene_owner,scene_ids):
    owners=set(resolver.owners);need(len(owners)==82 and scene_owner in owners
        and set(roots)=={6552,6604})
    graph={n:set() for n in owners};edges=Counter()
    for n in owners:
        ex=resolver.externals[n];need(len(ex)<=65536)
        for i in range(1,len(ex)+1):
            try:
                # This synthetic non-null path ID is used only to apply
                # the inherited exact file-index/basename resolver; it is
                # never used as an object lookup or PPtr observation.
                k=targets.operand.resolve_pointer(n,ex,{"m_FileID":i,"m_PathID":1})
                need(k is not None)
            except Exception:edges["invalid_external_header"]+=1;continue
            v=k[0]
            if v not in owners:edges["outside_authenticated_owners"]+=1;continue
            edges["within_authenticated_owners"]+=1
            graph[n].add(v)
    def headers(n):
        c=Counter(obj.type.name for obj in resolver.file(n).objects.values())
        return {k:c[k] for k in KINDS}
    rr=[]
    for size,n in sorted(roots.items()):
        need(n in owners and n!=scene_owner)
        rr.append(dict(body_bytes=size,owner_category=category(n),header_class_counts=headers(n),
            direct_declared_external_from_selected_scene=n in graph[scene_owner],
            direct_declared_external_to_selected_scene=scene_owner in graph[n],
            selected_to_root_owner_hops=shortest(graph,scene_owner,n),
            root_to_selected_owner_hops=shortest(graph,n,scene_owner),
            distinct_authenticated_inbound_owners=sum(n in graph[x] for x in owners if x!=n),
            distinct_authenticated_outbound_owners=len(graph[n]-{n})))
    return dict(authenticated_owner_count=len(owners),owner_category_counts=dict(Counter(category(n) for n in owners)),
        selected_owner_category=category(scene_owner),selected_owner_header_class_counts=headers(scene_owner),
        external_header_resolution_counts=dict(edges),distinct_declared_owner_edges=sum(map(len,graph.values())),
        root_rows=rr,root_owners_have_declared_routes_to_each_other=[shortest(graph,roots[6552],roots[6604]),shortest(graph,roots[6604],roots[6552])],
        declared_owner_routes_are_not_object_pointer_proof=True,loaded_scene_verified=False)

def verify(a,o):
    expected=history();roots={};box={};old=hierarchy.inspect
    def inspect(resolver,obj,x,y,scene_owner,scene_ids,q):
        result=old(resolver,obj,x,y,scene_owner,scene_ids,q)
        n=obj.byte_size;need(n in (6552,6604) and n not in roots)
        roots[n]=result[0][0]
        if len(roots)==2:box["report"]=graph_report(resolver,roots,scene_owner,scene_ids)
        return result
    hierarchy.inspect=inspect
    try:q=targets.report_seed();registry.verify(a,q)
    finally:hierarchy.inspect=old;roots.clear()
    o["phase"]="compare_original_registry_receipt"
    need(q==expected and "report" in box)
    o.update(status="OBSERVED_SAVED_ROOT_OWNER_ROUTES",phase="complete",measurement_complete=True,
        original_registry_receipt_reproduced=True,owner_route_provenance=box["report"],
        original_scene_selected=False,actual_script_execution_verified=False,
        actual_collection_empty_verified=False,original_runtime_numeric_value_verified=False,
        original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_ROOT_OWNER_ROUTES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SAVED_ROOT_OWNER_ROUTES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_category(self):
        self.assertEqual(category("level12"),"level_serialized_file")
        self.assertEqual(category("sharedassets4.assets"),"shared_assets_file")
        self.assertEqual(category("resources.assets"),"resources_file")
        self.assertEqual(category("level_fake"),"other_serialized_file")
    def test_shortest_cycle(self):
        g={"a":{"b"},"b":{"a","c"},"c":set(),"d":set()}
        self.assertEqual(shortest(g,"a","c"),2)
        self.assertEqual(shortest(g,"a","a"),0)
        self.assertIsNone(shortest(g,"c","a"))
        self.assertIsNone(shortest(g,"a","d"))
    def test_bounded_anonymous_graph(self):
        from types import SimpleNamespace as N
        names={"level1","level2","level3"}|{"private"+str(i) for i in range(79)}
        class R:
            owners=names
            externals={n:[] for n in names}
            def file(self,n):return N(objects={1:N(type=N(name="GameObject"))})
        r=R();r.externals["level1"]=["level2","missing"];r.externals["level2"]=["level3"]
        q=graph_report(r,{6552:"level2",6604:"level3"},"level1",{1})
        self.assertEqual([x["selected_to_root_owner_hops"] for x in q["root_rows"]],[1,2])
        self.assertEqual(q["external_header_resolution_counts"]["outside_authenticated_owners"],1)
        self.assertNotIn("level2",json.dumps(q));self.assertNotIn("private",json.dumps(q))
if __name__=="__main__":raise SystemExit(main())
