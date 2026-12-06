"""Match authenticated native arrays to exact-version public key schemas.

Indices are privately recovered from IL, not guessed from return ordering.
Publish only semantic key counts, structural match and index coverage. No
source values, literal indices, identifiers, evaluation or scene claims.
"""
import argparse,contextlib,json,math,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_pointer_targets as targets

source=targets.source
indexed=source.indexed
schema=source.schema
walk=source.walk
need=source.need
VERSION=(2021,3,45,2)
KINDS=("gradient","animation_curve")

def history():
    targets.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47681481087.json").read_text());q=r["observation"]
    need(r["run_id"]==47681481087 and r["job_id"]==146183314232 and r["head_sha"]=="b4a177de4efcca8e0628e793e9ae9527d91de3d8"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_POINTER_TARGETS")
    need(q["distinct_resolved_targets"]==1 and q["exact_target_script_matches"]==q["exact_native_array_candidates"]==4
        and q["original_runtime_numeric_value_verified"] is False)
    need(all(x["native_elements"]==3 and x["target_prefix"]["full_body_exact"]
        and x["target_prefix"]["body_bytes"]==18380 for x in q["pointer_rows"]))
    return q

def index_sites(chosen,returns):
    out={}
    for field,k,_ in chosen:
        kind,api=("gradient","UnityEngine.Gradient::Evaluate") if field==0 else ("animation_curve","UnityEngine.AnimationCurve::Evaluate")
        need(kind not in out);rows=returns[k];need(len(rows)==4)
        values=[]
        for e in rows:
            need(e is not None)
            if e[0]!="call" or indexed.base.public_api(e[1])!=api:continue
            need(e[3]=="virtual" and e[4] and len(e[7])==2)
            receiver,t=e[7]
            need(receiver[0]=="array_ref" and receiver[1]==("arg",1)
                and receiver[2][0]=="i32" and t[0]=="field" and t[2]=="System.Single")
            values.append(receiver[2][1])
        need(len(values)==3)
        out[kind]=tuple(values)
    need(set(out)==set(KINDS))
    return out

def exact_shape_match(node,catalog):
    return schema.shape(node) in catalog.get(node.m_Type,{})

def number(v):return type(v) is float and math.isfinite(v)
def integer(v):return type(v) is int
def ordered(v):return all(a<=b for a,b in zip(v,v[1:]))

def semantic_gradient(d):
    # Unity's fixed-slot native Gradient schema. Interpret active slots only
    # after the exact public class-database structural match.
    nc=d.get("m_NumColorKeys");na=d.get("m_NumAlphaKeys")
    need(integer(nc) and integer(na) and 0<=nc<=8 and 0<=na<=8)
    need(integer(d.get("m_Mode")))
    ct=[d["ctime"+str(i)] for i in range(8)]
    at=[d["atime"+str(i)] for i in range(8)]
    need(all(integer(x) and 0<=x<=65535 for x in ct+at))
    colors=[d["key"+str(i)] for i in range(8)]
    need(all(isinstance(c,dict) and all(number(c.get(k)) for k in "rgba") for c in colors))
    return dict(color_keys=nc,alpha_keys=na,active_color_time_nondecreasing=ordered(ct[:nc]),
        active_alpha_time_nondecreasing=ordered(at[:na]),finite_active_components=True,
        color_space_field_present="m_ColorSpace" in d)

def semantic_curve(d):
    k=d.get("m_Curve");need(isinstance(k,list) and len(k)<=8192)
    need(integer(d.get("m_PreInfinity")) and integer(d.get("m_PostInfinity")))
    required=("time","value","inSlope","outSlope")
    need(all(isinstance(x,dict) and all(number(x.get(n)) for n in required) for x in k))
    weighted=[x for x in k if all(n in x for n in ("weightedMode","inWeight","outWeight"))]
    need(len(weighted) in (0,len(k)))
    need(all(integer(x["weightedMode"]) and number(x["inWeight"]) and number(x["outWeight"]) for x in weighted))
    return dict(curve_keys=len(k),active_time_nondecreasing=ordered([x["time"] for x in k]),
        finite_active_components=True,weighted_key_fields=len(weighted),
        rotation_order_field_present="m_RotationOrder" in d)

def classify(kind,node,values,catalog,indices):
    need(kind in KINDS and isinstance(values,list) and len(values)==3)
    match=exact_shape_match(node,catalog)
    out=dict(native_category=kind,array_length=len(values),exact_public_version_schema=match,
        literal_index_sites=len(indices),distinct_literal_indices=len(set(indices)),
        all_literal_indices_in_bounds=all(0<=i<len(values) for i in indices),
        literal_indices_cover_array=set(indices)==set(range(len(values))))
    if not match:out["semantic_state"]="public_schema_shape_unproved";return out
    func=semantic_gradient if kind=="gradient" else semantic_curve
    rows=[]
    try:
        for v in values:rows.append(func(v))
    except (ValueError,KeyError,TypeError,AssertionError):
        out["semantic_state"]="native_key_fields_unproved";return out
    out.update(semantic_state="exact_schema_key_fields",element_census=rows)
    return out

def verify(a,o):
    expected=history();box={};observations={}
    old_index=indexed.summarize;old_terminal=source.terminal
    def index_hook(chosen,ids,types,calls,old_returns,new_returns,field_map,expected_old):
        box["indices"]=index_sites(chosen,new_returns)
        return old_index(chosen,ids,types,calls,old_returns,new_returns,field_map,expected_old)
    def terminal(node,values,list_path):
        q=old_terminal(node,values,list_path)
        if q["state"]!="exact_prefix_native_value_candidate" or list_path:return q
        o["phase"]="classify_authenticated_native_key_fields"
        kind=q["terminal_category"];need(kind in KINDS and len(values)==1)
        leaf=source.array_element(node);need(leaf is not None)
        if "catalog" not in box:
            box["catalog"],box["catalog_summary"]=schema.templates(VERSION)
            need(box["catalog_summary"]["template_shapes"]=={"AnimationCurve":3,"Gradient":1,"Keyframe":3})
        r=classify(kind,leaf,values[0],box["catalog"],box["indices"][kind])
        if kind in observations:
            need(observations[kind]["summary"]==r and observations[kind]["private_values"]==values[0])
            observations[kind]["references"]+=1
        else:observations[kind]=dict(summary=r,private_values=values[0],references=1)
        return q
    indexed.summarize=index_hook;source.terminal=terminal
    try:
        q=targets.report_seed();targets.verify(a,q)
    finally:indexed.summarize=old_index;source.terminal=old_terminal;box.clear()
    o["phase"]="compare_prior_pointer_receipt"
    need(q==expected and set(observations)==set(KINDS) and all(x["references"]==2 for x in observations.values()))
    rows=[dict(observations[k]["summary"],matching_references=observations[k]["references"]) for k in KINDS]
    observations.clear()
    verified=all(x["semantic_state"]=="exact_schema_key_fields" and x["all_literal_indices_in_bounds"] for x in rows)
    o.update(status="OBSERVED_COLOR_NATIVE_KEYS",phase="complete",measurement_complete=True,
        original_pointer_receipt_reproduced=True,original_source_owners_rehashed=True,
        original_managed_files_rehashed=True,native_arrays=rows,
        semantic_key_schema_verified=verified,
        literal_return_indices_all_in_bounds=all(x["all_literal_indices_in_bounds"] for x in rows),
        original_engine_evaluation_verified=False,actual_branch_selection_verified=False,
        original_scene_selected=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_NATIVE_KEYS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_NATIVE_KEYS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_gradient_active_slots(self):
        d=dict(m_NumColorKeys=2,m_NumAlphaKeys=1,m_Mode=0)
        for i in range(8):
            d["key"+str(i)]={k:float(i) for k in "rgba"}
            d["ctime"+str(i)]=i*10;d["atime"+str(i)]=i*10
        q=semantic_gradient(d);self.assertEqual(q["color_keys"],2);self.assertEqual(q["alpha_keys"],1)
        self.assertTrue(q["active_color_time_nondecreasing"])
        d["m_NumColorKeys"]=9
        with self.assertRaises(Exception):semantic_gradient(d)
    def test_curve_weighted_and_finite(self):
        d=dict(m_Curve=[dict(time=0.,value=1.,inSlope=0.,outSlope=0.,weightedMode=0,inWeight=.3,outWeight=.3)],m_PreInfinity=0,m_PostInfinity=0)
        q=semantic_curve(d);self.assertEqual(q["curve_keys"],1);self.assertEqual(q["weighted_key_fields"],1)
        d["m_Curve"][0]["value"]=float("nan")
        with self.assertRaises(Exception):semantic_curve(d)
    def test_index_site_structure(self):
        def call(api,i):
            return ("call","A|System.Single "+api+"(System.Single)","curve","virtual",True,False,True,
                (("array_ref",("arg",1),("i32",i)),("field","private","System.Single",("this",))))
        rows={}
        for k,api in (("c","UnityEngine.Gradient::Evaluate"),("b","UnityEngine.AnimationCurve::Evaluate")):
            rows[k]=[call(api,i) for i in (2,0,1)]+[("f32","3f800000")]
        q=index_sites([(0,"c",0),(2,"b",6)],rows)
        self.assertEqual(q["gradient"],(2,0,1));self.assertEqual(q["animation_curve"],(2,0,1))
        rows["b"][0]=("f32","00000000")
        with self.assertRaises(Exception):index_sites([(0,"c",0),(2,"b",6)],rows)
    def test_exact_shape_gate_and_private_index(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        node=N(0,"AnimationCurve","data",-1,1,[],m_MetaFlag=0)
        q=classify("animation_curve",node,[{}, {}, {}],{},(2,1,0))
        self.assertEqual(q["semantic_state"],"public_schema_shape_unproved");self.assertTrue(q["literal_indices_cover_array"])
        self.assertNotIn("indices",q)
        q=classify("animation_curve",node,[{}, {}, {}],{},(4,1,0));self.assertFalse(q["all_literal_indices_in_bounds"])

if __name__=="__main__":raise SystemExit(main())
