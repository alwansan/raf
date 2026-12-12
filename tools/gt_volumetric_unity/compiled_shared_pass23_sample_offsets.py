"""Pass2/3 sample-offset admission after exact blocked report replay.

Admit only validated ordinary float4 sample events with direct existing
descriptor roots. Constant signed int2 offsets within Vulkan guaranteed
texel offset bounds [-8,7] are supported; no dynamic offset/gather/fetch
inference. Literal offsets stay private; only categories/counts exported.
"""
import argparse,collections,json,sys,tempfile,copy
from pathlib import Path
from tools.gt_volumetric_unity import compiled_shared_pass23_fragment_ab as prev
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as frag
from tools.gt_volumetric_unity import compiled_fragment_raster_fill as fill
from tools.gt_volumetric_unity import compiled_reflection as refl
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-shared-pass23-fragment-ab-actual-48992060138.json")
MODES=("implicit","explicit_lod","explicit_grad","implicit_const_offset","explicit_lod_const_offset","explicit_grad_const_offset","unsupported")
REASONS=("other_image_opcode","mask_or_operand_count","unresolved_edge","unsupported_result_type","offset_not_constant_int2","offset_outside_guaranteed_range")
FLAGS=dict(private_names_or_payload_exported=False,runtime_texture_binding_verified=False,
    original_vertex_numeric_verified=False,original_raw_dxbc_numeric_verified=False,
    general_numeric_equivalence_verified=False,original_resource_contents_verified=False,
    production=False,game=False,device=False,XAPK=False)

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48992060138 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"offset_prior")
    need(q["observed"]["numeric_ordinals"]==0 and [x["ordinal"] for x in q["observed"]["rows"]]==[2,3] and all(x["blocker"]=="pass23_frag_sample_scope" for x in q["observed"]["rows"]),"offset_prior_blocked")
    return q

def constants(rows):
    out={}
    for op,a in rows:
        if op in (43,44,46) and len(a)>=2:
            need(a[1] not in out,"offset_constant_duplicate")
            out[a[1]]=(op,a[0],a[2:])
    return out

def signed32(v):
    return v-2**32 if v>=2**31 else v

def constant_int2(i,c,types):
    x=c.get(i)
    if x is None:return None
    op,t,a=x;ty=types.get(t)
    if ty is None or ty[0]!=23 or len(ty[1])!=2 or ty[1][1]!=2:return None
    scalar=ty[1][0]
    if types.get(scalar)!=(21,(32,1)):return None
    if op==46 and not a:return (0,0)
    if op!=44 or len(a)!=2:return None
    v=[]
    for k in a:
        x=c.get(k)
        if x is None or x[1]!=scalar:return None
        if x[0]==46 and not x[2]:v.append(0)
        elif x[0]==43 and len(x[2])==1:v.append(signed32(x[2][0]))
        else:return None
    return tuple(v)

def sample_form(op,a,c,types):
    # Exact mask and operand count. Vulkan validation precedes this parser.
    if op not in (87,88):return None,REASONS[0]
    if len(a)<4:return None,REASONS[1]
    mask=0 if len(a)==4 else a[4]
    forms={(87,0,4):("implicit",None,None),(88,2,6):("explicit_lod",5,None),
           (88,4,7):("explicit_grad",None,None),(87,8,6):("implicit_const_offset",None,5),
           (88,10,7):("explicit_lod_const_offset",5,6),(88,12,8):("explicit_grad_const_offset",None,7)}
    f=forms.get((op,mask,len(a)))
    if f is None:return None,REASONS[1]
    mode,lod,idx=f;offset=None;operand_class="none";literal=None
    if lod is not None:
        x=c.get(a[lod])
        if x is not None and types.get(x[1])==(22,(32,)) and x[0] in (43,46) and len(x[2])==int(x[0]==43):
            operand_class="constant_float32";literal=x[2][0] if x[0]==43 else 0
        else:operand_class="dynamic"
    elif "grad" in mode:operand_class="gradient"
    if idx is not None:
        offset=constant_int2(a[idx],c,types)
        if offset is None:return None,REASONS[4]
        if any(not -8<=v<=7 for v in offset):return None,REASONS[5]
    return (mode,mask,operand_class,literal,offset),None

def classify(m):
    _,rows=frag.words(m["raw"]);types=m["types"];c=constants(rows)
    loads={};copies={};pairs={}
    for op,a in rows:
        if op==61 and len(a)==3:loads[a[1]]=a[2]
        elif op==83 and len(a)==3:copies[a[1]]=a[2]
        elif op==86 and len(a)==4:pairs[a[1]]=a[2:]
    def follow(i):
        seen=set()
        while i in copies:
            need(i not in seen and len(seen)<32,"offset_copy_cycle")
            seen.add(i);i=copies[i]
        return i
    roots={r:(coord,kind) for coord,(r,kind) in m["roots"].items()}
    def resource(i,kind):
        x=loads.get(follow(i))
        if x is None:return None
        q=roots.get(follow(x))
        return q[0] if q is not None and q[1]==kind else None
    graph={}
    for i,(im,sa) in pairs.items():
        x,y=resource(im,"separate_images"),resource(sa,"separate_samplers")
        if x is not None and y is not None:graph[i]=(x,y)
    # Reconstruct independently, never accept an extra/unresolved descriptor.
    need(len(graph)==len(pairs) and set(graph.values())==m["edges"] and len(m["edges"])==2,"offset_direct_graph")
    events=resolved=0;signatures=collections.defaultdict(list);opcodes=collections.Counter();masks=collections.Counter()
    reasons=collections.Counter();unsupported=collections.Counter();modes=collections.Counter();axis=[0]*4
    for op,a in rows:
        if not (87<=op<=99 or 101<=op<=107 or 305<=op<=316):continue
        events+=1;opcodes[str(op)]+=1
        if op in (87,88):
            k="absent" if len(a)==4 else str(a[4]) if len(a)>=5 else "malformed"
            masks[str(op)+":"+k]+=1
        sig,error=sample_form(op,a,c,types)
        edge=graph.get(follow(a[2])) if len(a)>=4 else None
        if error is None and edge is None:error=REASONS[2]
        if error is None and (types.get(a[0],(0,()))[0]!=23 or m["layout"].float_width(a[0])!=4):error=REASONS[3]
        if error is not None:
            reasons[error]+=1;unsupported[str(op)]+=1;modes["unsupported"]+=1;continue
        resolved+=1;modes[sig[0]]+=1;signatures[edge].append(sig)
        off=sig[-1]
        if off is not None:
            x,y=off;axis[0 if x==y==0 else 1 if y==0 else 2 if x==0 else 3]+=1
    legacy=m["public"]
    need(events==legacy["sample_events"] and legacy["resolved_sample_events"]<=resolved<=events,"offset_legacy_partition")
    pub=dict(legacy_sample_events=events,legacy_resolved_events=legacy["resolved_sample_events"],legacy_used_sample_edges=legacy["used_sample_edges"],
             legacy_unsupported_image_events=legacy["unsupported_image_events"],image_opcode_counts=dict(sorted(opcodes.items())),
             ordinary_mask_counts=dict(sorted(masks.items())),mode_columns=list(MODES),mode_counts=[modes[k] for k in MODES],
             rejection_columns=list(REASONS),rejection_counts=[reasons[k] for k in REASONS],
             resolved_events=resolved,unsupported_events=events-resolved,used_sample_edges=len(signatures),direct_graph_replayed=True,
             constant_offset_axis_columns=["zero","horizontal","vertical","both"],constant_offset_axis_counts=axis,
             guaranteed_offset_bounds_checked=True,raw_offset_values_exported=False,
             all_sample_events_admitted=0<events==resolved<=128 and len(signatures)==2)
    new=dict(m)
    new["public"]={**legacy,"resolved_sample_events":resolved,"used_sample_edges":len(signatures),
                   "unsupported_image_events":dict(unsupported),"sample_modes":{k:modes[k] for k in MODES},
                   "float4_sample_results":resolved}
    new["signatures"]={k:sorted(v,key=repr) for k,v in signatures.items()}
    return new,pub

def calibrate(out):
    prior()
    # Independent operand-shape rejection controls; no game data.
    types={1:(21,(32,1)),2:(23,(1,2)),3:(21,(32,0)),4:(23,(3,2))}
    c={10:(43,1,(1,)),11:(43,1,(0xfffffffe,)),12:(44,2,(10,11)),
       13:(43,1,(8,)),14:(44,2,(13,11)),15:(46,2,()),16:(44,4,(10,11))}
    need(constant_int2(12,c,types)==(1,-2) and constant_int2(15,c,types)==(0,0),"offset_control_const")
    rejected=0
    for op,a,reason in (
        (87,(1,2,3,4,8,14),REASONS[5]),
        (87,(1,2,3,4,8,99),REASONS[4]),
        (87,(1,2,3,4,8,16),REASONS[4]),
        (87,(1,2,3,4,16,12),REASONS[1]),
        (87,(1,2,3,4,8),REASONS[1]),
        (96,(1,2,3,4),REASONS[0])):
        need(sample_form(op,a,c,types)==(None,reason),"offset_control_rejection");rejected+=1
    with tempfile.TemporaryDirectory(prefix="gt-pass23-offset-authored-") as td:
        d=Path(td);models=[];reports=[]
        for label,ref in (("reference",True),("candidate",False)):
            src=frag.fixture(ref)
            src=src.replace("texture(sampler2D(imageA,samplerA),uv)","textureOffset(sampler2D(imageA,samplerA),uv,ivec2(1,-2))")
            src=src.replace("textureLod(sampler2D(imageB,samplerB),uv,1.0)","textureLodOffset(sampler2D(imageB,samplerB),uv,1.0,ivec2(-2,1))")
            if not ref:src=src.replace("offset=16","offset=32")
            path=d/(label+".spv");frag.compile_source(path,src);old=frag.census(path)
            m,q=classify(old);models.append(m);reports.append(q)
            need(q["legacy_resolved_events"]==0 and q["resolved_events"]==2 and q["mode_counts"]==[0,0,0,1,1,0,0] and q["constant_offset_axis_counts"]==[0,0,0,2],"offset_control_shader")
        r,a=models
        expected,_=refl.members(r["q"],True);u,=expected["Tint"]
        original={"Tint":[dict(offset=16,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=r["ubo"][3],words=[0])]}
        serial={"Tint":[dict(offset=32,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=a["ubo"][3],words=[0x08010000])]}
        tex={"imageA":[(0x08000002,0x08000000,2)],"imageB":[(0x08000003,0x08000001,2)]}
        ps,admission=prev.plan(r,a,original,serial,tex)
        need(admission["exact_sample_signatures"]==2 and not admission["offset_equal"],"offset_control_plan")
        result=prev.execute(r,a,ps,d)
        need(all(m["finite_exact_components"]==m["compared_components"]==fill.P*4 and m["nonfinite_pairs"]==m["write_coverage_mismatch_pixels"]==0 for m in result["reference_candidate"].values()),"offset_control_parity")
        need(result["swapped_image_negative"]["finite_exact_components"]<fill.P*4,"offset_control_swap")
        q=dict(status="AUTHORED_SHARED_PASS23_CONST_OFFSET_PASS",original_read=False,negative_controls=rejected,positive_constant_controls=2,
               sample_reports=dict(zip(("reference","candidate"),reports,strict=True)),admission=admission,raster=result)
        out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_SHARED_PASS23_CONST_OFFSET_CONTROLS_PASS",flush=True)

def safe_block(e):
    import re
    s=str(e)
    return s if re.fullmatch(r"(?:offset|pass23_frag|frag|fraster)_[a-z0-9_]{1,100}",s) else type(e).__name__

def actual(a):
    old=prior();cal=json.loads(read(a.offset_calibration,256*1024))
    need(cal["status"]=="AUTHORED_SHARED_PASS23_CONST_OFFSET_PASS" and cal["negative_controls"]==6 and not cal["original_read"],"offset_calibration")
    plans=[]
    def capture(*args):
        plans.append(args)
        return prev.plan(*args)
    clone(prev.actual,{"plan":capture})(a)
    replay=json.loads(read(a.fragment_output,256*1024))
    need(prev.canonical(replay)==old["canonical_fragment_json_digest"] and len(plans)==2,"offset_exact_blocked_replay")
    rows=[]
    for oldrow,args in zip(replay["rows"],plans,strict=True):
        ordinal=oldrow["ordinal"];r,c,original,serial,tex=args
        row=dict(ordinal=ordinal,status="BLOCKED_EXTENDED_SAMPLE_ABI",legacy_blocker=oldrow["blocker"],
                 sample_reports={},admission=None,raster=None,fragment_numeric_executed=False)
        extended=[]
        try:
            for label,m in (("reference",r),("candidate",c)):
                q,report=classify(m);extended.append(q);row["sample_reports"][label]=report
            rr,cc=extended
            need(all(q["all_sample_events_admitted"] for q in row["sample_reports"].values()),"offset_unadmitted_sample_events")
            ps,admission=prev.plan(rr,cc,original,serial,tex)
        except (ValueError,KeyError,TypeError,IndexError,StopIteration) as e:
            row["blocker"]=safe_block(e);rows.append(row);continue
        row["admission"]=admission
        row["raster"]=prev.execute(rr,cc,ps,a.packet)
        row["fragment_numeric_executed"]=True;row["status"]="OBSERVED_BOUNDED_OFFSET_FRAGMENT_AB"
        row["all_tested_components_exact"]=all(x["nonfinite_pairs"]==x["write_coverage_mismatch_pixels"]==0 and x["finite_exact_components"]==x["compared_components"]>0 for x in row["raster"]["reference_candidate"].values())
        rows.append(row)
    q=dict(status="OBSERVED_SHARED_PASS23_SAMPLE_OFFSET_SCOPE",prior_fragment_run=48992060138,exact_prior_blocked_report_replayed=True,
           rows=rows,numeric_ordinals=sum(x["fragment_numeric_executed"] for x in rows),exact_numeric_ordinals=sum(x.get("all_tested_components_exact",False) for x in rows),
           actual_unity_android_vulkan_candidate=True,synthetic_textures=True,synthetic_sampler_states=True,constant_texel_offset_only=True,
           **FLAGS)
    with a.offset_output.open("x") as f:json.dump(q,f,sort_keys=True,indent=2)
    print("GT_SHARED_PASS23_SAMPLE_OFFSET_SCOPE_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("packet","bundle","decoder","baseline","output","fragment-output","fragment-calibration","offset-calibration","offset-output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:raise
        print("GT_SHARED_PASS23_SAMPLE_OFFSET_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
