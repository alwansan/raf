"""Offline interface and resource binding validation of unserved source routes.
Reconstruct all exact source-context witnesses from actual stage-gap census.
Deduplicate program pairs by pass and raw variant keys, retain all 15 private
material-pass memberships. Never compose/install or assert engine selection.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_untested_keyword_stage_gaps as gaps
from tools.white_mesh_batch import wm01_preserved_consumer_interface as interface

domain=gaps.domain;census=gaps.census;tx=gaps.tx;need=gaps.need;load=gaps.load
STATUS="OBSERVED_WM01_UNTESTED_STAGE_INTERFACES"
EXPECTED={0:80,3:40,4:40}

def history():
    gaps.history();interface.history()
    p=load(Path("clients/WHITE_MESH/actual-48225256887.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48225256887,148035246721,"cb45a78d9107251ac78dffc0932e0eafb58c8d45","success",57,16))
    need(q["status"]==gaps.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["gap_materials"],q["gap_source_slots"],q["gap_material_passes"],q["gap_both_stages_same_context_witness_available_material_passes"])==(5,30,15,15))
    need(all(q["gap_pass"+str(i)+"_same_raw_metadata_witnesses"]==n for i,n in EXPECTED.items()))
    need(q["gap_actual_engine_route_verified"] is q["gap_shader_keys_synthesized"] is q["gap_stage_interface_verified"] is False)

def summarize(members,checks,slots):
    need(bool(members) and all(v for v in members.values()))
    keys=set().union(*members.values());need(set(checks)==keys)
    need(all(type(v) is bool for v in checks.values()))
    accepted={k for k,v in checks.items() if v}
    by_material=defaultdict(list);out=Counter()
    for (pi,mk),ks in members.items():
        need(all(k[0]==pi for k in ks) and mk in slots)
        n=len(ks&accepted)
        out["interface_material_passes_with_accepted_witness"]+=n>0
        out["interface_material_passes_with_all_witnesses_accepted"]+=n==len(ks)
        out["interface_material_passes_without_accepted_witness"]+=n==0
        out["interface_accepted_witness_memberships"]+=n
        by_material[mk].append(n>0)
    full={mk for mk,rows in by_material.items() if all(rows)}
    out.update(interface_unique_witnesses=len(keys),interface_unique_accepted_witnesses=len(accepted),interface_witness_memberships=sum(map(len,members.values())),interface_material_passes=len(members),interface_all_gaps_covered_materials=len(full),interface_all_gaps_covered_source_slots=sum(slots[k] for k in full))
    return dict(out)

def inspect(parsed,table,distinct,matches,hits,details,names,flags,passes,routes,projection,progress,*,composition_hook=None):
    members=defaultdict(set)
    def collect(pi,mk,vk,fk):
        k=(pi,vk,fk);need(k not in members[(pi,mk)])
        members[(pi,mk)].add(k)
    q=gaps.inspect(matches,hits,details,names,flags,passes,routes,projection,progress,witness_hook=collect)
    need(q["gap_both_stages_same_context_witness_available_material_passes"]==15 and len(members)==15)
    need(all(sum(len(v) for (i,_),v in members.items() if i==pi)==n for pi,n in EXPECTED.items()))
    need(set(pi for pi,_ in members)==set(EXPECTED))
    plan=defaultdict(set)
    for ks in members.values():
        for pi,vk,fk in ks:
            v,f,p,ov,of=routes[pi]
            need(vk in v and fk in f and gaps.nonkeywords(vk)==gaps.nonkeywords(fk) and vk!=fk)
            plan[pi].add((vk,fk))
    total=sum(map(len,plan.values()));need(0<total<=160)
    checked={}
    def record(tasks,pairs,checks):
        need(len(pairs)==len(checks)==total)
        for (pi,a,b,vn,fn),r in zip(pairs,checks,strict=True):
            k=(pi,tasks[vn][3],tasks[fn][3])
            need(k not in checked and r["pass_ordinal"]==pi and type(r["accepted"]) is bool)
            checked[k]=r["accepted"]
    progress.update(phase="untested_exact_offline_interface_validation",interface_witness_memberships=160,interface_unique_witnesses=total)
    composition={}
    def compose(*args):composition.update(composition_hook(*args,members=members,slots=Counter(k for _,row in hits.values() for _,k in row),known=details["known_ordered"],progress=progress))
    proof=interface.verify_interfaces(parsed,table,distinct,routes,None,witness_plan=plan,result_hook=record,compose_hook=None if composition_hook is None else compose)
    slots=Counter(k for _,row in hits.values() for _,k in row)
    coverage=summarize(members,checked,{mk:slots[mk] for _,mk in members})
    need(coverage["interface_witness_memberships"]==160 and coverage["interface_material_passes"]==15 and coverage["interface_unique_witnesses"]==proof["witness_count"])
    need(coverage["interface_unique_accepted_witnesses"]==sum(checked.values()))
    # Preserve the existing verifier's complete safe scalar/nested receipts.
    # Namespace them rather than colliding with the historical domain census.
    need(not set(composition)&set(coverage))
    return dict(coverage,interface_offline_verifier=proof,interface_source_context_rejoined=True,interface_shader_composed=False,interface_candidate_installed=False,interface_actual_engine_route_verified=False,**composition)

def main(*,composition_hook=None,history_hook=None,status=STATUS):
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,o,lambda *args:domain.inspect(*args,program_hook=lambda *p:extra.update(inspect(*p,composition_hook=composition_hook)))))
        o["phase"]="inherited_source_rehash";return base
    try:
        history()
        if history_hook is not None:history_hook()
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["interface_witness_memberships"]==160 and not set(captured)&set(extra))
        o.update(captured);o.update(extra);o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_UNTESTED_STAGE_INTERFACES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_duplicate_membership_not_duplicate_pair(self):
        k=(0,"v","f");j=(3,"v","f")
        q=summarize({(0,"a"):{k},(0,"b"):{k},(3,"a"):{j}},{k:True,j:False},{"a":10,"b":5})
        self.assertEqual((q["interface_unique_witnesses"],q["interface_witness_memberships"],q["interface_material_passes_with_accepted_witness"],q["interface_all_gaps_covered_materials"],q["interface_all_gaps_covered_source_slots"]),(2,3,2,1,5))
    def test_reject_missing_result(self):
        with self.assertRaises(ValueError):summarize({(0,"a"):{(0,"v","f")}}, {},{"a":1})
    def test_reject_wrong_pass(self):
        k=(1,"v","f")
        with self.assertRaises(ValueError):summarize({(0,"a"):{k}},{k:True},{"a":1})

if __name__=="__main__":raise SystemExit(main())
