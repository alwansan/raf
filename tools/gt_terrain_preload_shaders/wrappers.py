"""Build source-bound ShaderLab candidates for the exact ten preload shaders.

Never replace the production/exported shader, relax metadata checks, or
publish candidate text/IDs/bytecode. A candidate is counted only when all
its original passes, properties, empty keyword routes, named bindings,
both compiled entries and interface comparisons pass. Classify unsupported
contracts per shader rather than failing the whole cohort or guessing.
"""
import argparse,contextlib,hashlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import translation as t
from scripts.gt_original_921_all_variants import enumerate_all,stage_parameter_records
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout
from scripts.gt_original_921_shaderlab import (paired_uniform_layouts,combine_stages,
    unity_varying_semantics,unity_resource_bindings)
from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers,verify_offsets
from scripts.gt_original_921_semantics import restore_vertex_inputs,pin_varying_locations
from scripts.w1_recover_depth_passes import variant_key
from scripts.w1_recover_graphics_programs import translate,command
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.b49_shaderlab_pass_contract import pass_coverage

gap,r,seq,a,c,need=t.gap,t.r,t.seq,t.a,t.c,t.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-translation-actual-47039620555.json"
RECEIPT_SHA="c27814dc3dee7d2cb0348d60a84be4dc8129caa5"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_SOURCE_BOUND_WRAPPERS"
MARKER="// Original stage programs attach here"
PHASES=("route_and_layout","parameter_resource_mesh_binding","combined_pass_compile_and_interface","complete_wrapper")
MAX_WRAPPER=16*1024*1024

def retained():
    plan=t.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47039620555 and h["job"]==144024361322 and h["conclusion"]=="success"
        and h["new_controls_passed"]==10 and q["status"]==t.PASS
        and q["source_shader_documents"]==10 and q["source_passes"]==17
        and q["source_stage_slots"]==34 and q["distinct_linked_stage_programs"]==27
        and q["unique_program_recovery_states"]=={"roundtrip_vulkan11_valid":27}
        and q["weighted_original_slot_recovery_states"]=={"roundtrip_vulkan11_valid":34}
        and q["source_pass_stage_population"]=={"one_vertex_one_fragment":17}
        and q["source_pass_pair_recovery_states"]=={"both_stages_roundtrip_valid":17}
        and q["source_unchanged"] is True and q["verified_source_owners"]==1
        and q["verified_source_bytes"]==34888388
        and q["interstage_interface_parity_proven"] is q["shader_program_parity_proven"] is False)
    return plan

def one_empty_route(routes,passes):
    need(len(routes)==len(passes)>0)
    for row,p in zip(routes,passes,strict=True):
        need((row["subshader"],row["pass"])==(p["subshader"],p["pass"])
             and len(row["routes"])==1 and row["routes"][0]["enabled"]==[]
             and row["keyword_universe"]==[] and row["unmatched_vertex_keywords"]==[])

def interface(reflection,side):
    entries=reflection.get(side,[])
    need(type(entries) is list)
    out={}
    for row in entries:
        loc=row.get("location")
        need(type(loc) is int and 0<=loc<=65535 and loc not in out
             and type(row.get("type")) is str)
        # Preserve array shape as well as reflected scalar/vector type.
        arr=row.get("array",[])
        need(type(arr) is list and all(type(v) is int and v>0 for v in arr))
        out[loc]=(row["type"],tuple(arr))
    return out

def compare_interfaces(vs,fs,base_vs,base_fs,mesh):
    for actual,side,expected in ((vs,"inputs",mesh),(vs,"outputs",base_vs),
                                (fs,"inputs",base_fs),(fs,"outputs",base_fs)):
        need(interface(actual,side)==interface(expected,side))
    outs,ins=interface(vs,"outputs"),interface(fs,"inputs")
    need(all(outs.get(k)==v for k,v in ins.items()))
    return {"mesh_inputs":len(interface(vs,"inputs")),"varyings":len(ins),
            "fragment_outputs":len(interface(fs,"outputs"))}

def offsets(reflected,layouts,stage):
    buffers=[]
    for item in layouts:
        name=item["name"]
        if name=="$Globals":name=f"gt_{stage}_raft921_cb{item['source_slot']}_Globals"
        matches=[r for r in reflected.get("ubos",[]) if r.get("name")==name]
        need(len(matches)==1 and matches[0].get("set")==0 and type(matches[0].get("binding")) is int)
        buffers.append(dict(item,name=name,translated_binding=matches[0]["binding"]))
    return verify_offsets(reflected,buffers)

def program_block(source):
    need(type(source) is str and 0<len(source)<=MAX_WRAPPER and
         len(re.findall(r"\bgt_vs_main\s*\(",source))==1 and
         len(re.findall(r"\bgt_fs_main\s*\(",source))==1)
    return "\n".join(("HLSLPROGRAM","#pragma target 5.0",
        "#pragma vertex gt_vs_main","#pragma fragment gt_fs_main",
        "#pragma use_dxc vulkan",source,"ENDHLSL"))

def attach(layout,blocks):
    need(type(layout) is str and layout.count(MARKER)==len(blocks)>0)
    out=layout
    for block in blocks:
        need(type(block) is str and MARKER not in block)
        out=out.replace(MARKER,block,1)
    shape=pass_coverage(out)
    need(len(out.encode("utf-8"))<=MAX_WRAPPER and MARKER not in out
        and "//DummyShaderTextExporter" not in out
        and shape["pass_count"]==shape["passes_with_complete_program"]==len(blocks)
        and shape["all_subshaders_programmed"])
    return out

def stage_source(private,bound,pair,program_dirs,layouts,index):
    stage=("vs","fs")[index]
    source=rebind_constant_buffers((bound/"resource-bound.hlsl").read_text(),layouts[index])
    if index==0:
        source,_=restore_vertex_inputs(source,(program_dirs[pair["vs"]["program_ref"]]/"source.dxbc").read_bytes())
    source=unity_varying_semantics(pin_varying_locations(source,1-index))
    source,n=re.subn(r"\bmain(?=\s*\()","gt_"+stage+"_main",source)
    need(n==1)
    return unity_resource_bindings(source,stage)

def final_pair(source,private,layouts,bound_vs,bound_fs):
    hlsl=private/"combined.hlsl";hlsl.write_text(source,encoding="utf-8")
    reflected=[];n=0
    for i,(stage,suffix,macro,entry) in enumerate(
        (("vs","vert","VERTEX","gt_vs_main"),("fs","frag","FRAGMENT","gt_fs_main"))):
        binary=private/(stage+"-combined.spv")
        need(command(["glslangValidator","-V","-D","--target-env","vulkan1.1",
          "--auto-map-bindings","-S",suffix,"-e",entry,"-DSHADER_STAGE_"+macro+"=1",
          "-o",str(binary),str(hlsl)]))
        need(command(["spirv-val","--target-env","vulkan1.1",str(binary)]))
        data=read_reflection(binary)
        need([r["name"] for r in data["entryPoints"]]==[entry])
        n+=offsets(data,layouts[i],stage);reflected.append(data)
    result=compare_interfaces(*reflected,read_reflection(bound_vs/"varying-bound.spv"),
        read_reflection(bound_fs/"varying-bound.spv"),read_reflection(bound_vs/"mesh-input-bound.spv"))
    return dict(result,entrypoints=2,reflected_original_offsets=n)

def build(tree,private,program_dirs,expected,progress):
    parsed=tree["m_ParsedForm"]
    tables=[gap.records(s) for p,s in gap.decoded_platforms(tree) if p==4]
    need(len(tables)==1)
    npass,ndistinct=expected
    pairs,orphans,passes,distinct=enumerate_all(parsed,tables[0],variants=gap.stage_variants,
        permutation=variant_key,linker=gap.linked_program,topology=(npass,npass,0,ndistinct))
    need(all(k in program_dirs for k in distinct) and not orphans)
    routes,_=keyword_routes(parsed,pairs,orphans,passes)
    one_empty_route(routes,passes)
    layout,counts=shaderlab_layout(parsed,passes,
        expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),
        allow_next23b_texture_hdr_flags=True)
    need(counts["original_render_states_serialized"]==npass)
    progress["route_layout_passes"]=npass
    progress["properties"]=counts["original_authored_property_count"]
    progress["phase"]="parameter_resource_mesh_binding"
    bound=stage_parameter_records(pairs,orphans,passes,tables[0],private,program_dirs)
    need(bound["original_variant_stages_with_parameter_records"]==2*npass
        and bound["named_constant_buffer_candidate_stages_vulkan11_valid"]==2*npass
        and bound["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==2*npass
        and bound["vertex_variants_with_verified_mesh_inputs"]==npass)
    progress["bound_stages"]=2*npass
    named=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
    need(len(named)==2*npass)
    blocks=[]
    progress["phase"]="combined_pass_compile_and_interface"
    for i,pair in enumerate(pairs):
        rows=named[2*i:2*i+2]
        need([v["stage"] for v in rows]==[1,0] and
             all((v["subshader"],v["pass"])==(pair["subshader"],pair["pass"]) for v in rows))
        layouts=paired_uniform_layouts(rows)
        vs,fs=private/f"bound-stage-{2*i:03d}",private/f"bound-stage-{2*i+1:03d}"
        sources=[stage_source(private,b,pair,program_dirs,layouts,j) for j,b in enumerate((vs,fs))]
        source=combine_stages(*sources)
        pair_dir=private/f"pair-{i:03d}";pair_dir.mkdir(mode=0o700)
        q=final_pair(source,pair_dir,layouts,vs,fs)
        blocks.append(program_block(source))
        progress["compiled_passes"]+=1
        progress["entrypoints"]+=q["entrypoints"]
        progress["offsets"]+=q["reflected_original_offsets"]
        progress["mesh_inputs"]+=q["mesh_inputs"];progress["varyings"]+=q["varyings"]
    progress["phase"]="complete_wrapper"
    shader=attach(layout,blocks)
    dest=private/"candidate.shader"
    dest.write_text(shader,encoding="utf-8")
    need(dest.read_text(encoding="utf-8")==shader)
    progress["status"]="source_bound_candidate_compiled"

def aggregate(results):
    need(len(results)==10 and sum(x["source_passes"] for x in results)==17)
    states=Counter();weighted=Counter();total=Counter()
    for q in results:
        n=q["source_passes"]
        need(0<=q["compiled_passes"]<=n and 0<=q["route_layout_passes"]<=n
            and 0<=q["bound_stages"]<=2*n and q["entrypoints"]==2*q["compiled_passes"])
        state=q["status"]
        need(state=="source_bound_candidate_compiled" or state in PHASES)
        if state=="source_bound_candidate_compiled":
            need(q["compiled_passes"]==q["route_layout_passes"]==n and q["bound_stages"]==2*n)
        states[state]+=1;weighted[state]+=n
        for k in ("route_layout_passes","properties","bound_stages","compiled_passes","entrypoints","offsets","mesh_inputs","varyings"):
            total[k]+=q[k]
    return dict(source_shader_documents=10,source_passes=17,shader_candidate_states=dict(states),
        source_pass_weighted_shader_states=dict(weighted),
        source_bound_candidates=states["source_bound_candidate_compiled"],
        source_passes_in_complete_candidates=weighted["source_bound_candidate_compiled"],
        source_render_state_and_keyword_layout_passes=total["route_layout_passes"],
        source_authored_properties_serialized=total["properties"],
        source_parameter_bound_stages=total["bound_stages"],
        final_compiled_interface_checked_passes=total["compiled_passes"],
        final_compiled_entrypoints=total["entrypoints"],
        reflected_original_offsets=total["offsets"],matched_mesh_inputs=total["mesh_inputs"],
        matched_varying_locations=total["varyings"],
        all_original_passes_in_complete_candidates=weighted["source_bound_candidate_compiled"]==17,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        unity_descriptor_assignment_proven=False,numeric_or_visual_equivalence=False)

def compare(args,q):
    import UnityPy
    counts,rows,catalog,_=retained()
    pin=rows[seq.PROVIDER];subset={seq.PROVIDER:pin}
    a.ex.verify_original(args.source,subset)
    try:
        q["phase"]="private_source"
        codes={};trees=[];weights=Counter()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            env=UnityPy.load(str(args.source/"Raft/Raft_Data"/seq.PROVIDER))
            anchor=r.local_anchor(seq.observe(env,seq.PROVIDER,catalog,counts[seq.PROVIDER]))
            need(len(anchor)==10)
            for ident in anchor:
                obj=env.file.objects.get(ident)
                need(obj is not None and seq.d.prior.native_id(obj,ident,seq.a.TARGET))
                tree=obj.read_typetree(check_read=True)
                local={};pairs,w=t.collect(tree,local)
                need(all(len(v)==len(f)==1 for v,f in pairs))
                for k,code in local.items():
                    need(k not in codes or codes[k]==code);codes[k]=code
                trees.append((tree,(len(pairs),len(local))));weights.update(w)
            del env
        need(len(codes)==27 and sum(weights.values())==34 and len(trees)==10
             and sum(n for _,(n,_) in trees)==17)
        q["phase"]="private_program_staging"
        with tempfile.TemporaryDirectory(prefix="gt-terrain-private-wrapper-") as tmp:
            private=Path(tmp);program_dirs={}
            for i,(k,code) in enumerate(sorted(codes.items())):
                folder=private/f"program-{i:03d}";folder.mkdir(mode=0o700)
                result=translate(code,k[0],folder)
                need(result.get("dxbc_sha256")==k[1].hex() and result.get("stage")==k[0]
                     and t.result_state(result)=="roundtrip_vulkan11_valid")
                program_dirs[(k[0],k[1].hex())]=folder
            q["distinct_private_programs_staged"]=len(program_dirs)
            q["phase"]="source_bound_candidate_construction"
            results=[]
            for i,(tree,expected) in enumerate(trees):
                folder=private/f"shader-{i:03d}";folder.mkdir(mode=0o700)
                progress=dict(source_passes=expected[0],phase="route_and_layout",
                    route_layout_passes=0,properties=0,bound_stages=0,compiled_passes=0,
                    entrypoints=0,offsets=0,mesh_inputs=0,varyings=0)
                try:
                    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        build(tree,folder,program_dirs,expected,progress)
                except Exception:
                    progress["status"]=progress["phase"]
                results.append(progress)
            q.update(aggregate(results))
        q["private_scratch_removed"]=not private.exists();need(q["private_scratch_removed"])
    finally:
        a.ex.verify_original(args.source,subset)
        q.update(source_unchanged=True,verified_source_owners=1,verified_source_bytes=pin["bytes"])
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_SOURCE_BOUND_WRAPPERS",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="source_bound_wrapper_cohort_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_SOURCE_BOUND_WRAPPERS "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
