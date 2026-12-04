"""Recover all 450 unique original linked array shader DXBC stage programs.
Reacquire exact source/export context because earlier private packets were
destroyed. Rejoin source identity, then translate each distinct stage once.
No guessed pairing, original data publication, ShaderLab or Unity admission.
"""
import argparse,contextlib,hashlib,json,shutil,tempfile,unittest,yaml
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import stage_variants,linked_program
from scripts.restore_builtin_shaders import exported_shader_identity
from tools.gt_full_b46_native_arrays import shader_program_census as census
from tools.gt_full_b46_native_arrays import shader_consumers as previous
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
old,reg,need,stage,plan=census.old,census.reg,census.need,census.stage,census.plan
HISTORY=census.HISTORY
CENSUS=Path("clients/GT/sessions/20261129-top-material-engine-context/full-array-source-shader-program-census-actual-47353196505.json")
PASS="OBSERVED_ARRAY_ORIGINAL_STAGE_TRANSLATION"
FIELDS=("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")
STATES=("roundtrip_vulkan11_valid","hlsl_roundtrip_unproven","spirv_valid_hlsl_unproven",
        "spirv_translation_or_validation_unproven","tool_or_receipt_unproven")
TOOLS=("vkd3d-compiler","spirv-val","spirv-cross","glslangValidator")

def state_of(result,ident,code):
    need(type(result) is dict and result.get("stage")==ident[0]
         and result.get("dxbc_sha256")==ident[1] and result.get("bytes")==len(code)
         and all(type(result.get(k)) is bool for k in FIELDS),"translation_identity")
    v,h,t=(result[k] for k in FIELDS)
    need((not h or v) and (not t or h),"translation_state_order")
    return STATES[0] if t else STATES[1] if h else STATES[2] if v else STATES[3]

def collect(trees):
    codes={};rows={};pairs={};nsub=npass=0
    for key,tree in trees.items():
        sub,ps=census.pass_slots(tree);nsub+=sub;npass+=len(ps)
        need(census.platform_budget(tree).count(4)==1,"source_table")
        tables=[records(s) for k,s in decoded_platforms(tree) if k==4]
        need(len(tables)==1,"source_table")
        local,programs=gate.source_inventory(tree["m_ParsedForm"],tables[0],variants=stage_variants,linker=linked_program)
        pairs[key]=gate.source_pairs(local)
        rows[key]=local
        for ident,data in programs.items():
            need(ident[0] in (0,1) and (ident not in codes or codes[ident]==data),"original_code_identity")
            codes[ident]=data
    weights=Counter(v[2] for d in rows.values() for v in d.values())
    stages=Counter(k[2] for d in rows.values() for k in d)
    paired=sum(len(x) for x in pairs.values())
    need(len(trees)==5 and nsub==5 and npass==20 and len(codes)==450
         and set(codes)==set(weights) and sum(weights.values())==874
         and stages=={0:401,1:473} and paired==401
         and sum(len(v) for v in rows.values())-2*paired==72,"retained_census_drift")
    need(sum(map(len,codes.values()))<=512*1024*1024,"translation_total_code_budget")
    return codes,rows,pairs,weights

def run_programs(codes,folder):
    need(all(shutil.which(x) for x in TOOLS),"translation_tools_missing")
    def one(item):
        ident,code=item
        try:
            need(hashlib.sha256(code).hexdigest()==ident[1],"original_code_digest")
            with tempfile.TemporaryDirectory(prefix="stage-",dir=folder) as tmp:
                r=translate(code,ident[0],Path(tmp))
                return ident,state_of(r,ident,code)
        except Exception:
            return ident,STATES[4]
    with ThreadPoolExecutor(max_workers=2) as ex:
        results=dict(ex.map(one,sorted(codes.items())))
    need(set(results)==set(codes),"translation_result_population")
    return results

def summarize(codes,rows,pairs,weights,results,consumers):
    need(set(codes)==set(weights)==set(results) and set(rows)==set(pairs)==set(consumers),"translation_scope")
    need(all(v in STATES for v in results.values()),"translation_state")
    unique=Counter(results.values());weighted=Counter();by_stage={0:Counter(),1:Counter()}
    for ident,n in weights.items():
        need(type(n) is int and n>0 and ident[0] in by_stage,"translation_weight")
        weighted[results[ident]]+=n;by_stage[ident[0]][results[ident]]+=1
    pair_states=Counter();orphan_states=Counter();shader_states=Counter();consumer_states=Counter();check=Counter()
    for shader,d in rows.items():
        used=set();full=True
        for vk,fk in pairs[shader]:
            need(vk in d and fk in d and vk[2]==1 and fk[2]==0 and not ({vk,fk}&used),"pair_population")
            used.update((vk,fk))
            pair_states["both_stages_roundtrip_valid" if results[d[vk][2]]==results[d[fk][2]]==STATES[0] else "one_or_both_unproven"]+=1
        for key,(_,_,ident) in d.items():
            check[ident]+=1
            full=full and results[ident]==STATES[0]
            if key not in used:
                need(key[2]==1,"unexpected_fragment_orphan")
                orphan_states[results[ident]]+=1
        label="all_stage_occurrences_roundtrip_valid" if full else "stage_recovery_incomplete"
        shader_states[label]+=1;consumer_states[label]+=consumers[shader]
    need(check==weights and sum(unique.values())==len(codes)
         and sum(weighted.values())==sum(weights.values())
         and sum(weighted.values())==2*sum(pair_states.values())+sum(orphan_states.values()),"result_partition")
    return dict(distinct_programs_attempted=len(codes),unique_program_recovery_states=dict(unique),
        weighted_original_stage_states=dict(weighted),vertex_unique_states=dict(by_stage[1]),fragment_unique_states=dict(by_stage[0]),
        paired_variant_states=dict(pair_states),unpaired_vertex_states=dict(orphan_states),
        shader_recovery_states=dict(shader_states),weighted_array_consumer_states=dict(consumer_states),
        all_distinct_roundtrip_valid=unique[STATES[0]]==len(codes),
        all_paired_variants_roundtrip_valid=pair_states["both_stages_roundtrip_valid"]==sum(pair_states.values()),
        prior_private_candidate_packets_available=False,exact_candidate_reuse_verified=False,
        interstage_interface_verified=False,parameter_abi_verified=False,shaderlab_installed=False)

def actual(a,out):
    receipt=old.load(CENSUS);q=receipt["observed"]
    need(receipt["actual_run"]==47353196505 and receipt["conclusion"]=="success" and receipt["independent_candidate_controls"]["passed"]==14
         and q["distinct_linked_stage_programs"]==450 and q["source_stage_slots"]==874
         and q["stage_link_states"]=={"linked_exact_stage_dxbc":874} and q["variant_pair_states"]=={"unique_linked_vertex_fragment":401,"unpaired_permutation":72}
         and q["original_source_unchanged"] is q["full_export_unchanged"] is True,"prior_program_census")
    # The historical aggregate is a prerequisite, not a source-ID substitute.
    h=old.load(HISTORY)
    need(h["actual_run"]==47347876909 and h["conclusion"]=="success"
         and h["shader"]["source_property_categories"]=={"exact_2darray_property":28}
         and h["shader"]["exported_shader_categories"]=={"dummy_shader":28}
         and h["shader"]["distinct_original_shader_objects_read"]==5,"prior_contract")
    state=stage.retained(a)
    w,b=old.load(a.w1),old.load(a.b02)
    bp,bg,mats=old.trace_indexes(w,b)
    meta,refs,bad,_,_=stage.complete.scan(a.project)
    need(not bad,"strict_census")
    targets=stage.selected_scope(a,w,refs)
    rows,_=plan.selected_slots(refs,[p[1] for p in targets])
    need(len(rows)==28,"slot_population")
    src=old.probe.Source(a);shaders=previous.shader_trace(w);cache={};trees={};keys=Counter();ptrs={}
    out["phase"]="exact_source_shader_rejoin"
    for rel,di,si,fid,g,kind in rows:
        ptr=(fid,g,kind)
        if rel not in cache:
            text=reg.read(a.project/rel);docs,_=reg.material_docs(text)
            cache[rel]=(old.material_slots(a.project,rel),docs)
        matdocs,docs=cache[rel];doc=matdocs[di];name=doc[2][si][0]
        _,tex=old.category(ptr,bp,bg)
        need(tex is not None and tex["class_id"]==187 and old.prove_slot(src,mats,doc,si,tex,ptr),"source_array_slot")
        candidates=mats.get(doc[:2],[])
        need(len(candidates)==1,"source_material")
        mo,mid=old.row_source(candidates[0])
        mat=src.obj((mo,mid),"Material").read_typetree()
        key=src.resolve(mo,mat["m_Shader"])
        need(key is not None,"original_shader_pointer")
        key=tuple(key)
        if key not in trees:
            trees[key]=src.obj(key,"Shader").read_typetree()
        parsed=trees[key]["m_ParsedForm"]
        need(previous.property_kind(parsed,name)=="exact_2darray_property","source_property")
        material=yaml.load(docs[di],Loader=old.UniqueLoader)["Material"]
        ep=old.b05._export_pointer(material["m_Shader"])
        need(shaders.get(key)==[ep],"source_export_shader_pointer")
        entry=meta.get(ep[1])
        need(entry is not None and not entry[2] and entry[0].suffix.lower()==".shader","shader_meta")
        text=reg.read(entry[0])
        need(exported_shader_identity(text)==parsed.get("m_Name") and "//DummyShaderTextExporter" in text,"dummy_identity")
        need(key not in ptrs or ptrs[key]==ep,"shader_pointer_drift")
        ptrs[key]=ep;keys[key]+=1
    need(len(keys)==len(set(ptrs.values()))==5 and sum(keys.values())==28,"exact_five_shader_population")
    out["phase"]="collect_exact_original_programs"
    codes,rows,pairs,weights=collect(trees)
    out.update(source_array_slots_exact=28,distinct_original_shaders=5,source_passes=20,source_stage_slots=874,
        distinct_linked_stage_programs=450,source_paired_variants=401,source_unpaired_vertex_variants=72)
    out["phase"]="translate_distinct_original_programs"
    with tempfile.TemporaryDirectory(prefix="gt-array-translation-",dir=a.out.parent) as tmp:
        results=run_programs(codes,tmp)
    out.update(summarize(codes,rows,pairs,weights,results,keys))
    need(stage.retained(a)==state,"source_export_drift")
    out.update(status=PASS,phase="complete",original_source_unchanged=True,full_export_unchanged=True)

class Controls(unittest.TestCase):
    def data(self):
        v=(1,hashlib.sha256(b"v").hexdigest());f=(0,hashlib.sha256(b"f").hexdigest())
        vk=(0,0,1,None,0);fk=(0,0,0,None,0);orphan=(0,0,1,None,1)
        codes={v:b"v",f:b"f"}
        rows={1:{vk:(b"",b"",v),fk:(b"",b"",f),orphan:(b"",b"",v)}}
        return codes,rows,{1:{(vk,fk)}},Counter({v:2,f:1}),v,f
    def test_all(self):
        c,r,p,w,v,f=self.data();q=summarize(c,r,p,w,{v:STATES[0],f:STATES[0]},{1:2})
        self.assertEqual(q["paired_variant_states"],{"both_stages_roundtrip_valid":1})
        self.assertEqual(q["weighted_original_stage_states"],{STATES[0]:3})
    def test_failed_vertex(self):
        c,r,p,w,v,f=self.data();q=summarize(c,r,p,w,{v:STATES[3],f:STATES[0]},{1:2})
        self.assertEqual(q["weighted_original_stage_states"],{STATES[3]:2,STATES[0]:1})
        self.assertEqual(q["unpaired_vertex_states"],{STATES[3]:1})
        self.assertFalse(q["all_paired_variants_roundtrip_valid"])
    def test_weight_drift(self):
        c,r,p,w,v,f=self.data();w[v]=1
        with self.assertRaisesRegex(ValueError,"result_partition"):summarize(c,r,p,w,{v:STATES[0],f:STATES[0]},{1:2})
    def test_result_identity(self):
        c,r,p,w,v,f=self.data()
        report=dict(stage=1,bytes=1,dxbc_sha256=v[1],vulkan11_valid=True,hlsl_recovered=True,roundtrip_vulkan11_valid=True)
        self.assertEqual(state_of(report,v,b"v"),STATES[0])
        report["stage"]=0
        with self.assertRaisesRegex(ValueError,"translation_identity"):state_of(report,v,b"v")
    def test_impossible_state(self):
        c,r,p,w,v,f=self.data()
        report=dict(stage=1,bytes=1,dxbc_sha256=v[1],vulkan11_valid=False,hlsl_recovered=True,roundtrip_vulkan11_valid=True)
        with self.assertRaisesRegex(ValueError,"translation_state_order"):state_of(report,v,b"v")
    def test_missing_result(self):
        c,r,p,w,v,f=self.data()
        with self.assertRaisesRegex(ValueError,"translation_scope"):summarize(c,r,p,w,{v:STATES[0]},{1:2})
    def test_fragment_orphan(self):
        c,r,p,w,v,f=self.data();p={1:set()}
        with self.assertRaisesRegex(ValueError,"unexpected_fragment_orphan"):summarize(c,r,p,w,{v:STATES[0],f:STATES[0]},{1:2})
    def test_tool_failure(self):
        c,r,p,w,v,f=self.data()
        with tempfile.TemporaryDirectory() as tmp,patch(__name__+".shutil.which",return_value="/authored"),patch(__name__+".translate",side_effect=ValueError()):
            self.assertEqual(run_programs(c,tmp),{v:STATES[4],f:STATES[4]})
            self.assertEqual(list(Path(tmp).iterdir()),[])

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","handoff","scope","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ARRAY_ORIGINAL_STAGE_TRANSLATION",phase="start",production=False,device=False,XAPK=False,
        shader_program_parity_verified=False,material_runtime_binding_verified=False,gpu_pixel_parity_verified=False,
        original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-array-shader-translation-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            actual(a,out)
    except Exception:out["rejection"]="private_failure"
    stage.write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_ARRAY_ORIGINAL_STAGE_TRANSLATION "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
