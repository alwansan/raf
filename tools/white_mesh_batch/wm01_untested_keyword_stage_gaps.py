"""Read-only discriminate five saved-keyword material gaps, not shader repair.
The same global saved-union projection and exact raw stage metadata are retained.
Stage-specific matches and union-compatible witnesses are hypotheses, not
engine-selected routes or permission to synthesize or install a shader.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_untested_saved_set_dependencies as dep
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as multi

domain=dep.domain;census=dep.census;tx=dep.tx;need=dep.need;load=dep.load
STATUS="OBSERVED_WM01_UNTESTED_KEYWORD_STAGE_GAPS"

def history():
    dep.history()
    p=load(Path("clients/WHITE_MESH/actual-48220158485.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48220158485,148017974649,"080192682d51507472534dd1fd01551c77b6a56f","success",53,16))
    need(q["status"]==dep.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["new_at_least_one_pass_no_candidate_materials"],q["new_at_least_one_pass_no_candidate_slots"],q["new_at_least_one_pass_no_candidate_exact_export_materials"])==(5,30,5))
    need(q["actual_engine_selected_route_verified"] is q["new_production_admitted"] is False)

def index(raw,count):
    d={}
    for k in raw:
        kw=frozenset(multi.route.keyword_key(k,count));need(kw not in d)
        d[kw]=k
    return d

def nonkeywords(k):
    return k[0],tuple((n,x) for n,x in k[1] if n!="m_KeywordIndices")

def discriminate(want,scope,v,f,original,diagnostic,*,witness_hook=None):
    # Each stage can ignore axes not present in any serialized variant for
    # that stage. Pairing still requires identical shared axes (including
    # non-saved axes), raw bucket and every non-keyword metadata field.
    av=set().union(*v);af=set().union(*f)
    sv=scope&av;sf=scope&af
    vv=[k for k in v if k&sv==want&sv]
    ff=[k for k in f if k&sf==want&sf]
    out=Counter(vertex_stage_matches=len(vv),fragment_stage_matches=len(ff))
    if not vv and not ff:out["neither_stage_exact"]=1
    elif not vv:out["vertex_stage_missing"]=1
    elif not ff:out["fragment_stage_missing"]=1
    else:out["both_stages_independently_match"]=1
    need(len(vv)*len(ff)<=256*256)
    for a in vv:
        for b in ff:
            if (a|b)&scope!=want&scope:continue
            out["union_projection_matches"]+=1
            if a&(av&af)!=b&(av&af):continue
            out["shared_axes_context_matches"]+=1
            if nonkeywords(v[a])!=nonkeywords(f[b]):continue
            out["same_raw_metadata_witnesses"]+=1
            if witness_hook is not None:witness_hook(v[a],f[b])
            if a==b:out["identical_keyword_pair_witnesses"]+=1
            if b in diagnostic and a|b==b:out["existing_diagnostic_fragment_witnesses"]+=1
    need(not (any(k&scope==want&scope for k in original|diagnostic)))
    need(out["identical_keyword_pair_witnesses"]==0)
    if vv and ff:
        if not out["union_projection_matches"]:out["both_stages_no_union_match"]=1
        elif not out["shared_axes_context_matches"]:out["both_stages_no_shared_axis_context"]=1
        elif not out["same_raw_metadata_witnesses"]:out["both_stages_no_raw_metadata_context"]=1
        else:out["both_stages_same_context_witness_available"]=1
    return dict(out)

def inspect(matches,hits,details,names,flags,passes,routes,projection,progress,*,witness_hook=None):
    known={tuple(r[2]) for r in details["known_ordered"]};exact=details["exact"]
    cats=dep.categories(matches,names,passes);slots=Counter(k for _,row in hits.values() for _,k in row)
    blocked={k for k in cats if cats[k]==dep.CATS[2]}
    need(len(blocked)==5 and blocked<=set(exact) and sum(slots[k] for k in blocked)==30 and all(matches[k] not in known for k in blocked))
    idx={n:i for i,n in enumerate(names)}
    union={idx[n] for s in matches.values() for n in s if n in idx}
    need(len(union)==7 and len(routes)==len(passes)==7)
    out=Counter(gap_materials=5,gap_source_slots=30)
    progress["phase"]="missing_key_stage_specific_projection"
    for pi,((rawv,rawf,p,ov,of),(original,diagnostic,used)) in enumerate(zip(routes,passes,strict=True)):
        v,f=index(rawv,len(names)),index(rawf,len(names))
        need(set(v)&set(f)==original)
        scope=union&used
        failed=0
        for mk in sorted(blocked):
            want={idx[n] for n in matches[mk] if n in idx}
            if any(k&scope==want&scope for k in original|diagnostic):continue
            failed+=1;prefix="gap_pass"+str(pi)+"_"
            out[prefix+"materials"]+=1;out[prefix+"source_slots"]+=slots[mk]
            a,b=domain.classify(want,original,diagnostic,used,"positive_saved_subset")
            out[prefix+"positive_subset_original_materials"]+=bool(a)
            out[prefix+"positive_subset_diagnostic_only_materials"]+=not a and bool(b)
            out[prefix+"positive_subset_no_candidate_materials"]+=not(a+b)
            q=discriminate(want,scope,v,f,original,diagnostic,witness_hook=None if witness_hook is None else lambda vk,fk:witness_hook(pi,mk,vk,fk))
            for k,n in q.items():
                out[prefix+k]+=n
                if k in ("neither_stage_exact","vertex_stage_missing","fragment_stage_missing","both_stages_independently_match","both_stages_no_union_match","both_stages_no_shared_axis_context","both_stages_no_raw_metadata_context","both_stages_same_context_witness_available"):
                    out["gap_"+k+"_material_passes"]+=n
            out["gap_material_passes"]+=1
        need(failed==projection.get("saved_union_pass_used_pass"+str(pi)+"_no_candidate_materials",0))
    need(out["gap_material_passes"]==15)
    need(sum(out["gap_"+k+"_material_passes"] for k in ("neither_stage_exact","vertex_stage_missing","fragment_stage_missing","both_stages_independently_match"))==15)
    return dict(out,gap_shader_keys_synthesized=False,gap_stage_interface_verified=False,gap_actual_engine_route_verified=False,gap_projection_hypothesis_only=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,o,lambda *args:domain.inspect(*args,stage_hook=lambda *p:extra.update(inspect(*p)))))
        o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["gap_material_passes"]==15 and not set(captured)&set(extra))
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_UNTESTED_KEYWORD_STAGE_GAPS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_vertex_missing(self):
        a=frozenset({0});b=frozenset({1});ab=a|b
        raw=lambda z:(0,(("m_KeywordIndices",str(sorted(z))),))
        q=discriminate(ab,ab,{a:raw(a),b:raw(b)},{a:raw(a),ab:raw(ab)},{a},set())
        self.assertEqual(q["vertex_stage_missing"],1)
    def test_stage_exclusive_axis_context(self):
        a=frozenset({0});b=frozenset({1});ab=a|b
        raw=lambda z,n=0:(n,(("m_KeywordIndices",str(sorted(z))),))
        q=discriminate(ab,ab,{a:raw(a)},{ab:raw(ab)},set(),set())
        self.assertEqual(q["both_stages_same_context_witness_available"],1)
        q=discriminate(ab,ab,{a:raw(a)},{ab:raw(ab,1)},set(),set())
        self.assertEqual(q["both_stages_no_raw_metadata_context"],1)
    def test_shared_axes_conflict(self):
        a=frozenset({0});b=frozenset({1});c=frozenset({2});ab=a|b
        raw=lambda z:(0,(("m_KeywordIndices",str(sorted(z))),))
        q=discriminate(ab,ab,{a|c:raw(a|c),c:raw(c)},{b:raw(b),c:raw(c)}, {c},set())
        self.assertEqual(q["both_stages_no_shared_axis_context"],1)

if __name__=="__main__":raise SystemExit(main())
