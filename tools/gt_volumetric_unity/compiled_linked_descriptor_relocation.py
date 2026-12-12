"""Reversible Binding-only diagnostic relocation of the independently translated
reference vertex module. No production mutation or linked pipeline execution.
Private SPIR-V, coordinates and pixel readback never leave the job.
"""
import argparse
import json
import struct
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_linked_stage_abi as linked
from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as vertex
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as fragment
from tools.gt_volumetric_unity import compiled_vertex_raster_convention as raster
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-linked-stage-abi-actual-48972671763.json")

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48972671763 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"relocate_prior")
    d=q["observed"];r=d["arms"]["reference"];c=d["arms"]["candidate"]
    need(r["cross_stage_collisions"]==r["incompatible_type_count_or_size_collisions"]==2 and r["unique_descriptor_slots"]==5 and not r["isolated_linked_abi_ready"] and c["isolated_linked_abi_ready"] and c["unique_descriptor_slots"]==7 and not d["linked_pipeline_executed"],"relocate_prior_scope")
    return d

def validate_plan(v,f,new):
    slots={u[3]:tuple(u[:2]) for u in v["ubos"]}
    need(set(slots)==set(new),"relocate_roots")
    need(len(set(new.values()))==len(new)==2 and not set(new.values())&set(f["roots"]),"relocate_collision")
    for root,old in slots.items():
        x=new[root]
        need(x[0]==old[0] and 0<=x[0]<8 and 0<=x[1]<4096,"relocate_set_bound")
        need((old in f["roots"])==(x!=old),"relocate_only_conflicts")
    return {root:(old[1],new[root][1]) for root,old in slots.items() if old!=new[root]}

def plan(v,f):
    old={u[3]:tuple(u[:2]) for u in v["ubos"]}
    occupied=set(old.values())|set(f["roots"])
    new={}
    for root,c in sorted(old.items(),key=lambda kv:kv[1]):
        if c not in f["roots"]:new[root]=c;continue
        available=next(((c[0],b) for b in range(4096) if (c[0],b) not in occupied),None)
        need(available is not None,"relocate_no_slot")
        new[root]=available;occupied.add(available)
    validate_plan(v,f,new)
    return new

def rewrite(raw,changes):
    header,rows=xfb.words(raw);out=list(header);seen=set()
    for op,args in rows:
        a=list(args)
        if op==71 and len(a)>=2 and a[0] in changes and a[1]==33:
            root=a[0];before,after=changes[root]
            need(len(a)==3 and root not in seen and a[2]==before and before!=after,"relocate_unique_binding_operand")
            a[2]=after;seen.add(root)
        out.extend([((len(a)+1)<<16)|op,*a])
    need(seen==set(changes),"relocate_missing_binding")
    return struct.pack("<"+"I"*len(out),*out)

def compare(v,f,positions,parent):
    before=linked.inspect(v,f);new=plan(v,f);changes=validate_plan(v,f,new)
    raw=v["raw"];replacement=rewrite(raw,changes)
    rev=rewrite(replacement,{k:(b,a) for k,(a,b) in changes.items()})
    need(rev==raw and len(raw)==len(replacement),"relocate_inverse")
    h0,r0=xfb.words(raw);h1,r1=xfb.words(replacement)
    need(h0==h1 and len(r0)==len(r1),"relocate_structure")
    differing=[(x,y) for x,y in zip(r0,r1,strict=True) if x!=y]
    need(len(differing)==len(changes) and all(x[0]==y[0]==71 and len(x[1])==len(y[1])==3 and x[1][:2]==y[1][:2] and x[1][1]==33 and changes.get(x[1][0])==(x[1][2],y[1][2]) for x,y in differing),"relocate_independent_delta")
    count=sum(x!=y for x,y in zip(struct.iter_unpack("<I",raw),struct.iter_unpack("<I",replacement),strict=True))
    need(count==len(changes)==before["cross_stage_collisions"],"relocate_word_count")
    with tempfile.TemporaryDirectory(prefix="gt-private-relocation-",dir=parent) as td:
        d=Path(td);target=d/"relocated.spv";target.write_bytes(replacement)
        moved=vertex.module(target)
        need(moved["entry"]==v["entry"] and moved["inputs"]==v["inputs"] and moved["outs"]==v["outs"] and moved["ports"]==v["ports"],"relocate_interfaces")
        actual={u[3]:tuple(u[:2]) for u in moved["ubos"]}
        need(actual==new and {u[3]:(u[2],u[4]) for u in moved["ubos"]}=={u[3]:(u[2],u[4]) for u in v["ubos"]},"relocate_block_identity")
        # Re-resolve the same typed matrix addresses by root and private coordinate,
        # not by the previous (possibly changed) sorted descriptor ordinal.
        def mapped(module,old):
            dest=new[old[0]] if module is moved else old[1]
            return vertex.member_address(module,dest,old[2],old[3],old[4],"row_major_mat4")
        rp=[mapped(v,x) for x in positions];mp=[mapped(moved,x) for x in positions]
        need(len(rp)==len(mp)==len(set(rp))==len(set(mp))==32,"relocate_matrix_population")
        need(all(v["ubos"][i][3]==moved["ubos"][j][3] and a==b for (i,a),(j,b) in zip(rp,mp,strict=True)),"relocate_matrix_identity")
        after=linked.inspect(moved,f)
        need(after["isolated_linked_abi_ready"] and after["unique_descriptor_slots"]==7,"relocate_link_ready")
        # Positive and negative viewport independently, but no actual fragment
        # execution here. Verify authored fragment is identical between arms.
        cases=raster.vectors()
        raster.setup(v,d/"before",rp,cases);raster.setup(moved,d/"after",mp,cases)
        need(read(d/"before/fragment.spv",1048576)==read(d/"after/fragment.spv",1048576),"relocate_same_diagnostic_fragment")
        metrics={};repeat={};coverage={};errors=warnings=0
        for sign in raster.SIGNS:
            imgs={}
            for arm in ("before","after"):
                data,caps=raster.draw(d/arm,sign)
                again,c2=raster.draw(d/arm,sign)
                key=arm+"_"+sign
                repeat[key]=(data==again and caps==c2);coverage[key]=raster.coverage(data);imgs[arm]=data
                errors+=caps["validation_errors"]+c2["validation_errors"]
                warnings+=caps["validation_warnings"]+c2["validation_warnings"]
            metrics[sign]=raster.compare_pixels(imgs["before"],imgs["after"])
        need(all(repeat.values()) and errors==warnings==0,"relocate_transport")
        need(all(c["nonempty_tiles"]==raster.N and c["min_tile_coverage"]>0 for c in coverage.values()),"relocate_nonvacuous")
        need(all(m["exact_rgba_pixels"]==m["coverage_equal_pixels"]==raster.PIXELS and m["joint_covered_pixels"]>0 and m["joint_exact_rgba_pixels"]==m["joint_covered_pixels"] for m in metrics.values()),"relocate_raster_parity")
        need(read(d/"before/capture.spv",1048576)==raw and read(d/"after/capture.spv",1048576)==replacement and read(target,1048576)==replacement,"relocate_bytes_preserved")
    return dict(before=before,after=after,changed_binding_operands=count,changed_descriptor_sets=0,
                exact_inverse_byte_identity=True,independent_instruction_delta_verified=True,
                exact_matrix_byte_lanes=32,fragment_binary_unchanged=True,reference_input_bytes_unchanged=True,
                cases=raster.N,pixels_per_image=raster.PIXELS,comparisons=metrics,repeat_bit_exact=repeat,coverage=coverage,
                validation_errors=errors,validation_warnings=warnings,diagnostic_fragment_only=True,
                linked_pipeline_executed=False,private_coordinates_or_payload_exported=False)

def positions(v,rows):
    # Rows are already authenticated in the linked matrix mapping.
    rmap={tuple(u[:2]):u[3] for u in v["ubos"]}
    need(len(rows)==2 and len(rmap)==2,"relocate_matrix_rows")
    return [(rmap[tuple(c)],tuple(c),off,col,row) for c,off in rows for row in range(4) for col in range(4)]

def calibrate(out):
    with tempfile.TemporaryDirectory(prefix="gt-relocation-cal-") as td:
        d=Path(td);asm=d/"vertex.spvasm";spv=d/"vertex.spv"
        asm.write_text(vertex.assembly(True))
        xfb.run(["spirv-as","--target-env","vulkan1.1",asm,"-o",spv],"relocate_fixture",30)
        v=vertex.module(spv);src=fragment.fixture(True)
        p=d/"clean.spv";fragment.compile_source(p,src);clean=fragment.census(p)
        noop=plan(v,clean)
        need(not validate_plan(v,clean,noop) and rewrite(v["raw"],{})==v["raw"],"relocate_noop")
        p=d/"conflict.spv"
        fragment.compile_source(p,src.replace("set=2,binding=4","set=0,binding=3").replace("set=2,binding=7","set=2,binding=1"))
        f=fragment.census(p)
        need(linked.inspect(v,f)["cross_stage_collisions"]==2,"relocate_cal_conflicts")
        rejected=False
        try:validate_plan(v,f,{u[3]:tuple(u[:2]) for u in v["ubos"]})
        except ValueError:rejected=True
        need(rejected,"relocate_occupied_negative")
        q=compare(v,f,positions(v,[((0,3),16),((2,1),32)]),d)
        need(q["changed_binding_operands"]==2,"relocate_cal_count")
    out.write_text(json.dumps(dict(status="AUTHORED_LINKED_RELOCATION_PASS",original_read=False,controls=4,validated_modules=4,noop_exact=True,occupied_plan_rejected=True,observed=q),sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_LINKED_RELOCATION_PASS",flush=True)

def actual(a):
    old=prior()
    cal=json.loads(read(a.relocation_calibration,256*1024))
    need(cal["status"]=="AUTHORED_LINKED_RELOCATION_PASS" and cal["controls"]==4 and not cal["original_read"],"relocate_calibration")
    captured=[]
    def capture(v,f):
        q=linked.inspect(v,f);captured.append((v,f));return q
    temp=a.output.parent/"linked-stage-abi.json"
    ns=SimpleNamespace(private=a.private,decoder=a.decoder,output=temp,run=a.run,linked_calibration=a.linked_calibration)
    clone(linked.actual,{"inspect":capture})(ns)
    need(json.loads(read(temp,256*1024))==old and len(captured)==2,"relocate_exact_linked_replay")
    v,f=captured[0]
    # Exact same ordering as vertex.actual_pairs, independently replayed above.
    named,_=vertex.reflection.members(v["layout"].ref,True)
    need(len(named)==2 and all(len(xs)==1 for xs in named.values()),"relocate_named_matrices")
    rows=[(tuple(xs[0]["descriptor"]),xs[0]["offset"]) for _,xs in sorted(named.items())]
    q=compare(v,f,positions(v,rows),a.private)
    need(q["changed_binding_operands"]==2 and q["before"]==old["arms"]["reference"],"relocate_actual_count")
    q.update(status="OBSERVED_LINKED_REFERENCE_DESCRIPTOR_RELOCATION",prior_linked_abi_run=48972671763,
             exact_prior_linked_abi_replay=True,candidate_unchanged=True,actual_original_derived_vertex_diagnostic_executed=True,
             original_binary_mutated=False,runtime_binding_verified=False,final_output_verified=False,
             production=False,game=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_LINKED_REFERENCE_DESCRIPTOR_RELOCATION_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","linked-calibration","relocation-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            import traceback
            traceback.print_exc()
        else:print("GT_LINKED_REFERENCE_DESCRIPTOR_RELOCATION_FAILED "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
