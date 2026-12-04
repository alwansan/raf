"""Original-source orphan candidate witness; no original FS selection assertion.

Inventory every D3D11 entry, preserve exact original occurrence and parameter
identity; only the public VERTEXLIGHT_ON strict subset relation is eligible
for a private projected compilation. Test each new candidate through the
already calibrated reversible binary location witness. Never relabel an
original fragment record, install a wrapper, or export source identifiers.
"""
import argparse,contextlib,hashlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.gt_original_921_semantics import verify_varyings
from scripts.probe_original_compute_containers import scan_blob
from scripts.run_original_dxbc_translation_probe import version_tokens
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import direct_array_keyword_structure as structure
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
need=gate.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="OBSERVED_ORIGINAL_ARRAY_ORPHAN_CANDIDATE_WITNESS"

# The historical eight-route inventory uses the same exact scanner and
# version-token identity. Keep the source-only dependency boundary narrow.
PUBLIC_ENGINE_BITS=frozenset(("DIRECTIONAL","LIGHTPROBE_SH","LIGHTMAP_ON","DIRLIGHTMAP_COMBINED","DYNAMICLIGHTMAP_ON","INSTANCING_ON","VERTEXLIGHT_ON","SHADOWS_SCREEN","SHADOWS_SHADOWMASK","LIGHTMAP_SHADOW_MIXING","FOG_LINEAR","FOG_EXP","FOG_EXP2"))
def references(pairs,orphans):
    variants=[p[r] for p in pairs for r in ("vs","fs")]+[o["variant"] for o in orphans]
    return {v["original_variant_metadata"]["m_BlobIndex"] for v in variants}
def inventory(table,referenced):
    all_programs=set();unlinked=set();entries=Counter();unlinked_entries=Counter();mixed=0
    for i,(_,raw) in enumerate(table):
        hits=scan_blob(raw)["valid_dxbc_containers"]
        if len(hits)>1:mixed+=1
        for h in hits:
            off=h["offset_in_original_object"];data=raw[off:off+h["bytes"]]
            v=version_tokens(data);need(len(v)==1,"raw_program_stage")
            stage=v[0]["shader_stage_code"];ident=(stage,hashlib.sha256(data).hexdigest())
            all_programs.add(ident);entries[stage]+=1
            if i not in referenced:unlinked.add(ident);unlinked_entries[stage]+=1
    return all_programs,unlinked,dict(entries),dict(unlinked_entries),mixed

def project(o,group,meta,names):
    om=meta(o);active=structure.indices(om)
    rows=[]
    for v,f in group:
        vm,fm=meta(v),meta(f)
        if v[:2]!=o[:2] or f[:2]!=o[:2] or v[3]!=o[3] or f[3]!=o[3]:continue
        if vm.get("m_ShaderHardwareTier")!=om.get("m_ShaderHardwareTier") or fm.get("m_ShaderHardwareTier")!=om.get("m_ShaderHardwareTier"):continue
        vk,fk=structure.indices(vm),structure.indices(fm)
        need(vk==fk,"original_pair_keyword_identity")
        if vk<active and len(active-vk)==1:rows.append((v,f,active-vk))
    if len(rows)!=1:return "one_bit_projection_unproven",None,None,None
    v,f,delta=rows[0];need(all(i<len(names) for i in delta),"keyword_index")
    bit=names[next(iter(delta))]
    if bit!="VERTEXLIGHT_ON":return "non_vertexlight_projection_unproved",None,None,bit
    return "vertexlight_projection_candidate",v,f,bit

def exact_candidate(parsed,table,rows,o,v,f,dirs,codes,cache,root):
    code=lambda k:codes[rows[k][2]]
    need(verify_varyings(code(o),code(f))>=0,"signature")
    _,src,original=ab.pair_sources(parsed,table,rows,o,f,dirs,codes,cache)
    _,base,base_original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
    # Both bodies preserve authentic source stage occurrences and original
    # metadata; the comparison arm is not an inferred original fragment.
    state,c=pin.witness(src,original,root)
    c["projected_combined_source_equal_to_paired"]+=int(src==base)
    c["projected_combined_source_different_from_paired"]+=int(src!=base)
    c["projected_original_fragment_pin_set_equal"]+=int(original[1]==base_original[1])
    need(original[1]==base_original[1],"projected_fragment_interface_drift")
    return state,c

def actual(a,out):
    p=json.loads((BASE/"direct-array-keyword-structure-actual-47384250883.json").read_text())
    q=p["observed"]
    need(p["actual_run"]==47384250883 and p["conclusion"]=="success"
         and q["orphan_projection_counts"]["one_bit_unique"]==72
         and q["orphan_projection_counts"]["compatible_unique"]==72
         and q["orphan_projection_counts"]["exact_vertex_unique"]==36,"prior_projection_census")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="source_acquisition"
    with tempfile.TemporaryDirectory(prefix="gt-array-orphan-candidate-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source";acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="source_cohort";cohort,codes=abi.load_cohort(source,known)
        out["phase"]="raw_D3D11_inventory";raw_counts=Counter();raw_stage=Counter();unlinked_stage=Counter();scope=Counter()
        for _,(parsed,table,rows,pairs,consumers,npass,nsub) in sorted(cohort.items()):
            pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
            ref=references(pairlist,orphans)
            all_programs,unlinked,entries,unlinked_entries,mixed=inventory(table,ref)
            linked={r[2] for r in rows.values()}
            need(linked<=all_programs,"raw_inventory_missing_referenced_program")
            new=unlinked-linked
            raw_counts.update(records=len(table),referenced_entries=len(ref),shader_distinct_raw_programs=len(all_programs),
                shader_distinct_linked_programs=len(linked),shader_distinct_unlinked_fragment_programs=sum(s==0 for s,h in new),
                shader_distinct_unlinked_vertex_programs=sum(s==1 for s,h in new),multi_program_records=mixed)
            raw_stage.update({str(k):v for k,v in entries.items()})
            unlinked_stage.update({str(k):v for k,v in unlinked_entries.items()})
            scope.update(shaders=1,passes=npass,paired_routes=len(pairs),unpaired_vertex=len(orphans),weighted_slots=consumers)
        need(scope=={"shaders":5,"passes":20,"paired_routes":401,"unpaired_vertex":72,"weighted_slots":28},"source_scope")
        out.update(source_scope=dict(scope),raw_table_counts=dict(raw_counts),raw_program_entries_by_stage=dict(raw_stage),raw_unlinked_entries_by_stage=dict(unlinked_stage))
        out["phase"]="regenerate_original_prerequisites";dirs=abi.regenerate(codes,root/"programs")
        out["phase"]="projected_candidate_compile";states=Counter();counts=Counter();public_bits=Counter();identity=Counter();shaders=Counter();weighted=Counter()
        for _,(parsed,table,rows,pairs,consumers,npass,nsub) in sorted(cohort.items()):
            pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
            packet,_=keyword_routes(parsed,pairlist,orphans,passes)
            groups=candidate.exact_route_pairs(parsed,rows,pairs,packet)
            used={k for pair in pairs for k in pair};os=[k for k in rows if k not in used]
            need(len(os)==len(orphans) and all(o[2]==1 for o in os),"orphan_scope")
            meta=lambda k:json.loads(rows[k][0]);params={};cache={};local=Counter()
            param=lambda k:structure.param_identity(parsed,table,k,params)
            for o in os:
                status,v,f,bit=project(o,groups[o[:2]],meta,parsed["m_KeywordNames"])
                if bit:public_bits[bit if bit in PUBLIC_ENGINE_BITS else "other_private_keyword"]+=1
                if status=="vertexlight_projection_candidate":
                    same_code=rows[o][2]==rows[v][2];same_params=param(o)==param(v)
                    identity["equal_code_equal_parameters" if same_code and same_params else "different_code_equal_parameters" if same_params else "equal_code_different_parameters" if same_code else "different_code_different_parameters"]+=1
                    try:
                        status,c=exact_candidate(parsed,table,rows,o,v,f,dirs,codes,cache,root);counts.update(c)
                        if status=="exact_binary_location_pair_verified" and same_code and same_params:
                            counts["identical_vertex_parameter_projected_source_witnesses"]+=int(c["projected_combined_source_equal_to_paired"]==1)
                    except Exception:status="projected_private_compile_or_abi_unproven"
                local[status]+=1
            states.update(local)
            label="all_projected_candidate_pairs_verified" if local["exact_binary_location_pair_verified"]==len(os) else "projected_candidates_unproven"
            shaders[label]+=1;weighted[label]+=consumers
        need(sum(states.values())==72 and sum(shaders.values())==5 and sum(weighted.values())==28,"projection_partition")
        out.update(projected_candidate_states=dict(states),projected_candidate_counts=dict(counts),
                   removed_public_engine_bit_counts=dict(public_bits),projected_vertex_identity_counts=dict(identity),
                   shader_projected_candidate_states=dict(shaders),weighted_slot_projected_candidate_states=dict(weighted),
                   all_projected_candidates_verified=states["exact_binary_location_pair_verified"]==72)
        out["phase"]="source_rehash";need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def fixture(self,bit="VERTEXLIGHT_ON",bucket=None):
        o=(0,0,1,bucket,2);v=(0,0,1,bucket,0);f=(0,0,0,bucket,0)
        meta={o:{"m_KeywordIndices":[0,1],"m_ShaderHardwareTier":0},v:{"m_KeywordIndices":[0],"m_ShaderHardwareTier":0},f:{"m_KeywordIndices":[0],"m_ShaderHardwareTier":0}}
        return o,v,f,meta,["DIRECTIONAL",bit]
    def test_vertexlight(self):
        o,v,f,m,n=self.fixture()
        self.assertEqual(project(o,[(v,f)],m.__getitem__,n),("vertexlight_projection_candidate",v,f,"VERTEXLIGHT_ON"))
    def test_unknown(self):
        o,v,f,m,n=self.fixture("PRIVATE")
        self.assertEqual(project(o,[(v,f)],m.__getitem__,n)[0],"non_vertexlight_projection_unproved")
    def test_tier_mismatch(self):
        o,v,f,m,n=self.fixture();m[f]["m_ShaderHardwareTier"]=1
        self.assertEqual(project(o,[(v,f)],m.__getitem__,n)[0],"one_bit_projection_unproven")
    def test_ambiguous(self):
        o,v,f,m,n=self.fixture()
        self.assertEqual(project(o,[(v,f),(v,f)],m.__getitem__,n)[0],"one_bit_projection_unproven")
    def test_fs_metadata_mismatch(self):
        o,v,f,m,n=self.fixture();m[f]["m_KeywordIndices"]=[]
        with self.assertRaisesRegex(ValueError,"original_pair_keyword_identity"):project(o,[(v,f)],m.__getitem__,n)
    def test_no_subset(self):
        o,v,f,m,n=self.fixture();m[o]["m_KeywordIndices"]=[1]
        self.assertEqual(project(o,[(v,f)],m.__getitem__,n)[0],"one_bit_projection_unproven")
def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_ORPHAN_CANDIDATE_WITNESS",phase="start",original_payload_exported=False,
             original_missing_fragment_program_recovered=False,original_stage_sharing_verified=False,original_runtime_keyword_selection_verified=False,
             same_export_rejoin=False,unity=False,production=False,device=False,XAPK=False)
    try:
        with (a.out.parent/"gt-array-orphan-candidate-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_contract_unproven"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_ORPHAN_CANDIDATE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
