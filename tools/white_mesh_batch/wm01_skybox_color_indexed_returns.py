"""Bounded indexed return recovery; prior exact expressions are immutable.

The extension admits only the exact typed IL element-load operation and both
ordered operands. It does not infer bounds, execute calls, or select branches.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_lifecycle_returns as lifecycle

base=lifecycle.base
prior=lifecycle.prior
fields=lifecycle.fields
upstream=lifecycle.upstream
numeric=lifecycle.numeric
methods=lifecycle.methods
need=lifecycle.need
ARRAYS=("array_ref","array_i1","array_u1","array_i2","array_u2","array_i4","array_u4","array_i8","array_i","array_r4","array_r8")

def history():
    lifecycle.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47677504086.json").read_text());q=r["observation"]
    need(r["run_id"]==47677504086 and r["job_id"]==146170604848
        and r["head_sha"]=="5155220616480f7a73e00e290dcff88fcd8ef6b3" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_LIFECYCLE_RETURNS" and q["original_runtime_numeric_value_verified"] is False)
    s=q["lifecycle_return_provenance"]
    need(s["total_return_sites"]==8 and s["exact_return_expressions"]==2 and s["distinct_new_return_fields"]==0
        and [x["primary_field"] for x in s["provider_rows"]]==[0,2])
    need(all(x["total_return_sites"]==4 and x["exact_return_expressions"]==1 for x in s["provider_rows"]))
    return s

def parse_indexed(raw):
    old=base.ARITY
    base.ARITY={**old,**{k:2 for k in ARRAYS}}
    try:return lifecycle.parse_returns(raw)
    finally:base.ARITY=old

def compare(old,new):
    need(len(old)==len(new))
    need(all(a is None or a==b for a,b in zip(old,new)))
    return sum(a is None and b is not None for a,b in zip(old,new))

def summarize(chosen,ids,types,calls,old_returns,new_returns,field_map,expected):
    original=dict(ids);rows=[]
    for field,k,ordinal in chosen:
        old=old_returns[k];new=new_returns[k]
        recovered=compare(old,new);shapes=[]
        for a,b in zip(old,new):
            c=Counter();s=base.shape(b,ids,types,calls,c) if b is not None else None
            if a is None and b is not None:need(sum(c[x] for x in ARRAYS)>0)
            shapes.append(dict(bounded_expression_exact=b is not None,newly_recovered=a is None and b is not None,
                expression=s,operations=dict(c)))
        rows.append(dict(primary_field=field,provider_group=ordinal,total_return_sites=len(new),
            prior_exact_returns=sum(x is not None for x in old),newly_recovered=recovered,
            exact_return_expressions=sum(x is not None for x in new),return_sites=shapes,
            actual_index_and_branch_verified=False))
    need([x["primary_field"] for x in rows]==[0,2] and sum(x["total_return_sites"] for x in rows)==8)
    frontier=[]
    for k,i in sorted(ids.items(),key=lambda x:x[1]):
        if k in original:continue
        q=fields.field_summary(k,field_map);need(q["definition_count"]==1)
        frontier.append(dict(anonymous_field=i,framework_type_category=upstream.exact_definition_kind(k,field_map),
            operand_type=prior.base.VALUE_TYPES.get(types[k],"other"),**q))
    need(len(ids)<=128 and len(calls)<=128)
    return dict(provider_rows=rows,additional_return_fields=frontier,distinct_new_fields=len(frontier),
        total_return_sites=8,prior_exact_returns=2,newly_recovered_returns=sum(x["newly_recovered"] for x in rows),
        exact_return_expressions=sum(x["exact_return_expressions"] for x in rows),prior_exact_returns_preserved=True,
        original_array_values_verified=False,original_runtime_values_admitted=False)

def verify(a,o):
    expected=history();box={}
    old_acquire=numeric.managed.acquire;old_parse=methods.parse;old_sum=lifecycle.summarize
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=old_parse(raw);d=box["dir"];o["phase"]="capture_private_indexed_return_sidecars"
        box["returns"]=parse_indexed((d/"events.tsv.color-indexed-returns.tsv").read_text())
        box["fields"]=fields.parse((d/"events.tsv.color-indexed-fields.tsv").read_text())[1]
        return p
    def hook(chosen,ids,types,calls,bodies,returns,return_fields):
        initial=(dict(ids),dict(types),dict(calls))
        q=old_sum(chosen,ids,types,calls,bodies,returns,return_fields);need(q==expected)
        o["phase"]="join_prior_and_indexed_returns"
        box["summary"]=summarize(chosen,*initial,returns,box["returns"],box["fields"],expected)
        return q
    numeric.managed.acquire=acquire;methods.parse=capture;lifecycle.summarize=hook
    try:q={};lifecycle.verify(a,q)
    finally:
        numeric.managed.acquire=old_acquire;methods.parse=old_parse;lifecycle.summarize=old_sum
    need(q["status"]=="OBSERVED_COLOR_LIFECYCLE_RETURNS" and q["lifecycle_return_provenance"]==expected and "summary" in box)
    o.update(status="OBSERVED_COLOR_INDEXED_RETURNS",phase="complete",measurement_complete=True,
        ordinal=4,indexed_return_provenance=box["summary"],original_runtime_numeric_value_verified=False,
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_INDEXED_RETURNS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_INDEXED_RETURNS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_indexed_operands_and_scope(self):
        import base64
        enc=lambda s:base64.b64encode(s.encode()).decode()
        v="(array_ref (field "+enc("private")+" "+enc("Private[]")+" (this)) (arg 1))"
        raw=enc("method")+"\t1\texact\t"+enc(v)
        old=base.ARITY;q=parse_indexed(raw)
        self.assertIs(base.ARITY,old)
        self.assertEqual(base.shape(q["method"][0],{},{},{},Counter()),["array_ref",["field",0,"other",["this"]],["arg",1]])
        with self.assertRaises(Exception):lifecycle.parse_returns(raw)
    def test_invalid_arity_rejected(self):
        import base64
        enc=lambda s:base64.b64encode(s.encode()).decode()
        for v in ("(array_ref (this))","(array_ref (this) (arg 1) (arg 2))","(array_unknown (this) (arg 1))"):
            with self.assertRaises(Exception):parse_indexed(enc("method")+"\t1\texact\t"+enc(v))
    def test_prior_exact_preservation(self):
        a=("f32","3f800000");b=("f32","00000000")
        self.assertEqual(compare([a,None],[a,b]),1)
        for r in ([b,None],[None,b],[a]):
            with self.assertRaises(Exception):compare([a,None],r)
    def test_reversed_operand_distinction(self):
        a=("array_ref",("this",),("arg",1));b=("array_ref",("arg",1),("this",))
        self.assertNotEqual(base.shape(a,{},{},{},Counter()),base.shape(b,{},{},{},Counter()))

if __name__=="__main__":raise SystemExit(main())
