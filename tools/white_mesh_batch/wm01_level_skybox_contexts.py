"""Compare the actual saved RenderSettings contexts of authenticated levels.

Replay the root-owner proof and verify the newer selected-scene route
receipt. Exact typed PPtrs and two-reader complete built-in bodies only.
Source identifiers, serialized settings values and payloads remain private.
No loaded scene, dynamic global value, or game rendering claim.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_root_owner_routes as owners
from tools.white_mesh_batch import wm01_selected_scene_skybox_routes as selected
hierarchy=owners.hierarchy
targets=owners.targets
need=owners.need
ROLES={"skybox":("m_SkyboxMaterial","Material"),
       "generated_reflection":("m_GeneratedSkyboxReflection","Cubemap"),
       "custom_reflection":("m_CustomReflection","Cubemap")}
ENUMS=("m_AmbientMode","m_DefaultReflectionMode","m_FogMode")
SCALARS=("m_AmbientIntensity","m_ReflectionIntensity")
COLORS=("m_AmbientSkyColor","m_AmbientEquatorColor","m_AmbientGroundColor","m_IndirectSpecularColor")

def history():
    selected.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47929074273.json").read_text());q=r["observation"]
    need(r["run_id"]==47929074273 and r["job_id"]==147012296453 and r["conclusion"]=="success"
        and r["head_sha"]=="859b8ab88063b908b57108a198f52d1375abc033" and q["status"]=="OBSERVED_SELECTED_SCENE_SKYBOX_ROUTES")
    p=q["selected_scene_route_provenance"]
    need(p["exact_unique_managed_type_instance_matches"]==5189 and p["exact_unique_managed_type_matches"]==107
        and all(x["selected_scene_candidate_instances"]==0 for x in p["route_rows"]))
    return selected.history()

def f32(v):
    need(type(v) in (int,float) and math.isfinite(v))
    return struct.pack("<f",v)

def scalar_packet(d):
    p={}
    for k in ENUMS:
        v=d.get(k)
        if type(v) is int:p[k]=v
    for k in SCALARS:
        if k in d:
            try:p[k]=f32(d[k])
            except Exception:pass
    for k in COLORS:
        v=d.get(k)
        if isinstance(v,dict) and set(v)=={"r","g","b","a"}:
            try:p[k]=b"".join(f32(v[c]) for c in ("r","g","b","a"))
            except Exception:pass
    return p

def typed(resolver,n,p,want):
    if p is None:return None,"field_absent",None
    k,obj,state=resolver.resolve(n,p)
    if state!="resolved":return None,state,None
    if obj.type.name!=want:return None,"type_mismatch",None
    need(resolver.owner(obj)==k[0])
    return k,"typed_"+want,obj

def context(resolver,n,obj,cache):
    try:d=hierarchy.full_builtin(obj)
    except Exception:return dict(state="render_settings_body_unproved")
    keys={};states={};material_obj=None
    for role,(name,typ) in ROLES.items():
        k,s,t=typed(resolver,n,d.get(name),typ);states[role]=s
        if k is not None:keys[role]=k
        if role=="skybox":material_obj=t
    if material_obj is not None:
        mk=keys["skybox"]
        if mk not in cache:
            try:
                mat=hierarchy.full_builtin(material_obj)
                k,s,_=typed(resolver,mk[0],mat.get("m_Shader"),"Shader")
                cache[mk]=(k,s)
            except Exception:cache[mk]=(None,"material_body_unproved")
        k,s=cache[mk];states["shader"]=s
        if k is not None:keys["shader"]=k
    else:states["shader"]="skybox_material_unproved"
    return dict(state="exact_render_settings_body",keys=keys,states=states,values=scalar_packet(d))

def compare(a,b):
    ka=a.get("keys",{});kb=b.get("keys",{})
    va=a.get("values",{});vb=b.get("values",{})
    return dict(pointer_identity_equal={k:ka[k]==kb[k] if k in ka and k in kb else None for k in (*ROLES,"shader")},
        settings_exact_equal={k:va[k]==vb[k] if k in va and k in vb else None for k in (*ENUMS,*SCALARS,*COLORS)})

def census(resolver,root_owners,scene_owner,scene_ids):
    levels=sorted(n for n in resolver.owners if owners.category(n)=="level_serialized_file")
    need(len(levels)==40 and scene_owner in levels and set(root_owners)=={6552,6604}
        and len({scene_owner,*root_owners.values()})==3 and all(x in levels for x in root_owners.values()))
    records={};cache={};coverage=Counter();states={k:Counter() for k in (*ROLES,"shader")}
    for n in levels:
        objs=[obj for obj in resolver.file(n).objects.values() if obj.type.name=="RenderSettings"]
        if len(objs)!=1:coverage["nonunique_render_settings_header"]+=1;continue
        r=context(resolver,n,objs[0],cache);coverage[r["state"]]+=1
        if r["state"]!="exact_render_settings_body":continue
        if n==scene_owner:need(objs[0].path_id in scene_ids)
        records[n]=r
        for k,v in r["states"].items():states[k][v]+=1
    need(scene_owner in records and all(x in records for x in root_owners.values()))
    scene=records[scene_owner];need("skybox" in scene["keys"] and "generated_reflection" in scene["keys"]
        and scene["states"]["custom_reflection"]=="null_pointer" and scene["values"]["m_DefaultReflectionMode"]==0)
    rows=[]
    for size,n in sorted(root_owners.items()):
        r=records[n]
        rows.append(dict(body_bytes=size,pointer_states=r["states"],comparison_to_selected=compare(scene,r)))
    return dict(level_owner_count=len(levels),render_settings_coverage=dict(coverage),
        pointer_resolution_counts={k:dict(v) for k,v in states.items()},selected_pointer_states=scene["states"],
        selected_exact_settings_members=len(scene["values"]),
        exact_distinct_targets={k:len({r["keys"][k] for r in records.values() if k in r["keys"]}) for k in (*ROLES,"shader")},
        selected_target_sharing_counts={k:sum(r["keys"].get(k)==scene["keys"][k] for r in records.values()) if k in scene["keys"] else None for k in (*ROLES,"shader")},
        roots=rows,root_to_root_comparison=compare(records[root_owners[6552]],records[root_owners[6604]]),
        all_level_bodies_exact=len(records)==len(levels),actual_loaded_render_settings_verified=False)

def verify(a,o):
    expected=history();box={};roots={};old=hierarchy.inspect
    def inspect(resolver,obj,x,y,scene_owner,scene_ids,q):
        result=old(resolver,obj,x,y,scene_owner,scene_ids,q)
        n=obj.byte_size;need(n in (6552,6604) and n not in roots)
        roots[n]=result[0][0]
        if len(roots)==2:box["report"]=census(resolver,roots,scene_owner,scene_ids)
        return result
    hierarchy.inspect=inspect
    try:q=targets.report_seed();owners.verify(a,q)
    finally:hierarchy.inspect=old;roots.clear()
    o["phase"]="compare_exact_owner_receipt"
    need(q==expected and "report" in box)
    o.update(status="OBSERVED_LEVEL_SKYBOX_CONTEXTS",phase="complete",measurement_complete=True,
        original_owner_receipt_reproduced=True,selected_scene_route_receipt_checked=True,level_context_provenance=box["report"],
        original_scene_selected=False,actual_global_value_verified=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args();o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_LEVEL_SKYBOX_CONTEXTS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_LEVEL_SKYBOX_CONTEXTS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_settings_bits(self):
        q=scalar_packet({"m_AmbientMode":1,"m_AmbientIntensity":0.,"m_ReflectionIntensity":float("nan"),
            "m_AmbientSkyColor":dict(r=1.,g=0.,b=0.,a=1.)})
        self.assertEqual(len(q),3);self.assertNotIn("m_ReflectionIntensity",q)
        a={"values":q};b={"values":dict(q,m_AmbientIntensity=f32(-0.))}
        self.assertFalse(compare(a,b)["settings_exact_equal"]["m_AmbientIntensity"])
    def test_identity_comparison_unknown(self):
        a=dict(keys={"skybox":("private",1),"shader":("private",2)})
        b=dict(keys={"skybox":("private",1),"shader":("private",3)})
        q=compare(a,b)
        self.assertEqual(q["pointer_identity_equal"],dict(skybox=True,generated_reflection=None,custom_reflection=None,shader=False))
        self.assertNotIn("private",json.dumps(q))
    def test_typed_resolution(self):
        from types import SimpleNamespace as N
        class R:
            def resolve(self,n,p):return ("private",1),N(type=N(name="Material")),"resolved"
            def owner(self,o):return "private"
        self.assertEqual(typed(R(),"scene",{},"Shader")[:2],(None,"type_mismatch"))
        self.assertEqual(typed(R(),"scene",None,"Shader")[:2],(None,"field_absent"))
        self.assertEqual(typed(R(),"scene",{},"Material")[1],"typed_Material")
if __name__=="__main__":raise SystemExit(main())
