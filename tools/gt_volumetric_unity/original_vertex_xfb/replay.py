"""Private original vertex replay via reversible transform feedback instrumentation."""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from collections import Counter

from tools.gt_volumetric_unity import original_vertex_binding_plan as binding
from tools.gt_volumetric_unity import original_output_numeric_output_replay as numeric
from tools.gt_volumetric_unity import original_output_symbolic_output_dag as symbolic
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_input_interface_identity as interface
from tools.gt_volumetric_unity.authored_vertex_xfb import fixture
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.compiled_reflection import reflect
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.original_vertex_xfb.compose import compose

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-vertex-binding-plan-actual-48959138577.json")
RUNNER=Path("tools/gt_volumetric_unity/authored_vertex_xfb/capture.cpp")
N=56
R=3
GUARD=24
CATEGORIES=("common","fused_only","split_only","outside_models","nonfinite")

def norm(b):
    return 0 if b==0x80000000 else b

def run(args,label,timeout=120):
    p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    # No private resource identifiers or shader source can leave the runner.
    need(p.returncode==0,label)

def words(raw):
    need(len(raw)%4==0 and len(raw)>=20,"xfb_binary")
    w=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(w[0]==0x07230203,"xfb_magic")
    rows=[];i=5
    while i<len(w):
        size=w[i]>>16;op=w[i]&65535
        need(size>0 and i+size<=len(w),"xfb_instruction")
        rows.append((op,tuple(w[i+1:i+size])));i+=size
    return w[:5],rows

def binary(header,rows):
    w=list(header)
    for op,a in rows:w.extend((((len(a)+1)<<16)|op,*a))
    return struct.pack("<"+"I"*len(w),*w)

def capture_annotations(entry,ports):
    extra=[]
    for root,member_type,path,offset in ports:
        extra.extend(((71,(root,36,0)),(71,(root,37,24))))
        if path:
            need(len(path)==1,"xfb_member_path")
            extra.append((72,(member_type,path[0],35,offset)))
        else:extra.append((71,(root,35,offset)))
    need(len(extra)==len(set(extra)),"xfb_unique_annotations")
    return [(17,(53,)),(16,(entry,11))],extra

def instrument(raw,entry,ports):
    header,rows=words(raw)
    lead,extra=capture_annotations(entry,ports)
    cap,mode=lead
    need(cap not in rows and not any(op==16 and len(a)>=2 and a[:2]==(entry,11) for op,a in rows),"existing_xfb")
    for root,st,path,off in ports:
        need(not any(op==71 and a[0]==root and a[1] in (35,36,37) for op,a in rows),"existing_xfb_annotation")
        if path:need(not any(op==72 and a[:2]==(st,path[0]) and a[2]==35 for op,a in rows),"existing_member_offset")
    cp=next(i for i,(op,a) in enumerate(rows) if op!=17)
    rows.insert(cp,cap)
    ep=max(i for i,(op,a) in enumerate(rows) if op in (15,16))+1
    rows.insert(ep,mode)
    ap=next(i for i,(op,a) in enumerate(rows) if op in (19,20,21,22,23,24,25,26,27,28,29,30,31,32,33))
    rows[ap:ap]=extra
    data=binary(header,rows)
    h,check=words(data)
    for row in lead+extra:
        need(check.count(row)==1,"xfb_annotation_count")
        check.remove(row)
    need(binary(h,check)==raw,"xfb_inverse_identity")
    return data

def name(rows,entry):
    a,= [a for op,a in rows if op==15 and a[:2]==(0,entry)]
    s=struct.pack("<"+"I"*len(a[2:]),*a[2:]).split(b"\0",1)[0].decode("ascii")
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",s) is not None,"xfb_entry_name")
    return s

def header(d,locs,descriptors,entry):
    need(len(locs)==len(set(locs))==2 and len(descriptors)==2 and descriptors==sorted(descriptors),"xfb_header")
    need(all(0<=s<8 and 0<=b<4096 and 0<z<=16384 and z%4==0 for s,b,z in descriptors),"xfb_descriptor_bounds")
    need(all(0<=x<32 for x in locs),"xfb_location_bounds")
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",entry) is not None,"xfb_entry")
    text="#pragma once\nconstexpr uint32_t LOC[2]={"+",".join(map(str,locs))+"};\n"
    text+="struct UboInfo { uint32_t set,binding,size; };\nconstexpr UboInfo UBO[2]={"+",".join("{%d,%d,%d}"%x for x in descriptors)+"};\n"
    text+="constexpr const char* ENTRY="+json.dumps(entry)+";\n"
    (d/"layout.hpp").write_text(text)

def compile_runner(d):
    compose(RUNNER,d/"runner.cpp")
    run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"xfb_runner_compile")

def validate(p):
    run(["spirv-val","--target-env","vulkan1.1",p],"xfb_spirv_validation",30)

def readback(d,probe):
    validate(d/"capture.spv")
    run([probe,d],"xfb_execution",120)
    caps=json.loads(read(d/"caps.json",16384))
    need(caps["cpu_vulkan"] and caps["transform_feedback"] and caps["validation_errors"]==0,"xfb_validation")
    raw=read(d/"capture.bin",1048576)
    need(len(raw)==48+N*R*24 and raw[:24]==raw[-24:]==b"\xa5"*24,"xfb_guards")
    values=[struct.unpack_from("<6I",raw,24+i*24) for i in range(N*R)]
    return [tuple(map(norm,row)) for row in values],caps

def calibration(out):
    # Extend the existing 56-case authored shader with a second independent
    # descriptor in a sparse set; preserve its exact arithmetic and expected
    # outputs. Round-trip remove/reinsert Xfb declarations at binary level.
    with tempfile.TemporaryDirectory(prefix="gt-dual-xfb-") as td:
        d=Path(td)
        fixture.prepare(d)
        src=fixture.assembly()
        src=src.replace("OpDecorate %ubo Binding 3\n","OpDecorate %ubo Binding 3\nOpDecorate %ubo2 DescriptorSet 2\nOpDecorate %ubo2 Binding 1\n")
        src=src.replace("%ubo = OpVariable %up Uniform\n","%ubo = OpVariable %up Uniform\n%ubo2 = OpVariable %up Uniform\n")
        for i in range(4,8):
            a=f"%ptr{i} = OpAccessChain %u4 %ubo %i0 %i{i}"
            need(src.count(a)==1,"xfb_authored_anchor")
            src=src.replace(a,a.replace("%ubo ","%ubo2 "))
        (d/"dual.spvasm").write_text(src)
        run(["spirv-as","--target-env","vulkan1.1",d/"dual.spvasm","-o",d/"dual.spv"],"xfb_authored_assemble",30)
        validate(d/"dual.spv")
        raw=read(d/"dual.spv",1048576)
        h,rows=words(raw)
        layout=binding.Layout(rows,reflect(d/"dual.spv",0))
        _,entry,ids=next(x for x in layout.entries if x[0]==0)
        ports=[]
        for r in ids:
            if layout.variables.get(r,(None,None,None))[1]!=3:continue
            coord,w,t=layout.output_port(r,(),ids)
            ports.append((r,t,(),0 if coord[0]=="builtin" else 16))
        need(len(ports)==2,"xfb_authored_ports")
        lead,ann=capture_annotations(entry,ports)
        for x in lead+ann:
            need(rows.count(x)==1,"xfb_authored_annotations")
            rows.remove(x)
        uninstrumented=binary(h,rows)
        (d/"plain.spv").write_bytes(uninstrumented);validate(d/"plain.spv")
        (d/"capture.spv").write_bytes(instrument(uninstrumented,entry,ports))
        header(d,[2,5],[(0,3,144),(2,1,144)],"main")
        ub=read(d/"uniform.bin",1048576)
        b0=bytearray(ub);b1=bytearray(ub)
        for i in range(N):
            struct.pack_into("<16f",b0,i*144+80,*([7.25]*16))
            struct.pack_into("<16f",b1,i*144+16,*([-3.5]*16))
        (d/"uniform0.bin").write_bytes(b0);(d/"uniform1.bin").write_bytes(b1)
        compile_runner(d)
        rows,caps=readback(d,d/"probe")
        host=fixture.ctypes.CDLL("libm.so.6").fmaf
        host.argtypes=[fixture.ctypes.c_float]*3;host.restype=fixture.ctypes.c_float
        matches=0;split_cancel=0;repeat=True
        for i,v in enumerate(fixture.vectors()):
            want=fixture.oracle(tuple(fixture.bits(x) for x in v[:5]),tuple(fixture.bits(x) for x in v[5:]),host)
            for r in range(R):
                got=rows[i*R+r]
                repeat &= got==rows[i*R]
                matches+=sum(x==y for x,y in zip(got,want))
                if i==38:split_cancel+=int(got[5]==0 and got[0] in (want[0],0))
                else:need(got==want,"xfb_dual_descriptor_control")
        need(matches in (1005,1008) and split_cancel==3 and repeat,"xfb_dual_transport")
    result=dict(status="AUTHORED_DUAL_DESCRIPTOR_XFB_PASS",cases=N,vertices=N*R,comparisons=N*R*6,
                fused_oracle_matches=matches,accepted_cancellation_variants=3,repeat_stable=True,
                dual_descriptor_transport=True,sparse_set_layout=True,xfb_inverse_identity=True,
                guard_bytes_intact=True,capabilities=caps,original_read=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_DUAL_DESCRIPTOR_XFB_PASS",flush=True)

class SplitHost(numeric.Host):
    def calc(self,tag,bits):
        if tag=="fma":
            return super().calc("fadd",[super().calc("fmul",bits[:2]),bits[2]])
        return super().calc(tag,bits)

def split_graph(d,k,values,memo):
    if k in memo:return memo[k]
    tag,children,leaf=d.nodes[k]
    if tag in ("input","uniform"):b=values[numeric.leaf_key(tag,leaf)]
    elif tag=="literal":b=numeric.pack(numeric.unpack(leaf[2]))
    else:
        args=[split_graph(d,x,values,memo) for x in children]
        if tag in numeric.ALIASES:b=args[0]
        elif tag=="fma":b=numeric.exact("fadd",[numeric.exact("fmul",args[:2]),args[2]])
        else:b=numeric.exact(tag,args)
    memo[k]=b
    return b

def original_capture(ix,types,ops,constants,imports,seeds,targets,edges,classes,p,old):
    # Re-authenticate all binding details. Derive private coordinates afresh,
    # not from public counts, and capture actual Position/Varying interfaces.
    need(binding.capture_plan(ix,types,ops,constants,imports,seeds,targets,edges,classes,p)==
         {k:v for k,v in old.items() if k not in ("status","prior_numeric_run","prior_fma_run","exact_prior_numeric_replay","original_spirv_executed","original_shader_mutated","runtime_vertex_binding_verified","runtime_descriptor_binding_verified","final_output_verified","numeric_equivalence_verified","production","game","device","XAPK")},"xfb_prior_abi")
    raw=read(p,1048576)
    layout=binding.Layout(ix.rows,reflect(p,0))
    _,entry,ids=next(x for x in layout.entries if x[0]==0)
    declared=[]
    for r in ids:
        if layout.variables.get(r,(None,None,None))[1]==1:
            identity,w=layout.input_port(entry,r,ids)
            declared.append((identity,w))
    declared.sort(key=lambda x:x[0][3])
    need(len(declared)==2 and len({x[0][3] for x in declared})==2,"xfb_vertex_locations")
    locs=[x[0][3] for x in declared]
    descriptors=[]
    for r,(_,sc,_) in layout.variables.items():
        if sc==2:
            st,coord,b,size=layout.descriptor(r)
            descriptors.append((*coord,size))
    descriptors.sort()
    need(len(descriptors)==2,"xfb_ubo_population")
    block_idx={x[:2]:i for i,x in enumerate(descriptors)}
    graph=symbolic.Dag(ix,types,ops,constants,imports,targets,edges)
    sinks=[]
    for label,i,base in sorted(seeds,key=lambda x:0 if x[0]=="position" else 1):
        need(label in ("position","varying") and base==0 and graph.width(i)==(4 if label=="position" else 2),"xfb_sink_type")
        for n in range(graph.width(i)):sinks.append((i,n));graph.walk((i,n))
    need(len(sinks)==6 and len(graph.nodes)==176,"xfb_sink_population")
    keys=sorted({numeric.leaf_key(tag,leaf) for tag,_,leaf in graph.nodes.values() if tag in ("input","uniform")})
    need(len(keys)==37,"xfb_key_population")
    key_pos={}
    for k in keys:
        kind,identity=k
        if kind=="input":
            fn,r,tag,loc,c=identity
            need(tag=="location" and fn==entry and loc in locs and 0<=c<4,"xfb_input_identity")
            key_pos[k]=("v",locs.index(loc)*16+c*4)
        else:
            coord,shape,size=layout.uniform_lane(*identity)
            need(shape=="row_major_mat4","xfb_uniform_orientation")
            key_pos[k]=(block_idx[coord[:2]],coord[2])
    need(len(set(key_pos.values()))==37,"xfb_physical_alias")
    ports=[]
    for label,i,base in seeds:
        hits=[(f,a,ix.resolve(a[0])) for f,b,pos,a in ix.stores if len(a)==2 and a[1]==i and ix.pointee(a[0]) and ix.pointee(a[0])[0]==3]
        need(len(hits)==1 and hits[0][2] is not None,"xfb_output_store")
        f,a,(r,sub,t)=hits[0]
        coord,w,_=layout.output_port(r,sub,ids)
        need(w==(4 if label=="position" else 2),"xfb_output_width")
        ports.append((r,layout.pointer(r,3),sub,0 if label=="position" else 16))
    need(len(ports)==2 and len({p[0] for p in ports})==2,"xfb_output_roots")
    captured=instrument(raw,entry,ports)
    fused=[];split=[];vectors=list(numeric.vectors(keys))
    need(len(vectors)==N,"xfb_case_count")
    fused_host=numeric.Host();split_host=SplitHost()
    for values in vectors:
        fm={};sm={}
        fraw=numeric.Raw(ix,types,ops,constants,imports,targets,edges,values,fused_host)
        sraw=numeric.Raw(ix,types,ops,constants,imports,targets,edges,values,split_host)
        f=tuple(numeric.eval_dag(graph,k,values,fm) for k in sinks)
        s=tuple(split_graph(graph,k,values,sm) for k in sinks)
        need(f==tuple(fraw.eval(k) for k in sinks) and s==tuple(sraw.eval(k) for k in sinks) and fm==fraw.memo and sm==sraw.memo,"xfb_dual_oracle")
        fused.append(f);split.append(s)
    result={};captures={}
    # All declared attributes/UBO bytes are initialized. The second fill is
    # independent of the 37 certified leaves and checks hidden dependencies.
    with tempfile.TemporaryDirectory(prefix="gt-original-xfb-",dir=str(p.parent.parent)) as td:
        d=Path(td);header(d,locs,descriptors,name(tuple((op,tuple(a)) for op,a in ix.rows),entry));compile_runner(d)
        for arm,fill in (("zero",0),("dyadic",numeric.pack(0.125))):
            a=d/arm;a.mkdir()
            vb=bytearray();ubs=[bytearray(),bytearray()]
            for values in vectors:
                v=bytearray(struct.pack("<8I",*([fill]*8)))
                u=[bytearray(struct.pack("<"+"I"*(z//4),*([fill]*(z//4)))) for _,_,z in descriptors]
                for k,b in values.items():
                    target,offset=key_pos[k]
                    struct.pack_into("<I",v if target=="v" else u[target],offset,b)
                vb.extend(v*R)
                for j in range(2):ubs[j].extend(u[j])
            (a/"vertex.bin").write_bytes(vb)
            for j in range(2):(a/f"uniform{j}.bin").write_bytes(ubs[j])
            (a/"capture.spv").write_bytes(captured)
            rows,caps=readback(a,d/"probe");captures[arm]=rows
            cat={k:0 for k in CATEGORIES};lanes=[{k:0 for k in CATEGORIES} for _ in range(6)]
            stable=True
            for i in range(N):
                for r in range(R):
                    got=rows[i*R+r];stable &= got==rows[i*R]
                    for k,(x,f,s) in enumerate(zip(got,fused[i],split[i])):
                        label="nonfinite" if x&0x7f800000==0x7f800000 else "common" if x==f==s else "fused_only" if x==f else "split_only" if x==s else "outside_models"
                        cat[label]+=1;lanes[k][label]+=1
            result[arm]=dict(categories=cat,per_lane=lanes,repeat_stable=stable,guard_bytes_intact=True,capabilities=caps,
                             fused_model_matches=cat["common"]+cat["fused_only"],split_model_matches=cat["common"]+cat["split_only"])
    cross=sum(x==y for a,b in zip(captures["zero"],captures["dyadic"]) for x,y in zip(a,b))
    need(read(p,1048576)==raw,"xfb_original_unchanged")
    return dict(arms=result,fill_cross_arm_bit_matches=cross,cases=N,repeats=R,vertices_per_arm=N*R,output_comparisons_per_arm=N*R*6,
                total_output_comparisons=2*N*R*6,input_identities=5,uniform_identities=32,output_lanes=6,
                original_binary_unchanged=True,xfb_inverse_identity=True,original_instruction_stream_executed=True,
                instrumented_copy_executed=True,arithmetic_instructions_modified=False,unmodified_binary_executed=False,
                synthetic_vertex_and_descriptor_bindings=True,exact_host_rational_parity=True,signed_zero_normalized=True)

def observe(a):
    rec=json.loads(read(RECEIPT,256*1024))
    need(rec["run"]==48959138577 and rec["artifact_digest_locally_verified"] and rec["independent_aggregate_pass"] and rec["observed"]["replay_layout_ready"],"xfb_binding_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"dual-descriptor-xfb-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_DUAL_DESCRIPTOR_XFB_PASS" and cal["dual_descriptor_transport"] and cal["xfb_inverse_identity"] and not cal["original_read"],"xfb_calibration")
    p=a.private/"1/named.spv";raw=read(p,1048576)
    captures=[]
    def plan(*args):
        need(not captures,"xfb_capture_once")
        captures.append(args)
        return binding.capture_plan(*args)
    result=clone(binding.observe,{"capture_plan":plan})(a)
    old=rec["observed"]
    need(len(captures)==1 and json.loads(read(a.output.parent/"vertex-binding-plan.json",256*1024))==old,"xfb_binding_replay")
    need(captures[0][-1]==p,"xfb_original_path")
    obs=original_capture(*captures[0],old)
    need(read(p,1048576)==raw,"xfb_original_unchanged")
    data=dict(status="OBSERVED_ORIGINAL_INSTRUMENTED_VERTEX_XFB",prior_binding_run=48959138577,prior_numeric_run=48949238182,
              prior_fma_run=48957238722,exact_prior_binding_replay=True,**obs,original_shader_mutated=False,
              runtime_vertex_binding_verified=False,runtime_descriptor_binding_verified=False,
              numeric_equivalence_verified=False,final_output_verified=False,device_float_controls_verified=False,
              rebuilt_shader_compared=False,production=False,game=False,device=False,XAPK=False)
    (a.output.parent/"original-vertex-xfb.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_INSTRUMENTED_VERTEX_XFB_OBSERVED",flush=True)
    return result

if __name__=="__main__":
    if "--xfb-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--xfb-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibration(p.parse_args().output)
    else:clone(join.main,{"observe":observe})()
