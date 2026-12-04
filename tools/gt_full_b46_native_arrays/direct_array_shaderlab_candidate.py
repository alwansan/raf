"""Private original array ShaderLab diagnostic composition, CPU Vulkan only.

Reuse the authenticated direct-source cohort and recovered explicit sampler
state mapping. Compose every exact paired permutation, then compile both
combined entrypoints. Only all-pairs-complete shaders get a private wrapper.
Orphans remain recorded in the private source manifest, never synthesized.
Diagnostic selectors are NOT original engine keyword selection or admission.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers
from scripts.gt_original_921_semantics import restore_vertex_inputs,pin_varying_locations
from scripts.gt_original_921_shaderlab import paired_uniform_layouts,unity_varying_semantics,unity_resource_bindings,combine_stages
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout,routed_stage
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_recover_graphics_programs import command
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_explicit_sampler as sampler
from tools.gt_full_b46_native_arrays import direct_array_resource_diagnostic as diag
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
need=gate.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="OBSERVED_DIRECT_ARRAY_SHADERLAB_COMPOSITION"
ANCHOR="// Original stage programs attach here"
MAX_WRAPPER_BYTES=64*1024*1024
REJECTIONS=frozenset(("original_921_incompatible_shared_uniform_block","original_921_conflicting_shared_uniform_member",
    "original_921_shared_HLSL_declaration_drift","original_921_uniform_in_multiple_buffers","original_921_uniform_incompatible_type",
    "original_921_varying_semantic_location_mismatch","original_921_unmapped_vulkan_location",
    "original_921_unmapped_vertex_input_register","original_921_ambiguous_vertex_input_register",
    "entrypoint_identity","candidate_compile","candidate_spirv_validation","candidate_reflection_entrypoint","candidate_varying_shape"))

def exact_route_pairs(parsed,rows,pairs,packet):
    names=parsed["m_KeywordNames"];by_scope={}
    for v,f in pairs:
        need(v[:2]==f[:2] and v[2]==1 and f[2]==0,"pair_identity")
        vm=json.loads(rows[v][0]);fm=json.loads(rows[f][0])
        ids=vm.get("m_KeywordIndices",[])
        need(type(ids) is list and all(type(i) is int and 0<=i<len(names) for i in ids)
             and len(ids)==len(set(ids)) and ids==fm.get("m_KeywordIndices",[]),"source_keyword_indices")
        enabled=tuple(names[i] for i in sorted(ids));key=(v[:2],enabled)
        need(key not in by_scope,"source_route_duplicate")
        by_scope[key]=(v,f)
    result={};seen=set()
    for p in packet:
        scope=(p["subshader"],p["pass"]);need(scope not in result,"route_pass_duplicate")
        routes=[]
        for r in p["routes"]:
            key=(scope,tuple(r["enabled"]));need(key in by_scope and key not in seen,"route_identity")
            v,f=by_scope[key]
            need(rows[v][2]==r["vs"] and rows[f][2]==r["fs"],"route_program_identity")
            seen.add(key);routes.append((v,f))
        need(routes,"empty_source_route_pass");result[scope]=routes
    need(seen==set(by_scope),"route_coverage")
    return result

def stage_source(parsed,table,rows,key,dirs,cache):
    ident=rows[key][2];hlsl=(dirs[ident]/"private.hlsl").read_text(encoding="utf8")
    common,names,layout=sampler.inputs(parsed,table,key,cache)
    mapping,_,_=sampler.map_resources(hlsl,common,names,layout["resources"])
    buffers=bind_constant_buffers(hlsl,common,names,layout)
    for b in buffers:b["original_named_lanes"]=constant_buffer_lanes(b)
    return sampler.rename(hlsl,mapping),{"source_constant_buffer_layouts":buffers}

def prepare_pair(parsed,table,rows,v,f,dirs,codes,cache):
    stage_rows=[stage_source(parsed,table,rows,key,dirs,cache) for key in (v,f)]
    layouts=paired_uniform_layouts([r[1] for r in stage_rows])
    sources=[]
    for i,(key,label) in enumerate(zip((v,f),("vs","fs"),strict=True)):
        source=rebind_constant_buffers(stage_rows[i][0],layouts[i])
        if label=="vs":source,_=restore_vertex_inputs(source,codes[rows[key][2]])
        source=unity_varying_semantics(pin_varying_locations(source,key[2]))
        source,n=re.subn(r"\bmain(?=\s*\()",f"gt_{label}_main",source)
        need(n==1,"entrypoint_identity")
        sources.append(unity_resource_bindings(source,label))
    return combine_stages(*sources)

def interface(reflection,side):
    rows=reflection.get(side,[]);need(type(rows) is list,"candidate_varying_shape")
    result={}
    for row in rows:
        loc=row.get("location");typ=row.get("type")
        need(type(loc) is int and loc>=0 and type(typ) is str and loc not in result,"candidate_varying_shape")
        result[loc]=typ
    return result

def verify_pair(code,root):
    with tempfile.TemporaryDirectory(prefix="combined-route-",dir=root) as tmp:
        p=Path(tmp);source=p/"combined.hlsl";source.write_text(code,encoding="utf8")
        interfaces=[]
        for suffix,macro,entry,side in (("vert","VERTEX","gt_vs_main","outputs"),("frag","FRAGMENT","gt_fs_main","inputs")):
            binary=p/(suffix+".spv")
            need(command(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entry,
                "-DSHADER_STAGE_"+macro+"=1","-o",str(binary),str(source)]),"candidate_compile")
            need(command(["spirv-val","--target-env","vulkan1.1",str(binary)]),"candidate_spirv_validation")
            r=read_reflection(binary)
            need([x.get("name") for x in r.get("entryPoints",[])]==[entry],"candidate_reflection_entrypoint")
            interfaces.append(interface(r,side))
        return len(interfaces[1]),all(interfaces[0].get(k)==v for k,v in interfaces[1].items())

def selector_block(index,codes):
    need(type(index) is int and index>=0 and 0<len(codes)<=1024 and all(type(c) is str and c.strip() for c in codes),"diagnostic_selector_scope")
    names=[f"GT_ARRAY_DIAG_P{index}_V{i}" for i in range(1,len(codes))]
    clauses=[{"enabled":[names[i-1]] if i else [],"program":i} for i in range(len(codes))]
    router=routed_stage(clauses,names,dict(enumerate(codes)))
    pragmas=["#pragma multi_compile __ "+" ".join(names)] if names else []
    # For a single route, no invalid selector combinations exist. Do not emit
    # #if 1/#else branches as proof of original runtime selection.
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma only_renderers vulkan",
        "#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",
        *pragmas,router,"ENDHLSL"])

def wrap(layout,pass_codes):
    blocks=layout.split(ANCHOR)
    need(len(blocks)==len(pass_codes)+1,"layout_anchor_population")
    text=blocks[0]
    for i,codes in enumerate(pass_codes):text+=selector_block(i,codes)+blocks[i+1]
    need(len(text.encode("utf8"))<=MAX_WRAPPER_BYTES,"wrapper_budget")
    q=pass_coverage(text)
    need(q["subshader_pass_counts"]==[len(pass_codes)] and q["all_passes_programmed"]
         and q["passes_with_complete_program"]==len(pass_codes),"wrapper_pass_coverage")
    return text

def prepare_shader(c,dirs,codes,root):
    parsed,table,rows,pairs,consumers,npass,nsub=c
    need(nsub==1 and all(p["m_Type"]==0 for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]),"source_normal_pass_scope")
    pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
    packet,_=keyword_routes(parsed,pairlist,orphans,passes)
    exact=exact_route_pairs(parsed,rows,pairs,packet)
    need(list(exact)==[(0,i) for i in range(npass)] and sum(map(len,exact.values()))==len(pairs),"source_pass_routes")
    layout,_=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),
        allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    # Keep source-derived packet private, including all unmatched VS rows.
    manifest={"schema":1,"original_shader_ParsedForm_full_private":parsed,"original_passes":passes,
              "paired":pairlist,"unpaired":orphans,"keyword_routes":packet}
    (root/"original-private-candidate-manifest.json").write_text(json.dumps(manifest),encoding="utf8")
    stages=Counter();pairs_state=Counter();detail=Counter();cache={};all_codes=[]
    for scope,route_pairs in exact.items():
        compiled=[]
        for v,f in route_pairs:
            try:
                text=prepare_pair(parsed,table,rows,v,f,dirs,codes,cache)
                stages["combined_pair_composed"]+=1
            except Exception as exc:
                reason=diag.error_category(exc,REJECTIONS);pairs_state["composition_unproven"]+=1;detail[reason]+=1;continue
            try:
                n,matched=verify_pair(text,root)
                stages["both_combined_entrypoints_vulkan_valid"]+=1
                stages["reflected_combined_fragment_inputs"]+=n
                if matched:pairs_state["both_entries_and_varyings_verified"]+=1
                else:pairs_state["combined_varying_location_unproven"]+=1
                # Retain source text even when CPU reflected varying locations
                # drift after stripping explicit Vulkan attributes; never
                # classify it as admitted. A full wrapper requires all pairs.
                if matched:compiled.append(text)
            except Exception as exc:
                reason=diag.error_category(exc,REJECTIONS);pairs_state["combined_entrypoint_unproven"]+=1;detail[reason]+=1
        all_codes.append(compiled)
    need(sum(pairs_state.values())==len(pairs),"pair_result_partition")
    result="all_pairs_complete"
    if pairs_state["both_entries_and_varyings_verified"]==len(pairs):
        try:
            text=wrap(layout,all_codes)
            (root/"private-diagnostic.shader").write_text(text,encoding="utf8")
            stages["private_wrapper_passes"]+=npass;stages["private_wrapper_routes"]+=len(pairs)
            result="private_diagnostic_wrapper_complete"
        except Exception:result="private_wrapper_unproven"
    else:result="pair_composition_or_validation_unproven"
    return result,stages,pairs_state,detail,len(orphans)

def actual(a,out):
    prior=json.loads((BASE/"direct-array-explicit-sampler-actual-47365914427.json").read_text());q=prior["observed"]
    gpu=json.loads((BASE/"inline-array-sampler-gpu-actual-47367627765.json").read_text())
    need(prior["actual_run"]==47365914427 and prior["conclusion"]=="success"
         and q["all_affected_stages_verified"] is q["all_pairs_verified"] is True
         and q["explicit_packed_sampler_state_word_counts"]=={"84":168,"85":576}
         and gpu["actual_run"]==47367627765 and gpu["conclusion"]=="success" and gpu["total_channels"]==1024
         and gpu["observed"]["status"]=="PASS_AUTHORED_GRAPHICS_INLINE_ARRAY_SAMPLERS","prior_evidence")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="stage_original_owners"
    with tempfile.TemporaryDirectory(prefix="gt-direct-array-compose-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source";acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="rejoin_direct_source_cohort"
        cohort,codes=abi.load_cohort(source,known)
        out["phase"]="regenerate_private_prerequisites"
        dirs=abi.regenerate(codes,root/"programs")
        out["private_program_prerequisites_regenerated"]=450
        out["phase"]="compose_original_pair_candidates"
        stage_counts=Counter();pair_counts=Counter();errors=Counter();shaders=Counter();weighted=Counter();orphan_total=0
        for i,(_,c) in enumerate(sorted(cohort.items())):
            folder=root/("candidate-%02d"%i);folder.mkdir(mode=0o700)
            result,steps,pairs,detail,orphans=prepare_shader(c,dirs,codes,folder)
            stage_counts.update(steps);pair_counts.update(pairs);errors.update(detail);shaders[result]+=1;weighted[result]+=c[4];orphan_total+=orphans
        need(sum(pair_counts.values())==401 and sum(shaders.values())==5 and sum(weighted.values())==28 and orphan_total==72,"candidate_population")
        out.update(pair_candidate_states=dict(pair_counts),candidate_step_counts=dict(stage_counts),
            safe_rejection_categories=dict(errors),shader_candidate_states=dict(shaders),weighted_array_slot_candidate_states=dict(weighted),
            private_unpaired_vertex_records_preserved=orphan_total,all_original_pairs_combined_verified=pair_counts["both_entries_and_varyings_verified"]==401,
            all_private_diagnostic_wrappers_complete=shaders["private_diagnostic_wrapper_complete"]==5)
        out["phase"]="source_rehash"
        need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def pair_fixture(self):
        v=(0,0,1,0,0);f=(0,0,0,0,0);m=json.dumps({"m_KeywordIndices":[0]})
        rows={v:(m,"{}",(1,"v")),f:(m,"{}",(0,"f"))}
        return v,f,rows,[{"subshader":0,"pass":0,"routes":[{"enabled":["A"],"vs":(1,"v"),"fs":(0,"f")}]}]
    def test_exact_route(self):
        v,f,rows,packet=self.pair_fixture()
        self.assertEqual(exact_route_pairs({"m_KeywordNames":["A"]},rows,[(v,f)],packet),{(0,0):[(v,f)]})
    def test_wrong_program(self):
        v,f,rows,packet=self.pair_fixture();packet[0]["routes"][0]["vs"]=(1,"wrong")
        with self.assertRaisesRegex(ValueError,"route_program_identity"):exact_route_pairs({"m_KeywordNames":["A"]},rows,[(v,f)],packet)
    def test_missing_route(self):
        v,f,rows,packet=self.pair_fixture()
        with self.assertRaisesRegex(ValueError,"route_coverage"):exact_route_pairs({"m_KeywordNames":["A"]},rows,[(v,f)],[])
    def test_duplicate_route(self):
        v,f,rows,packet=self.pair_fixture();packet[0]["routes"]*=2
        with self.assertRaisesRegex(ValueError,"route_identity"):exact_route_pairs({"m_KeywordNames":["A"]},rows,[(v,f)],packet)
    def test_private_selectors(self):
        q=selector_block(2,["float a;","float b;","float c;"])
        self.assertIn("#pragma multi_compile __ GT_ARRAY_DIAG_P2_V1 GT_ARRAY_DIAG_P2_V2",q)
        self.assertIn("#error Unmapped_original_keyword_set",q)
        self.assertIn("defined(GT_ARRAY_DIAG_P2_V1) && !defined(GT_ARRAY_DIAG_P2_V2)",q)
    def test_single_selector(self):
        q=selector_block(0,["float a;"])
        self.assertNotIn("#pragma multi_compile",q)
    def test_wrapper(self):
        q=wrap('Shader "Authored" { SubShader { Pass {\n'+ANCHOR+'\n} } }',[["float a;"]])
        self.assertTrue(pass_coverage(q)["all_passes_programmed"])
    def test_wrong_anchor_count(self):
        with self.assertRaisesRegex(ValueError,"layout_anchor_population"):wrap("no anchor",[["float a;"]])
    def test_duplicate_reflection_location(self):
        with self.assertRaisesRegex(ValueError,"candidate_varying_shape"):interface({"inputs":[{"location":0,"type":"vec4"},{"location":0,"type":"vec4"}]},"inputs")

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_DIRECT_ARRAY_SHADERLAB_COMPOSITION",phase="start",assetripper_used=False,nuget_used=False,
        same_export_rejoin=False,private_diagnostic_selectors_only=True,original_runtime_keyword_selection_verified=False,
        original_shader_runtime_verified=False,unity=False,shaderlab_installed=False,production=False,device=False,XAPK=False,
        original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-direct-array-compose-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_SHADERLAB_COMPOSITION "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
