"""Offline combined HLSL/SPIR-V audit of the 128 proven stage witnesses.
Keep existing 564 keys immutable. Union keys are proposed only: detect
collisions/ambiguity and declaration cover excess, never choose a fallback.
"""
import unittest
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.white_mesh_batch import wm01_untested_stage_interfaces as prior
from tools.white_mesh_batch import wm01_preserved_consumer_compose as compose

need=prior.need;load=prior.load
STATUS="OBSERVED_WM01_UNTESTED_STAGE_COMPOSITION"

def history():
    prior.history();compose.history()
    p=load(Path("clients/WHITE_MESH/actual-48225942986.json"));q=p["observation"];v=q["interface_offline_verifier"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48225942986,148037537525,"f037efcf9412bc5201a596947db25c20d6611ec3","success",66,17))
    need(q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["interface_unique_witnesses"],q["interface_unique_accepted_witnesses"],q["interface_witness_memberships"],q["interface_material_passes_with_all_witnesses_accepted"])==(128,128,160,15))
    need(v["all_offline_witness_interfaces_compatible"] and v["distinct_programs_translated"]==102 and v["parameter_blobs_decoded"]==72)
    need(q["interface_candidate_installed"] is q["interface_actual_engine_route_verified"] is False)

def catalog(old,added):
    # Raw stage tuples are private identity evidence, not exported labels.
    groups=defaultdict(set)
    for k,pair in added:groups[k].add(pair)
    collision={k for k in groups if k in old and groups[k]!={old[k]}}
    overlap={k for k in groups if k in old and groups[k]=={old[k]}}
    ambiguous={k for k,v in groups.items() if len(v)>1 and k not in old}
    novel=set(groups)-set(old)-ambiguous
    need(len(groups)==len(collision)+len(overlap)+len(ambiguous)+len(novel))
    return novel,dict(proposed_union_keys=len(groups),existing_key_collisions=len(collision),existing_identical_pairs=len(overlap),ambiguous_novel_keys=len(ambiguous),unambiguous_novel_keys=len(novel))

def observe(parsed,rows,saved,tasks,pairs,stages,checks,dirs,bound,root,*,members,slots,known,progress):
    need(len(tasks)==len(stages)==256 and len(pairs)==len(checks)==128 and all(r["accepted"] for r in stages+checks))
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    decode=lambda k:frozenset(compose.domain.route.keyword_key(k,len(names)))
    sets=[frozenset(i for i,n in enumerate(names) if n in known[j][2]) for j in (0,4)]
    originals=[];proposed=defaultdict(list);entries=[];raw=[]
    for pi,(v,f,p,ov,of) in enumerate(rows):
        old={decode(k):(k,k) for k in p}
        for vk,fk in prior.interface.select_witnesses(v,f,p,sets,len(names)):
            need(decode(fk) not in old);old[decode(fk)]=(vk,fk)
        need(len(old)==len(p)+compose.gap.EXPECTED[pi])
        originals.append(old)
    need(sum(map(len,originals))==564)
    for pi,a,b,vn,fn in pairs:
        vk,fk=tasks[vn][3],tasks[fn][3]
        need(tasks[vn][2]==1 and tasks[fn][2]==0 and stages[vn]["number"]==vn and stages[fn]["number"]==fn)
        entries.append((pi,a,b,stages[vn],stages[fn]))
        raw.append((pi,vk,fk));proposed[pi].append((decode(vk)|decode(fk),(vk,fk)))
    plans=[]
    for pi in range(7):
        novel,q=catalog(originals[pi],proposed[pi]);keys=set(originals[pi])|novel
        groups,fixed,superset=compose.cover.plan(keys,flags)
        need(keys<=superset and len({k-fixed for k in keys})==len(keys))
        plans.append(dict(pass_ordinal=pi,existing_keys=len(originals[pi]),candidate_keys=len(keys),declaration_cover_keys=len(superset),unassigned_cover_keys=len(superset-keys),**q))
    progress.update(phase="untested_offline_combined_stage_compilation",composition_proposed_unique_pairs=128)
    output=root/"untested-composed";output.mkdir(mode=0o700)
    def worker(task):return compose.compose.combined_pair(task,dirs,bound,output,pinned_varyings=True,stage_guard_probe=True)
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(worker,enumerate(entries)))
    need(len(results)==128 and all(r["pass_ordinal"]==k[0] for r,k in zip(results,raw,strict=True)))
    accepted={k:compose.exact_combined(r) for k,r in zip(raw,results,strict=True)}
    cov=prior.summarize(members,accepted,{mk:slots[mk] for _,mk in members})
    return dict(composition_catalogs=plans,composition_existing_keys_preserved=564,composition_unambiguous_novel_keys=sum(q["unambiguous_novel_keys"] for q in plans),composition_existing_key_collisions=sum(q["existing_key_collisions"] for q in plans),composition_ambiguous_novel_keys=sum(q["ambiguous_novel_keys"] for q in plans),composition_compiled_census=compose.compose.summarize(results),composition_exact_pairs=sum(accepted.values()),composition_gap_coverage=cov,composition_unity_shader_built=False,composition_candidate_installed=False,composition_actual_engine_route_verified=False)

def main():
    return prior.main(composition_hook=observe,history_hook=history,status=STATUS)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_collision_never_replaces_existing(self):
        a,b,c,d=map(frozenset,({1},{2},{3},{4}))
        novel,q=catalog({a:("v","f"),b:("v","f")},[(a,("x","f")),(b,("v","f")),(c,("v","f")),(c,("x","f")),(d,("v","f"))])
        self.assertEqual(novel,{d})
        self.assertEqual((q["existing_key_collisions"],q["existing_identical_pairs"],q["ambiguous_novel_keys"],q["unambiguous_novel_keys"]),(1,1,1,1))

if __name__=="__main__":raise SystemExit(main())
