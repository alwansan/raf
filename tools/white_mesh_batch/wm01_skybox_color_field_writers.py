"""Same-run exact color formula replay and bounded writer expression recovery.

The managed assemblies are authenticated and never executed. No original
identifiers or literal bits leave the private job. Anonymous structural
expressions distinguish constructor candidates from actual lifecycle values.
"""
import argparse,contextlib,json,math,re,struct,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_provider_formula as prior
from tools.white_mesh_batch import wm01_skybox_vertex_field_providers as fields
from tools.white_mesh_batch import wm01_skybox_numeric_dependencies as deps
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric

need=prior.need
ARITY={**prior.ARITY,"f64":1,"f64cast":1,"i32cast":1,"local":1}
PUBLIC={
 "UnityEngine.AnimationCurve":{"Evaluate"},
 "UnityEngine.Mathf":{"Abs","Clamp","Clamp01","Lerp","LerpUnclamped","InverseLerp","Sin","Cos","Pow","Sqrt","Min","Max","Repeat","SmoothStep"},
 "System.Math":{"Abs","Sin","Cos","Pow","Sqrt","Min","Max","Round","Floor","Ceiling"},
 "System.Convert":{"ToSingle","ToDouble","ToInt32"},
 "UnityEngine.Color":{".ctor","get_white","get_black","get_clear","get_red","get_green","get_blue","get_linear","get_gamma","Lerp","LerpUnclamped","op_Multiply"},
 "UnityEngine.Gradient":{"Evaluate"},
 "UnityEngine.Time":{"get_time","get_deltaTime","get_fixedTime"},
}
def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47670294316.json").read_text());q=r["observation"]
    need(r["run_id"]==47670294316 and r["job_id"]==146147622326 and r["head_sha"]=="a026fbb5c62ccedc93cbddbc54d716d8b125c0bc"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_PROVIDER_FORMULA" and q["ordinal"]==4)
    f=q["formula"];need(f["exact_provider_and_argument_expression"] and f["distinct_caller_fields"]==3)
    need([x["store_sites"] for x in f["caller_field_provenance"]]==[4,1,4])
    return f

def public_api(key):
    # The method identity is retained privately. Only fixed public framework
    # symbols are allowed in the aggregate; custom names are never published.
    s=key.split("|",1)[-1]
    m=re.fullmatch(r".+ ([A-Za-z0-9_.]+)::([A-Za-z0-9_.]+)\(.*\)",s)
    if m and m[2] in PUBLIC.get(m[1],set()):return m[1]+"::"+m[2]
    return "other"

def parse_expr(s):
    need(type(s) is str and 0<len(s)<=65536)
    ts=re.findall(r"\(|\)|[^\s()]+",s);i=0;budget=256
    def take():
        nonlocal i
        need(i<len(ts));v=ts[i];i+=1;return v
    def expr(depth):
        nonlocal budget
        budget-=1;need(depth<=24 and budget>=0 and take()=="(")
        op=take();need(op in ARITY or op=="call")
        if op=="field":
            key,typ=fields.decode(take()),fields.decode(take());need(key and typ);a=(key,typ,expr(depth+1))
        elif op=="call":
            key=fields.decode(take());api,kind=take(),take()
            need(key and api in deps.API and kind in ("direct","virtual","constructor"))
            exact,body,internal=(fields.flag(take()) for _ in range(3))
            n=take();need(re.fullmatch("[0-9]{1,2}",n) and int(n)<=16 and (exact or not(body or internal)))
            a=(key,api,kind,exact,body,internal,tuple(expr(depth+1) for _ in range(int(n))))
        elif op=="arg":
            v=take();need(re.fullmatch("[0-9]{1,2}",v));a=(int(v),)
        elif op in ("f32","f64"):
            v=take();n=8 if op=="f32" else 16
            need(re.fullmatch("[0-9a-f]{"+str(n)+"}",v) and math.isfinite(struct.unpack(">f" if op=="f32" else ">d",bytes.fromhex(v))[0]));a=(v,)
        elif op=="i32":
            v=take();need(re.fullmatch("-?[0-9]{1,10}",v) and -(1<<31)<=int(v)<(1<<31));a=(int(v),)
        else:
            need(op not in ("color","channel"))
            a=tuple(expr(depth+1) for _ in range(ARITY[op]))
        need(take()==")");return (op,*a)
    v=expr(0);need(i==len(ts));return v

def parse_rows(raw):
    need(type(raw) is str and 0<len(raw)<=16*1024**2)
    rows=defaultdict(list);seen=set()
    for line in raw.splitlines():
        p=line.split("\t");need(len(p)==7 and p[5] in ("exact","unsupported") and re.fullmatch("[0-9]{1,9}",p[2]))
        key,method=fields.decode(p[0]),fields.decode(p[1]);identity=(key,method,int(p[2]))
        need(key and method and identity not in seen and (p[5]=="exact")==bool(p[6]));seen.add(identity)
        rows[key].append(dict(method=method,constructor=fields.flag(p[3]),lifecycle=fields.flag(p[4]),
            expr=parse_expr(fields.decode(p[6])) if p[6] else None))
    return rows

def shape(e,ids,types,call_ids,c):
    op,*a=e;c[op]+=1
    if op=="field":
        key,typ,rec=a
        if key not in ids:ids[key]=len(ids)
        need(key not in types or types[key]==typ);types[key]=typ
        return ["field",ids[key],prior.base.VALUE_TYPES.get(typ,"other"),shape(rec,ids,types,call_ids,c)]
    if op=="call":
        key,api,kind,exact,body,internal,children=a
        if key not in call_ids:call_ids[key]=len(call_ids)
        return ["call",call_ids[key],api,public_api(key),kind,exact,body,internal,*[shape(x,ids,types,call_ids,c) for x in children]]
    if op in ("f32","f64","i32"):return [op,"literal"]
    if op=="arg":return [op,a[0]]
    return [op,*[shape(x,ids,types,call_ids,c) for x in a]]

def pure_candidate(e):
    if e is None:return False
    op,*a=e
    if op in ("f32","f64","i32"):return True
    if op in ("neg","f32cast","f64cast","i32cast","local",*prior.BINARY):return all(pure_candidate(x) for x in a)
    if op=="call":
        key,api,kind,exact,body,internal,children=a
        return exact and body and kind!="virtual" and public_api(key) in ("UnityEngine.Color::.ctor","UnityEngine.Color::get_white","UnityEngine.Color::get_black","UnityEngine.Color::get_clear") and all(pure_candidate(x) for x in children)
    return False

def summarize(formula_row,field_map,writer_rows,dependency_fields,expected):
    args=[prior.parse_expr(fields.decode(x)) for x in formula_row[5:7]]
    ids={};types={}
    for x in args:prior.shape(x,ids,types,Counter(),False)
    need(len(ids)==3)
    primary=dict(ids);call_ids={};summaries=[]
    for key,i in sorted(primary.items(),key=lambda x:x[1]):
        rows=writer_rows.get(key,[])
        old=expected["caller_field_provenance"][i]
        need(len(rows)==old["store_sites"] and sum(x["constructor"] for x in rows)==old["constructor_stores"]
            and sum(x["lifecycle"] for x in rows)==old["named_lifecycle_stores"])
        q=[]
        for x in rows:
            c=Counter();e=x["expr"];expr=shape(e,ids,types,call_ids,c) if e is not None else None
            q.append(dict(constructor=x["constructor"],named_lifecycle=x["lifecycle"],bounded_expression_exact=e is not None,
                expression=expr,operations=dict(c),constant_constructor_candidate=x["constructor"] and pure_candidate(e)))
        summaries.append(dict(anonymous_field=i,field_type=old["field_type"],writer_sites=q,
            exact_writer_expressions=sum(x["bounded_expression_exact"] for x in q)))
    need(len(ids)<=64)
    additional=[]
    for k,i in sorted(ids.items(),key=lambda x:x[1]):
        if k in primary:continue
        q=fields.field_summary(k,dependency_fields)
        additional.append(dict(anonymous_field=i,operand_type=prior.base.VALUE_TYPES.get(types[k],"other"),**q))
    return dict(primary_fields=summaries,additional_dependency_fields=additional,
        distinct_additional_fields=len(additional),distinct_call_declarations=len(call_ids),
        exact_writer_expressions=sum(x["exact_writer_expressions"] for x in summaries),
        total_direct_writer_sites=sum(len(x["writer_sites"]) for x in summaries),
        constructor_constant_candidate_fields=[x["anonymous_field"] for x in summaries if any(w["constant_constructor_candidate"] for w in x["writer_sites"])],
        original_runtime_values_admitted=False)

def verify(a,o):
    expected=history();box={};old_acquire=numeric.managed.acquire;old_inspect=prior.inspect_formula
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def inspect(row,field_map):
        f=old_inspect(row,field_map);need(f==expected)
        d=box["dir"]
        box["writers"]=summarize(row,field_map,parse_rows((d/"events.tsv.color-writers.tsv").read_text()),
            fields.parse((d/"events.tsv.color-writer-fields.tsv").read_text())[1],expected)
        return f
    numeric.managed.acquire=acquire;prior.inspect_formula=inspect
    try:q={};prior.verify(a,q)
    finally:numeric.managed.acquire=old_acquire;prior.inspect_formula=old_inspect
    need(q["status"]=="OBSERVED_COLOR_PROVIDER_FORMULA" and q["formula"]==expected and "writers" in box)
    o.update(status="OBSERVED_COLOR_FIELD_WRITERS",phase="complete",measurement_complete=True,
        ordinal=4,writer_provenance=box["writers"],original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_FIELD_WRITERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_FIELD_WRITERS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_public_api_and_private_constants(self):
        import base64
        b=lambda s:base64.b64encode(s.encode()).decode()
        k="engine|UnityEngine.Color UnityEngine.Color::get_white()"
        e=parse_expr("(call "+b(k)+" color direct 1 1 0 0)")
        self.assertTrue(pure_candidate(e));q=shape(e,{},{},{},Counter())
        self.assertEqual(q[3],"UnityEngine.Color::get_white");self.assertNotIn(k,json.dumps(q))
        e=parse_expr("(mul (f32 3f800000) (f64 4000000000000000))")
        self.assertTrue(pure_candidate(e));self.assertNotIn("3f800000",json.dumps(shape(e,{},{},{},Counter())))
    def test_fail_closed(self):
        for s in ("(f32 7f800000)","(f64 7ff0000000000000)","(unknown)","(add (i32 1))"):
            with self.assertRaises(Exception):parse_expr(s)
    def test_custom_method_names_not_exported(self):
        self.assertEqual(public_api("private|System.Single Private.Secret::Hidden()"),"other")

if __name__=="__main__":raise SystemExit(main())
