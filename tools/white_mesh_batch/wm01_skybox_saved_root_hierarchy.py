"""Verify original script-to-GameObject and Transform hierarchy ownership.

The selected scene table is authenticated by the inherited source recovery.
Saved activity is not runtime execution; no original names/IDs/pointers,
source transforms or asset payloads are published.
"""
import argparse,contextlib,json,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_return_time_dependency as dep

targets=dep.targets
need=dep.need
MAX_DEPTH=32
TRANSFORMS=("Transform","RectTransform")

def history():
    dep.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47900158406.json").read_text());q=r["observation"]
    need(r["run_id"]==47900158406 and r["head_sha"]=="7e4ea2ec507e0fd8919e1f103bc904cd5fffaaf5"
        and r["job_id"]==146912643007 and r["conclusion"]=="success" and q["exact_saved_return_time_dependencies"]==4)
    return q

def saved_bool(v):
    need(type(v) in (bool,int) and v in (0,1))
    return bool(v)

def full_builtin(obj):
    raw=obj.get_raw_data();need(0<len(raw)==obj.byte_size<=1024**2 and obj.assets_file.unity_version=="2021.3.45f2")
    node=obj._get_typetree_node()
    x,y,q=targets.read_prefix(raw,obj.reader.endian,node,{},obj.assets_file)
    need(q["full_body_exact"] and x==y)
    return x

def resolved(resolver,owner,p,types):
    k,obj,status=resolver.resolve(owner,p)
    need(status=="resolved" and obj.type.name in types and resolver.owner(obj)==k[0])
    return k,obj

def component_pointers(d):
    a=d["m_Component"];need(isinstance(a,list) and 0<len(a)<=256)
    out=[]
    for row in a:
        need(type(row) is dict and set(row)=={"component"})
        p=row["component"];need(targets.operand.ownership.ptr(p))
        out.append(p)
    return out

def component_keys(resolver,k,body):
    out=[]
    for p in component_pointers(body):
        c,obj,status=resolver.resolve(k[0],p)
        need(status=="resolved" and c is not None and resolver.owner(obj)==c[0])
        out.append((c,obj))
    need(len({c for c,_ in out})==len(out))
    return out

def backref(resolver,k,body,owner_key):
    p=body["m_GameObject"]
    v,_,status=resolver.resolve(k[0],p)
    need(status=="resolved" and v==owner_key)

def child_link(resolver,parent,body,child):
    pp=body["m_Children"];need(isinstance(pp,list) and len(pp)<=65536)
    keys=[]
    for p in pp:
        need(targets.operand.ownership.ptr(p))
        v,_,status=resolver.resolve(parent[0],p)
        need(status=="resolved");keys.append(v)
    need(len(set(keys))==len(keys) and keys.count(child)==1)

def inspect(resolver,root_obj,x,y,scene_owner,scene_ids,q):
    root_owner=resolver.owner(root_obj);root_key=(root_owner,root_obj.path_id)
    need(x["m_GameObject"]==y["m_GameObject"] and saved_bool(x["m_Enabled"])==saved_bool(y["m_Enabled"]))
    q.update(script_in_selected_scene_table=root_owner==scene_owner and root_obj.path_id in scene_ids,
             script_saved_enabled=saved_bool(x["m_Enabled"]))
    q["phase"]="resolve_game_object"
    gk,go=resolved(resolver,root_owner,x["m_GameObject"],("GameObject",))
    g=full_builtin(go);members=component_keys(resolver,gk,g)
    need(sum(k==root_key for k,_ in members)==1)
    tr=[(k,obj) for k,obj in members if obj.type.name in TRANSFORMS];need(len(tr)==1)
    q.update(exact_script_component_backreference=True,game_object_saved_active=saved_bool(g["m_IsActive"]),
        game_object_in_selected_scene_table=gk[0]==scene_owner and gk[1] in scene_ids)
    q["phase"]="follow_transform_parent_chain"
    tk,obj=tr[0];seen=set();active=[];cross=0
    for depth in range(MAX_DEPTH):
        need(tk not in seen);seen.add(tk)
        t=full_builtin(obj);backref(resolver,tk,t,gk)
        active.append(saved_bool(g["m_IsActive"]))
        pk,pobj,status=resolver.resolve(tk[0],t["m_Father"])
        if status=="null_pointer":
            q.update(phase="complete",state="exact_saved_hierarchy",transform_depth=len(active),
                saved_active_in_hierarchy=all(active),saved_enabled_and_active=q["script_saved_enabled"] and all(active),
                owner_crossing_parent_edges=cross,top_transform_in_selected_scene_table=tk[0]==scene_owner and tk[1] in scene_ids)
            return root_key,gk,tk
        need(status=="resolved" and pobj.type.name in TRANSFORMS and resolver.owner(pobj)==pk[0])
        pbody=full_builtin(pobj);child_link(resolver,pk,pbody,tk)
        pgk,pgo=resolved(resolver,pk[0],pbody["m_GameObject"],("GameObject",))
        pg=full_builtin(pgo);need(sum(k==pk for k,_ in component_keys(resolver,pgk,pg))==1)
        cross+=pk[0]!=tk[0]
        tk,obj,gk,g=pk,pobj,pgk,pg
    raise ValueError("bounded_parent_chain")

def verify(a,o):
    expected=history();scene={};seen={};rows={};identities={}
    old_scan=targets.typetree.scan;old_follow=targets.Resolver.follow
    def scan(ctx,plan,paths,report):
        g,_,_,owner,_,_=ctx
        need(not scene);scene.update(owner=owner,ids=set(g.table))
        return old_scan(ctx,plan,paths,report)
    def follow(self,obj,node,x,y,identity,fields):
        r=old_follow(self,obj,node,x,y,identity,fields)
        key=(self.owner(obj),obj.path_id)
        if key in seen:return r
        seen[key]=True;n=obj.byte_size;need(n in (6552,6604) and n not in rows)
        q=dict(body_bytes=n,state="unresolved",phase="header")
        try:identities[n]=inspect(self,obj,x,y,scene["owner"],scene["ids"],q)
        except Exception as e:q.update(state="hierarchy_unproved",failure_type=targets.typetree.safe_error(e))
        rows[n]=q
        return r
    targets.typetree.scan=scan;targets.Resolver.follow=follow
    try:q=targets.report_seed();dep.verify(a,q)
    finally:targets.typetree.scan=old_scan;targets.Resolver.follow=old_follow
    o["phase"]="compare_exact_saved_return_receipt"
    need(q==expected and set(rows)=={6552,6604} and len(seen)==2)
    exact=len(identities)==2
    rr=[rows[n] for n in (6552,6604)]
    o.update(status="OBSERVED_SAVED_ROOT_HIERARCHY",phase="complete",measurement_complete=True,
        original_saved_return_dependency_receipt_reproduced=True,root_rows=rr,
        exact_saved_hierarchies=sum(x["state"]=="exact_saved_hierarchy" for x in rr),
        script_instances_in_selected_scene_table=sum(x.get("script_in_selected_scene_table",False) for x in rr),
        same_hierarchy_root=identities[6552][2]==identities[6604][2] if exact else None,
        original_scene_selected=False,actual_script_execution_verified=False,actual_time_inputs_verified=False,
        actual_branch_selection_verified=False,original_runtime_numeric_value_verified=False,
        original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_ROOT_HIERARCHY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SAVED_ROOT_HIERARCHY" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_saved_flags(self):
        self.assertTrue(saved_bool(1));self.assertFalse(saved_bool(False))
        for v in (2,"1",1.0,None):
            with self.assertRaises(Exception):saved_bool(v)
    def test_component_schema(self):
        p={"m_FileID":0,"m_PathID":9}
        self.assertEqual(component_pointers({"m_Component":[{"component":p}]}),[p])
        with self.assertRaises(Exception):component_pointers({"m_Component":[p]})
    def test_parent_child_exact_and_duplicate_rejection(self):
        class R:
            def resolve(self,o,p):return ((o,p["m_PathID"]),None,"resolved")
        p={"m_FileID":0,"m_PathID":9};r=R()
        child_link(r,("a",1),{"m_Children":[p]},("a",9))
        for rows in ([],[p,p]):
            with self.assertRaises(Exception):child_link(r,("a",1),{"m_Children":rows},("a",9))

if __name__=="__main__":raise SystemExit(main())
