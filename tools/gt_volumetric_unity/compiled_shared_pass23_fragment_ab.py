"""Original shared Pass2/3 named recovery and conditional fragment raster A/B.
No inference from same names alone: independent serialized/reflected mapping,
typed descriptor graph, bounded UBO loads and explicit refusal to draw outside
the supported domain. Original translated named stage is not the game binary.
"""
import argparse,hashlib,json,sys,tempfile
from pathlib import Path
from tools.gt_volumetric_unity import compiled_shared_pass23_audit as base
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as frag
from tools.gt_volumetric_unity import compiled_fragment_raster_fill as fill
from tools.gt_volumetric_unity import compiled_serialized_binding_join as binding
from tools.gt_volumetric_unity import compiled_reflection as refl
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read
from scripts.gt_volumetric_extra_pass_named_candidate import stage_candidate
from scripts.w1_recover_depth_passes import stage_variants

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-shared-pass23-audit-actual-48991031612.json")
FLAGS=dict(private_names_or_payload_exported=False,runtime_texture_binding_verified=False,
    original_vertex_numeric_verified=False,original_raw_dxbc_numeric_verified=False,
    general_numeric_equivalence_verified=False,original_resource_contents_verified=False,
    production=False,game=False,device=False,XAPK=False)

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48991031612 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"pass23_frag_prior")
    need(q["observed"]["ordinals"]==[2,3] and q["observed"]["each_fragment_serialized_member_names"]==[1,3,1,0] and not q["observed"]["numeric_or_visual_equivalence_verified"],"pass23_frag_prior_scope")
    return q

def canonical(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def unique_row(rows,n):
    r=rows.get(n,[])
    need(len(r)==1,"pass23_frag_unique_member")
    return r[0]

def shape(s):
    return s["type"],s["dim"],s["matrix"],s["array_size"] in (0,1)

def plan(r,a,original,serial,tex):
    """One named float4, offsets checked independently; no assumed same offset."""
    need(r["input_ports"]==a["input_ports"] and r["output_port"]==a["output_port"]==(0,0,4),"pass23_frag_interface")
    need(len(r["input_ports"])==1 and r["input_ports"][0][1:]==(0,2),"pass23_frag_input")
    for m in (r,a):
        q=m["public"]
        need(all(q[k]==0 for k in ("builtin_input_count","builtin_output_count","discard_instructions","unresolved_output_store_events")) and not q["depth_replacing"] and q["output_lanes_written"]==[0,1,2,3],"pass23_frag_output_scope")
        need(0<q["sample_events"]==q["resolved_sample_events"]<=128 and not q["unsupported_image_events"] and q["used_sample_edges"]==2,"pass23_frag_sample_scope")
    named,_=refl.members(r["q"],True)
    need(len(named)==1,"pass23_frag_reference_members")
    n,=named
    u=unique_row(named,n);s0=unique_row(original,n);s1=unique_row(serial,n)
    need(shape(s0)==shape(s1)==(0,4,False,True) and u["type"]=="vec4" and not u["array"],"pass23_frag_vec4_shape")
    need(s0["offset"]==u["offset"] and len(s0["words"])==len(s1["words"])==1,"pass23_frag_original_offset")
    d=binding.decode(s1["words"][0],4,"ubo")
    need(d is not None and d[1],"pass23_frag_candidate_ubo_domain")
    rc=tuple(u["descriptor"]);ac=d[0];ro=s0["offset"];ao=s1["offset"]
    # The reflected member offset can differ between independently compiled
    # blocks. Still require the exact supported float4 layout on both sides.
    ru=frag.selected_uniform(r,rc,ro);au=frag.selected_uniform(a,ac,ao)
    need(bool(ru["relative_lanes_read"]) and bool(au["relative_lanes_read"]),"pass23_frag_used_member")
    need(s0["block_size"]>=ro+16 and s1["block_size"]>=ao+16,"pass23_frag_serialized_block")
    b= binding.resource_join_bounded(r["q"],a["q"],tex,4,r["edges"],a["edges"])
    need(b["complete_named_coordinate_candidate"] and b["named_edge_unique_matches"]==2 and b["image_word_in_observed_domain"]==b["sampler_word_in_observed_domain"]==2,"pass23_frag_named_edges")
    ri=refl.resources(r["q"],"separate_images")
    bycoord={tuple(v[0][:2]):k for k,v in ri.items()}
    pairs=[]
    for e in sorted(r["edges"],key=lambda e:bycoord[e[0]]):
        (iw,sw,dim),=tex[bycoord[e[0]]]
        x,ix=binding.decode(iw,4,"image");y,iy=binding.decode(sw,4,"sampler")
        need(ix and iy and dim==2 and (x,y) in a["edges"],"pass23_frag_edge")
        pairs.append((e,(x,y)))
    need(len(pairs)==2,"pass23_frag_pair_count")
    ps=[(r,rc,ro,[x[0] for x in pairs]),(a,ac,ao,[x[1] for x in pairs])]
    byte_plans=[fill.byte_plan(m,c,o) for m,c,o,_ in ps]
    q=dict(named_vec4_members=1,original_serialized_offset_reflection_match=True,
           candidate_serialized_offset_reflection_match=True,offset_equal=ro==ao,exact_named_edge_matches=2,
           reference_relative_lanes=ru["relative_lanes_read"],candidate_relative_lanes=au["relative_lanes_read"],
           reference_sample_events=r["public"]["sample_events"],candidate_sample_events=a["public"]["sample_events"],
           exact_sample_signatures=sum(r["signatures"].get(x)==a["signatures"].get(y) for x,y in pairs),
           bounded_uniform_loads=dict(zip(("reference","candidate"),byte_plans,strict=True)))
    return ps,q

def setup(m,coord,offset,edges,d):
    # Same guarded raster runner as the prior fragment test; broaden only
    # supported sample-event cardinality after exact direct graph admission.
    d.mkdir()
    need(0<m["public"]["sample_events"]==m["public"]["resolved_sample_events"]<=128 and not m["public"]["unsupported_image_events"],"pass23_frag_sample_scope")
    bp=fill.byte_plan(m,coord,offset)
    slot=lambda c:"{%d,%d}"%tuple(c)
    h="#pragma once\nstruct Slot {uint32_t set,binding;};\n"
    h+="constexpr Slot UBO="+slot(coord)+";\nconstexpr uint32_t UB_SIZE="+str(m["ubo"][3])+";\n"
    h+="constexpr Slot IMAGE[2]={"+",".join(slot(e[0]) for e in edges)+"};\n"
    h+="constexpr Slot SAMPLER[2]={"+",".join(slot(e[1]) for e in edges)+"};\n"
    h+="constexpr const char* ENTRY="+json.dumps(fill.entry_name(m["raw"]))+";\n"
    (d/"layout.hpp").write_text(h)
    v="""#version 450
layout(location=LOC) out vec2 uv;
void main(){
  vec2 p=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
  gl_Position=vec4(p*2.0-1.0,0.25,1.0);
  uv=p*1.25-0.125;
}
""".replace("LOC",str(m["input_ports"][0][0]))
    (d/"diagnostic.vert").write_text(v)
    fill.xfb.run(["glslangValidator","-V","--target-env","vulkan1.1","-S","vert","-o",d/"vertex.spv",d/"diagnostic.vert"],"pass23_frag_vertex_compile",30)
    fill.xfb.validate(d/"vertex.spv")
    (d/"capture.spv").write_bytes(m["raw"]);fill.xfb.validate(d/"capture.spv")
    fill.compose(fill.xfb.RUNNER,d/"runner.cpp")
    fill.xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"pass23_frag_runner_compile")
    return bp

def execute(r,a,ps,parent):
    q=clone(fill.execute,{"plan":lambda *args:ps,"setup":setup})(r,a,None,None,parent)
    need(all(q["repeat_bit_exact"].values()) and q["validation_errors"]==q["validation_warnings"]==0,"pass23_frag_repeat_validation")
    need(all(c["written_pixels"]>0 for c in q["coverage"].values()),"pass23_frag_coverage")
    return q

def source(a):
    prior()
    def capture(p,entries,d):
        q=base.source_pass(p,entries,d)
        ordinal=int(d.name);need(ordinal in (2,3),"pass23_frag_ordinal")
        need(q["public"]["exact_paired_routes"]==q["public"]["distinct_vertex_programs"]==q["public"]["distinct_fragment_programs"]==1,"pass23_frag_original_route")
        rows=[]
        for stage in (1,0):
            prog=p["progVertex" if stage==1 else "progFragment"]
            need(len(stage_variants(prog))==1,"pass23_frag_single_variant")
            folder=d/f"named-{stage}";row,_=stage_candidate(p,entries,stage,folder);rows.append(row)
            if row["status"]=="exact_named_candidate":
                (a.packet/f"pass{ordinal}-named-{stage}.spv").write_bytes(read(folder/"named.spv",16*1024**2))
        n=name_table(p["m_NameIndices"])
        qmeta=dict(stage_rows=rows,original_fragment_serialized=binding.serialized_members(p["progFragment"],n))
        with (a.packet/f"pass{ordinal}-named-private.json").open("x") as f:json.dump(qmeta,f,sort_keys=True)
        return q
    clone(base.source,{"source_pass":capture})(a)

def actual(a):
    old=prior();private={}
    def capture(p,entries,decoder,d):
        q=base.candidate_pass(p,entries,decoder,d)
        ordinal=int(d.name);need(ordinal in (2,3),"pass23_frag_ordinal")
        if q["public"]["stage_rows"][1]["distinct_modules"]==1:
            path=a.packet/f"pass{ordinal}-candidate-frag.spv"
            path.write_bytes(read(d/"1-0.spv",16*1024**2))
            v=p["progVertex"];f=p["progFragment"]
            if not stage_variants(f):f=v
            names=name_table(p["m_NameIndices"])
            private[ordinal]=(path,binding.serialized_members(f,names),common_rows(f,names)[1])
        return q
    # Base report is reproduced byte-independently and canonicalized before
    # any newly proposed execution is permitted.
    clone(base.actual,{"candidate_pass":capture})(a)
    boundary=json.loads(read(a.output,256*1024))
    need(canonical(boundary)==old["canonical_boundary_json_digest"],"pass23_frag_exact_boundary_replay")
    rows=[]
    for ordinal in (2,3):
        meta=json.loads(read(a.packet/f"pass{ordinal}-named-private.json",256*1024))
        named=meta["stage_rows"]
        row=dict(ordinal=ordinal,named_recovery_stage_rows=named,fragment_numeric_executed=False,admission=None,raster=None)
        if named[1]["status"]!="exact_named_candidate" or ordinal not in private:
            row["status"]="BLOCKED_NAMED_OR_UNIQUE_MODULE";rows.append(row);continue
        path,serial,tex=private[ordinal]
        # Bound all reads and identities before dispatch; a missing admission
        # is a measured blocker, not a passing equivalence result.
        try:
            r=frag.census(a.packet/f"pass{ordinal}-named-0.spv")
            c=frag.census(path)
            ps,admission=plan(r,c,meta["original_fragment_serialized"],serial,tex)
        except (ValueError,KeyError,TypeError,IndexError,StopIteration) as e:
            msg=str(e)
            row["status"]="BLOCKED_FRAGMENT_ABI"
            # Only known authored labels, never arbitrary exception payload.
            import re
            row["blocker"]=msg if re.fullmatch(r"(?:pass23_frag|frag|fraster)_[a-z0-9_]{1,100}",msg) else type(e).__name__
            rows.append(row);continue
        row["admission"]=admission
        row["raster"]=execute(r,c,ps,a.packet)
        row["fragment_numeric_executed"]=True
        m=row["raster"]["reference_candidate"]
        row["status"]="OBSERVED_BOUNDED_FRAGMENT_AB"
        row["all_tested_components_exact"]=all(x["nonfinite_pairs"]==x["write_coverage_mismatch_pixels"]==0 and x["finite_exact_components"]==x["compared_components"]>0 for x in m.values())
        rows.append(row)
    q=dict(status="OBSERVED_SHARED_PASS23_NAMED_RECOVERY_CONDITIONAL_FRAGMENT_AB",prior_boundary_run=48991031612,
           exact_boundary_replay=True,actual_unity_android_vulkan_candidate=True,source_only_named_stage_scope=True,
           synthetic_texture_format="VK_FORMAT_R32G32B32A32_SFLOAT",synthetic_sampler_states=True,
           rows=rows,numeric_ordinals=sum(x["fragment_numeric_executed"] for x in rows),
           exact_numeric_ordinals=sum(x.get("all_tested_components_exact",False) for x in rows),**FLAGS)
    with a.fragment_output.open("x") as f:json.dump(q,f,sort_keys=True,indent=2)
    print("GT_SHARED_PASS23_NAMED_FRAGMENT_AB_OBSERVED",flush=True)

def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-pass23-frag-cal-") as td:
        d=Path(td)
        frag.compile_source(d/"ref.spv",frag.fixture(True))
        frag.compile_source(d/"act.spv",frag.fixture(False).replace("offset=16","offset=32"))
        r=frag.census(d/"ref.spv");a=frag.census(d/"act.spv")
        expected,_=refl.members(r["q"],True);u,=expected["Tint"]
        original={"Tint":[dict(offset=16,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=r["ubo"][3],words=[0])]}
        serial={"Tint":[dict(offset=32,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=a["ubo"][3],words=[0x08010000])]}
        tex={"imageA":[(0x08000002,0x08000000,2)],"imageB":[(0x08000003,0x08000001,2)]}
        ps,q=plan(r,a,original,serial,tex)
        need(not q["offset_equal"] and q["exact_named_edge_matches"]==2,"pass23_frag_fixture_remap")
        import copy
        negatives=0
        for field,value in (("offset",16),("dim",3),("matrix",True),("words",[0x0801000f])):
            s=copy.deepcopy(serial);s["Tint"][0][field]=value
            try:plan(r,a,original,s,tex)
            except ValueError:negatives+=1
        bad=copy.deepcopy(tex);bad["imageB"]=bad["imageA"]
        try:plan(r,a,original,serial,bad)
        except ValueError:negatives+=1
        need(negatives==5,"pass23_frag_fixture_negatives")
        result=execute(r,a,ps,d)
        need(all(m["finite_exact_components"]==m["compared_components"]==fill.P*4 and m["nonfinite_pairs"]==m["write_coverage_mismatch_pixels"]==0 for m in result["reference_candidate"].values()),"pass23_frag_fixture_parity")
        need(result["swapped_image_negative"]["finite_exact_components"]<fill.P*4,"pass23_frag_fixture_swap")
        q=dict(status="AUTHORED_SHARED_PASS23_FRAGMENT_REMAP_PASS",negative_controls=negatives,original_read=False,admission=q,raster=result)
        out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_SHARED_PASS23_FRAGMENT_REMAP_CONTROLS_PASS",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true");p.add_argument("--capture-original",action="store_true")
    for k in ("source","zip2","packet","bundle","decoder","baseline","output","fragment-output","fragment-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        elif a.capture_original:source(a)
        else:
            q=json.loads(read(a.fragment_calibration,256*1024));need(q["status"]=="AUTHORED_SHARED_PASS23_FRAGMENT_REMAP_PASS" and q["negative_controls"]==5 and not q["original_read"],"pass23_frag_calibration")
            actual(a)
    except Exception as e:
        if a.calibrate:raise
        print("GT_SHARED_PASS23_FRAGMENT_AB_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
