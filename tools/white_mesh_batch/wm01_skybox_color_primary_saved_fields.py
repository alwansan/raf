"""Recover only exact saved primary color-formula field candidates.

The direct C/A/B fields are distinct from the nested saved selector/time
operands. No source field names, identifiers, literal bits or values leave
the runner. A nonserialized field's absence is not a runtime zero proof.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_return_time_dependency as dep
from tools.white_mesh_batch import wm01_skybox_color_saved_time_editor as editor

targets=dep.targets
source=targets.source
need=dep.need
TYPES=("UnityEngine.Color","System.Single","System.Single")
LABELS=("C_color","A_curve_multiplier","B_scalar")
def history():
    dep.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47900158406.json").read_text());q=r["observation"]
    need(r["run_id"]==47900158406 and r["job_id"]==146912643007 and r["conclusion"]=="success"
        and r["head_sha"]=="7e4ea2ec507e0fd8919e1f103bc904cd5fffaaf5" and q["exact_saved_return_time_dependencies"]==4)
    r=json.loads(Path("clients/WHITE_MESH/actual-47670294316.json").read_text());s=r["observation"]["formula"]
    need(r["run_id"]==47670294316 and r["conclusion"]=="success" and s["exact_provider_and_argument_expression"]
         and s["distinct_caller_fields"]==3)
    p=s["caller_field_provenance"]
    need([x["anonymous_field"] for x in p]==[0,1,2] and [x["metadata_serialization_candidate"] for x in p]==[True,False,True]
         and [x["field_type"] for x in p]==["color","float","float"]
         and p[1]["store_sites"]==1 and p[1]["address_sites"]==0)
    return q,p

def f32(v):
    need(type(v) is float and math.isfinite(v))
    return struct.pack("<f",v)

def finite_lanes(node,v,typ):
    if typ=="System.Single":
        need(node.m_Type in ("float","Single","Float32") and not node.m_Children)
        return f32(v)
    need(typ=="UnityEngine.Color" and node.m_Type in ("ColorRGBA","Color","Color4f")
         and isinstance(v,dict) and set(v)=={"r","g","b","a"})
    children={x.m_Name:x for x in node.m_Children}
    need(set(children)==set(v) and len(node.m_Children)==4)
    return b"".join(finite_lanes(children[k],v[k],"System.Single") for k in ("r","g","b","a"))

def inspect(node,x,y,identity,f,metadata):
    need(targets.owner_identity(identity,f))
    n=source.child(node,f["name"])
    q=dict(metadata_serialization_candidate=metadata["metadata_serialization_candidate"],
        observed_direct_stores=metadata["store_sites"],present_in_generated_schema=n is not None)
    if n is None:return dict(q,state="not_in_generated_schema"),None
    if not all(isinstance(v,dict) and f["name"] in v for v in (x,y)):
        return dict(q,state="outside_exact_prefix"),None
    if not metadata["metadata_serialization_candidate"]:
        return dict(q,state="nonserialized_metadata_conflict"),None
    try:a=finite_lanes(n,x[f["name"]],f["typ"]);b=finite_lanes(n,y[f["name"]],f["typ"])
    except Exception:return dict(q,state="native_field_shape_or_value_unproved"),None
    if a!=b:return dict(q,state="independent_float32_disagreement"),None
    return dict(q,state="exact_saved_finite_candidate",finite_float_lanes=len(a)//4),a

def verify(a,o):
    expected,metadata=history();plan={};rows={};values={}
    old_summary=dep.time.summarize;old_follow=targets.Resolver.follow
    def summary(chosen,ids,types,calls,returns,field_map,writers,dependencies,selectors,offsets,old):
        need(not plan)
        k={i:key for key,i in ids.items()};need(all(i in k for i in range(3)))
        for i in range(3):
            key=k[i];need(types[key]==TYPES[i])
            plan[i]=source.field_identity(key,types[key])
        return old_summary(chosen,ids,types,calls,returns,field_map,writers,dependencies,selectors,offsets,old)
    def follow(self,obj,node,x,y,identity,fields):
        r=old_follow(self,obj,node,x,y,identity,fields)
        n=obj.byte_size;need(n in (6552,6604))
        if n not in rows:
            rr=[]
            for i in range(3):
                q,v=inspect(node,x,y,identity,plan[i],metadata[i])
                rr.append(dict(field=LABELS[i],**q))
                if v is not None:values[(n,i)]=v
            rows[n]=rr
        return r
    dep.time.summarize=summary;targets.Resolver.follow=follow
    try:q=targets.report_seed();dep.verify(a,q)
    finally:dep.time.summarize=old_summary;targets.Resolver.follow=old_follow
    o["phase"]="compare_exact_saved_dependency_receipt"
    need(q==expected and set(rows)=={6552,6604})
    eq=[]
    for i in range(3):
        v=[values.get((n,i)) for n in (6552,6604)]
        eq.append(dict(field=LABELS[i],both_exact=all(x is not None for x in v),
            exact_bits_equal=v[0]==v[1] if all(x is not None for x in v) else None))
    o.update(status="OBSERVED_COLOR_PRIMARY_SAVED_FIELDS",phase="complete",measurement_complete=True,
        original_saved_return_receipt_reproduced=True,
        primary_field_rows=[dict(body_bytes=n,fields=rows[n]) for n in sorted(rows)],cross_root_comparison=eq,
        exact_saved_primary_field_candidates=len(values),runtime_initial_value_verified=False,
        original_runtime_numeric_value_verified=False,original_scene_selected=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)
    plan.clear();values.clear()

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_PRIMARY_SAVED_FIELDS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_PRIMARY_SAVED_FIELDS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_color_bits(self):
        from types import SimpleNamespace as N
        s=lambda name:N(m_Type="float",m_Name=name,m_Children=[])
        c=N(m_Type="ColorRGBA",m_Name="color",m_Children=[s(k) for k in ("r","g","b","a")])
        v=dict(r=1.,g=.25,b=.5,a=0.)
        self.assertEqual(finite_lanes(c,v,"UnityEngine.Color"),struct.pack("<4f",1.,.25,.5,0.))
        self.assertNotEqual(finite_lanes(c,dict(v,a=-0.),"UnityEngine.Color"),finite_lanes(c,v,"UnityEngine.Color"))
        with self.assertRaises(Exception):finite_lanes(c,dict(v,r=float("nan")),"UnityEngine.Color")
    def test_private_nonserialized_and_missing(self):
        from types import SimpleNamespace as N
        node=N(m_Children=[N(m_Name="field",m_Type="float",m_Children=[])])
        f=dict(assembly="PrivateAssembly",owner="Private.Class",name="field",typ="System.Single")
        ident=("PrivateAssembly","Private","Class")
        m=dict(metadata_serialization_candidate=False,store_sites=1)
        self.assertEqual(inspect(node,{}, {},ident,f,m)[0]["state"],"outside_exact_prefix")
        self.assertEqual(inspect(node,{"field":0.},{"field":0.},ident,f,m)[0]["state"],"nonserialized_metadata_conflict")
        self.assertEqual(inspect(N(m_Children=[]),{}, {},ident,f,m)[0]["state"],"not_in_generated_schema")
    def test_scalar_signed_zero_and_exact(self):
        from types import SimpleNamespace as N
        node=N(m_Children=[N(m_Name="x",m_Type="float",m_Children=[])])
        f=dict(assembly="A",owner="C",name="x",typ="System.Single");m=dict(metadata_serialization_candidate=True,store_sites=4)
        self.assertEqual(inspect(node,{"x":.25},{"x":.25},("A","","C"),f,m)[1],struct.pack("<f",.25))
        self.assertEqual(inspect(node,{"x":0.},{"x":-0.},("A","","C"),f,m)[0]["state"],"independent_float32_disagreement")
if __name__=="__main__":raise SystemExit(main())
