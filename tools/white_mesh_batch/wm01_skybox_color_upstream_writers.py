"""Second-hop exact writer provenance for the admitted original Color formula.

All original names, literals, full type names, and expressions remain private.
A bounded expression is a static candidate, not executed behavior or a value.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_field_writers as base

need=base.need
fields=base.fields
prior=base.prior
numeric=base.numeric
EXPECTED_ORDINALS=tuple(range(3,14))

def history():
    base.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47673485336.json").read_text());q=r["observation"]
    need(r["run_id"]==47673485336 and r["job_id"]==146157810730
        and r["head_sha"]=="da8ab55b502478c9944ea0c6802fd674d76e2e1a" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_FIELD_WRITERS" and q["original_runtime_numeric_value_verified"] is False)
    s=q["writer_provenance"]
    need(s["exact_writer_expressions"]==7 and s["total_direct_writer_sites"]==9
        and s["distinct_additional_fields"]==11 and s["constructor_constant_candidate_fields"]==[0,2])
    need(tuple(x["anonymous_field"] for x in s["additional_dependency_fields"])==EXPECTED_ORDINALS)
    need(sum(x["store_sites"] for x in s["additional_dependency_fields"])==14)
    return s

def type_class(t):
    # Fixed exact framework type categories; never copy a source type string.
    known={"UnityEngine.AnimationCurve":"animation_curve","UnityEngine.Gradient":"gradient",
           "UnityEngine.Color":"color","System.Single":"float","System.Int32":"int",
           "System.Double":"double","System.Boolean":"bool"}
    if t in known:return known[t]
    if t.startswith("System.Collections.Generic.List`1<") and t.endswith(">"):return "generic_list"
    if t.startswith("System.Collections.Generic.Dictionary`2<") and t.endswith(">"):return "generic_dictionary"
    if t.endswith("[]"):return "array"
    return "other"

def exact_definition_kind(k,meta):
    d=meta[k]["definitions"];need(len(d)==1)
    return type_class(d[0]["field_type"])

def join_sites(rows,meta):
    # Match all sites to the independent field census including multiplicity.
    a=Counter((x["method"],x["constructor"],x["lifecycle"]) for x in rows)
    b=Counter((x["method"],x["constructor"],x["lifecycle"]) for x in meta["stores"])
    need(a==b)

def summarize(row,field_map,writer_rows,dependency_fields,formula_expected,
              upstream_rows,upstream_fields,expected,original_summary):
    q=original_summary(row,field_map,writer_rows,dependency_fields,formula_expected)
    need(q==expected)
    ids={};types={}
    for x in (prior.parse_expr(fields.decode(v)) for v in row[5:7]):
        prior.shape(x,ids,types,Counter(),False)
    need(len(ids)==3)
    primary=dict(ids);calls={}
    # Reconstruct exactly the original ordinal assignment/order.
    for key,i in sorted(primary.items(),key=lambda x:x[1]):
        for w in writer_rows[key]:
            if w["expr"] is not None:base.shape(w["expr"],ids,types,calls,Counter())
    need(len(ids)==14 and len(calls)==7)
    previous=dict(ids);result=[]
    for k,i in sorted(previous.items(),key=lambda x:x[1]):
        if i<3:continue
        old=expected["additional_dependency_fields"][i-3]
        need(old["anonymous_field"]==i)
        observed=fields.field_summary(k,dependency_fields)
        need(dict(anonymous_field=i,operand_type=prior.base.VALUE_TYPES.get(types[k],"other"),**observed)==old)
        rows=upstream_rows.get(k,[])
        join_sites(rows,dependency_fields[k])
        expanded=[]
        for w in rows:
            c=Counter();expr=w["expr"];shape=base.shape(expr,ids,types,calls,c) if expr is not None else None
            expanded.append(dict(constructor=w["constructor"],named_lifecycle=w["lifecycle"],
                bounded_expression_exact=expr is not None,expression=shape,operations=dict(c),
                constant_constructor_candidate=w["constructor"] and base.pure_candidate(expr)))
        result.append(dict(anonymous_field=i,framework_type_category=exact_definition_kind(k,dependency_fields),
            prior_store_sites=old["store_sites"],prior_address_sites=old["address_sites"],
            metadata_serialization_candidate=old["metadata_serialization_candidate"],writer_sites=expanded,
            exact_writer_expressions=sum(w["bounded_expression_exact"] for w in expanded)))
    need(tuple(x["anonymous_field"] for x in result)==EXPECTED_ORDINALS
        and sum(x["prior_store_sites"] for x in result)==14 and len(ids)<=128)
    frontier=[]
    for k,i in sorted(ids.items(),key=lambda x:x[1]):
        if k in previous:continue
        s=fields.field_summary(k,upstream_fields)
        need(s["definition_count"]==1)
        frontier.append(dict(anonymous_field=i,framework_type_category=exact_definition_kind(k,upstream_fields),
            operand_type=prior.base.VALUE_TYPES.get(types[k],"other"),**s))
    curve=result[7-3];collection=result[8-3];index=result[9-3];time=result[10-3]
    return dict(rows=result,additional_frontier_fields=frontier,
        distinct_new_fields=len(frontier),distinct_new_call_declarations=len(calls)-7,
        exact_upstream_writer_expressions=sum(x["exact_writer_expressions"] for x in result),
        total_upstream_writer_sites=14,curve_dependency_ordinals=[7,8,9,10],
        curve_receiver_exact_animation_curve=curve["framework_type_category"]=="animation_curve",
        collection_type_category=collection["framework_type_category"],
        index_type_category=index["framework_type_category"],time_type_category=time["framework_type_category"],
        curve_receiver_observed_direct_stores=curve["prior_store_sites"],
        normalized_time_exact_writer_expressions=time["exact_writer_expressions"],
        original_curve_keys_verified=False,original_collection_index_verified=False,
        original_runtime_values_admitted=False)

def verify(a,o):
    expected=history();box={}
    old_acquire=numeric.managed.acquire;old_parse=prior.prior.parse;old_summary=base.summarize
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        # Capture while inherited managed TemporaryDirectory still exists.
        o["phase"]="capture_private_upstream_sidecars"
        p=old_parse(raw);d=box["dir"]
        box["rows"]=base.parse_rows((d/"events.tsv.color-upstream-writers.tsv").read_text())
        box["fields"]=fields.parse((d/"events.tsv.color-upstream-fields.tsv").read_text())[1]
        return p
    def summary(row,field_map,writer_rows,dependency_fields,formula_expected):
        o["phase"]="join_exact_upstream_writer_census"
        box["summary"]=summarize(row,field_map,writer_rows,dependency_fields,formula_expected,
            box["rows"],box["fields"],expected,old_summary)
        return expected
    numeric.managed.acquire=acquire;prior.prior.parse=capture;base.summarize=summary
    try:q={};base.verify(a,q)
    finally:
        numeric.managed.acquire=old_acquire;prior.prior.parse=old_parse;base.summarize=old_summary
    need(q["status"]=="OBSERVED_COLOR_FIELD_WRITERS" and q["writer_provenance"]==expected and "summary" in box)
    o.update(status="OBSERVED_COLOR_UPSTREAM_WRITERS",phase="complete",measurement_complete=True,
        ordinal=4,upstream_provenance=box["summary"],original_runtime_numeric_value_verified=False,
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_UPSTREAM_WRITERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_UPSTREAM_WRITERS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_type_privacy(self):
        self.assertEqual(type_class("UnityEngine.AnimationCurve"),"animation_curve")
        self.assertEqual(type_class("System.Collections.Generic.List`1<Private.Secret>"),"generic_list")
        self.assertEqual(type_class("Private.Secret"),"other")
        self.assertNotIn("Private",type_class("Private.Secret[]"))
    def test_census_multiplicity(self):
        a=dict(method="private",constructor=False,lifecycle=True)
        join_sites([a,a],{"stores":[a,a]})
        with self.assertRaises(Exception):join_sites([a],{"stores":[a,a]})
    def test_empty_store_census(self):
        join_sites([],{"stores":[]})
        with self.assertRaises(Exception):join_sites([],{"stores":[dict(method="x",constructor=False,lifecycle=True)]})
    def test_type_definition_gate(self):
        self.assertEqual(exact_definition_kind("private",{"private":{"definitions":[{"field_type":"UnityEngine.AnimationCurve"}]}}),"animation_curve")
        with self.assertRaises(Exception):exact_definition_kind("private",{"private":{"definitions":[]}})

if __name__=="__main__":raise SystemExit(main())
