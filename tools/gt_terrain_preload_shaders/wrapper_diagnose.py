"""Private first-failure localization for each of the 17 original passes.

Retain the previous exact admission criteria. A failed pass does not block
diagnosis of its later siblings. Only fixed phase/category counts leave the
runner; never serialize exceptions, compiler logs, source names or shader text.
"""
import argparse,contextlib,json,os,re,subprocess,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import wrappers as w

t,gap,r,seq,a,need=w.t,w.gap,w.r,w.seq,w.a,w.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-wrappers-actual-47040933087.json"
RECEIPT_SHA="d64ce0c35dee987e61d3e89b56512db72fd10b4f"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_WRAPPER_FIRST_FAILURES"
PHASES=("parameter_binding","bound_record_contract","shared_buffer_layout","vertex_stage_source",
        "fragment_stage_source","combine_declarations","vertex_compile","vertex_validate",
        "vertex_reflection","vertex_offsets","fragment_compile","fragment_validate",
        "fragment_reflection","fragment_offsets","pair_interface","program_block")
OK="pass_candidate_compiled"
GROUPS={
    "parameter_index":("invalid_original_parameter_blob_index",),
    "parameter_record_schema":("Invalid original Shader parameter record bytes","Truncated original parameter record integer",
        "Truncated original unsigned parameter field","Original parameter array count out of bounds",
        "Truncated original shader parameter string","Original parameter string padding drift",
        "Original Shader parameter record has trailing bytes","Unsupported original parameter serializer version",
        "Original nonempty constant buffer declares zero size","Original numeric parameter schema inconsistent",
        "Original struct parameter geometry invalid","Original struct member schema invalid",
        "Unrecognized original Shader resource binding type","Original texture dimension metadata invalid"),
    "resource_slot_mapping":("resource_source_not_text","duplicate_translated_resource_symbol",
        "unsupported_texture_sampler_declaration_or_register_space","resource_register_class_mismatch",
        "duplicate_translated_resource_symbol_or_slot","invalid_or_duplicate_original_texture_slot",
        "original_texture_name_index_missing","original_texture_or_sampler_slot_missing",
        "original_texture_or_sampler_binding_ambiguous","original_resource_symbol_collision",
        "duplicate_original_resource_slot","unresolved_original_resource_name"),
    "resource_rebind_compile_or_identity":("original_resource_rebound_compile_failed","original_resource_rebound_spirv_invalid",
        "original_resource_spirv_normalization_failed","original_resource_rebound_changed_spirv"),
    "constant_buffer_layout":("ambiguous_original_constant_buffer_metadata","duplicate_original_constant_buffer_slot",
        "conflicting_original_constant_buffer_binding","unresolved_original_constant_buffer_slot",
        "original_constant_buffer_layout_or_span_unresolved","shared_original_struct_layout_not_decoded",
        "original_constant_buffer_member_offset_outside_layout","original_constant_buffer_struct_outside_layout",
        "unsupported_translated_constant_buffer_declaration","unsupported_original_constant_buffer_member_shape",
        "misaligned_original_constant_buffer_member","original_constant_buffer_vector_crosses_register",
        "original_constant_buffer_lane_conflict"),
    "constant_buffer_access":("unsupported_original_constant_buffer_access","unused_original_constant_buffer_layout",
        "invalid_original_uniform_identifier","invalid_original_buffer_identifier",
        "original_array_padding_source_full_vector_read_unproven","original_array_padding_source_swizzle_unverifiable",
        "original_array_padding_source_constant_reserved_component_read","original_array_padding_dynamic_read_not_proven",
        "original_array_padding_unparsed_raw_read","unverified_original_typed_padding_zero_optin"),
    "constant_buffer_compile":("named_constant_buffer_candidate_compile_failed","named_constant_buffer_candidate_spirv_invalid",
        "named_constant_buffer_reflection_failed","source_declared_cb_block_usage_unverifiable",
        "ambiguous_original_raw_cb_usage_proof","untrusted_original_cb_reflection_shape"),
    "constant_buffer_reflected_layout":("named_constant_buffer_descriptor_collision","named_constant_buffer_offset_mismatch",
        "named_constant_buffer_array_count_mismatch","named_constant_buffer_matrix_stride_mismatch",
        "named_constant_buffer_struct_stride_mismatch","named_constant_buffer_array_stride_mismatch",
        "named_constant_buffer_source_name_at_wrong_descriptor","named_constant_buffer_source_block_not_reflected",
        "named_constant_buffer_source_block_name_changed"),
    "vertex_mesh_semantics":("original_921_missing_translated_vertex_input","original_921_ambiguous_vertex_input_register",
        "original_921_unmapped_vertex_input_register","original_921_mesh_input_candidate_compile_failed",
        "original_921_mesh_input_candidate_spirv_invalid"),
    "varying_semantics":("original_921_vertex_fragment_varying_mismatch","original_921_missing_translated_varying_interface",
        "original_921_ambiguous_varying_register","original_921_duplicate_varying_location",
        "original_921_unmapped_varying_location","original_921_varying_candidate_compile_failed",
        "original_921_varying_candidate_spirv_invalid","original_921_duplicate_reflected_varying",
        "original_921_vulkan_varying_type_or_location_mismatch","original_921_varying_semantic_location_mismatch",
        "original_921_unmapped_vulkan_location"),
    "shared_buffer_span_or_struct":("original_921_incompatible_shared_uniform_block",),
    "shared_buffer_member_conflict":("original_921_conflicting_shared_uniform_member","original_921_duplicate_uniform_offset"),
    "shared_declaration_conflict":("original_921_shared_HLSL_declaration_drift","original_921_uniform_in_multiple_buffers",
        "original_921_uniform_incompatible_type"),
    "bounded_contract":("preload_shader_source_contract",),
}
ERRORS={value:key for key,values in GROUPS.items() for value in values}
COMPILE_PATTERNS=(
    ("duplicate_definition",r"redefinition|already defined|already has a body|duplicate"),
    ("missing_symbol",r"undeclared identifier|unknown variable|unknown identifier|no matching overloaded function"),
    ("entrypoint",r"entry point not found|entry point.*not found|missing entry point"),
    ("syntax_or_type",r"syntax error|parse error|cannot convert|type mismatch|expected"),
    ("binding_or_register",r"overlapping register|binding.*conflict|register.*overlap"),
)
CATEGORIES=set(GROUPS)|{"unknown_value_error","missing_field","type_error","index_error",
    "io_error","unknown_exception","tool_timeout","tool_error_other","tool_invalid_binary"}|{k for k,_ in COMPILE_PATTERNS}
class FixedFailure(Exception):
    def __init__(self,category):
        need(category in CATEGORIES);self.category=category

def classify(exc):
    if isinstance(exc,FixedFailure):return exc.category
    if type(exc) is ValueError:
        arg=exc.args[0] if len(exc.args)==1 else None
        return ERRORS.get(arg,"unknown_value_error") if type(arg) is str else "unknown_value_error"
    if type(exc) is KeyError:return "missing_field"
    if type(exc) is TypeError:return "type_error"
    if type(exc) is IndexError:return "index_error"
    if isinstance(exc,OSError):return "io_error"
    return "unknown_exception"

def compile_category(raw):
    if type(raw) is not bytes or len(raw)>1024*1024:return "tool_error_other"
    text=raw.decode("utf-8",errors="replace").lower()
    for category,pattern in COMPILE_PATTERNS:
        if re.search(pattern,text):return category
    return "tool_error_other"

def run_tool(argv,compiler=False):
    try:
        out=subprocess.run(argv,capture_output=True,timeout=30,check=False)
    except subprocess.TimeoutExpired:raise FixedFailure("tool_timeout") from None
    if out.returncode!=0:
        raise FixedFailure(compile_category(out.stdout+b"\n"+out.stderr) if compiler else "tool_invalid_binary")

def retained():
    plan=w.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47040933087 and h["job"]==144028784421 and h["conclusion"]=="success"
        and h["new_controls_passed"]==10 and q["status"]==w.PASS
        and q["source_shader_documents"]==10 and q["source_passes"]==17
        and q["source_render_state_and_keyword_layout_passes"]==17
        and q["source_authored_properties_serialized"]==44
        and q["source_parameter_bound_stages"]==28 and q["source_bound_candidates"]==0
        and q["shader_candidate_states"]=={"combined_pass_compile_and_interface":7,"parameter_resource_mesh_binding":3}
        and q["source_pass_weighted_shader_states"]=={"combined_pass_compile_and_interface":14,"parameter_resource_mesh_binding":3}
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["shader_program_parity_proven"] is False)
    return plan

def diagnose_pass(pair,passes,table,private,program_dirs):
    phase="parameter_binding";bound=entries=0
    try:
        b=w.stage_parameter_records([pair],[],passes,table,private,program_dirs)
        need(b["original_variant_stages_with_parameter_records"]==2
            and b["named_constant_buffer_candidate_stages_vulkan11_valid"]==2
            and b["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==2
            and b["vertex_variants_with_verified_mesh_inputs"]==1)
        bound=2
        phase="bound_record_contract"
        rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(rows)==2 and [v["stage"] for v in rows]==[1,0]
             and all((v["subshader"],v["pass"])==(pair["subshader"],pair["pass"]) for v in rows))
        phase="shared_buffer_layout"
        layouts=w.paired_uniform_layouts(rows)
        vs,fs=private/"bound-stage-000",private/"bound-stage-001"
        phase="vertex_stage_source";v=w.stage_source(private,vs,pair,program_dirs,layouts,0)
        phase="fragment_stage_source";f=w.stage_source(private,fs,pair,program_dirs,layouts,1)
        phase="combine_declarations";source=w.combine_stages(v,f)
        hlsl=private/"combined.hlsl";hlsl.write_text(source,encoding="utf-8")
        reflected=[]
        for i,(stage,suffix,macro,entry,label) in enumerate(
                (("vs","vert","VERTEX","gt_vs_main","vertex"),("fs","frag","FRAGMENT","gt_fs_main","fragment"))):
            binary=private/(stage+"-combined.spv")
            phase=label+"_compile"
            run_tool(["glslangValidator","-V","-D","--target-env","vulkan1.1",
                "--auto-map-bindings","-S",suffix,"-e",entry,"-DSHADER_STAGE_"+macro+"=1",
                "-o",str(binary),str(hlsl)],compiler=True)
            phase=label+"_validate"
            run_tool(["spirv-val","--target-env","vulkan1.1",str(binary)])
            phase=label+"_reflection"
            data=w.read_reflection(binary)
            need([v["name"] for v in data["entryPoints"]]==[entry])
            phase=label+"_offsets";w.offsets(data,layouts[i],stage)
            reflected.append(data);entries+=1
        phase="pair_interface"
        w.compare_interfaces(*reflected,w.read_reflection(vs/"varying-bound.spv"),
            w.read_reflection(fs/"varying-bound.spv"),w.read_reflection(vs/"mesh-input-bound.spv"))
        phase="program_block";block=w.program_block(source)
        return (OK,"none",bound,entries),block
    except Exception as exc:
        return (phase,classify(exc),bound,entries),None

def summarize(groups):
    need(len(groups)==10 and sum(len(p) for p,_,_ in groups)==17)
    phases=Counter();categories=Counter();joint=Counter();shaders=Counter();weighted=Counter()
    bound=entries=0
    for passes,state,properties in groups:
        need(type(properties) is int and properties>=0 and passes)
        need(state in ("all_passes_candidate_compiled","pass_blocked","wrapper_attachment_blocked"))
        all_passes=True
        for phase,reason,b,e in passes:
            need(phase in PHASES or phase==OK)
            need((reason=="none")==(phase==OK))
            need(reason=="none" or reason in CATEGORIES)
            need(b in (0,2) and 0<=e<=2 and (b==2 or e==0))
            if phase==OK:need(b==e==2)
            else:all_passes=False
            phases[phase]+=1;categories[reason]+=1;joint[(phase,reason)]+=1
            bound+=b;entries+=e
        need(all_passes==(state!="pass_blocked"))
        shaders[state]+=1;weighted[state]+=len(passes)
    need(sum(phases.values())==sum(categories.values())==17 and sum(shaders.values())==10
        and sum(p for _,_,p in groups)==44)
    return dict(source_shader_documents=10,source_passes=17,source_authored_properties_serialized=44,
        original_pass_first_failure_phases=dict(phases),original_pass_first_failure_categories=dict(categories),
        pass_phase_category_counts=[dict(phase=p,category=c,count=n) for (p,c),n in sorted(joint.items())],
        independently_bound_stages=bound,validated_entrypoints_before_first_failure=entries,
        independently_compiled_interface_checked_passes=phases[OK],shader_candidate_states=dict(shaders),
        source_pass_weighted_shader_states=dict(weighted),source_bound_candidates=shaders["all_passes_candidate_compiled"],
        passes_in_complete_candidates=weighted["all_passes_candidate_compiled"],
        no_admission_relaxation=True,shader_program_parity_proven=False)

def provider_path(source):
    # Match the authenticated checkout and the successful wrapper/translation readers.
    path=source/"Raft"/"Raft_Data"/seq.PROVIDER
    need(path.is_file())
    return path

def compare(args,q):
    import UnityPy
    counts,rows,catalog,_=retained()
    pin=rows[seq.PROVIDER];subset={seq.PROVIDER:pin}
    a.ex.verify_original(args.source,subset)
    try:
        q["phase"]="private_source_selection"
        codes={};trees=[];weights=Counter()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            env=UnityPy.load(str(provider_path(args.source)))
            anchor=r.local_anchor(seq.observe(env,seq.PROVIDER,catalog,counts[seq.PROVIDER]))
            need(len(anchor)==10)
            for ident in anchor:
                obj=env.file.objects.get(ident)
                need(obj is not None and seq.d.prior.native_id(obj,ident,seq.a.TARGET))
                tree=obj.read_typetree(check_read=True);local={};pairs,weight=t.collect(tree,local)
                need(all(len(v)==len(f)==1 for v,f in pairs))
                for k,code in local.items():
                    need(k not in codes or codes[k]==code);codes[k]=code
                trees.append((tree,(len(pairs),len(local))));weights.update(weight)
            del env
        need(len(codes)==27 and sum(weights.values())==34 and sum(n for _,(n,_) in trees)==17)
        q["phase"]="private_stage_regeneration"
        with tempfile.TemporaryDirectory(prefix="gt-terrain-private-first-failure-") as tmp:
            private=Path(tmp);program_dirs={}
            for i,(k,code) in enumerate(sorted(codes.items())):
                folder=private/f"program-{i:03d}";folder.mkdir(mode=0o700)
                result=w.translate(code,k[0],folder)
                need(result.get("dxbc_sha256")==k[1].hex() and result.get("stage")==k[0]
                    and t.result_state(result)=="roundtrip_vulkan11_valid")
                program_dirs[(k[0],k[1].hex())]=folder
            q["distinct_private_programs_staged"]=27
            q["phase"]="independent_original_pass_diagnosis"
            groups=[]
            with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                for si,(tree,(npass,ndistinct)) in enumerate(trees):
                    parsed=tree["m_ParsedForm"]
                    tables=[gap.records(s) for p,s in gap.decoded_platforms(tree) if p==4]
                    need(len(tables)==1)
                    pairs,orphans,passes,distinct=w.enumerate_all(parsed,tables[0],variants=gap.stage_variants,
                        permutation=w.variant_key,linker=gap.linked_program,topology=(npass,npass,0,ndistinct))
                    need(not orphans and all(k in program_dirs for k in distinct))
                    routes,_=w.keyword_routes(parsed,pairs,orphans,passes);w.one_empty_route(routes,passes)
                    layout,props=w.shaderlab_layout(parsed,passes,
                        expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),
                        allow_next23b_texture_hdr_flags=True)
                    need(props["original_render_states_serialized"]==npass)
                    folder=private/f"shader-{si:03d}";folder.mkdir(mode=0o700)
                    results=[];blocks=[]
                    for i,pair in enumerate(pairs):
                        p=folder/f"pass-{i:03d}";p.mkdir(mode=0o700)
                        result,block=diagnose_pass(pair,passes,tables[0],p,program_dirs)
                        results.append(result)
                        if block is not None:blocks.append(block)
                    state="pass_blocked"
                    if len(blocks)==npass:
                        try:
                            text=w.attach(layout,blocks)
                            target=folder/"candidate.shader";target.write_text(text,encoding="utf-8")
                            need(target.read_text(encoding="utf-8")==text)
                            state="all_passes_candidate_compiled"
                        except Exception:state="wrapper_attachment_blocked"
                    groups.append((results,state,props["original_authored_property_count"]))
            q.update(summarize(groups))
        q["private_scratch_removed"]=not private.exists();need(q["private_scratch_removed"])
    finally:
        a.ex.verify_original(args.source,subset)
        q.update(source_unchanged=True,verified_source_owners=1,verified_source_bytes=pin["bytes"])
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_WRAPPER_FIRST_FAILURES",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="independent_pass_diagnostic_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_WRAPPER_FIRST_FAILURES "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
