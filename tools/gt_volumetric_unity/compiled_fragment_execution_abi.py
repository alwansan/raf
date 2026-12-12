"""Private execution-ABI census for the selected original and Unity fragment stages.

No private resource names, coordinates, offsets, literal values, module bytes,
or pixel payloads leave the process. This is a binding/execution-plan admission
test, not an execution or semantic-equivalence claim.
"""
import argparse
import collections
import contextlib
import io
import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.gt_volumetric_unity.audit import need, read, sha
from tools.gt_volumetric_unity import compiled_reflection as refl
from tools.gt_volumetric_unity import compiled_serialized_binding_join as binding
from tools.gt_volumetric_unity.authored_name_canary import name_table, common_rows
from tools.gt_volumetric_unity.authored_same_type_lod_dataflow import coordinates
from tools.gt_volumetric_unity.original_vertex_binding_plan import Layout
from tools.gt_volumetric_unity.original_vertex_xfb.replay import words
from scripts.w1_recover_depth_passes import stage_variants

RECEIPT = Path("clients/GT/sessions/20261212-volumetric-compiled-vertex-raster-convention-actual-48964613308.json")
OLD = Path("clients/GT/sessions/20261209-volumetric-compiled-matrix-output-dependency-actual-48358857319.json")
MODES = ("implicit", "explicit_lod", "explicit_grad", "unsupported")

def prior():
    q = json.loads(read(RECEIPT, 256*1024))
    need(q["run"] == 48964613308 and q["conclusion"] == "success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"], "frag_prior")
    d=q["observed"]
    need(d["unmodified_vertex_binaries_executed"] and d["diagnostic_fragment_only"] and not d["actual_original_fragment_executed"] and not d["unity_runtime_viewport_verified"], "frag_prior_scope")
    need(all(d["comparisons"][k]["exact_rgba_pixels"] == 57344 and d["comparisons"][k]["joint_covered_pixels"] == 11176 for k in ("positive_negative", "negative_positive")), "frag_prior_pixels")
    need(all(d["repeat_bit_exact"].values()) and d["validation_errors"] == d["validation_warnings"] == 0, "frag_prior_repeat")
    return q

def compile_source(path, source):
    path.with_suffix(".frag").write_text(source)
    p=subprocess.run(["glslangValidator","-V","--target-env","vulkan1.1","-S","frag","-o",str(path),str(path.with_suffix(".frag"))],capture_output=True,timeout=30)
    # Only called with authored fixtures.
    if p.returncode:
        print("GT_FRAGMENT_AUTHORED_COMPILE_ERROR",p.stderr.decode(errors="replace")[-1200:],file=sys.stderr)
    need(p.returncode==0,"frag_fixture_compile")

def census(path):
    raw=read(path,16*1024**2)
    q=refl.reflect(path,4)
    _,rows=words(raw)
    lay=Layout(rows,q)
    entries=[r for r in lay.entries if r[0]==4]
    need(len(entries)==1 and len(lay.entries)==1,"frag_entry")
    _,entry,ids=entries[0]
    types=dict(lay.types)
    for op,a in rows:
        if op in (20,25,26,27):
            need(a[0] not in types,"frag_duplicate_type")
            types[a[0]]=(op,a[1:])
    result_type={}; ptrs={}; loads={}; copies={}; pairs={}; const={}; stores=[]
    for op,a in rows:
        # Validated module. Only known typed result instructions are admitted
        # for the particular direct descriptor chain and uniform pointer loads.
        if op in (41,42,43,44,45,46,59,61,65,66,67,70,79,80,81,82,83,86,87,88,100) and len(a)>=2:
            result_type[a[1]]=a[0]
        if op==43 and len(a)==3:
            const[a[1]]=(a[0],a[2])
        elif op==46 and len(a)==2:
            const[a[1]]=(a[0],0)
        if op in (65,66) and len(a)>=4:
            ptrs[a[1]]=(a[2],tuple(a[3:]))
        elif op==61 and len(a)>=3:
            loads[a[1]]=a
        elif op==83 and len(a)==3:
            copies[a[1]]=a[2]
        elif op==86 and len(a)==4:
            pairs[a[1]]=a
        elif op==62 and len(a)>=2:
            stores.append(a)
    def integer(i):
        x=const.get(i)
        return x[1] if x and types.get(x[0]) in ((21,(32,0)),(21,(32,1))) and x[1]<2**31 else None
    def follow(i,seen=()):
        if i in seen or len(seen)>=32:return None
        if i not in copies:return i
        return follow(copies[i],seen+(i,))
    def pointer(i,seen=()):
        if i in seen or len(seen)>=32:return None
        if i in lay.variables:return i,()
        if i in copies:return pointer(copies[i],seen+(i,))
        if i in ptrs:
            b,ix=ptrs[i];p=pointer(b,seen+(i,))
            if p is not None:return p[0],p[1]+tuple(integer(j) for j in ix)
        return None
    def pointed(t):
        op,a=types.get(t,(0,()))
        return a if op==32 and len(a)==2 else None
    def ptr_storage(i):
        p=pointed(result_type.get(i))
        return p[0] if p else None

    families={k:coordinates(q,k) for k in ("separate_images","separate_samplers","ubos")}
    need(not any(q.get(k) for k in ("textures","images","ssbos","push_constants","subpass_inputs","acceleration_structures","storage_images","atomic_counters")),"frag_extra_reflected_resources")
    need(tuple(len(families[k]) for k in ("separate_images","separate_samplers","ubos"))==(2,2,1),"frag_descriptor_population")
    need(len(set().union(*(set(v) for v in families.values())))==5,"frag_descriptor_collision")
    roots={}; raw_types={}; ubos=[]
    for root,(_,sc,_) in lay.variables.items():
        if sc==2:
            st,c,b,z=lay.descriptor(root)
            need(0<z<=16384 and z%4==0 and c not in roots,"frag_ubo_bounds")
            roots[c]=(root,"ubo");ubos.append((root,st,c,z))
        elif sc==0:
            ty=lay.pointer(root,0)
            ds=lay.decorations(root)
            c=(lay.one(ds,34,1),lay.one(ds,33,1))
            need(c not in roots,"frag_raw_descriptor_collision")
            op,a=types.get(ty,(0,()))
            if op==25:
                # float sampled, nonarray, single-sample 2D texture.
                need(len(a)==7 and types.get(a[0])==(22,(32,)) and a[1]==1 and a[2] in (0,1,2) and a[3:]==(0,0,1,0),"frag_image_raw_type")
                kind="separate_images";raw_types[c]=(a[2],a[3],a[4],a[5],a[6])
                need(families[kind].get(c,{}).get("type")=="texture2D","frag_image_reflection")
            elif op==26:
                need(not a,"frag_sampler_raw_type")
                kind="separate_samplers"
                need(families[kind].get(c,{}).get("type")=="sampler","frag_sampler_reflection")
            else:raise ValueError("frag_unsupported_descriptor_type")
            roots[c]=(root,kind)
        else:
            need(sc not in (9,11,12,5349),"frag_extra_raw_resource")
    need(set(roots)==set().union(*(set(v) for v in families.values())) and len(ubos)==1,"frag_raw_reflection_population")
    root_coord={r:c for c,(r,k) in roots.items()}
    def resource(i,kind):
        i=follow(i)
        a=loads.get(i)
        if a is None or len(a)!=3:return None
        p=pointer(a[2])
        if p is None or p[1] or p[0] not in root_coord:return None
        c=root_coord[p[0]]
        if roots[c][1]!=kind:return None
        if lay.pointer(p[0],0)!=a[0]:return None
        return c
    graph={}
    for i,a in pairs.items():
        x=resource(a[2],"separate_images");y=resource(a[3],"separate_samplers")
        if x is None or y is None:continue
        if types.get(a[0])!=(27,(lay.pointer(roots[x][0],0),)):continue
        graph[i]=(x,y)
    # Independent direct sampled-image joins agree with previously calibrated
    # name mapping. A declaration or OpSampledImage alone is not a sample event.
    edge_set=set(graph.values())
    need(len(graph)==len(pairs) and edge_set==binding.graph(raw,q),"frag_direct_graph")
    signatures=collections.defaultdict(list); modes=collections.Counter();unsupported=collections.Counter()
    sample_types=collections.Counter()
    sample_events=0;resolved=0
    for op,a in rows:
        if not (87<=op<=99 or 101<=op<=107 or 305<=op<=316):
            continue
        sample_events+=1
        if op not in (87,88) or len(a)<4:
            unsupported[str(op)]+=1;modes["unsupported"]+=1;continue
        edge=graph.get(follow(a[2]))
        mask=0 if len(a)==4 else a[4]
        operand_class="none";literal=None;mode="unsupported"
        if op==87 and len(a)==4:
            mode="implicit"
        elif op==88 and len(a)==6 and mask==2:
            mode="explicit_lod"
            lod=follow(a[5]);c=const.get(lod)
            if c and types.get(c[0])==(22,(32,)):
                operand_class="constant_float32";literal=c[1]
            else:operand_class="dynamic"
        elif op==88 and len(a)==7 and mask==4:
            mode="explicit_grad";operand_class="gradient"
        modes[mode]+=1
        if edge is None or mode=="unsupported":
            unsupported[str(op)]+=1
            continue
        # Validate result type independently (ordinary non-Dref float4 only).
        if types.get(a[0],(0,()))[0]!=23 or lay.float_width(a[0])!=4:
            unsupported[str(op)]+=1;continue
        resolved+=1;sample_types["float4"]+=1
        signatures[edge].append((mode,mask,operand_class,literal))
    signature={k:sorted(v,key=repr) for k,v in signatures.items()}

    uroot,ust,uc,usize=ubos[0]
    # Keep private exact typed load paths; public summary only relative lanes.
    def at_type(path):
        t=ust
        for i in path:
            if i is None:return None
            op,a=types.get(t,(0,()))
            if op==30 and i<len(a):t=a[i]
            elif op==23 and i<a[1]:t=a[0]
            else:return None
        return t
    uniform_loads=[];unresolved_uniform=0
    for a in loads.values():
        if ptr_storage(a[2])!=2:continue
        p=pointer(a[2])
        if p is None or p[0]!=uroot or len(a)!=3 or at_type(p[1])!=a[0]:
            unresolved_uniform+=1;continue
        uniform_loads.append((p[1],a[0]))
    input_ports=[];output_ports=[];builtin_inputs=[];builtin_outputs=[]
    for r in ids:
        sc=lay.variables.get(r,(None,None,None))[1]
        if sc not in (1,3):continue
        ds=lay.decorations(r)
        b=lay.one(ds,11,1,True)
        if b is not None:
            (builtin_inputs if sc==1 else builtin_outputs).append(b)
            continue
        if sc==1:
            identity,w=lay.input_port(entry,r,ids);input_ports.append((identity[3],identity[4],w))
        else:
            ident,w,t=lay.output_port(r,(),ids)
            output_ports.append((r,ident[1],ident[2],w,t))
    need(len(input_ports)==1 and input_ports[0][2]==2 and len(output_ports)==1 and output_ports[0][3]==4,"frag_interface")
    oroot,oloc,ocomp,ow,ot=output_ports[0]
    output_lanes=set();output_events=0;unresolved_output=0
    for a in stores:
        if ptr_storage(a[0])!=3:continue
        p=pointer(a[0])
        if p is None or p[0]!=oroot or len(a)!=2:
            unresolved_output+=1;continue
        if p[1]==():output_lanes.update(range(4))
        elif len(p[1])==1 and p[1][0] in range(4):output_lanes.add(p[1][0])
        else:unresolved_output+=1;continue
        output_events+=1
    # No speculative control-flow admission. These counts guide a raster test.
    exec_modes=[a[1] for op,a in rows if op==16 and len(a)>=2 and a[0]==entry]
    need(7 in exec_modes,"frag_origin_upper_left")
    public=dict(descriptors=len(roots),uniform_buffers=1,separate_images=2,separate_samplers=2,
        sampled_image_constructions=len(pairs),direct_edges=len(edge_set),sample_events=sample_events,resolved_sample_events=resolved,
        sample_modes={k:modes[k] for k in MODES},unsupported_image_events=dict(sorted(unsupported.items())),float4_sample_results=sample_types["float4"],
        used_sample_edges=len(signature),uniform_load_events=len(uniform_loads),unresolved_uniform_load_events=unresolved_uniform,
        output_store_events=output_events,output_lanes_written=sorted(output_lanes),unresolved_output_store_events=unresolved_output,
        user_input_ports=len(input_ports),user_output_ports=len(output_ports),builtin_input_count=len(builtin_inputs),builtin_output_count=len(builtin_outputs),
        fragment_origin_upper_left=True,early_fragment_tests=9 in exec_modes,depth_replacing=12 in exec_modes,
        derivative_instructions=sum(207<=op<=215 for op,_ in rows),
        discard_instructions=sum(op in (252,4416,5380) for op,_ in rows),
        function_calls=sum(op==57 for op,_ in rows))
    return dict(raw=raw,q=q,layout=lay,types=types,roots=roots,raw_types=raw_types,edges=edge_set,signatures=signature,ubo=ubos[0],
                uniform_loads=uniform_loads,input_ports=input_ports,output_port=(oloc,ocomp,ow),public=public)

def selected_uniform(m,coord,offset):
    root,st,c,z=m["ubo"];lay=m["layout"]
    need(c==tuple(coord) and offset%4==0 and 0<=offset and offset+16<=z,"frag_uniform_coordinate")
    members=lay.ty(st,30)
    hits=[i for i in range(len(members)) if lay.one(lay.member_decorations(st,i),35,1,True)==offset]
    need(len(hits)==1,"frag_uniform_member")
    idx=hits[0];t=members[idx]
    need(lay.float_width(t)==4,"frag_uniform_vec4")
    r=[r for r in m["q"]["types"][lay.ubos[c]["type"]]["members"] if r["offset"]==offset]
    need(len(r)==1 and r[0].get("type")=="vec4" and not r[0].get("array") and not r[0].get("matrix_stride"),"frag_uniform_reflection")
    # Exclude every other member from the selected 16-byte window.
    need(all(not offset<=x["offset"]<offset+16 for x in m["q"]["types"][lay.ubos[c]["type"]]["members"] if x is not r[0]),"frag_uniform_overlap")
    lanes=set();outside=0
    for p,ty in m["uniform_loads"]:
        if p==(idx,) and ty==t:lanes.update(range(4))
        elif len(p)==2 and p[0]==idx and p[1] in range(4) and m["types"].get(ty)==(22,(32,)):lanes.add(p[1])
        else:outside+=1
    return dict(relative_lanes_read=sorted(lanes),unique_bytes_read=4*len(lanes),outside_selected_member_loads=outside,
                all_uniform_loads_admitted=outside==0 and m["public"]["unresolved_uniform_load_events"]==0 and bool(lanes))

def compare(ref,act,serial,tex):
    r=ref["q"];a=act["q"]
    need(ref["input_ports"]==act["input_ports"] and ref["output_port"]==act["output_port"],"frag_pair_interface")
    member_join=binding.member_join_bounded(r,a,serial,4)
    resource_join=binding.resource_join_bounded(r,a,tex,4,ref["edges"],act["edges"])
    need(member_join["expected"]==1 and member_join["complete_named_coordinate_candidate"] and member_join["word_in_observed_domain"]==1,"frag_named_uniform")
    need(resource_join["complete_named_coordinate_candidate"] and resource_join["named_edge_unique_matches"]==2 and resource_join["image_word_in_observed_domain"]==resource_join["sampler_word_in_observed_domain"]==2,"frag_named_resources")
    expected,_=refl.members(r,True)
    n,(u,)=next(iter(expected.items()));s,=serial[n]
    ac,inside=binding.decode(s["words"][0],4,"ubo");need(inside,"frag_uniform_domain")
    ru=selected_uniform(ref,u["descriptor"],u["offset"]);au=selected_uniform(act,ac,s["offset"])
    ri=refl.resources(r,"separate_images")
    by_image={tuple(v[0][:2]):n for n,v in ri.items()}
    pairs=[]
    for edge in sorted(ref["edges"],key=lambda e:by_image[e[0]]):
        name=by_image[edge[0]]
        (iw,sw,dim),=tex[name]
        x,ix=binding.decode(iw,4,"image");y,iy=binding.decode(sw,4,"sampler")
        need(ix and iy and dim==2 and (x,y) in act["edges"],"frag_mapped_edge")
        ae=(x,y)
        rs=ref["signatures"].get(edge,[]);acs=act["signatures"].get(ae,[])
        # Internal literal bits used only for equality; never serialized.
        pairs.append(dict(reference_sample_events=len(rs),candidate_sample_events=len(acs),
                          reference_modes=dict(collections.Counter(v[0] for v in rs)),
                          candidate_modes=dict(collections.Counter(v[0] for v in acs)),
                          sample_signature_equal=bool(rs) and rs==acs,
                          image_raw_type_equal=ref["raw_types"][edge[0]]==act["raw_types"][x]))
    ready=all(m["public"]["sample_events"]==m["public"]["resolved_sample_events"]>0 and m["public"]["used_sample_edges"]==2
              and not m["public"]["unsupported_image_events"] and m["public"]["output_lanes_written"]==[0,1,2,3]
              and m["public"]["unresolved_output_store_events"]==0 and m["public"]["builtin_input_count"]==m["public"]["builtin_output_count"]==0
              and not m["public"]["discard_instructions"] and not m["public"]["depth_replacing"] for m in (ref,act))
    ready=ready and ru["all_uniform_loads_admitted"] and au["all_uniform_loads_admitted"]
    return dict(reference=ref["public"],candidate=act["public"],named_image_sampler_pairs=pairs,
        reference_uniform=ru,candidate_uniform=au,uniform_relative_lane_set_equal=ru["relative_lanes_read"]==au["relative_lanes_read"],
        named_resource_join_complete=True,named_uniform_join_complete=True,matched_image_sampler_pairs=2,
        sample_signatures_equal=sum(p["sample_signature_equal"] for p in pairs),
        bounded_execution_abi_ready=bool(ready),actual_fragment_executed=False,fragment_numeric_equivalence_verified=False)

def fixture(ref):
    a,b,c,d=(4,5,6,7) if ref else (2,3,0,1)
    set_=2 if ref else 0
    return f"""#version 450
layout(set={set_},binding={a}) uniform texture2D imageA;
layout(set={set_},binding={b}) uniform texture2D imageB;
layout(set={set_},binding={c}) uniform sampler samplerA;
layout(set={set_},binding={d}) uniform sampler samplerB;
layout(std140,set={3 if ref else 1},binding={0}) uniform Block {{ layout(offset=16) vec4 Tint; }} ubo;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 color;
void main() {{
  vec4 a = texture(sampler2D(imageA,samplerA),uv);
  vec4 b = textureLod(sampler2D(imageB,samplerB),uv,1.0);
  color = (a+b*0.5)*ubo.Tint;
}}
"""
def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-fragment-abi-authored-") as td:
        d=Path(td)
        for n,ref in (("reference",True),("candidate",False)):
            compile_source(d/(n+".spv"),fixture(ref))
        r=census(d/"reference.spv");a=census(d/"candidate.spv")
        expected,_=refl.members(r["q"],True)
        need(set(expected)=={"Tint"},"frag_fixture_uniform")
        u,=expected["Tint"]
        serial={"Tint":[dict(offset=16,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=a["ubo"][3],words=[0x08010000])]}
        tex={"imageA":[(0x08000002,0x08000000,2)],"imageB":[(0x08000003,0x08000001,2)]}
        good=compare(r,a,serial,tex)
        need(good["bounded_execution_abi_ready"] and good["sample_signatures_equal"]==2 and good["uniform_relative_lane_set_equal"],"frag_fixture_positive")
        need(good["reference"]["sample_modes"]=={"implicit":1,"explicit_lod":1,"explicit_grad":0,"unsupported":0},"frag_fixture_mode")
        need(good["reference_uniform"]["relative_lanes_read"]==good["candidate_uniform"]["relative_lanes_read"]==[0,1,2,3],"frag_fixture_lanes")
        # Swapping both coordinates preserves the graph cardinality and types;
        # distinct LOD modes must still reject the false semantic pairing.
        bad=compare(r,a,serial,{"imageA":tex["imageB"],"imageB":tex["imageA"]})
        need(bad["sample_signatures_equal"]==0 and bad["matched_image_sampler_pairs"]==2,"frag_fixture_swapped_negative")
        wrong={"Tint":[dict(serial["Tint"][0],offset=0)]}
        rejected=False
        try:compare(r,a,wrong,tex)
        except ValueError:rejected=True
        need(rejected,"frag_fixture_uniform_negative")
    q=dict(status="AUTHORED_FRAGMENT_EXECUTION_ABI_PASS",original_read=False,validated_modules=2,
           positive=good,swapped_name_negative=bad,wrong_uniform_offset_rejected=rejected)
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_FRAGMENT_EXECUTION_ABI_PASS",flush=True)

def actual(args):
    import UnityPy
    prior()
    cal=json.loads(read(args.authored,256*1024))
    need(cal["status"]=="AUTHORED_FRAGMENT_EXECUTION_ABI_PASS" and not cal["original_read"] and cal["positive"]["sample_signatures_equal"]==2 and cal["swapped_name_negative"]["sample_signatures_equal"]==0 and cal["wrong_uniform_offset_rejected"],"frag_calibration")
    old=json.loads(read(OLD,256*1024))
    now=json.loads(read(args.output.parent/"diagnosis.json",256*1024))
    need(old["run"]==48358857319 and old["conclusion"]=="success" and old["private_cleanup_pass"],"frag_old_receipt")
    need({k:v for k,v in now.items() if k!="run"}=={k:v for k,v in old["observed"].items() if k!="run"} and now["run"]==args.run,"frag_prior_exact_replay")
    p=args.private;rec=json.loads(read(p/"reference-digests-private.json",4096))
    need(rec["run"]==args.run and sha(p/"reference-0.spv",16*1024**2)==rec["digests"]["0"],"frag_reference_digest")
    bundle=p/"bundle/gtprobe";data=refl.selected(bundle,args.decoder)
    need(len(data)==2,"frag_selected_stages")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    need(list(t["platforms"])==[18],"frag_platform")
    sub,=t["m_ParsedForm"]["m_SubShaders"]
    need(len(sub["m_Passes"])==13,"frag_passes")
    selected=sub["m_Passes"][12];f=stage_variants(selected["progFragment"]);v=stage_variants(selected["progVertex"])
    need(len(f or v)==3,"frag_routes")
    prog=selected["progFragment"] if f else selected["progVertex"]
    names=name_table(selected["m_NameIndices"])
    serial=binding.serialized_members(prog,names);_,tex=common_rows(prog,names)
    with tempfile.TemporaryDirectory(prefix="gt-fragment-execution-abi-",dir=p) as td:
        target=Path(td)/"actual.spv";target.write_bytes(data[1])
        r=census(p/"reference-0.spv");a=census(target)
        q=compare(r,a,serial,tex)
        need(read(p/"reference-0.spv",16*1024**2)==r["raw"] and read(target,16*1024**2)==a["raw"],"frag_module_identity")
    q.update(status="OBSERVED_COMPILED_FRAGMENT_EXECUTION_ABI",prior_raster_run=48964613308,prior_storage_run=48358857319,
             exact_prior_storage_replay=True,actual_unity_compiled_candidate=True,original_derived_fragment_binary_preserved=True,
             candidate_fragment_binary_preserved=True,validated_fragment_modules=2,selected_ordinal=12,
             private_names_or_payload_exported=False,runtime_texture_binding_verified=False,final_output_verified=False,
             production=False,game=False,device=False,XAPK=False)
    args.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_COMPILED_FRAGMENT_EXECUTION_ABI_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","authored"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            # No original source acquired in this arm.
            import traceback
            traceback.print_exc()
        else:
            label=str(e)
            print("GT_COMPILED_FRAGMENT_EXECUTION_ABI_FAILED "+(label if isinstance(e,ValueError) and re.fullmatch(r"(frag|raw|reflection|unsupported|missing_or_duplicate_decoration|member|uniform|descriptor|direct)[a-z0-9_]*",label) else type(e).__name__),file=sys.stderr,flush=True)
        raise SystemExit(1) from None
