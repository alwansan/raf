"""Audit exact public Unity API signatures in the two original transform time writers.

Only fixed allowlisted API signatures and anonymous topology are public. An
unrecognized declaration remains unresolved; no source field identities,
values, scene transforms, or executed behavior are inferred.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_time_writers as time

need=time.need
V="UnityEngine.Vector3"
T="UnityEngine.Transform"
F="System.Single"
S="System.Boolean"
Q="UnityEngine.Quaternion"
# Exact Cecil method signatures; receiver count is checked separately.
APIS={}
def add(owner,name,ret,args,instance):
    signature=f"{ret} {owner}::{name}({','.join(args)})"
    APIS[signature]=(owner+"::"+name,len(args)+int(instance))
for owner in ("UnityEngine.Component","UnityEngine.GameObject"):
    add(owner,"get_transform",T,(),True)
for name in ("get_forward","get_up","get_right","get_position","get_localPosition","get_eulerAngles","get_localEulerAngles"):
    add(T,name,V,(),True)
for name in ("get_rotation","get_localRotation"):
    add(T,name,Q,(),True)
for name in ("TransformDirection","InverseTransformDirection","TransformPoint","InverseTransformPoint"):
    add(T,name,V,(V,),True)
for name in ("Dot","Angle","Distance","SignedAngle"):
    add(V,name,F,(V,V,V) if name=="SignedAngle" else (V,V),False)
for name in ("Cross","op_Subtraction","op_Addition"):
    add(V,name,V,(V,V),False)
for name in ("get_normalized",):
    add(V,name,V,(),True)
for name in ("get_magnitude","get_sqrMagnitude"):
    add(V,name,F,(),True)
for name in ("Normalize","op_UnaryNegation"):
    add(V,name,V,(V,),False)
add(Q,"op_Multiply",V,(Q,V),False)
add("UnityEngine.Mathf","InverseLerp",F,(F,F,F),False)

def history():
    time.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47684590835.json").read_text())
    q=r["observation"]
    need(r["run_id"]==47684590835 and r["job_id"]==146193161312
         and r["head_sha"]=="f5f4c556d9adec8c262171d1c6c95e38c5063bf4" and r["conclusion"]=="success"
         and q["status"]=="OBSERVED_COLOR_TIME_WRITERS" and q["time_provenance"]["exact_writer_expressions"]==8)
    return q

def api(e):
    need(e[0]=="call" and len(e)==8)
    key,category,kind,exact,body,internal,children=e[1:]
    scope,sep,sig=key.partition("|")
    need(sep and exact and kind in ("direct","virtual"))
    if scope.split(",",1)[0] not in ("UnityEngine","UnityEngine.CoreModule"):
        return None
    match=APIS.get(sig)
    if match is None or match[1]!=len(children):return None
    return match[0]

def tree(e):
    if e==("this",):return ["this"]
    if e[0]=="field":
        need(len(e)==4 and e[3]==("this",))
        return ["scene_field"]
    need(e[0]=="call")
    return ["call",api(e) or "unresolved",e[2],e[3],*[tree(x) for x in e[7]]]

def collect(e):
    if e[0]=="call":
        out=[api(e)]
        for c in e[7]:out.extend(collect(c))
        return out
    need(e[0] in ("field","this"))
    return []

def roots(e):
    if e[0]=="call":
        return [r for c in e[7] for r in roots(c)]
    if e[0]=="field":return [e]
    need(e==("this",));return []

def inverse_lerp(e,raw_key):
    need(api(e)=="UnityEngine.Mathf::InverseLerp" and e[3]=="direct" and len(e[7])==3)
    a,b,c=e[7];need(a[0]==b[0]=="f32" and c==("field",raw_key,F,("this",)))
    values=[struct.unpack(">f",bytes.fromhex(x[1]))[0] for x in (a,b)]
    need(all(math.isfinite(x) for x in values))
    return dict(exact_raw_writer_dependency=True,finite_literal_bounds=True,distinct_literal_bounds=values[0]!=values[1])

def inspect(chosen,ids,types,calls,returns,writers):
    frontier=time.time_fields(chosen,returns,dict(ids),dict(types),dict(calls))
    inv={i:k for k,i in frontier.items()}
    rows=[];root_fields=[]
    for ordinal in (18,19):
        w=writers[inv[ordinal]]
        need(len(w)==1 and w[0]["lifecycle"] and not w[0]["constructor"])
        e=w[0]["expr"];rr=roots(e);need(len(rr)==1 and rr[0][3]==("this",))
        root_fields.append(rr[0])
        aa=collect(e);need(len(aa)==6)
        norm=writers[inv[ordinal-3]]
        need(len(norm)==1 and norm[0]["lifecycle"] and not norm[0]["constructor"])
        rows.append(dict(raw_writer_ordinal=ordinal,normalized_writer_ordinal=ordinal-3,
            exact_public_api_count=sum(x is not None for x in aa),unresolved_api_count=sum(x is None for x in aa),
            call_topology=tree(e),**inverse_lerp(norm[0]["expr"],inv[ordinal])))
    need(root_fields[0]!=root_fields[1])
    return dict(rows=rows,exact_public_api_calls=sum(x["exact_public_api_count"] for x in rows),
        unresolved_api_calls=sum(x["unresolved_api_count"] for x in rows),
        same_public_call_topology=rows[0]["call_topology"]==rows[1]["call_topology"],
        distinct_private_scene_field_roots=True,exact_normalization_dependencies=2)

def verify(a,o):
    expected=history();box={}
    original=time.summarize
    def summary(chosen,ids,types,calls,returns,field_map,writers,dependencies,selectors,offsets,old):
        need("audit" not in box)
        box["audit"]=inspect(chosen,ids,types,calls,returns,writers)
        return original(chosen,ids,types,calls,returns,field_map,writers,dependencies,selectors,offsets,old)
    time.summarize=summary
    try:q={};time.verify(a,q)
    finally:time.summarize=original
    o["phase"]="compare_original_time_receipt"
    # time.verify populates only the measured fields of its report.
    need(all(q[k]==expected[k] for k in q) and "audit" in box)
    o.update(status="OBSERVED_TRANSFORM_TIME_API",phase="complete",measurement_complete=True,
        original_time_receipt_reproduced=True,transform_time_provenance=box["audit"],
        original_scene_selected=False,actual_time_inputs_verified=False,actual_branch_selection_verified=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,
        original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_TRANSFORM_TIME_API "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_TRANSFORM_TIME_API" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_signature_scope_and_arity(self):
        e=("call","UnityEngine.CoreModule, Version=0.0.0.0|UnityEngine.Vector3 UnityEngine.Transform::get_forward()","scene_engine_state","virtual",True,True,False,(("this",),))
        self.assertEqual(api(e),"UnityEngine.Transform::get_forward")
        self.assertIsNone(api((e[0],e[1].replace("UnityEngine.CoreModule","Private"),*e[2:])))
        self.assertIsNone(api((*e[:7],())))
        self.assertIsNone(api((e[0],e[1].replace("get_forward","get_private"),*e[2:])))
    def test_normalization_exact_dependency(self):
        e=("call","UnityEngine.CoreModule|System.Single UnityEngine.Mathf::InverseLerp(System.Single,System.Single,System.Single)","math","direct",True,True,False,(("f32","00000000"),("f32","3f800000"),("field","private",F,("this",))))
        self.assertTrue(inverse_lerp(e,"private")["distinct_literal_bounds"])
        with self.assertRaises(Exception):inverse_lerp(e,"wrong")
    def test_field_identity_never_exported(self):
        self.assertEqual(tree(("field","private",V,("this",))),["scene_field"])

if __name__=="__main__":raise SystemExit(main())
