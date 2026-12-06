"""Recover time-field writers and bounded conditional selectors of C/B.

Replay all indexed-return evidence first. All original identities, constants
and return offsets remain private. No runtime branch choice or value proof.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_skybox_color_indexed_returns as indexed

base=indexed.base
prior=indexed.prior
fields=indexed.fields
upstream=indexed.upstream
numeric=indexed.numeric
methods=indexed.methods
need=indexed.need

def history():
    indexed.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47678499135.json").read_text());q=r["observation"]
    need(r["run_id"]==47678499135 and r["job_id"]==146173776280 and r["head_sha"]=="b9633d386283b61a4508d0db6dbddcc2050ce751"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_INDEXED_RETURNS")
    s=q["indexed_return_provenance"];need(s["exact_return_expressions"]==8 and s["distinct_new_fields"]==6)
    need([x["anonymous_field"] for x in s["additional_return_fields"]]==list(range(14,20)))
    need([x["store_sites"] for x in s["additional_return_fields"]]==[2,1,1,2,1,1])
    return s

def offsets(raw):
    out={}
    for l in raw.splitlines():
        k,o,_,_=l.split("\t");k=fields.decode(k)
        need(re.fullmatch("[0-9]{1,9}",o) is not None)
        out.setdefault(k,[]).append(int(o))
    need(all(v==sorted(set(v)) for v in out.values()))
    return out

def parse_selectors(raw):
    need(0<len(raw)<=1024**2)
    out={}
    for l in raw.splitlines():
        p=l.split("\t");need(len(p)==5)
        k=fields.decode(p[0]);need(k not in out and re.fullmatch("[0-9]{1,5}",p[1]))
        need(p[2] in ("exact_switch","unsupported"))
        exact=p[2]=="exact_switch";need(exact==bool(p[3])==bool(p[4]))
        expr=base.parse_expr(fields.decode(p[3])) if exact else None
        if exact:
            need(re.fullmatch("[0-9]{1,9}(,[0-9]{1,9}){1,16}",p[4]))
        out[k]=dict(conditional_branches=int(p[1]),exact=exact,expr=expr,
            offsets=tuple(map(int,p[4].split(","))) if exact else ())
    need(len(out)<=32);return out

def time_fields(chosen,returns,ids,types,calls):
    original=set(ids)
    for _,k,_ in chosen:
        for e in returns[k]:
            need(e is not None);base.shape(e,ids,types,calls,Counter())
    new={k:i for k,i in ids.items() if k not in original}
    need(sorted(new.values())==list(range(14,20)) and all(types[k]=="System.Single" for k in new))
    return new

def selector_summary(row,ret_offsets,ids,types,calls):
    need(row["conditional_branches"]==1 and len(ret_offsets)==4)
    if not row["exact"]:return dict(conditional_branches=1,exact_switch_tail_mapping=False)
    need(all(v in ret_offsets for v in row["offsets"]))
    c=Counter();expr=base.shape(row["expr"],ids,types,calls,c)
    return dict(conditional_branches=1,exact_switch_tail_mapping=True,case_count=len(row["offsets"])-1,
        distinct_return_sites=len(set(row["offsets"])),all_return_sites_covered=set(row["offsets"])==set(ret_offsets),
        selector_expression=expr,selector_operations=dict(c),actual_branch_selection_verified=False)

def summarize(chosen,ids,types,calls,new_returns,field_map,writer_rows,dependency_fields,selectors,return_offsets,expected):
    frontier=time_fields(chosen,new_returns,ids,types,calls);previous=set(ids);rows=[]
    for k,i in sorted(frontier.items(),key=lambda x:x[1]):
        old=expected["additional_return_fields"][i-14]
        s=fields.field_summary(k,field_map)
        need(s=={n:v for n,v in old.items() if n not in ("anonymous_field","framework_type_category","operand_type")})
        w=writer_rows.get(k,[]);upstream.join_sites(w,field_map[k])
        q=[]
        for x in w:
            e=x["expr"];c=Counter();expr=base.shape(e,ids,types,calls,c) if e is not None else None
            q.append(dict(bounded_expression_exact=e is not None,constructor=x["constructor"],
                named_lifecycle=x["lifecycle"],expression=expr,operations=dict(c)))
        rows.append(dict(anonymous_field=i,store_sites=len(w),exact_writer_expressions=sum(x["bounded_expression_exact"] for x in q),writer_sites=q))
    need(sum(x["store_sites"] for x in rows)==8)
    # Capture newly discovered fields before selector expansion; selectors can
    # refer to a separate argument or field not in the writer census.
    more=[]
    for k,i in sorted(ids.items(),key=lambda x:x[1]):
        if k in previous:continue
        q=fields.field_summary(k,dependency_fields);need(q["definition_count"]==1)
        more.append(dict(anonymous_field=i,framework_type_category=upstream.exact_definition_kind(k,dependency_fields),**q))
    select=[]
    for field,k,ordinal in chosen:
        select.append(dict(primary_field=field,provider_group=ordinal,**selector_summary(selectors[k],return_offsets[k],ids,types,calls)))
    need(len(ids)<=128 and len(calls)<=128)
    return dict(time_field_rows=rows,additional_writer_fields=more,distinct_new_writer_fields=len(more),
        total_direct_writer_sites=8,exact_writer_expressions=sum(x["exact_writer_expressions"] for x in rows),
        selector_rows=select,exact_switch_tail_mappings=sum(x["exact_switch_tail_mapping"] for x in select),
        actual_time_inputs_verified=False,actual_branch_selection_verified=False)

def verify(a,o):
    expected=history();box={}
    old_acquire=numeric.managed.acquire;old_parse=methods.parse;old_sum=indexed.summarize
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=old_parse(raw);d=box["dir"];o["phase"]="capture_private_time_writer_sidecars"
        box["writers"]=base.parse_rows((d/"events.tsv.color-time-writers.tsv").read_text())
        box["fields"]=fields.parse((d/"events.tsv.color-time-fields.tsv").read_text())[1]
        box["selectors"]=parse_selectors((d/"events.tsv.color-selectors.tsv").read_text())
        box["offsets"]=offsets((d/"events.tsv.color-indexed-returns.tsv").read_text())
        return p
    def hook(chosen,ids,types,calls,old_returns,new_returns,field_map,expected_old):
        initial=(dict(ids),dict(types),dict(calls))
        q=old_sum(chosen,ids,types,calls,old_returns,new_returns,field_map,expected_old);need(q==expected)
        o["phase"]="join_exact_time_field_writers_and_selectors"
        box["summary"]=summarize(chosen,*initial,new_returns,field_map,box["writers"],box["fields"],
            box["selectors"],box["offsets"],expected)
        return q
    numeric.managed.acquire=acquire;methods.parse=capture;indexed.summarize=hook
    try:q={};indexed.verify(a,q)
    finally:numeric.managed.acquire=old_acquire;methods.parse=old_parse;indexed.summarize=old_sum
    need(q["status"]=="OBSERVED_COLOR_INDEXED_RETURNS" and q["indexed_return_provenance"]==expected and "summary" in box)
    o.update(status="OBSERVED_COLOR_TIME_WRITERS",phase="complete",measurement_complete=True,
        time_provenance=box["summary"],original_indexed_returns_reproduced=8,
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_TIME_WRITERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_TIME_WRITERS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_selector_tail_coverage(self):
        row=dict(conditional_branches=1,exact=True,expr=("arg",2),offsets=(11,22,33,44))
        q=selector_summary(row,[11,22,33,44],{},{},{})
        self.assertTrue(q["all_return_sites_covered"]);self.assertEqual(q["selector_expression"],["arg",2])
        self.assertNotIn("offsets",q)
        row["offsets"]=(11,22,33,45)
        with self.assertRaises(Exception):selector_summary(row,[11,22,33,44],{},{},{})
    def test_selector_unsupported(self):
        self.assertEqual(selector_summary(dict(conditional_branches=1,exact=False),[1,2,3,4],{},{},{}),
            dict(conditional_branches=1,exact_switch_tail_mapping=False))
    def test_parse_selector_exact(self):
        import base64
        b=lambda s:base64.b64encode(s.encode()).decode()
        q=parse_selectors(b("private")+"\t1\texact_switch\t"+b("(arg 2)")+"\t1,2,3,4")
        self.assertEqual(q["private"]["offsets"],(1,2,3,4))
        with self.assertRaises(Exception):parse_selectors(b("private")+"\t1\texact_switch\t\t1,2,3,4")
    def test_offsets_unique(self):
        import base64
        k=base64.b64encode(b"private").decode()
        row=lambda i:k+"\t"+str(i)+"\texact\tx"
        self.assertEqual(offsets(row(1)+"\n"+row(2)),{"private":[1,2]})
        with self.assertRaises(Exception):offsets(row(2)+"\n"+row(2))

if __name__=="__main__":raise SystemExit(main())
