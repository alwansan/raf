"""Private linked-stage ABI admission for the selected BilateralBlur pass.

No GPU draw, engine binding claim, private coordinates, names or payload export.
Compatible descriptor collisions are not assumed to denote the same resource.
"""
import argparse
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as vertex
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as fragment
from tools.gt_volumetric_unity import compiled_fragment_raster_fill as fill
from tools.gt_volumetric_unity.audit import need, read, sha
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb

RECEIPTS=Path("clients/GT/sessions")
PRIOR=RECEIPTS/"20261212-volumetric-compiled-fragment-raster-fill-actual-48968235421.json"
DOMAIN=RECEIPTS/"20261209-volumetric-authored-multi-matrix-ubo-actual-48350270664.json"
INTERPOLATION={13,14,15,16,17} # NoPerspective, Flat, Patch, Centroid, Sample

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48968235421 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"linked_prior")
    d=q["observed"]
    need(d["actual_unmodified_fragment_binaries_executed"] and d["diagnostic_vertex_only"] and not d["final_output_verified"],"linked_prior_scope")
    need(len(d["reference_candidate"])==3 and all(m["finite_exact_components"]==m["compared_components"]==57344 and m["nonfinite_pairs"]==0 for m in d["reference_candidate"].values()),"linked_prior_pixels")
    need(sum(m["finite_exact_components"] for g in d["unselected_fill_cross"].values() for m in g.values())==229376 and d["swapped_image_negative"]["finite_exact_components"]==0,"linked_prior_controls")
    fragment.prior()
    return d

def interface(v,f):
    vl=v["layout"];fl=f["layout"]
    _,_,vi=next(x for x in vl.entries if x[0]==0)
    _,fe,fi=next(x for x in fl.entries if x[0]==4)
    outputs=[];inputs=[];flags=0
    for root,t,path,_ in v["ports"]:
        c,w,_=vl.output_port(root,path,vi)
        if c[0]!="location":continue
        ds=vl.member_decorations(t,path[0]) if path else vl.decorations(root)
        flags+=sum(d[0] in INTERPOLATION for d in ds)
        outputs.append((c[1],c[2],w))
    for root in fi:
        if fl.variables.get(root,(None,None,None))[1]!=1:continue
        ident,w=fl.input_port(fe,root,fi)
        ds=fl.decorations(root)
        flags+=sum(d[0] in INTERPOLATION for d in ds)
        inputs.append((ident[3],ident[4],w))
    need(sorted(inputs)==sorted(f["input_ports"]) and sorted(outputs)==sorted(x[1:] for x in v["outs"] if x[0]=="location"),"linked_interface_replay")
    need(len(outputs)==len(inputs)==1,"linked_interface_population")
    return outputs==inputs,flags

def inspect(v,f):
    # Each census independently authenticates raw types and count=1 through
    # reflection. Keep actual descriptor coordinates private.
    match,flags=interface(v,f)
    vslots={tuple(u[:2]):("ubo",u[2],1) for u in v["ubos"]}
    fslots={tuple(c):(kind,f["ubo"][3] if kind=="ubo" else 0,1) for c,(_,kind) in f["roots"].items()}
    need(len(vslots)==2 and len(fslots)==5,"linked_stage_population")
    union=set(vslots)|set(fslots)
    collision=set(vslots)&set(fslots)
    incompatible=sum(vslots[c]!=fslots[c] for c in collision)
    equal_shape=len(collision)-incompatible
    # No cross-stage resource sharing is admitted from layout alone.
    slots={**vslots,**fslots}
    order=sorted(c for c,t in slots.items() if t[0]=="ubo")
    independent=[(s,b) for s in sorted({x[0] for x in union}) for b in sorted(x[1] for x in union if x[0]==s) if (s,b) in slots and slots[(s,b)][0]=="ubo"]
    bounded=all(0<=s<8 and 0<=b<4096 for s,b in union)
    full_ranges=all(z>0 and z%4==0 and z<=16384 for k,z,n in list(vslots.values())+list(fslots.values()) if k=="ubo")
    dynamic_ok=order==independent and len(order)==3 and not collision
    q=dict(vertex_descriptor_count=2,fragment_descriptor_count=5,unique_descriptor_slots=len(union),
           stage_exclusive_vertex_slots=len(set(vslots)-collision),stage_exclusive_fragment_slots=len(set(fslots)-collision),
           cross_stage_collisions=len(collision),incompatible_type_count_or_size_collisions=incompatible,
           same_shape_unproven_sharing_collisions=equal_shape,uniform_slots=len(order),
           separate_images=sum(t[0]=="separate_images" for t in slots.values()),
           separate_samplers=sum(t[0]=="separate_samplers" for t in slots.values()),
           location_component_width_match=match,nondefault_interpolation_decorations=flags,
           bounded_descriptor_coordinates=bounded,full_uniform_block_ranges_bounded=full_ranges,
           dynamic_offset_order_unique=dynamic_ok,descriptor_count_one=all(t[2]==1 for t in list(vslots.values())+list(fslots.values())),
           stage_visibility_plan_complete=not collision)
    q["isolated_linked_abi_ready"]=bool(match and flags==0 and not collision and bounded and full_ranges and dynamic_ok)
    return q

def calibrate(out):
    with tempfile.TemporaryDirectory(prefix="gt-linked-abi-cal-") as td:
        d=Path(td)
        vertices={}
        for label,mat in (("reference",True),("candidate",False)):
            asm=d/(label+".spvasm");spv=d/(label+".vert.spv")
            asm.write_text(vertex.assembly(mat))
            xfb.run(["spirv-as","--target-env","vulkan1.1",asm,"-o",spv],"linked_fixture_assemble",30)
            vertices[label]=vertex.module(spv)
        src=fragment.fixture(True)
        fixtures={
            "reference":(src,"reference"),
            "candidate":(fragment.fixture(False),"candidate"),
            "wrong_location":(src.replace("layout(location=0) in vec2 uv","layout(location=1) in vec2 uv"),"reference"),
            "wrong_interpolation":(src.replace("layout(location=0) in vec2 uv","layout(location=0) flat in vec2 uv"),"reference"),
            "image_ubo_collision":(src.replace("set=2,binding=4","set=0,binding=3"),"reference"),
            "ubo_ubo_collision":(src.replace("set=3,binding=0","set=0,binding=3"),"reference")}
        results={}
        for label,(text,side) in fixtures.items():
            spv=d/(label+".spv")
            fragment.compile_source(spv,text)
            results[label]=inspect(vertices[side],fragment.census(spv))
        need(all(results[k]["isolated_linked_abi_ready"] and results[k]["unique_descriptor_slots"]==7 for k in ("reference","candidate")),"linked_authored_positive")
        need(not results["wrong_location"]["location_component_width_match"] and not results["wrong_location"]["isolated_linked_abi_ready"],"linked_location_negative")
        need(results["wrong_interpolation"]["nondefault_interpolation_decorations"]==1 and not results["wrong_interpolation"]["isolated_linked_abi_ready"],"linked_interpolation_negative")
        for k in ("image_ubo_collision","ubo_ubo_collision"):
            need(results[k]["cross_stage_collisions"]==1 and not results[k]["isolated_linked_abi_ready"],"linked_collision_negative")
        need(results["image_ubo_collision"]["incompatible_type_count_or_size_collisions"]==1,"linked_type_collision")
        # Pure model control for equal-size UBO alias, no shared identity admission.
        v=vertices["reference"];m=fragment.census(d/"ubo_ubo_collision.spv")
        m=dict(m,ubo=(*m["ubo"][:3],v["ubos"][0][2]))
        eq=inspect(v,m)
        need(eq["same_shape_unproven_sharing_collisions"]==1 and not eq["isolated_linked_abi_ready"],"linked_equal_shape_negative")
        results["same_shape_model_collision"]=eq
    out.write_text(json.dumps(dict(status="AUTHORED_LINKED_ABI_PASS",controls=7,validated_modules=8,original_read=False,results=results),sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_LINKED_ABI_PASS",flush=True)

def actual(a):
    import UnityPy
    old=prior()
    cal=json.loads(read(a.linked_calibration,256*1024))
    need(cal["status"]=="AUTHORED_LINKED_ABI_PASS" and cal["controls"]==7 and not cal["original_read"],"linked_calibration")
    current=json.loads(read(a.output.parent/"fragment-execution-abi.json",256*1024))
    need(current==fill.prior(),"linked_exact_fragment_abi_replay")
    p=a.private
    rec=json.loads(read(p/"reference-digests-private.json",4096))
    need(rec["run"]==a.run and all(sha(p/f"reference-{s}.spv",16*1024**2)==rec["digests"][str(s)] for s in (0,1)),"linked_source_identity")
    bundle=p/"bundle/gtprobe";data=fragment.refl.selected(bundle,a.decoder)
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    sub,=t["m_ParsedForm"]["m_SubShaders"]
    need(list(t["platforms"])==[18] and len(sub["m_Passes"])==13,"linked_pass")
    pass_=sub["m_Passes"][12]
    vp=pass_["progVertex"];fp=pass_["progFragment"]
    fprog=fp if fragment.stage_variants(fp) else vp
    names=fragment.name_table(pass_["m_NameIndices"])
    vserial=fragment.binding.serialized_members(vp,names)
    fserial=fragment.binding.serialized_members(fprog,names);_,tex=fragment.common_rows(fprog,names)
    domain=vertex.storage.observed_domain(json.loads(read(DOMAIN,256*1024)))
    with tempfile.TemporaryDirectory(prefix="gt-linked-abi-",dir=p) as td:
        d=Path(td);cv=d/"candidate.vert.spv";cf=d/"candidate.frag.spv"
        cv.write_bytes(data[0]);cf.write_bytes(data[1])
        rv=vertex.module(p/"reference-1.spv");av=vertex.module(cv)
        rf=fragment.census(p/"reference-0.spv");af=fragment.census(cf)
        need(rv["inputs"]==av["inputs"] and rv["outs"]==av["outs"],"linked_vertex_interface_replay")
        pairs=vertex.actual_pairs(rv,av,vserial,domain)
        rp,cp,tp=vertex.mapped_positions(rv,av,pairs)
        need(len(rp)==len(cp)==len(tp)==32,"linked_matrix_lanes")
        q=fragment.compare(rf,af,fserial,tex)
        need(all(current[k]==v for k,v in q.items()),"linked_fragment_compare_replay")
        byte_plans=[fill.byte_plan(m,coord,off) for m,coord,off,_ in fill.plan(rf,af,fserial,tex)]
        need(dict(zip(("reference","candidate"),byte_plans,strict=True))==old["bounded_uniform_loads"],"linked_fragment_byte_replay")
        arms={"reference":inspect(rv,rf),"candidate":inspect(av,af)}
        need(all(read(path,16*1024**2)==m["raw"] for path,m in ((p/"reference-1.spv",rv),(p/"reference-0.spv",rf),(cv,av),(cf,af))),"linked_unchanged_binaries")
    q=dict(status="OBSERVED_LINKED_STAGE_ABI",prior_fragment_raster_run=48968235421,prior_vertex_raster_run=48964613308,
           selected_ordinal=12,validated_modules=4,exact_fragment_abi_replay=True,exact_fragment_byte_plan_replay=True,
           vertex_matrix_lane_population=32,arms=arms,linked_abi_ready=all(x["isolated_linked_abi_ready"] for x in arms.values()),
           binaries_unchanged=True,actual_unity_compiled_candidate=True,private_coordinates_or_payload_exported=False,
           linked_pipeline_executed=False,runtime_binding_verified=False,final_output_verified=False,
           production=False,game=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_LINKED_STAGE_ABI_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","linked-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            import traceback
            traceback.print_exc()
        else:
            print("GT_LINKED_STAGE_ABI_FAILED "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
