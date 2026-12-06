"""Bounded symbolic extraction of the exact source color provider for ordinal4.

No original assemblies are executed. Private formula/field identities and
literal bits are consumed only in the guarded job. Report anonymous operand
shape and field writer census; never infer serialized or runtime values.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_fragment_method_providers as prior
from tools.white_mesh_batch import wm01_skybox_vertex_field_providers as fields
from tools.white_mesh_batch import wm01_skybox_scalar_value_provenance as base
from tools.white_mesh_batch import wm01_skybox_numeric_setters as numeric

need=base.need
ARITY={"this":0,"static":0,"arg":1,"f32":1,"i32":1,"field":3,"channel":2,
       "add":2,"sub":2,"mul":2,"div":2,"neg":1,"f32cast":1,"color":4}
BINARY={"add","sub","mul","div"}

def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47667806286.json").read_text());q=r["observation"]
    need(r["run_id"]==47667806286 and r["job_id"]==146139691930 and r["head_sha"]=="4b8bd183b19dc0c3f045817ea5ccc83f3305c2de"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_FRAGMENT_METHOD_SINGLETON_ANDROID"
        and q["conditional_fragment_method_contrasts_admitted"] and q["conditional_coverage_sufficient_ordinals"]==[4])
    r=json.loads(Path("clients/WHITE_MESH/actual-47669368762.json").read_text());q=r["observation"]
    need(r["run_id"]==47669368762 and r["job_id"]==146144643872 and r["head_sha"]=="150af3dabe1b5516139dc2bbe6e6bed67ccfa09f"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_FRAGMENT_METHOD_PROVIDERS")
    s=q["method_provenance"];row,=[x for x in s["rows"] if x["ordinal"]==4];provider,=[x for x in s["providers"] if x["provider_group"]==row["provider_group"]]
    need(row["setter_sites"]==1 and row["explicit_argument_sites"]==2 and row["return_type"]=="color"
        and provider["ordinals"]==[4] and provider["declared_static"] and provider["conditional_branches"]==0
        and provider["body_call_kind_counts"]=={"constructor":1} and provider["body_field_read_sites"]==4)
    return s

def parse_expr(s):
    need(type(s) is str and 0<len(s)<=65536)
    ts=re.findall(r"\(|\)|[^\s()]+",s);i=0;budget=128
    def take():
        nonlocal i
        need(i<len(ts));v=ts[i];i+=1;return v
    def expr(depth):
        nonlocal budget
        budget-=1;need(depth<=16 and budget>=0 and take()=="(")
        op=take();need(op in ARITY)
        if op=="field":
            key,typ=fields.decode(take()),fields.decode(take());need(key and typ)
            a=(key,typ,expr(depth+1))
        elif op=="arg":
            v=take();need(re.fullmatch("[0-9]{1,2}",v));a=(int(v),)
        elif op=="f32":
            v=take();need(re.fullmatch("[0-9a-f]{8}",v) and fields.finite_literal(v));a=(v,)
        elif op=="i32":
            v=take();need(re.fullmatch("-?[0-9]{1,10}",v) and -(1<<31)<=int(v)<(1<<31));a=(int(v),)
        elif op=="channel":
            v=take();need(v in ("r","g","b","a"));a=(v,expr(depth+1))
        else:a=tuple(expr(depth+1) for _ in range(ARITY[op]))
        need(take()==")");return (op,*a)
    v=expr(0);need(i==len(ts));return v

def shape(e,indices,types,c,provider):
    op,*a=e;c[op]+=1
    if op=="field":
        need(not provider);key,typ,rec=a
        if key not in indices:indices[key]=len(indices)
        need(key not in types or types[key]==typ);types[key]=typ
        return ["field",indices[key],base.VALUE_TYPES.get(typ,"other"),shape(rec,indices,types,c,provider)]
    if op=="arg":
        need(not provider or a[0] in (0,1));return [op,a[0]]
    if op in ("f32","i32"):return [op,"literal"]
    if op=="channel":
        need(provider);return [op,a[0],shape(a[1],indices,types,c,provider)]
    if op in ("this","static"):need(not provider);return [op]
    if op=="color":need(provider)
    return [op,*(shape(x,indices,types,c,provider) for x in a)]

def inspect_formula(row,field_map):
    need(len(row)==7 and row[3] in ("exact","unsupported"))
    if row[3]!="exact":
        return dict(exact_provider_and_argument_expression=False,
                    provider_expression_recovered=bool(row[4]),caller_argument_expressions_recovered=sum(bool(x) for x in row[5:7]))
    formula=parse_expr(fields.decode(row[4]));args=[parse_expr(fields.decode(x)) for x in row[5:7]]
    need(formula[0]=="color")
    indices={};types={};provider_counts=Counter();arg_counts=Counter()
    f=shape(formula,indices,types,provider_counts,True)
    need(not indices and provider_counts["color"]==1 and provider_counts["channel"]==4)
    arg_shapes=[shape(x,indices,types,arg_counts,False) for x in args]
    need(len(indices)<=8)
    rows=[]
    for k,i in sorted(indices.items(),key=lambda r:r[1]):
        q=fields.field_summary(k,field_map)
        rows.append(dict(anonymous_field=i,operand_type=base.VALUE_TYPES.get(types[k],"other"),**q))
    return dict(exact_provider_and_argument_expression=True,provider_expression=f,
        provider_operation_counts=dict(provider_counts),caller_argument_shapes=arg_shapes,
        caller_operation_counts=dict(arg_counts),distinct_caller_fields=len(indices),caller_field_provenance=rows,
        original_constructor_or_runtime_values_admitted=False)

def verify(a,o):
    expected=history();box={};old_acquire=numeric.managed.acquire;old_parse=prior.parse;old_sum=prior.summarize
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def parse_hook(raw):
        p=old_parse(raw);d=box["dir"]
        box["field_map"]=fields.parse((d/"events.tsv.providers.tsv").read_text())[1]
        s=(d/"events.tsv.color-formula.tsv").read_text();need(0<len(s)<=1024**2)
        box["formula_rows"]=[x.split("\t") for x in s.splitlines()]
        return p
    def summarize(pop,details,parsed,old):
        q=old_sum(pop,details,parsed,old);need(q==expected)
        n,=[n for n,x in pop.items() if x["ordinal"]==4 and x["group"]=="fragment_only"]
        row,=[x for x in box["formula_rows"] if len(x)==7 and fields.decode(x[0])==n]
        sites,_,_=parsed;k,v=[(k,v) for k,v in sites.items() if k[0]==n][0]
        need(fields.decode(row[1])==v["method"] and fields.decode(row[2])==k[1])
        box["formula"]=inspect_formula(row,box["field_map"])
        return q
    numeric.managed.acquire=acquire;prior.parse=parse_hook;prior.summarize=summarize
    try:q={};prior.verify(a,q)
    finally:numeric.managed.acquire=old_acquire;prior.parse=old_parse;prior.summarize=old_sum
    need(q["status"]=="OBSERVED_FRAGMENT_METHOD_PROVIDERS" and q["method_provenance"]==expected and "formula" in box)
    o.update(status="OBSERVED_COLOR_PROVIDER_FORMULA",phase="complete",measurement_complete=True,
        ordinal=4,formula=box["formula"],original_runtime_numeric_value_verified=False,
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_PROVIDER_FORMULA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_PROVIDER_FORMULA" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_symbolic_shape(self):
        s="(color (mul (channel r (arg 0)) (arg 1)) (mul (channel g (arg 0)) (arg 1)) (mul (channel b (arg 0)) (arg 1)) (channel a (arg 0)))"
        c=Counter();q=shape(parse_expr(s),{},{},c,True)
        self.assertEqual(c["channel"],4);self.assertEqual(c["mul"],3);self.assertEqual(q[4],["channel","a",["arg",0]])
    def test_reject(self):
        for s in ("(unknown)","(f32 7f800000)","(arg 0) (arg 1)","(mul (arg 0))"):
            with self.assertRaises(Exception):parse_expr(s)
    def test_private_bits_and_fields(self):
        import base64
        b=lambda s:base64.b64encode(s.encode()).decode()
        s="(mul (field "+b("private")+" "+b("System.Single")+" (this)) (f32 3f800000))"
        ids={};q=shape(parse_expr(s),ids,{},Counter(),False)
        self.assertEqual(ids,{"private":0});self.assertNotIn("private",json.dumps(q));self.assertNotIn("3f800000",json.dumps(q))

if __name__=="__main__":raise SystemExit(main())
