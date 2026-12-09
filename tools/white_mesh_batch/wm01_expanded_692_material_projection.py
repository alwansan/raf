"""Reproject the full 450-material source census onto the verified 692-key catalog.

Distinguish fixed old scope from expanded declared axes; a new declaration can
invalidate old projected matches even though the original key bodies survived.
Measure ambiguity, unassigned declaration cover and regressions, not runtime
route selection. No material/shader edits, no private identities in receipts.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_expanded_692_unity as full
from tools.white_mesh_batch import wm01_untested_keyword_stage_gaps as gaps
from tools.white_mesh_batch import wm01_untested_stage_composition as expansion

domain=gaps.domain;census=gaps.census;tx=gaps.tx;need=gaps.need;load=gaps.load
STATUS="OBSERVED_WM01_EXPANDED_692_MATERIAL_PROJECTION"
CATS=("all_passes_original_compatible","all_passes_with_diagnostic_only","at_least_one_pass_no_candidate")

def history():
    full.history()
    p=load(Path("clients/WHITE_MESH/actual-48229062342.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48229062342,148047968537,"36f8214f1ad7c141c6c10838704b8246c2af0663","success",80,21))
    need(q["status"]=="OBSERVED_WM01_EXPANDED_692_UNITY_IMPORT" and q["candidate_bundle_verified"] and q["decoded_pairs"]==q["source_named_graph_exact_pairs"]==q["source_compatible_pairs"]==692 and q["original_per_pass_io_nonregression"] and q["game_runtime"] is False)
    p=load(Path("clients/WHITE_MESH/actual-48130999642.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48130999642,147706825264,"3e0b33108577075d3a49f7841e248c5453d21741","success",49,15))
    need(q["status"]=="OBSERVED_BOUNDED_COHORT_KEYWORD_DOMAIN_PROJECTION" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need([q["saved_union_pass_used_"+c+"_materials"] for c in CATS]==[402,43,5] and [q["saved_union_pass_used_"+c+"_slots"] for c in CATS]==[33229,1326,30])
    return q

def match(want,keys,scope):
    return {k for k in keys if k&scope==want&scope}

def pass_delta(want,original,old_diag,novel,old_scope,new_scope,cover):
    old=original|old_diag;candidate=old|novel
    need(not original&old_diag and not old&novel and old_scope<=new_scope and candidate<=cover)
    a=match(want,old,old_scope);b=match(want,old,new_scope);n=match(want,novel,new_scope)
    fixed=match(want,candidate,old_scope);e=b|n;unassigned=match(want,cover-candidate,new_scope)
    need(b<=a and a<=fixed and not e&unassigned)
    old_original=bool(a&original);new_original=bool(b&original)
    oldcat="original" if old_original else "diagnostic" if a else "none"
    newcat="original" if new_original else "diagnostic" if e else "none"
    return dict(old_category=oldcat,new_category=newcat,old_count=len(a),old_surviving=len(b),new_count=len(e),novel_count=len(n),fixed_scope_new_count=len(fixed),unassigned_count=len(unassigned),old_keys_lost=len(a-b),regression=bool(a) and not e,restored=not a and bool(e),original_regression=old_original and not new_original,new_ambiguity=len(a)==1 and len(e)>1,unassigned_only=not e and bool(unassigned),old_route_retained=bool(b),novel_only=bool(n) and not b)

def category(rows,side):
    a=[r[side+"_category"] for r in rows]
    return CATS[2] if "none" in a else CATS[0] if all(x=="original" for x in a) else CATS[1]

def inspect(matches,hits,details,names,flags,passes,routes,projection,progress):
    old=history()
    need(len(matches)==450 and len(details["exact"])==449 and all(s is not None for s in matches.values()))
    for c in CATS:
        for suffix in ("materials","slots","exact_export_materials"):
            key="saved_union_pass_used_"+c+"_"+suffix
            need(projection[key]==old[key])
    plan=defaultdict(set);members=[]
    def collect(pi,mk,vk,fk):plan[pi].add((vk,fk));members.append((pi,mk,vk,fk))
    gap=gaps.inspect(matches,hits,details,names,flags,passes,routes,projection,progress,witness_hook=collect)
    need(len(members)==len(set(members))==160 and [len(plan.get(i,())) for i in range(7)]==full.EXTRA)
    need(gap["gap_material_passes"]==15)
    known=details["known_ordered"];saved=[frozenset(i for i,n in enumerate(names) if n in known[j][2]) for j in (0,4)]
    decode=lambda k:frozenset(expansion.compose.domain.route.keyword_key(k,len(names)))
    idx={n:i for i,n in enumerate(names)};axes={idx[n] for s in matches.values() for n in s if n in idx}
    need(len(axes)==7)
    catalogs=[];catalog_rows=[]
    for i,((v,f,p,_,_),(original,diag,used)) in enumerate(zip(routes,passes,strict=True)):
        entries=full.pairs_for_pass(v,f,p,saved,len(names),plan.get(i,set()),i)
        keys={decode(vk)|decode(fk) for vk,fk,_ in entries};novel=keys-(original|diag)
        need(original|diag<=keys and len(novel)==full.EXTRA[i] and len(keys)==full.COUNTS[i])
        _,fixed,cover=full.cover.plan(keys,flags)
        need(len(cover)==full.COVERS[i])
        new_used=set().union(*keys);old_scope=axes&used;new_scope=axes&new_used
        need(used<=new_used)
        catalogs.append((original,diag,novel,old_scope,new_scope,cover))
        catalog_rows.append(dict(pass_ordinal=i,old_saved_axes=len(old_scope),expanded_saved_axes=len(new_scope),added_saved_axes=len(new_scope-old_scope),old_declared_axes=len(used),expanded_declared_axes=len(new_used),novel_keys=len(novel),candidate_keys=len(keys),unassigned_keys=len(cover-keys)))
    progress["phase"]="expanded_material_projection_delta"
    slots=Counter(k for _,row in hits.values() for _,k in row);exact=details["exact"]
    groups=defaultdict(list)
    for mk,s in matches.items():groups[s].append(mk)
    need(len(groups)==16 and sum(slots.values())==34585)
    counts=Counter();per_pass=[Counter() for _ in range(7)];transitions=Counter()
    for s,materials in groups.items():
        want=frozenset(idx[n] for n in s if n in idx)
        n=len(materials);w=sum(slots[k] for k in materials);nx=sum(k in exact for k in materials)
        results=[pass_delta(want,*p) for p in catalogs]
        a=category(results,"old");b=category(results,"new")
        for side,c in (("old",a),("expanded",b)):
            for suffix,value in (("materials",n),("slots",w),("exact_export_materials",nx)):counts[side+"_"+c+"_"+suffix]+=value
        for suffix,value in (("materials",n),("slots",w),("exact_export_materials",nx)):transitions[a+"__"+b+"_"+suffix]+=value
        for key in ("regression","restored","original_regression","new_ambiguity","unassigned_only","novel_only"):
            if any(r[key] for r in results):
                counts["any_"+key+"_materials"]+=n;counts["any_"+key+"_slots"]+=w
        for i,r in enumerate(results):
            row=per_pass[i];row["material_passes"]+=n;row["source_slots"]+=w
            for key in ("old_category","new_category"):
                row[key+"_"+r[key]+"_materials"]+=n;row[key+"_"+r[key]+"_slots"]+=w
            for key in ("regression","restored","original_regression","new_ambiguity","unassigned_only","novel_only","old_route_retained"):
                row[key+"_materials"]+=n*int(r[key]);row[key+"_slots"]+=w*int(r[key])
            for key in ("old_count","old_surviving","new_count","novel_count","fixed_scope_new_count","unassigned_count","old_keys_lost"):
                row[key+"_material_memberships"]+=n*r[key];row[key+"_slot_memberships"]+=w*r[key]
    for c in CATS:
        for suffix in ("materials","slots","exact_export_materials"):
            need(counts["old_"+c+"_"+suffix]==old["saved_union_pass_used_"+c+"_"+suffix])
    for suffix,total in (("materials",450),("slots",34585),("exact_export_materials",449)):
        need(sum(counts["expanded_"+c+"_"+suffix] for c in CATS)==total)
        need(sum(transitions[a+"__"+b+"_"+suffix] for a in CATS for b in CATS)==total)
    for i,r in enumerate(per_pass):
        need(r["material_passes"]==450 and r["source_slots"]==34585)
        for side in ("old","new"):
            need(sum(r[side+"_category_"+k+"_materials"] for k in ("original","diagnostic","none"))==450)
    return dict(expanded_projection_catalogs=catalog_rows,expanded_projection_counts=dict(counts),expanded_projection_transitions=dict(transitions),expanded_projection_passes=[dict(pass_ordinal=i,**r) for i,r in enumerate(per_pass)],expanded_projection_candidate_keys=692,expanded_projection_hypothesis_only=True,expanded_projection_actual_engine_route_verified=False,expanded_projection_installation_admitted=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,o,lambda *args:domain.inspect(*args,stage_hook=lambda *q:extra.update(inspect(*q)))))
        o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["expanded_projection_candidate_keys"]==692 and not set(extra)&set(captured))
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_EXPANDED_692_MATERIAL_PROJECTION "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_expanded_axes_can_invalidate_old_projection(self):
        a,b=map(frozenset,({0},{1}))
        r=pass_delta(a|b,{a},set(),{b},a,a|b,{a,b,a|b})
        self.assertTrue(r["regression"]);self.assertTrue(r["unassigned_only"]);self.assertEqual(r["old_keys_lost"],1)
    def test_novel_only_recovery(self):
        a,b=map(frozenset,({0},{1}))
        r=pass_delta(a|b,{a},set(),{a|b},a|b,a|b,{a,a|b})
        self.assertTrue(r["restored"]);self.assertTrue(r["novel_only"]);self.assertEqual(r["new_category"],"diagnostic")
    def test_ambiguity_not_unique_route(self):
        a,b=map(frozenset,({0},{1}))
        r=pass_delta(a,{a},set(),{a|b},a,a,{a,a|b})
        self.assertTrue(r["new_ambiguity"]);self.assertEqual(r["new_count"],2)

if __name__=="__main__":raise SystemExit(main())
