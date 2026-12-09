"""WM02: source-authenticated distinct original stage conversion and pair IO.
Only linked original DXBC programs are converted. Preserve unpaired routes.
No fallback, runtime, shader installation, original payload publication or
claim that reflection implies numerical equivalence.
"""
import argparse,hashlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program,reflection,interfaces_match
from tools.white_mesh_batch import wm02_gt_selector_route_census as census

prior=census.prior;tx=census.tx;need=census.need;load=census.load
STATUS="OBSERVED_WM02_LINKED_SOURCE_STAGE_TRANSLATION"

def history():
    census.history()
    p=load(Path("clients/WHITE_MESH/actual-48290583333.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48290583333,148256696211,"4e9e905afd31f925a6e667c5e89fb4494975b2e5","success",5,16))
    need(p["cleanup_success"] and q["status"]==census.STATUS and q["source_rehash_gate_passed"] and q["wm02_gt_full_scope_rehashed"]
         and q["wm02_exact_source_shader_route_inventory"] and q["wm02_gt_nine_selector_scope_complete"] and q["wm02_gt_nine_selector_exact_identity_match"] is False)
    need(q["wm02_gt_nine_source_selectors_reauthenticated"]==9 and q["wm02_gt_six_scene_source_slots"]==0)
    need(tuple(q[k] for k in ("distinct_vertex_programs","distinct_fragment_programs","paired_keys","vertex_only_keys","fragment_only_keys","table_records","referenced_table_records","unreferenced_table_records"))==(25,30,31,8,0,112,70,42))
    need([(r["paired_keys"],r["vertex_only_keys"],r["fragment_only_keys"]) for r in q["pass_rows"]]==[(8,8,0),(13,0,0),(8,0,0),(2,0,0)])
    return q

def collect(passes,table,*,variants=stage_variants,keyer=variant_key,linker=linked_program):
    programs={};links={}
    def collect_link(metadata,table,stage):
        code,link=linker(metadata,table,stage)
        k=(stage,hashlib.sha256(code).hexdigest())
        if k in programs:need(programs[k]==code)
        else:programs[k]=code
        links[(stage,id(metadata))]=k
        return code,link
    profile=census.measure_routes(passes,table,variants=variants,keyer=keyer,linker=collect_link)
    pairs=[];orphans=[]
    for i,p in enumerate(passes):
        per={}
        for field,s in (("progVertex",1),("progFragment",0)):
            d={}
            for b,_,m in variants(p[field]):
                key=(b,keyer(m));need(key not in d);d[key]=links[(s,id(m))]
            per[s]=d
        vs,fs=per[1],per[0]
        pairs.extend((i,vs[k],fs[k]) for k in vs.keys()&fs.keys())
        orphans.extend((i,vs[k]) for k in vs.keys()-fs.keys())
        orphans.extend((i,fs[k]) for k in fs.keys()-vs.keys())
    need(len(pairs)==profile["paired_keys"] and len(orphans)==profile["vertex_only_keys"]+profile["fragment_only_keys"]
         and len(programs)==profile["distinct_vertex_programs"]+profile["distinct_fragment_programs"])
    return profile,programs,pairs,orphans

def convert(programs,root,*,translator=translate,reflector=reflection):
    results={};counts=Counter()
    for i,(k,code) in enumerate(sorted(programs.items())):
        stage,digest=k;need(stage in (0,1) and hashlib.sha256(code).hexdigest()==digest)
        path=root/str(i);path.mkdir(mode=0o700)
        row=dict(vulkan=False,hlsl=False,roundtrip=False,resource_slots_exact=False,inputs_exact=False,outputs_exact=False,
                 original_reflection=None,roundtrip_reflection=None)
        try:
            r=translator(code,stage,path)
            need(r["dxbc_sha256"]==digest and r["stage"]==stage and r["bytes"]==len(code))
            row["vulkan"]=r["vulkan11_valid"] is True
            row["hlsl"]=r["hlsl_recovered"] is True
            row["roundtrip"]=r["roundtrip_vulkan11_valid"] is True
            need(not row["hlsl"] or row["vulkan"]);need(not row["roundtrip"] or row["hlsl"])
            if row["vulkan"]:
                row["original_reflection"]=reflector(path/"original.spv")
            if row["roundtrip"]:
                row["roundtrip_reflection"]=reflector(path/"roundtrip.spv")
            a,b=row["original_reflection"],row["roundtrip_reflection"]
            if a is not None and b is not None:
                for f in ("inputs","outputs","resource_slots"):row[f+"_exact"]=a[f]==b[f]
        except Exception:
            row["conversion_or_reflection_unproved"]=True
        results[k]=row
        label="vertex" if stage==1 else "fragment"
        counts[label+"_programs"]+=1
        for f in ("vulkan","hlsl","roundtrip","resource_slots_exact","inputs_exact","outputs_exact"):
            counts[label+"_"+f]+=int(row[f])
        counts[label+"_reflection_pair"]+=int(row["original_reflection"] is not None and row["roundtrip_reflection"] is not None)
        counts[label+"_full_structural_exact"]+=int(all(row[f] for f in ("vulkan","hlsl","roundtrip","resource_slots_exact","inputs_exact","outputs_exact")))
        counts[label+"_conversion_or_reflection_unproved"]+=int(row.get("conversion_or_reflection_unproved",False))
    return results,dict(counts)

def pair_summary(results,pairs,orphans):
    rows=[Counter(pass_ordinal=i) for i in range(4)]
    for i,v,f in pairs:
        need(v[0]==1 and f[0]==0)
        a,b=results[v],results[f];r=rows[i];r["source_pairs"]+=1
        for label,field in (("original","original_reflection"),("roundtrip","roundtrip_reflection")):
            aa,bb=a[field],b[field];ok=aa is not None and bb is not None
            r[label+"_reflection_pairs"]+=int(ok)
            r[label+"_compatible_io_pairs"]+=int(ok and interfaces_match(aa,bb))
        exact=all(z[g] for z in (a,b) for g in ("vulkan","hlsl","roundtrip","resource_slots_exact","inputs_exact","outputs_exact"))
        r["full_stage_structural_exact_pairs"]+=int(exact)
    for i,k in orphans:
        rows[i]["unpaired_source_keys"]+=1
        rows[i]["unpaired_stage_roundtrip_valid"]+=int(results[k]["roundtrip"])
    fields=("source_pairs","original_reflection_pairs","original_compatible_io_pairs","roundtrip_reflection_pairs","roundtrip_compatible_io_pairs",
            "full_stage_structural_exact_pairs","unpaired_source_keys","unpaired_stage_roundtrip_valid")
    return [dict(pass_ordinal=i,**{k:r[k] for k in fields}) for i,r in enumerate(rows)]

def observe(a,source,project,w,b,t,key,rows,refs,weights,physical,states,trace,baseline,o):
    h=history()
    need(all(baseline[f]==h[f] for f in ("wm02_selected_materials","wm02_source_mesh_renderer_slots","wm02_distinct_texture2d_identities",
                                          "original_shader_raw_bytes","original_pass_count","exported_pass_count","exported_dummy_marker")))
    obj=source.obj(key,"Shader");raw=obj.get_raw_data();tree=obj.read_typetree(check_read=False)
    need(len(raw)==45556 and tree["platforms"]==[4])
    sub=tree["m_ParsedForm"]["m_SubShaders"];need(len(sub)==1 and len(sub[0]["m_Passes"])==4)
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4];need(len(tables)==1)
    o["phase"]="wm02_exact_linked_source_program_rejoin"
    profile,programs,pairs,orphans=collect(sub[0]["m_Passes"],tables[0])
    need(all(profile[k]==h[k] for k in profile) and len(programs)==55 and len(pairs)==31 and len(orphans)==8)
    o.update(profile,wm02_source_program_inventory_reproduced=True,phase="wm02_distinct_program_conversion")
    with tempfile.TemporaryDirectory(prefix="wm02-private-stage-",dir=a.out.parent) as folder:
        results,counts=convert(programs,Path(folder))
        o.update(counts,phase="wm02_pair_interface_reconciliation")
        r=pair_summary(results,pairs,orphans)
    need(sum(x["source_pairs"] for x in r)==31 and sum(x["unpaired_source_keys"] for x in r)==8)
    need(obj.get_raw_data()==raw)
    o.update(wm02_pass_conversion_rows=r,wm02_all_distinct_programs_attempted=len(results)==55,
             wm02_all_distinct_roundtrip_valid=counts["vertex_roundtrip"]+counts["fragment_roundtrip"]==55,
             wm02_all_distinct_structural_exact=counts["vertex_full_structural_exact"]+counts["fragment_full_structural_exact"]==55,
             wm02_all_paired_io_compatible=sum(x["roundtrip_compatible_io_pairs"] for x in r)==31,
             wm02_unpaired_routes_synthesized=0,wm02_unused_records_translated=0,wm02_gt_nine_selector_exclusion_historical=True,
             wm02_gt_all_other_candidate_scopes_crosschecked=False,wm02_numeric_equivalence_verified=False,
             wm02_candidate_rebuilt=False,wm02_original_shader_restored=False,wm02_new_provider_acquired=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return prior.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:observe(a,*xs,extra))
        captured.update(prior.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_all_distinct_programs_attempted"])
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_LINKED_SOURCE_STAGE_TRANSLATION "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_deduplicate_and_preserve_orphan(self):
        v=[(0,0,{"k":0,"i":0}),(1,0,{"k":0,"i":1})];f=[(0,0,{"k":0,"i":2})]
        p=dict(m_Type=0,progVertex=v,progFragment=f)
        q,programs,pairs,orphans=collect([p]*4,[0,1,2],variants=lambda x:x,keyer=lambda x:x["k"],linker=lambda x,t,s:(bytes([s,x["i"]]),{"blob_index":x["i"]}))
        self.assertEqual((len(programs),len(pairs),len(orphans)),(3,4,4))
        self.assertTrue(all(k[0]==1 for _,k in orphans))
    def test_conversion_classification(self):
        code=b"fixture";k=(1,hashlib.sha256(code).hexdigest())
        with tempfile.TemporaryDirectory() as d:
            def fake(c,s,p):return dict(dxbc_sha256=k[1],bytes=len(c),stage=s,vulkan11_valid=True,hlsl_recovered=True,roundtrip_vulkan11_valid=True)
            def reflect(p):return dict(inputs=[],outputs=[dict(location=0,type="vec4")],resource_slots={"ubos":[[0,0 if p.name=="original.spv" else 1]]})
            results,q=convert({k:code},Path(d),translator=fake,reflector=reflect)
            self.assertEqual((q["vertex_roundtrip"],q["vertex_resource_slots_exact"],q["vertex_full_structural_exact"]),(1,0,0))
            self.assertTrue(results[k]["outputs_exact"])
    def test_pair_io_mismatch_not_hidden(self):
        def row(field,typ):
            ref=dict(inputs=[dict(location=0,type=typ)] if field=="inputs" else [],outputs=[dict(location=0,type=typ)] if field=="outputs" else [],resource_slots={})
            return dict(vulkan=True,hlsl=True,roundtrip=True,resource_slots_exact=True,inputs_exact=True,outputs_exact=True,original_reflection=ref,roundtrip_reflection=ref)
        v,f=(1,"v"),(0,"f")
        r=pair_summary({v:row("outputs","vec4"),f:row("inputs","vec3")},[(0,v,f)],[(0,v)])
        self.assertEqual((r[0]["source_pairs"],r[0]["roundtrip_compatible_io_pairs"],r[0]["unpaired_source_keys"]),(1,0,1))

if __name__=="__main__":raise SystemExit(main())
