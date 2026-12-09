"""WM02 original per-occurrence parameters and pinned stage interfaces.
The 55 shared bytecodes have 70 authenticated source occurrences. Resolve
each original parameter blob independently, never guess a missing pair.
Use retained strict named resource/CB/vertex/varying validators.
"""
import argparse,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from scripts import gt_original_921_all_variants as variants
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.w1_recover_graphics_programs import command,decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program,reflection
from scripts.gt_original_921_semantics import pin_varying_locations
from tools.white_mesh_batch import wm02_linked_stage_translation as prior
from tools.white_mesh_batch import wm01_direct_multi_parameters as binding
pre=prior.prior;tx=prior.tx;need=prior.need;load=prior.load
STATUS="OBSERVED_WM02_SOURCE_PARAMETER_AND_PINNED_INTERFACE_CENSUS"

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48292319123.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48292319123,148262701551,"eff359b724eaeb79b5a9ba4533a20a72e26822a1","success",4,17))
    need(p["cleanup_success"] and q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["wm02_all_distinct_roundtrip_valid"] and not q["wm02_all_distinct_structural_exact"])
    need(tuple(q[k] for k in ("vertex_programs","fragment_programs","vertex_roundtrip","fragment_roundtrip","vertex_resource_slots_exact","fragment_resource_slots_exact","vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact"))==(25,30,25,30,17,30,0,0,1,30))
    need([(x["source_pairs"],x["original_compatible_io_pairs"],x["roundtrip_compatible_io_pairs"],x["unpaired_stage_roundtrip_valid"]) for x in q["wm02_pass_conversion_rows"]]==[(8,8,6,8),(13,13,13,0),(8,8,4,0),(2,2,2,0)])
    return q

def make_tasks(parsed,pairs,orphans,distinct,table):
    passes=parsed["m_SubShaders"][0]["m_Passes"];tasks=[];pt=[];ot=[];seen=set()
    def add(row,stage,v):
        pi=row["pass"];need(row["subshader"]==0 and 0<=pi<len(passes))
        p=passes[pi];prog=p["progVertex" if stage==1 else "progFragment"]
        bucket,ordinal=v["player_bucket"],v["bucket_ordinal"];ident=v["program_ref"]
        indices=prog["m_ParameterBlobIndices"]
        need(type(bucket) is int and 0<=bucket<len(indices) and type(ordinal) is int and 0<=ordinal<len(indices[bucket]))
        idx=indices[bucket][ordinal];need(type(idx) is int and 0<=idx<len(table) and ident in distinct and ident[0]==stage)
        k=(pi,stage,bucket,ordinal);need(k not in seen);seen.add(k)
        n=len(tasks);record=dict(ident=ident,parameter_index=idx)
        tasks.append((n,pi,stage,k,record,p));return n
    for row in pairs:pt.append((row["pass"],add(row,1,row["vs"]),add(row,0,row["fs"])))
    for row in orphans:
        need(row["stage"]==1);ot.append(add(row,1,row["variant"]))
    need(len(seen)==len(tasks)==2*len(pt)+len(ot))
    return tasks,pt,ot

def pin_orphan(q,temp):
    if not q["accepted"]:return False
    folder=temp/f'bound-{q["number"]:04d}'
    candidate=folder/"varying-bound.hlsl";binary=candidate.with_suffix(".spv")
    try:
        source=(folder/"mesh-input-bound.hlsl").read_text(encoding="utf-8")
        candidate.write_text(pin_varying_locations(source,1),encoding="utf-8")
        return command(["glslangValidator","-V","-D","-S","vert","-e","main","-o",str(binary),str(candidate)]) and command(["spirv-val","--target-env","vulkan1.1",str(binary)])
    except Exception:return False

def original_location_comparison(task,result,dirs,temp,admitted):
    if not admitted or not result["accepted"]:return None
    n,_,stage,_,record,_=task
    try:
        a=reflection(dirs[record["ident"]]/"original.spv")
        b=reflection(temp/f"bound-{n:04d}"/"varying-bound.spv")
        side="outputs" if stage==1 else "inputs"
        return a[side]==b[side]
    except Exception:return None

def observe(a,source,project,w,b,t,key,rows,refs,weights,physical,states,trace,baseline,o,*,composition_hook=None):
    h=history()
    need(all(baseline[f]==h[f] for f in ("wm02_selected_materials","wm02_source_mesh_renderer_slots","wm02_distinct_texture2d_identities","original_shader_raw_bytes","original_pass_count","exported_pass_count","exported_dummy_marker")))
    obj=source.obj(key,"Shader");raw=obj.get_raw_data();tree=obj.read_typetree(check_read=False);need(len(raw)==45556 and tree["platforms"]==[4])
    parsed=tree["m_ParsedForm"];sub=parsed["m_SubShaders"];need(len(sub)==1 and len(sub[0]["m_Passes"])==4)
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4];need(len(tables)==1);table=tables[0]
    o["phase"]="wm02_parameter_exact_source_occurrences"
    profile,programs,_,_=prior.collect(sub[0]["m_Passes"],table);need(all(profile[k]==h[k] for k in profile))
    pairs,orphans,passes,distinct=variants.enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program,topology=(4,31,8,55))
    need(set(programs)==set(distinct) and all(programs[k]==v["source_code"] for k,v in distinct.items()))
    tasks,pt,ot=make_tasks(parsed,pairs,orphans,distinct,table)
    need(len(tasks)==70 and len(pt)==31 and len(ot)==8 and Counter(t[2] for t in tasks)=={1:39,0:31})
    indices={t[4]["parameter_index"] for t in tasks};need(0<len(indices)<=70)
    o.update(wm02_source_occurrence_count=70,wm02_parameter_indices_observed=len(indices),wm02_original_pair_count=31,wm02_original_unpaired_vertex_count=8)
    with tempfile.TemporaryDirectory(prefix="wm02-private-parameter-",dir=a.out.parent) as d:
        root=Path(d);program_root=root/"programs";program_root.mkdir(mode=0o700)
        o["phase"]="wm02_reproduce_actual_translation"
        raw_results,raw_counts=prior.convert(programs,program_root)
        need(all(raw_counts[k]==h[k] for k in raw_counts) and len(raw_results)==55)
        dirs={k:program_root/str(i) for i,k in enumerate(sorted(programs))}
        o["wm02_historical_translation_counts_exact"]=True
        o["phase"]="wm02_decode_original_parameter_blobs"
        layouts={};fail=Counter()
        for idx in sorted(indices):
            try:
                x={};parse_parameter_blob(table[idx][1],private_layout=x);layouts[idx]=x
            except Exception as e:fail[binding.reason(e)]+=1
        o.update(wm02_parameter_blobs_decoded=len(layouts),wm02_parameter_blob_failures=dict(fail))
        o["phase"]="wm02_original_named_stage_binding"
        temp=root/"bound";temp.mkdir(mode=0o700)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda t:binding.stage_result(t,layouts,dirs,temp),tasks))
        need([q["number"] for q in results]==list(range(70)))
        fields=("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted")
        o["wm02_named_stage_census"]=binding.tally(results,fields)
        o["wm02_named_stage_by_pass"]=[{str(s):binding.tally([q for q in results if q["pass_ordinal"]==i and q["stage"]==s],fields) for s in (0,1)} for i in range(4)]
        o["wm02_named_stage_totals"]={k:sum(x.get(k,0) for x in results) for k in ("texture_bindings","sampler_bindings","reflected_offsets","vertex_semantics_restored")}
        o["phase"]="wm02_source_pair_and_explicit_location_binding"
        def pair(p):
            i,v,f=p
            return binding.pair_result(tasks[v][4],tasks[f][4],results[v],results[f],dirs,temp)|{"pass_ordinal":i}
        with ThreadPoolExecutor(max_workers=4) as pool:
            pair_rows=list(pool.map(pair,pt))
        pf=("original_signature_exact","bound_stages_admitted","vulkan_locations_exact","accepted")
        o["wm02_named_pair_census"]=binding.tally(pair_rows,pf)
        o["wm02_named_pair_by_pass"]=[binding.tally([q for q in pair_rows if q["pass_ordinal"]==i],pf) for i in range(4)]
        o["wm02_original_varying_records"]=sum(x.get("original_varyings",0) for x in pair_rows)
        o["wm02_pinned_vulkan_varying_records"]=sum(x.get("vulkan_varyings",0) for x in pair_rows)
        admitted=set()
        for p,q in zip(pt,pair_rows,strict=True):
            if q["accepted"]:admitted.update(p[1:])
        orphan_valid=[]
        for n in ot:
            if pin_orphan(results[n],temp):admitted.add(n);orphan_valid.append(n)
        o["wm02_unpaired_vertex_named_stage_census"]=binding.tally([results[n] for n in ot],fields)
        o["wm02_unpaired_vertex_pinned_valid"]=len(orphan_valid)
        o["phase"]="wm02_exact_original_location_type_comparison"
        loc=Counter()
        for task,result in zip(tasks,results,strict=True):
            n,pi,stage,*_=task
            value=original_location_comparison(task,result,dirs,temp,n in admitted)
            label="vertex" if stage==1 else "fragment"
            loc[label+"_observed"]+=int(value is not None)
            loc[label+"_exact"]+=int(value is True)
        o["wm02_pinned_original_interstage_location_counts"]=dict(loc)
        o["wm02_pinned_original_interstage_location_all_exact"]=(loc["vertex_exact"],loc["fragment_exact"])==(39,31)
        if composition_hook is not None:
            need(callable(composition_hook) and len(layouts)==len(indices) and all(q["accepted"] for q in results)
                 and all(q["accepted"] for q in pair_rows) and len(orphan_valid)==8 and o["wm02_pinned_original_interstage_location_all_exact"])
            composition_hook(parsed,pairs,orphans,tasks,pt,ot,results,dirs,temp,root,o)
    need(obj.get_raw_data()==raw)
    o.update(wm02_parameter_measurement_complete=True,wm02_all_parameter_bindings_and_paired_interfaces_exact=len(layouts)==len(indices) and all(q["accepted"] for q in results) and all(q["accepted"] for q in pair_rows) and len(orphan_valid)==8,
             wm02_unpaired_routes_synthesized=0,wm02_original_shader_restored=False,wm02_candidate_rebuilt=False,wm02_new_provider_acquired=False,wm02_runtime_uniform_upload_verified=False,wm02_numeric_equivalence_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:observe(a,*xs,extra))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_parameter_measurement_complete"])
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_SOURCE_PARAMETER_PINNED_INTERFACE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        parsed={"m_SubShaders":[{"m_Passes":[{"progVertex":{"m_ParameterBlobIndices":[[0,1]]},"progFragment":{"m_ParameterBlobIndices":[[2]]}}]}]}
        def v(stage,ordinal):return dict(player_bucket=0,bucket_ordinal=ordinal,program_ref=(stage,"v" if stage else "f"))
        p=dict(subshader=0,pass_=0);p["pass"]=p.pop("pass_")
        return parsed,[dict(p,vs=v(1,0),fs=v(0,0))],[dict(p,stage=1,variant=v(1,1))],{(1,"v"):1,(0,"f"):2},[0,1,2]
    def test_shared_bytecode_distinct_parameters(self):
        t,p,o=make_tasks(*self.fixture())
        self.assertEqual(([x[4]["parameter_index"] for x in t],p,o),([0,2,1],[(0,0,1)],[2]))
        self.assertEqual(t[0][4]["ident"],t[2][4]["ident"])
    def test_bad_index_and_duplicate_rejected(self):
        x=list(self.fixture());x[0]["m_SubShaders"][0]["m_Passes"][0]["progVertex"]["m_ParameterBlobIndices"][0][1]=3
        with self.assertRaises(ValueError):make_tasks(*x)
        x=list(self.fixture());x[2][0]["variant"]["bucket_ordinal"]=0
        with self.assertRaises(ValueError):make_tasks(*x)
    def test_unadmitted_orphan_not_pinned(self):
        self.assertFalse(pin_orphan(dict(accepted=False),Path("nonexistent")))
        self.assertIsNone(original_location_comparison(None,dict(accepted=False),{},None,False))

if __name__=="__main__":raise SystemExit(main())
