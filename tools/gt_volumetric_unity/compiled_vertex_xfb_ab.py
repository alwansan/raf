"""Private A/B of original and actual Unity-compiled ordinal12 vertex outputs.

Only aggregate numerical comparisons are exported. Both shader binaries are
preserved; the temporary executable copies add reversible Xfb annotations.
"""
import argparse
import contextlib
import io
import json
import re
import struct
import sys
import tempfile
from pathlib import Path

from tools.gt_volumetric_unity.audit import need,read,sha
from tools.gt_volumetric_unity import compiled_reflection as reflection
from tools.gt_volumetric_unity import compiled_matrix_storage_reconciled as storage
from tools.gt_volumetric_unity.compiled_serialized_binding_join import decode,serialized_members
from tools.gt_volumetric_unity.authored_name_canary import name_table
from tools.gt_volumetric_unity.original_vertex_binding_plan import Layout
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb
from scripts.w1_recover_depth_passes import stage_variants

PRIOR=Path("clients/GT/sessions/20261212-volumetric-original-vertex-xfb-actual-48960017072.json")
OLD=Path("clients/GT/sessions/20261209-volumetric-compiled-matrix-output-dependency-actual-48358857319.json")
N=56
R=3
ARMS=("copy_copy","copy_transpose","transpose_copy","transpose_transpose")
FILLS=("zero","dyadic")

def authenticate():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48960017072 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"ab_prior_receipt")
    v=q["observed"]
    need(v["instrumented_copy_executed"] and v["original_instruction_stream_executed"] and not v["unmodified_binary_executed"] and not v["rebuilt_shader_compared"],"ab_prior_scope")
    need(v["total_output_comparisons"]==2016 and v["fill_cross_arm_bit_matches"]==1008 and all(a["categories"]["common"]==1008 and a["repeat_stable"] for a in v["arms"].values()),"ab_prior_numeric")

def vectors():
    # 38 one-lane perturbations of asymmetric base + base + 17 mixed.
    base=[0.75,-0.5,1.25,1.0,-0.375,0.625]+[((i*7+i//4*3)%19-9)/8 for i in range(32)]
    rows=[]
    for i in range(38):
        v=list(base);v[i]+=0.25;rows.append(v)
    rows.append(base)
    for c in range(17):
        rows.append([((c*19+k*13+k*k*3)%41-20)/16 for k in range(38)])
    need(len(rows)==N,"ab_cases")
    return rows

def module(path):
    raw=read(path,1048576);_,rows=xfb.words(raw)
    layout=Layout(rows,reflection.reflect(path,0))
    entries=[x for x in layout.entries if x[0]==0]
    need(len(entries)==1,"ab_entry")
    _,entry,ids=entries[0]
    inputs=[];ports=[];outs=[]
    for r in ids:
        sc=layout.variables.get(r,(None,None,None))[1]
        if sc==1:
            ident,w=layout.input_port(entry,r,ids)
            inputs.append((ident[3],ident[4],w))
        elif sc==3:
            t=layout.pointer(r,3)
            op,types=layout.types.get(t,(None,()))
            paths=[(i,) for i in range(len(types))] if op==30 else [()]
            for p in paths:
                ds=layout.member_decorations(t,p[0]) if p else layout.decorations(r)
                builtin=layout.one(ds,11,1,True)
                loc=layout.one(ds,30,1,True)
                if builtin is not None and builtin!=0:
                    need(loc is None,"ab_builtin_conflict")
                    continue
                coord,w,_=layout.output_port(r,p,ids)
                need((coord[:2]==("builtin",0) and w==4) or (coord[0]=="location" and w==2),"ab_output_type")
                ports.append((r,t,p,0 if coord[0]=="builtin" else 16));outs.append((*coord,w))
    inputs.sort();outs.sort()
    need(len(inputs)==2 and sum(x[2] for x in inputs)==6 and len({x[0] for x in inputs})==2,"ab_inputs")
    need(len(ports)==2 and len({p[0] for p in ports})==2 and len(outs)==2 and sum(x[3] for x in outs)==6,"ab_outputs")
    ubos=[]
    for r,(_,sc,_) in layout.variables.items():
        if sc==2:
            st,c,b,z=layout.descriptor(r);ubos.append((c[0],c[1],z,r,st))
        else:need(sc not in (0,9,12,5349),"ab_other_resources")
    ubos.sort()
    need(len(ubos)==len(layout.ubos)==2 and len({u[:2] for u in ubos})==2,"ab_descriptors")
    need(not any(layout.ref.get(k) for k in ("textures","separate_images","separate_samplers","images","ssbos","push_constants","subpass_inputs","acceleration_structures")),"ab_reflected_resources")
    return dict(raw=raw,layout=layout,entry=entry,entry_name=xfb.name(rows,entry),inputs=inputs,ports=ports,outs=outs,ubos=ubos)

def member_address(m,coord,offset,c,r,expected):
    layout=m["layout"]
    hits=[(i,u) for i,u in enumerate(m["ubos"]) if u[:2]==tuple(coord)]
    need(len(hits)==1,"ab_matrix_slot")
    i,u=hits[0];root,st=u[3:]
    ms=layout.ty(st,30)
    indices=[j for j in range(len(ms)) if layout.one(layout.member_decorations(st,j),35,1,True)==offset]
    need(len(indices)==1,"ab_matrix_member")
    physical,kind,size=layout.uniform_lane(root,(indices[0],c,r))
    need(kind==expected and physical[:2]==tuple(coord) and size==u[2],"ab_matrix_layout")
    return i,physical[2]

def mapped_positions(ref,act,pairs):
    rp=[];cp=[];tp=[]
    for rc,ro,ac,ao in pairs:
        for row in range(4):
            for col in range(4):
                rp.append(member_address(ref,rc,ro,col,row,"row_major_mat4"))
                cp.append(member_address(act,ac,ao,row,col,"vec4_array"))
                tp.append(member_address(act,ac,ao,col,row,"vec4_array"))
    need(all(len(set(x))==32 for x in (rp,cp,tp)) and set(cp)==set(tp),"ab_matrix_alias")
    return rp,cp,tp

def actual_pairs(ref,act,serial,domain):
    rq=ref["layout"].ref;aq=act["layout"].ref
    q=storage.matrix_join(rq,aq,serial,0,act["raw"],domain)
    need(q["expected"]==q["storage_candidates"]==2 and q["identity_collisions"]==0 and all(x["reference_layout"]=="square_mat4" for x in q["rows"]),"ab_matrix_join")
    expected,_=reflection.members(rq,True)
    need(len(expected)==2 and all(len(v)==1 for v in expected.values()),"ab_matrix_names")
    pairs=[]
    for n,(r,) in sorted(expected.items()):
        s,=serial[n];coord,_=decode(s["words"][0],0,"ubo")
        pairs.append((tuple(r["descriptor"]),r["offset"],coord,s["offset"]))
    return pairs

def positions(cp,tp,arm):
    a,b=arm.split("_")
    return (cp if a=="copy" else tp)[:16]+(cp if b=="copy" else tp)[16:]

def capture(m,d,mp,fill,rows,probe):
    d.mkdir()
    vs=bytearray();ubs=[bytearray(),bytearray()]
    sizes=[x[2] for x in m["ubos"]]
    vp=[16*i+4*(c+k) for i,(_,c,w) in enumerate(m["inputs"]) for k in range(w)]
    need(len(vp)==len(set(vp))==6,"ab_input_alias")
    for values in rows:
        vb=bytearray(struct.pack("<8f",*([fill]*8)))
        u=[bytearray(struct.pack("<"+"f"*(n//4),*([fill]*(n//4)))) for n in sizes]
        for off,value in zip(vp,values[:6],strict=True):struct.pack_into("<f",vb,off,value)
        for (j,off),value in zip(mp,values[6:],strict=True):struct.pack_into("<f",u[j],off,value)
        vs.extend(vb*R)
        for j in range(2):ubs[j].extend(u[j])
    (d/"vertex.bin").write_bytes(vs)
    for j in range(2):(d/f"uniform{j}.bin").write_bytes(ubs[j])
    (d/"capture.spv").write_bytes(xfb.instrument(m["raw"],m["entry"],m["ports"]))
    return xfb.readback(d,probe)

def metrics(a,b):
    need(len(a)==len(b)==N*R,"ab_population")
    lanes=[0]*6;basis=mixed=nonfinite=matches=0
    for i,(left,right) in enumerate(zip(a,b,strict=True)):
        for k,(x,y) in enumerate(zip(left,right,strict=True)):
            finite=(x&0x7f800000)!=0x7f800000 and (y&0x7f800000)!=0x7f800000
            if not finite:nonfinite+=1
            if finite and x==y:
                matches+=1;lanes[k]+=1
                if i//R<38:basis+=1
                else:mixed+=1
    return dict(matches=matches,per_lane_matches=lanes,basis_matches=basis,mixed_matches=mixed,nonfinite_pairs=nonfinite)

def stable(a):
    return all(a[i]==a[i//R*R] for i in range(len(a)))

def compare(ref,act,pairs,parent,authored=False):
    need(ref["inputs"]==act["inputs"] and ref["outs"]==act["outs"],"ab_interfaces")
    rp,cp,tp=mapped_positions(ref,act,pairs)
    rows=vectors();caps={};refs={};cand={};arms={}
    with tempfile.TemporaryDirectory(prefix="gt-vertex-ab-",dir=parent) as td:
        d=Path(td)
        for label,m in (("reference",ref),("candidate",act)):
            p=d/label;p.mkdir()
            xfb.header(p,[x[0] for x in m["inputs"]],[u[:3] for u in m["ubos"]],m["entry_name"])
            xfb.compile_runner(p)
        for f in FILLS:
            fill=0.0 if f=="zero" else 0.125
            refs[f],caps["ref_"+f]=capture(ref,d/("ref-"+f),rp,fill,rows,d/"reference/probe")
            for arm in ARMS:
                cand[arm,f],caps[arm+"_"+f]=capture(act,d/(arm+"-"+f),positions(cp,tp,arm),fill,rows,d/"candidate/probe")
    oracle_matches=None
    if authored:
        # Independently compute matrix columns weighted by vertex components.
        # All input values are small exact dyadics; these sums are exact fp32.
        expected=[]
        for v in rows:
            a=[sum(v[6+16*m+4*r+c]*v[c] for m in range(2) for c in range(4)) for r in range(4)]+v[4:6]
            bits=tuple(xfb.norm(x) for x in struct.unpack("<6I",struct.pack("<6f",*a)))
            expected.extend([bits]*R)
        oracle_matches=sum(metrics(refs[f],expected)["matches"] for f in FILLS)
        need(oracle_matches==2016,"ab_authored_oracle")
    for arm in ARMS:
        a={f:metrics(refs[f],cand[arm,f])|{"repeat_stable":stable(cand[arm,f]) and stable(refs[f])} for f in FILLS}
        a["fill_cross_arm"]=metrics(cand[arm,"zero"],cand[arm,"dyadic"])
        a["both_fill_matches"]=sum(a[f]["matches"] for f in FILLS)
        arms[arm]=a
    reference_fill=metrics(refs["zero"],refs["dyadic"])
    need(all(c["validation_errors"]==0 and c["cpu_vulkan"] and c["transform_feedback"] for c in caps.values()),"ab_validation")
    matches=[a for a in ARMS if arms[a]["both_fill_matches"]==2016 and arms[a]["fill_cross_arm"]["matches"]==1008 and all(arms[a][f]["repeat_stable"] for f in FILLS)]
    return dict(cases=N,basis_cases=38,mixed_cases=18,declared_input_components=6,matrix_lanes=32,
        vertices_per_run=N*R,output_comparisons_per_arm_per_fill=N*R*6,total_candidate_comparisons=8*N*R*6,
        arms=arms,reference_fill_cross_arm=reference_fill,reference_repeat_stable=all(stable(x) for x in refs.values()),
        orientation_candidates=matches,all_validation_errors=sum(c["validation_errors"] for c in caps.values()),
        all_validation_warnings=sum(c["validation_warnings"] for c in caps.values()),
        same_float_capabilities=all(c==caps["ref_zero"] for c in caps.values()),
        inverse_byte_identity=True,arithmetic_instructions_modified=False,signed_zero_normalized=True,
        authored_reference_oracle_matches=oracle_matches)

def assembly(mat):
    t="mat" if mat else "arr"
    s=["OpCapability Shader","OpMemoryModel Logical GLSL450",'OpEntryPoint Vertex %main "main" %vin %uv %pos %vary',
       "OpDecorate %vin Location 2","OpDecorate %uv Location 5","OpDecorate %pos BuiltIn Position","OpDecorate %vary Location 0"]
    if not mat:s.append("OpDecorate %arr ArrayStride 16")
    for n,off,set_,b in (("A",16,0 if mat else 1,3 if mat else 2),("B",32,2 if mat else 1,1 if mat else 3)):
        s += [f"OpDecorate %block{n} Block",f"OpMemberDecorate %block{n} 0 Offset {off}",f"OpDecorate %ubo{n} DescriptorSet {set_}",f"OpDecorate %ubo{n} Binding {b}"]
        if mat:s += [f"OpMemberDecorate %block{n} 0 RowMajor",f"OpMemberDecorate %block{n} 0 MatrixStride 16"]
    s += ["%void = OpTypeVoid","%fn = OpTypeFunction %void","%float = OpTypeFloat 32","%v4 = OpTypeVector %float 4","%v2 = OpTypeVector %float 2","%uint = OpTypeInt 32 0"]
    s += [f"%i{i} = OpConstant %uint {i}" for i in range(5)]
    s += ["%mat = OpTypeMatrix %v4 4" if mat else "%arr = OpTypeArray %v4 %i4",
          f"%blockA = OpTypeStruct %{t}",f"%blockB = OpTypeStruct %{t}","%pa = OpTypePointer Uniform %blockA","%pb = OpTypePointer Uniform %blockB","%u4 = OpTypePointer Uniform %v4",
          "%in4 = OpTypePointer Input %v4","%in2 = OpTypePointer Input %v2","%out4 = OpTypePointer Output %v4","%out2 = OpTypePointer Output %v2",
          "%vin = OpVariable %in4 Input","%uv = OpVariable %in2 Input","%pos = OpVariable %out4 Output","%vary = OpVariable %out2 Output","%uboA = OpVariable %pa Uniform","%uboB = OpVariable %pb Uniform",
          "%main = OpFunction %void None %fn","%entry = OpLabel","%v = OpLoad %v4 %vin","%u = OpLoad %v2 %uv"]
    for i in range(4):s.append(f"%x{i} = OpCompositeExtract %float %v {i}")
    for n in ("A","B"):
        for i in range(4):
            s += [f"%p{n}{i} = OpAccessChain %u4 %ubo{n} %i0 %i{i}",f"%m{n}{i} = OpLoad %v4 %p{n}{i}",f"%t{n}{i} = OpVectorTimesScalar %v4 %m{n}{i} %x{i}"]
    terms=[f"%t{n}{i}" for n in ("A","B") for i in range(4)]
    last=terms[0]
    for i,t in enumerate(terms[1:],1):
        s.append(f"%sum{i} = OpFAdd %v4 {last} {t}");last=f"%sum{i}"
    s += [f"OpStore %pos {last}","OpStore %vary %u","OpReturn","OpFunctionEnd"]
    return "\n".join(s)+"\n"

def calibrate(out):
    authenticate()
    with tempfile.TemporaryDirectory(prefix="gt-authored-orientation-") as td:
        d=Path(td)
        for label,mat in (("ref",True),("act",False)):
            (d/(label+".spvasm")).write_text(assembly(mat))
            xfb.run(["spirv-as","--target-env","vulkan1.1",d/(label+".spvasm"),"-o",d/(label+".spv")],"ab_authored_assemble",30)
        ref=module(d/"ref.spv");act=module(d/"act.spv")
        # Authored identities are known independently, not inferred by shape.
        q=compare(ref,act,[((0,3),16,(1,2),16),((2,1),32,(1,3),32)],d,True)
        need(q["orientation_candidates"]==["transpose_transpose"] and q["reference_fill_cross_arm"]["matches"]==1008 and q["reference_repeat_stable"],"ab_authored_orientation")
        need(all(q["arms"][a]["both_fill_matches"]<2016 for a in ARMS if a!="transpose_transpose"),"ab_authored_negatives")
        need(all(q["arms"][a][f]["repeat_stable"] and q["arms"][a][f]["nonfinite_pairs"]==0 for a in ARMS for f in FILLS),"ab_authored_repeat")
    q.update(status="AUTHORED_COMPILED_VERTEX_XFB_AB_PASS",original_read=False,validated_vulkan11_modules=2)
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_COMPILED_VERTEX_XFB_AB_PASS",flush=True)

def actual(a):
    import UnityPy
    authenticate()
    domain=storage.observed_domain(json.loads(read(a.calibration,256*1024)))
    cal=json.loads(read(a.authored,256*1024))
    need(cal["status"]=="AUTHORED_COMPILED_VERTEX_XFB_AB_PASS" and cal["orientation_candidates"]==["transpose_transpose"] and cal["authored_reference_oracle_matches"]==2016 and not cal["original_read"],"ab_calibration")
    old=json.loads(read(OLD,256*1024));now=json.loads(read(a.output.parent/"diagnosis.json",256*1024))
    need(old["run"]==48358857319 and old["conclusion"]=="success" and old["private_cleanup_pass"],"ab_storage_receipt")
    need({k:v for k,v in now.items() if k!="run"}=={k:v for k,v in old["observed"].items() if k!="run"} and now["run"]==a.run,"ab_storage_replay")
    p=a.private;rec=json.loads(read(p/"reference-digests-private.json",4096))
    need(rec["run"]==a.run and sha(p/"reference-1.spv",16*1024**2)==rec["digests"]["1"],"ab_original_digest")
    bundle=p/"bundle/gtprobe"
    data=reflection.selected(bundle,a.decoder)
    need(len(data)==2,"ab_selected_stages")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    need(list(t["platforms"])==[18],"ab_platform")
    sub,=t["m_ParsedForm"]["m_SubShaders"]
    need(len(sub["m_Passes"])==13,"ab_pass_count")
    selected=sub["m_Passes"][12];prog=selected["progVertex"]
    need(len(stage_variants(prog))==3,"ab_route_count")
    serial=serialized_members(prog,name_table(selected["m_NameIndices"]))
    with tempfile.TemporaryDirectory(prefix="gt-compiled-vertex-ab-",dir=p) as td:
        d=Path(td);target=d/"candidate.spv";target.write_bytes(data[0])
        ref=module(p/"reference-1.spv");act=module(target)
        q=compare(ref,act,actual_pairs(ref,act,serial,domain),d)
        need(read(p/"reference-1.spv",1048576)==ref["raw"] and read(target,1048576)==act["raw"],"ab_unchanged_modules")
    q.update(status="OBSERVED_COMPILED_VERTEX_XFB_AB",prior_original_run=48960017072,prior_storage_run=48358857319,
             exact_storage_replay=True,actual_unity_compiled_candidate=True,original_instruction_stream_executed=True,
             candidate_instruction_stream_executed=True,original_binary_unchanged=True,candidate_binary_unchanged=True,
             instrumented_copies_only=True,synthetic_descriptor_bindings=True,runtime_matrix_orientation_verified=False,
             original_numeric_equivalence_verified=False,final_output_verified=False,production=False,game=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_COMPILED_VERTEX_XFB_AB_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","calibration","authored"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        label=str(e)
        print("GT_COMPILED_VERTEX_XFB_AB_FAILED "+(label if isinstance(e,ValueError) and re.fullmatch(r"(ab|xfb|missing_or_duplicate_decoration|unsupported|raw|uniform|reflection|member|array|matrix)[a-z0-9_]*",label) else type(e).__name__),file=sys.stderr,flush=True)
        raise SystemExit(1) from None
