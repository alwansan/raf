"""Strict read-only program inventory for the five actual original array shaders.

Rejoin the 28 exact source Material slots in a fresh authenticated export.
Inspect original pass, stage and variant tables; link DXBC records by index
and stage, never by name or list position. Only count aggregates leave runner.
No ShaderLab replacement, compilation, Unity import or runtime parity claim.
"""
import argparse,contextlib,hashlib,json,unittest,yaml
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,linked_program,variant_key
from scripts.restore_builtin_shaders import exported_shader_identity
from tools.gt_full_b46_native_arrays import shader_consumers as previous
old,reg,need,stage,plan=previous.old,previous.reg,previous.need,previous.stage,previous.plan
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/full-array-original-shader-consumers-actual-47347876909.json")
HISTORY_BLOB="744c7baa331e20be82c18a49801e62917ae1240d"
STAGES=(("progVertex",1),("progFragment",0),("progGeometry",2),("progHull",3),("progDomain",4))
MAX_SLOTS=16384
MAX_DECODED=256*1024*1024
PASS="OBSERVED_ARRAY_SOURCE_SHADER_PROGRAM_CENSUS"

def platform_budget(tree):
    blob=tree.get("compressedBlob")
    need(type(blob) in (bytes,bytearray,list) and len(blob)<=128*1024*1024,"compressed_budget")
    p=tree.get("platforms")
    need(type(p) is list and len(p)<=64 and all(type(x) is int for x in p),"platform_schema")
    a=[tree.get(x) for x in ("offsets","compressedLengths","decompressedLengths")]
    need(all(type(x) is list and len(x)==len(p) for x in a),"platform_arrays")
    total=0
    for starts,sizes,lengths in zip(*a):
        if type(starts) is int:starts,sizes,lengths=[starts],[sizes],[lengths]
        need(all(type(x) is list for x in (starts,sizes,lengths)) and len(starts)==len(sizes)==len(lengths)<=128,"segment_arrays")
        for st,size,length in zip(starts,sizes,lengths):
            need(all(type(x) is int for x in (st,size,length)) and st>=0 and size>0 and length>0 and st+size<=len(blob),"segment_range")
            total+=length
            need(total<=MAX_DECODED,"decoded_budget")
    return p

def pass_slots(tree):
    parsed=tree.get("m_ParsedForm")
    need(type(parsed) is dict,"parsed_form")
    subs=parsed.get("m_SubShaders")
    need(type(subs) is list and 0<len(subs)<=128,"subshader_schema")
    result=[]
    n=0
    for sub in subs:
        need(type(sub) is dict and type(sub.get("m_Passes")) is list,"pass_schema")
        for p in sub["m_Passes"]:
            need(type(p) is dict and len(result)<1024,"pass_budget")
            row=[]
            for field,st in STAGES:
                program=p.get(field)
                if program is None:continue
                need(type(program) is dict,"program_schema")
                legacy=program.get("m_SubPrograms",[])
                player=program.get("m_PlayerSubPrograms",[])
                need(type(legacy) is list and type(player) is list and len(player)<=128 and all(type(x) is list for x in player),"variant_schema")
                n+=len(legacy)+sum(len(x) for x in player)
                need(n<=MAX_SLOTS,"variant_budget")
                for bucket,ordinal,meta in stage_variants(program):
                    need(type(meta) is dict,"variant_metadata")
                    row.append((field,st,bucket,ordinal,meta))
            result.append(row)
    return len(subs),result

def observe(tree):
    subs,passes=pass_slots(tree)
    p=platform_budget(tree)
    table_state="d3d11_absent_or_ambiguous"
    tables=[]
    if p.count(4)==1:
        try:
            tables=[records(s) for k,s in decoded_platforms(tree) if k==4]
            need(len(tables)==1,"d3d11_table_population")
            table_state="d3d11_table_observed"
        except Exception:
            tables=[];table_state="d3d11_decode_unproven"
    states=Counter();stages=Counter();routes=Counter();unique=set()
    for row in passes:
        if not row:
            routes["no_serialized_stage_slots"]+=1
            continue
        groups=defaultdict(Counter)
        for field,st,bucket,ordinal,meta in row:
            stages[field]+=1
            linked=False
            if len(tables)==1:
                try:
                    code,_=linked_program(meta,tables[0],st)
                    need(type(code) is bytes and 0<len(code)<=16*1024*1024,"program_extent")
                    unique.add((st,hashlib.sha256(code).digest()))
                    linked=True
                except Exception:pass
            states["linked_exact_stage_dxbc" if linked else ("stage_record_unproven" if tables else "d3d11_table_unavailable")]+=1
            # Exact serialized keyword/tier signature within the same bucket.
            # Do not treat ordinal order, duplicate permutations or linkage alone as a pair.
            if st in (0,1):
                groups[(bucket,variant_key(meta))][(st,linked)]+=1
        for counts in groups.values():
            v=sum(counts[(1,x)] for x in (True,False));f=sum(counts[(0,x)] for x in (True,False))
            if v==f==1:
                routes["unique_linked_vertex_fragment" if counts[(1,True)]==counts[(0,True)]==1 else "unique_pair_unproven_link"]+=1
            elif v>1 or f>1:routes["ambiguous_permutation"]+=1
            else:routes["unpaired_permutation"]+=1
    need(sum(states.values())==sum(stages.values()),"stage_partition")
    return dict(subshaders=subs,passes=len(passes),stage_counts=dict(stages),link_states=dict(states),table_state=table_state,route_states=dict(routes)),unique

def actual(a,out):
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
    out["phase"]="original_pass_and_variant_program_linkage"
    stages=Counter();links=Counter();routes=Counter();tables=Counter();coverage=Counter();weighted=Counter();unique=set();nsub=npass=0
    for key,tree in trees.items():
        q,u=observe(tree)
        unique.update(u);nsub+=q["subshaders"];npass+=q["passes"]
        stages.update(q["stage_counts"]);links.update(q["link_states"]);routes.update(q["route_states"])
        tables[q["table_state"]]+=1
        n=sum(q["stage_counts"].values())
        status="all_serialized_slots_linked" if n and q["link_states"].get("linked_exact_stage_dxbc")==n else ("no_serialized_slots" if not n else "unresolved_stage_slots")
        coverage[status]+=1;weighted[status]+=keys[key]
    need(sum(coverage.values())==5 and sum(weighted.values())==28 and sum(links.values())==sum(stages.values()),"aggregate_partition")
    need(stage.retained(a)==state,"source_export_drift")
    out.update(status=PASS,phase="complete",distinct_original_shaders=5,source_array_slots_exact=28,
        source_subshaders=nsub,source_passes=npass,source_stage_slots=sum(stages.values()),source_stage_counts=dict(stages),
        program_table_states=dict(tables),stage_link_states=dict(links),distinct_linked_stage_programs=len(unique),
        variant_pair_states=dict(routes),shader_link_coverage=dict(coverage),weighted_array_slot_coverage=dict(weighted),
        original_source_unchanged=True,full_export_unchanged=True)

class Controls(unittest.TestCase):
    def tree(self):
        m={"m_BlobIndex":0,"m_KeywordIndices":[1]}
        p={"progVertex":{"m_SubPrograms":[dict(m)]},"progFragment":{"m_SubPrograms":[dict(m)]}}
        return {"m_ParsedForm":{"m_SubShaders":[{"m_Passes":[p]}]},"compressedBlob":b"abcd","platforms":[4],
                "offsets":[[0]],"compressedLengths":[[4]],"decompressedLengths":[[8]]}
    def test_unique_pair(self):
        with patch(__name__+".decoded_platforms",return_value=[(4,[b"t"])]),patch(__name__+".records",return_value=[(0,b"t")]),patch(__name__+".linked_program",return_value=(b"code",{})):
            q,u=observe(self.tree())
        self.assertEqual(q["route_states"],{"unique_linked_vertex_fragment":1})
        self.assertEqual(q["link_states"],{"linked_exact_stage_dxbc":2})
        self.assertEqual(len(u),2)
    def test_missing_table(self):
        t=self.tree();t["platforms"]=[9]
        q,u=observe(t)
        self.assertEqual(q["link_states"],{"d3d11_table_unavailable":2})
        self.assertEqual(q["route_states"],{"unique_pair_unproven_link":1})
        self.assertFalse(u)
    def test_duplicate_variant(self):
        t=self.tree();p=t["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]["progVertex"]["m_SubPrograms"];p.append(dict(p[0]))
        t["platforms"]=[9];q,_=observe(t)
        self.assertEqual(q["route_states"],{"ambiguous_permutation":1})
    def test_distinct_keyword(self):
        t=self.tree();t["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]["progFragment"]["m_SubPrograms"][0]["m_KeywordIndices"]=[2]
        t["platforms"]=[9];q,_=observe(t)
        self.assertEqual(q["route_states"],{"unpaired_permutation":2})
    def test_range(self):
        t=self.tree();t["compressedLengths"]=[[5]]
        with self.assertRaisesRegex(ValueError,"segment_range"):platform_budget(t)
    def test_budget(self):
        t=self.tree();t["decompressedLengths"]=[[MAX_DECODED+1]]
        with self.assertRaisesRegex(ValueError,"decoded_budget"):platform_budget(t)
    def test_mixed_tables(self):
        t=self.tree();t["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]["progVertex"]["m_PlayerSubPrograms"]=[[{}]]
        with self.assertRaises(ValueError):pass_slots(t)
    def test_failed_link_not_pair(self):
        with patch(__name__+".decoded_platforms",return_value=[(4,[b"t"])]),patch(__name__+".records",return_value=[(0,b"t")]),patch(__name__+".linked_program",side_effect=[(b"code",{}),ValueError()]):
            q,u=observe(self.tree())
        self.assertEqual(q["link_states"],{"linked_exact_stage_dxbc":1,"stage_record_unproven":1})
        self.assertEqual(q["route_states"],{"unique_pair_unproven_link":1})

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","handoff","scope","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ARRAY_SOURCE_SHADER_PROGRAM_CENSUS",phase="start",production=False,device=False,XAPK=False,
        shader_program_parity_verified=False,material_runtime_binding_verified=False,gpu_pixel_parity_verified=False,
        original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-array-shader-program-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            actual(a,out)
    except Exception:out["rejection"]="private_failure"
    stage.write(a.out,(json.dumps(out,sort_keys=True,indent=2)+"\n").encode())
    print("GT_ARRAY_SOURCE_SHADER_PROGRAM_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
