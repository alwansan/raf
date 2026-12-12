"""Bounded linked raster comparison of the two actual shader stages.
Reference vertex changes ONLY the two independently proven Binding operands.
All other binaries remain byte-identical. Synthetic inputs; no runtime claim.
"""
import argparse
import json
import struct
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_linked_stage_abi as linked
from tools.gt_volumetric_unity import compiled_linked_descriptor_relocation as relocate
from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as vertex
from tools.gt_volumetric_unity import compiled_vertex_y_sign as ys
from tools.gt_volumetric_unity import compiled_vertex_raster_convention as raster
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as fragment
from tools.gt_volumetric_unity import compiled_fragment_raster_fill as fill
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb
from tools.gt_volumetric_unity.original_vertex_xfb.linked_raster_compose import compose
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-linked-descriptor-relocation-actual-48973614768.json")
FILLS=("zero","patterned")

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48973614768 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"linkdraw_prior")
    d=q["observed"]
    need(d["exact_inverse_byte_identity"] and d["independent_instruction_delta_verified"] and d["changed_binding_operands"]==2 and d["exact_matrix_byte_lanes"]==32 and d["after"]["isolated_linked_abi_ready"] and not d["linked_pipeline_executed"],"linkdraw_prior_scope")
    need(all(m["exact_rgba_pixels"]==57344 and m["joint_exact_rgba_pixels"]==11176 for m in d["comparisons"].values()),"linkdraw_prior_parity")
    return d

def moved_reference(v,f,pairs,d,expected=None):
    new=relocate.plan(v,f);changes=relocate.validate_plan(v,f,new)
    raw=relocate.rewrite(v["raw"],changes)
    need(len(changes)==2 and relocate.rewrite(raw,{k:(b,a) for k,(a,b) in changes.items()})==v["raw"],"linkdraw_reversible")
    h0,r0=xfb.words(v["raw"]);h1,r1=xfb.words(raw)
    diffs=[(a,b) for a,b in zip(r0,r1,strict=True) if a!=b]
    need(h0==h1 and len(diffs)==2 and all(a[0]==b[0]==71 and a[1][:2]==b[1][:2] and a[1][1]==33 and changes.get(a[1][0])==(a[1][2],b[1][2]) for a,b in diffs),"linkdraw_delta")
    path=d/"relocated.spv";path.write_bytes(raw);m=vertex.module(path)
    need(m["inputs"]==v["inputs"] and m["outs"]==v["outs"] and m["ports"]==v["ports"] and m["entry"]==v["entry"],"linkdraw_interfaces")
    need({u[3]:(u[2],u[4]) for u in m["ubos"]}=={u[3]:(u[2],u[4]) for u in v["ubos"]},"linkdraw_block_identity")
    need({u[3]:tuple(u[:2]) for u in m["ubos"]}==new,"linkdraw_slots")
    root={tuple(u[:2]):u[3] for u in v["ubos"]}
    remapped=[(new[root[tuple(c)]],off,ac,ao) for c,off,ac,ao in pairs]
    rp=[vertex.member_address(v,c,off,col,row,"row_major_mat4") for c,off,_,_ in pairs for row in range(4) for col in range(4)]
    mp=[vertex.member_address(m,c,off,col,row,"row_major_mat4") for c,off,_,_ in remapped for row in range(4) for col in range(4)]
    need(len(set(rp))==len(set(mp))==32 and all(v["ubos"][i][3]==m["ubos"][j][3] and a==b for (i,a),(j,b) in zip(rp,mp,strict=True)),"linkdraw_matrix_identity")
    after=linked.inspect(m,f)
    need(after["isolated_linked_abi_ready"],"linkdraw_reference_ready")
    if expected is not None:need(linked.inspect(v,f)==expected["before"] and after==expected["after"],"linkdraw_relocation_replay")
    return m,remapped

def cases():
    rows=[]
    for i,(vertices,mats) in enumerate(raster.vectors()):
        # Keep asymmetric coverage, but use different UVs per vertex.
        # Dyadic offset avoids trivial constant-texture output.
        dx=(i%7)/64;dy=(i//7)/64
        uv=[(.125+dx,.1875+dy),(.8125-dx,.3125+dy),(.3125+dx,.875-dy)]
        rows.append(([(*v[:4],*t) for v,t in zip(vertices,uv,strict=True)],mats))
    return rows

def setup(v,mp,fp,d):
    f,coord,off,edges=fp
    need(linked.inspect(v,f)["isolated_linked_abi_ready"],"linkdraw_setup_ready")
    need(f["output_port"]==(0,0,4) and all(f["public"][k]==0 for k in ("builtin_input_count","builtin_output_count","discard_instructions","unresolved_output_store_events")) and not f["public"]["depth_replacing"],"linkdraw_fragment_scope")
    need(f["public"]["sample_events"]==f["public"]["resolved_sample_events"]==2 and not f["public"]["unsupported_image_events"],"linkdraw_sample_scope")
    bp=fill.byte_plan(f,coord,off)
    d.mkdir()
    slot=lambda c:"{%d,%d}"%tuple(c)
    loc=[u[0] for u in v["inputs"]]
    need(len(loc)==2 and len(set(loc))==2 and max(loc)<32 and len(edges)==2,"linkdraw_input_scope")
    sizes=[u[2] for u in v["ubos"]]+[f["ubo"][3]]
    h="#pragma once\nstruct Slot {uint32_t set,binding;};\n"
    h+="constexpr Slot UBO[3]={"+",".join(slot(c) for c in [u[:2] for u in v["ubos"]]+[coord])+"};\n"
    h+="constexpr uint32_t UB_SIZE[3]={"+",".join(map(str,sizes))+"};\n"
    h+="constexpr uint32_t LOC[2]={"+",".join(map(str,loc))+"};\n"
    h+="constexpr Slot IMAGE[2]={"+",".join(slot(e[0]) for e in edges)+"};\n"
    h+="constexpr Slot SAMPLER[2]={"+",".join(slot(e[1]) for e in edges)+"};\n"
    h+="constexpr const char* ENTRY="+json.dumps(fill.entry_name(f["raw"]))+";\n"
    h+="constexpr const char* VERTEX_ENTRY="+json.dumps(v["entry_name"])+";\n"
    (d/"layout.hpp").write_text(h)
    vp=[16*i+4*(c+k) for i,(_,c,w) in enumerate(v["inputs"]) for k in range(w)]
    need(len(vp)==len(set(vp))==6,"linkdraw_vertex_lanes")
    data=bytearray();ubs=[bytearray(),bytearray()]
    for vv,mat in cases():
        for x in vv:
            b=bytearray(32)
            for offset,value in zip(vp,x,strict=True):struct.pack_into("<f",b,offset,value)
            data.extend(b)
        bufs=[bytearray(z) for z in sizes[:2]]
        for (j,offset),value in zip(mp,mat,strict=True):struct.pack_into("<f",bufs[j],offset,value)
        for j in range(2):ubs[j].extend(bufs[j])
    (d/"vertex.bin").write_bytes(data)
    for j in range(2):(d/f"uniform{j}.bin").write_bytes(ubs[j])
    (d/"vertex.spv").write_bytes(v["raw"]);(d/"capture.spv").write_bytes(f["raw"])
    xfb.validate(d/"vertex.spv");xfb.validate(d/"capture.spv")
    compose(xfb.RUNNER,d/"runner.cpp")
    xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"linkdraw_runner_compile")
    return bp

def execute(rv,av,rf,af,pairs,plans,parent,authored=False,expected=None):
    need(plans[0][0] is rf and plans[1][0] is af,"linkdraw_stage_identity")
    with tempfile.TemporaryDirectory(prefix="gt-linked-draw-",dir=parent) as td:
        d=Path(td);moved,pairs=moved_reference(rv,rf,pairs,d,expected)
        rp,cp,tp=vertex.mapped_positions(moved,av,pairs)
        mp=vertex.positions(cp,tp,"transpose_transpose" if authored else "copy_copy")
        need(linked.inspect(av,af)["isolated_linked_abi_ready"],"linkdraw_candidate_ready")
        bounds={};images={};repeats={};errors=warnings=0
        for label,v,m,fp,sign in (("reference",moved,rp,plans[0],"positive"),("candidate",av,mp,plans[1],"negative")):
            path=d/label;bounds[label]=setup(v,m,fp,path)
            def draw(key,arm):
                nonlocal errors,warnings
                a,c=fill.draw(path,arm);b,e=fill.draw(path,arm)
                repeats[key]=a==b and c==e;images[key]=a
                errors+=c["validation_errors"]+e["validation_errors"];warnings+=c["validation_warnings"]+e["validation_warnings"]
            for name in FILLS:
                fill.bind_fill(path,fp[0]["ubo"][3],fp[2],name)
                (path/"uniform.bin").replace(path/"uniform2.bin")
                draw(label+"_"+name,sign+"_normal")
            if label=="candidate":
                fill.bind_fill(path,fp[0]["ubo"][3],fp[2],"zero")
                (path/"uniform.bin").replace(path/"uniform2.bin")
                draw("candidate_wrong_viewport","positive_normal")
                draw("candidate_swapped_images","negative_swapped")
            need(read(path/"vertex.spv",1048576)==v["raw"] and read(path/"capture.spv",16*1024**2)==fp[0]["raw"],"linkdraw_module_unchanged")
        need(all(repeats.values()) and errors==warnings==0,"linkdraw_validation")
        cov={k:fill.coverage(a) for k,a in images.items()}
        need(all(c["written_pixels"]==c["finite_pixels"]>0 and c["distinct_finite_pixels"]>16 for c in cov.values()),"linkdraw_nonvacuous")
        tile_cov={k:[0]*56 for k in images}
        for k,a in images.items():
            for i,row in enumerate(a):
                if fill.written(row):tile_cov[k][(i//fill.W//16)*8+(i%fill.W//16)]+=1
        need(all(min(x)>0 for x in tile_cov.values()),"linkdraw_all_tiles")
        q=dict(cases=56,width=fill.W,height=fill.H,pixels_per_image=fill.P,fill_arms=list(FILLS),
            reference_candidate={f:fill.metric(images["reference_"+f],images["candidate_"+f]) for f in FILLS},
            unselected_fragment_fill_cross={l:fill.metric(images[l+"_zero"],images[l+"_patterned"]) for l in ("reference","candidate")},
            wrong_viewport_negative=fill.metric(images["reference_zero"],images["candidate_wrong_viewport"]),
            swapped_image_negative=fill.metric(images["candidate_zero"],images["candidate_swapped_images"]),
            coverage=cov,nonempty_tiles={k:sum(x>0 for x in a) for k,a in tile_cov.items()},repeat_bit_exact=repeats,
            bounded_uniform_loads=bounds,validation_errors=errors,validation_warnings=warnings,
            reference_vertex_binding_operands_changed=2,reference_fragment_unchanged=True,candidate_pair_unchanged=True,
            distinct_dynamic_ubo_strides=True,dynamic_offsets_sorted_by_set_binding=True,stage_specific_descriptor_visibility=True,
            culling_disabled=True,depth_test_disabled=True,blend_disabled=True,nonconstant_vertex_uv=True,
            all_uniform_bytes_initialized=True,synthetic_textures=2,single_mip=True,linked_pipeline_executed=True,
            raw_payload_exported=False,runtime_binding_verified=False,final_output_verified=False)
    return q

def calibrate(out):
    with tempfile.TemporaryDirectory(prefix="gt-linkdraw-cal-",dir=None) as td:
        d=Path(td);v=[]
        for label,mode in (("reference","reference"),("candidate","negative_y")):
            a=d/(label+".spvasm");b=d/(label+".vert.spv");a.write_text(ys.assembly(mode))
            xfb.run(["spirv-as","--target-env","vulkan1.1",a,"-o",b],"linkdraw_fixture_assemble",30);v.append(vertex.module(b))
        f=[]
        for label,ref in (("reference",True),("candidate",False)):
            a=d/(label+".frag.spv");src=fragment.fixture(ref)
            if ref:src=src.replace("set=2,binding=4","set=0,binding=3").replace("set=2,binding=7","set=2,binding=1")
            fragment.compile_source(a,src);f.append(fragment.census(a))
        rv,av=v;rf,af=f
        pairs=[((0,3),16,(1,2),16),((2,1),32,(1,3),32)]
        # Independent authored named resource coordinates, known from fixture.
        plans=[(rf,(3,0),16,[((0,3),(2,6)),((2,5),(2,1))]),(af,(1,0),16,[((0,2),(0,0)),((0,3),(0,1))])]
        q=execute(rv,av,rf,af,pairs,plans,d,True)
        for m in q["reference_candidate"].values():
            need(m["write_coverage_mismatch_pixels"]==m["nonfinite_pairs"]==0 and m["finite_abs_1e5_components"]==m["compared_components"]>0,"linkdraw_authored_parity")
        need(q["wrong_viewport_negative"]["write_coverage_mismatch_pixels"]>0 and q["swapped_image_negative"]["max_finite_abs_difference"]>0.01,"linkdraw_authored_negatives")
        need(all(m["finite_exact_components"]==m["compared_components"] for m in q["unselected_fragment_fill_cross"].values()),"linkdraw_authored_fill")
    q.update(status="AUTHORED_LINKED_RASTER_AB_PASS",original_read=False,validated_input_modules=4)
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_AUTHORED_LINKED_RASTER_AB_PASS",flush=True)

def actual(a):
    old=prior();old_link=relocate.prior()
    cal=json.loads(read(a.raster_calibration,256*1024))
    need(cal["status"]=="AUTHORED_LINKED_RASTER_AB_PASS" and not cal["original_read"],"linkdraw_calibration")
    captured=[];pairs=[];plans=[]
    def inspect(v,f):
        captured.append((v,f));return linked.inspect(v,f)
    def matrix_pairs(*args):
        q=vertex.actual_pairs(*args);pairs.append(q);return q
    def frag_plan(*args):
        q=fill.plan(*args);plans.extend(q);return q
    ns=SimpleNamespace(private=a.private,decoder=a.decoder,output=a.output.parent/"linked-stage-abi.json",run=a.run,linked_calibration=a.linked_calibration)
    clone(linked.actual,{"inspect":inspect,"vertex":SimpleNamespace(**{**vars(vertex),"actual_pairs":matrix_pairs}),"fill":SimpleNamespace(**{**vars(fill),"plan":frag_plan})})(ns)
    need(json.loads(read(ns.output,256*1024))==old_link and len(captured)==2 and len(pairs)==1 and len(plans)==2,"linkdraw_exact_abi_replay")
    (rv,rf),(av,af)=captured
    q=execute(rv,av,rf,af,pairs[0],plans,a.private,expected=old)
    need(q["bounded_uniform_loads"]==linked.prior()["bounded_uniform_loads"],"linkdraw_fragment_byte_replay")
    q.update(status="OBSERVED_COMPILED_LINKED_RASTER_AB",prior_relocation_run=48973614768,prior_linked_abi_run=48972671763,
             exact_linked_abi_replay=True,reference_relocation_replayed=True,actual_unity_compiled_candidate=True,
             original_binary_mutated=False,original_reference_pair_unmodified=False,production=False,game=False,device=False,XAPK=False,
             general_numeric_equivalence_verified=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_COMPILED_LINKED_RASTER_AB_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","linked-calibration","raster-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            import traceback
            traceback.print_exc()
        else:print("GT_COMPILED_LINKED_RASTER_AB_FAILED "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
