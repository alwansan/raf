"""Exact C/B lifecycle provider return dependencies from authenticated IL.

Reproduce the full upstream receipt before admitting the two provider bodies.
Private identifiers, literals, and raw expressions never enter the aggregate.
Bounded return roots do not prove control flow, input values, or execution.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_upstream_writers as upstream

base=upstream.base
prior=upstream.prior
fields=upstream.fields
numeric=upstream.numeric
need=upstream.need
methods=prior.prior

def history():
    upstream.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47676369073.json").read_text());q=r["observation"]
    need(r["run_id"]==47676369073 and r["job_id"]==146167043224
        and r["head_sha"]=="bacaeb2416466e5681caea2323f569aecc88faa8" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_UPSTREAM_WRITERS" and q["original_runtime_numeric_value_verified"] is False)
    s=q["upstream_provenance"]
    need(s["exact_upstream_writer_expressions"]==11 and s["total_upstream_writer_sites"]==14
        and s["distinct_new_fields"]==5 and s["curve_receiver_exact_animation_curve"]
        and s["normalized_time_exact_writer_expressions"]==2 and s["curve_receiver_observed_direct_stores"]==0)
    return s

def parse_returns(raw):
    need(type(raw) is str and 0<len(raw)<=16*1024**2)
    out=defaultdict(list);seen=set()
    for line in raw.splitlines():
        p=line.split("\t");need(len(p)==4 and p[2] in ("exact","unsupported") and re.fullmatch("[0-9]{1,9}",p[1]))
        k=fields.decode(p[0]);identity=(k,int(p[1]));need(k and identity not in seen and (p[2]=="exact")==bool(p[3]))
        seen.add(identity);out[k].append(base.parse_expr(fields.decode(p[3])) if p[3] else None)
    need(len(out)<=32 and len(seen)<=4096)
    return out

def select(formula_row,writer_rows):
    ids={};types={}
    for x in (prior.parse_expr(fields.decode(v)) for v in formula_row[5:7]):
        prior.shape(x,ids,types,Counter(),False)
    need(len(ids)==3)
    primary=dict(ids);calls={};chosen=[]
    for key,i in sorted(primary.items(),key=lambda x:x[1]):
        for w in writer_rows[key]:
            e=w["expr"]
            if e is not None:base.shape(e,ids,types,calls,Counter())
            if i in (0,2) and w["lifecycle"]:
                need(e is not None and e[0]=="call")
                k,api,kind,exact,body,internal,args=e[1:]
                need(kind=="direct" and exact and body and not internal and len(args)==3)
                chosen.append((i,k,calls[k]))
    need([(i,j) for i,_,j in chosen]==[(0,0),(2,6)] and len(ids)==14 and len(calls)==7)
    return chosen,ids,types,calls

def summarize(chosen,ids,types,calls,bodies,returns,return_fields):
    old_ids=dict(ids);results=[]
    for field,k,ordinal in chosen:
        need(k in bodies and k in returns)
        body=methods.body_summary(bodies[k]);rows=returns[k]
        need(len(rows)==body["return_roots"]["expressions"] and len(rows)>0)
        parsed=[]
        for e in rows:
            c=Counter()
            s=base.shape(e,ids,types,calls,c) if e is not None else None
            parsed.append(dict(bounded_expression_exact=e is not None,expression=s,operations=dict(c)))
        # Census of method body is not equivalent to a value dependency graph.
        results.append(dict(primary_field=field,provider_group=ordinal,body_census=body,
            return_sites=parsed,exact_return_expressions=sum(x["bounded_expression_exact"] for x in parsed),
            total_return_sites=len(rows),control_flow_and_runtime_value_verified=False))
    need(len(ids)<=128 and len(calls)<=128)
    frontier=[]
    for k,i in sorted(ids.items(),key=lambda x:x[1]):
        if k in old_ids:continue
        s=fields.field_summary(k,return_fields);need(s["definition_count"]==1)
        frontier.append(dict(anonymous_field=i,framework_type_category=upstream.exact_definition_kind(k,return_fields),
            operand_type=prior.base.VALUE_TYPES.get(types[k],"other"),**s))
    return dict(provider_rows=results,return_dependency_fields=frontier,
        distinct_new_return_fields=len(frontier),exact_return_expressions=sum(x["exact_return_expressions"] for x in results),
        total_return_sites=sum(x["total_return_sites"] for x in results),original_runtime_values_admitted=False)

def verify(a,o):
    expected=history();box={}
    old_acquire=numeric.managed.acquire;old_parse=methods.parse;old_sum=upstream.summarize
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        o["phase"]="capture_private_lifecycle_return_sidecars"
        p=old_parse(raw);d=box["dir"]
        box["bodies"]=old_parse((d/"events.tsv.color-lifecycle-bodies.tsv").read_text())[2]
        box["returns"]=parse_returns((d/"events.tsv.color-lifecycle-returns.tsv").read_text())
        box["fields"]=fields.parse((d/"events.tsv.color-lifecycle-fields.tsv").read_text())[1]
        return p
    def hook(row,field_map,writer_rows,dependency_fields,formula_expected,
             upstream_rows,upstream_fields,expected_primary,original_summary):
        q=old_sum(row,field_map,writer_rows,dependency_fields,formula_expected,
             upstream_rows,upstream_fields,expected_primary,original_summary)
        need(q==expected)
        o["phase"]="join_exact_lifecycle_provider_bodies"
        chosen,ids,types,calls=select(row,writer_rows)
        box["summary"]=summarize(chosen,ids,types,calls,box["bodies"],box["returns"],box["fields"])
        return q
    numeric.managed.acquire=acquire;methods.parse=capture;upstream.summarize=hook
    try:q={};upstream.verify(a,q)
    finally:
        numeric.managed.acquire=old_acquire;methods.parse=old_parse;upstream.summarize=old_sum
    need(q["status"]=="OBSERVED_COLOR_UPSTREAM_WRITERS" and q["upstream_provenance"]==expected and "summary" in box)
    o.update(status="OBSERVED_COLOR_LIFECYCLE_RETURNS",phase="complete",measurement_complete=True,
        ordinal=4,lifecycle_return_provenance=box["summary"],original_runtime_numeric_value_verified=False,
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_LIFECYCLE_RETURNS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_LIFECYCLE_RETURNS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_return_rows(self):
        import base64
        enc=lambda s:base64.b64encode(s.encode()).decode()
        r=enc("private")
        raw="\n".join((r+"\t1\texact\t"+enc("(f32 3f800000)"),r+"\t2\tunsupported\t"))
        q=parse_returns(raw);self.assertEqual(q["private"],[("f32","3f800000"),None])
        for bad in (raw+"\n"+raw.splitlines()[0],r+"\t0\texact\t",r+"\t0\tunsupported\t"+enc("(i32 0)")):
            with self.assertRaises(Exception):parse_returns(bad)
    def test_private_shape(self):
        q=base.shape(("f32","3f800000"),{},{},{},Counter())
        self.assertEqual(q,["f32","literal"])
    def test_missing_body_rejected(self):
        with self.assertRaises(Exception):summarize([(0,"private",0)],{},{},{},{},{},{})
    def test_return_count_gate(self):
        from unittest.mock import patch
        with patch.object(methods,"body_summary",return_value={"return_roots":{"expressions":2}}):
            with self.assertRaises(Exception):summarize([(0,"private",0)],{},{},{},{"private":{}},{"private":[None]},{})

if __name__=="__main__":raise SystemExit(main())
