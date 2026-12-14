#!/usr/bin/env python3
"""Rank22 source-only census repair for exactly one authentic undeclared +Inf.
Do not alter the original values, global normalizer, shader or runtime material.
"""
import argparse,contextlib,json,math,struct
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twenty_second_weighted_residual_property_join as old
from scripts import gt_p05_rank22_material_family_diagnostic as diag
from scripts import t3_original_921_material_property_contract as families
need=old.need
PROOF=old.BASE/"p05-rank22-material-family-diagnostic-actual-49258624513.json"

def previous():
    old.previous();diag.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49258624513 and r["head"]=="fdb06ff1e30af9bdc2e55843179bc250557c2a76" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"],"diagnostic_receipt")
    need(q["strict_decoded_materials"]==2 and q["strict_blocked_materials"]==1 and q["strict_blocked_categories"]=={"COLORS_READER":1} and not q["full_material_family_join_verified"] and q["prior_native_run"]==49253256655 and q["prior_blocked_run"]==49256855758 and q["exact_prior_candidate_replay"] and q["declared_families"]=={"color":2,"float":2} and q["stage_records"]==70,"diagnostic_scope")
    rows=q["anonymous_material_observations"];bad=[x for x in rows if x["family_diagnostic"]["strict_state"]=="blocked"]
    need(len(rows)==3 and len(bad)==1 and bad[0]["all_owner_slots"]==1,"diagnostic_scope")
    c=bad[0]["family_diagnostic"]["fields"]["m_Colors"]
    need(c["component_classes"]=={"finite":35,"positive_infinity":1} and c["declared_component_classes"]=={"finite":8} and c["declared_name_entries"]==2 and c["entries"]==9 and c["shape_errors"]==c["duplicate_names"]==0,"diagnostic_scope")
    need(all(x["declared_texture_saved_bound"]==x["declared_texture_saved_null"]==x["declared_texture_uv_finite"]==0 for x in rows),"diagnostic_scope")
    return q,bad[0]

def scoped_colors(entries,declared,reader):
    # Existing strict schema/duplicate checks, with its established nonfinite
    # opt-in ONLY inside this source-authenticated census call.
    colors=reader(entries,allow_nonfinite=True)
    nonfinite=[(k,i,v) for k,row in colors.items() for i,v in enumerate(row) if not math.isfinite(v)]
    need(len(nonfinite)==1,"nonfinite_population")
    name,channel,value=nonfinite[0]
    need(name not in declared and math.isinf(value) and value>0 and struct.unpack("<I",struct.pack("<f",value))[0]==0x7f800000,"nonfinite_scope")
    need(all(math.isfinite(v) for k,row in colors.items() if k in declared for v in row),"declared_finite")
    return colors,name,channel

def resource_name_occurrences(records,name):
    counts=[]
    for p in range(4):
        r=[x for x in records if x["pass"]==p]
        t=s=u=n=st=cb=0
        for x in r:
            for b in x["source_texture_sampler_bindings"]:
                if b["source_texture_name"]==name:
                    if b["kind"]=="t":t+=1
                    elif b["kind"]=="s":s+=1
                    else:raise ValueError("resource_kind")
            for b in x["source_constant_buffer_layouts"]:
                cb+=int(b["name"]==name)
                u+=sum(m["name"]==name for m in b["members"])
                for z in b["structs"]:
                    st+=int(z["name"]==name)
                    n+=sum(m["name"]==name for m in z["members"])
        counts.append(dict(pass_ordinal=p,texture=t,sampler=s,top_level_uniform=u,nested_uniform=n,struct_name=st,buffer_name=cb))
    return counts

def actual(a):
    expected,blocked=previous();cap={};events=[];proof=[]
    normalize=families.normalize_private_saved_properties;reader=families.normalize_colors;aggregate=old.aggregate
    def capture_aggregate(parsed,records,shaders,witness):
        declared,dc,by=aggregate(parsed,records,shaders,witness)
        need(not cap,"duplicate_aggregate");cap.update(declared=declared,records=records)
        return declared,dc,by
    def classify(saved):
        need(bool(cap),"missing_aggregate")
        declared=cap["declared"]
        # Reproduce the strict decoder outcome before any scoped call.
        fields={k:diag.rows_for(saved,k,declared) for k in ("m_TexEnvs","m_Colors","m_Floats","m_Ints")}
        try:v=normalize(saved)
        except families.PrivateFamilyDecodeError as e:
            d=dict(strict_state="blocked",category=e.category,fields=fields)
            need(d==blocked["family_diagnostic"] and e.category=="COLORS_READER" and not proof,"unexpected_failure")
            entries=saved["m_Colors"];colors,name,channel=scoped_colors(entries,declared,reader)
            occurrences=resource_name_occurrences(cap["records"],name);calls=[]
            def only_exact_color_input(data):
                need(data is entries and not calls,"color_call_scope");calls.append(True)
                return colors
            with patch.object(families,"normalize_colors",side_effect=only_exact_color_input):
                v=normalize(saved)
            need(len(calls)==1 and "color" in v[0].get(name,()) and struct.unpack("<I",struct.pack("<f",colors[name][channel]))[0]==0x7f800000,"nonfinite_preservation")
            proof.append(dict(scoped_source_colors_only=True,strict_failure_reproduced=True,positive_infinity_components=1,declared_nonfinite_components=0,original_binary32_bits="0x7f800000",unchanged_nonfinite_value=True,source_resource_exact_name_occurrences=occurrences,resource_name_occurrence_total=sum(v for r in occurrences for k,v in r.items() if k!="pass_ordinal")))
        else:d=dict(strict_state="decoded",category=None,fields=fields)
        events.append(d)
        return v
    with patch.object(old,"aggregate",side_effect=capture_aggregate),patch.object(families,"normalize_private_saved_properties",side_effect=classify):
        q=old.actual(a)
    # Full join is a names/families census, not full source/export/value fidelity.
    key=lambda x:json.dumps(x,sort_keys=True)
    need(len(events)==3 and len(proof)==1 and sorted(map(key,events))==sorted(key(r["family_diagnostic"]) for r in expected["anonymous_material_observations"]),"diagnostic_replay")
    rows=q["anonymous_material_observations"];oldrows=[{k:v for k,v in r.items() if k!="family_diagnostic"} for r in expected["anonymous_material_observations"] if r["family_diagnostic"]["strict_state"]=="decoded"]
    unmatched=list(rows)
    for r in oldrows:
        need(r in unmatched,"strict_row_replay");unmatched.remove(r)
    need(len(unmatched)==1,"repaired_row_population")
    row=unmatched[0]
    need(all(row[k]==blocked[k] for k in ("scene_slots","all_owner_slots","declared_texture_saved_bound","declared_texture_saved_null","declared_texture_uv_finite","serialized_keyword_scope")),"blocked_row_replay")
    need(row["saved_family_counts"]=={"color":9,"float":43,"int":0,"texture":0,"texture_bound":0},"family_population")
    need(q["pass_resource_populations"]==expected["pass_resource_populations"] and q["declared_families"]==expected["declared_families"],"stage_replay")
    q.update(status="OBSERVED_P05_RANK22_UNDECLARED_COLOR_INF_JOIN",prior_diagnostic_run=49258624513,strict_decoded_materials=2,scoped_nonfinite_materials=1,exact_prior_diagnostic_replay=True,all_three_material_family_census_completed=True,nonfinite_value_proof=proof[0],runtime_nonfinite_binding_verified=False,source_export_value_parity_verified=False)
    return q

def selftest():
    previous();old.selftest()
    reader=families.normalize_colors
    rows=[("fixture_undeclared",{"r":float("inf"),"g":1.0,"b":0.0,"a":1.0})]
    v,k,i=scoped_colors(rows,{},reader)
    need(k=="fixture_undeclared" and i==0 and math.isinf(v[k][i]),"positive_fixture")
    for entries,declared in ((rows,{"fixture_undeclared":"color"}),([("fixture",{"r":float("nan"),"g":1.0,"b":0.0,"a":1.0})],{}),([("fixture",{"r":float("-inf"),"g":1.0,"b":0.0,"a":1.0})],{}),([("fixture",{"r":float("inf"),"g":float("inf"),"b":0.0,"a":1.0})],{})):
        try:scoped_colors(entries,declared,reader)
        except ValueError:pass
        else:raise AssertionError("invalid nonfinite scope accepted")
    try:reader(rows)
    except ValueError:pass
    else:raise AssertionError("global strict reader weakened")
    print("GT_P05_RANK22_UNDECLARED_COLOR_INF_JOIN_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank22-undeclared-color-inf-join-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK22_UNDECLARED_COLOR_INF_JOIN_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"diagnostic_receipt","diagnostic_scope","duplicate_aggregate","missing_aggregate","unexpected_failure","nonfinite_population","nonfinite_scope","declared_finite","resource_kind","color_call_scope","nonfinite_preservation","diagnostic_replay","strict_row_replay","repaired_row_population","blocked_row_replay","family_population","stage_replay","paths"}
        print("GT_P05_RANK22_UNDECLARED_COLOR_INF_JOIN_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
