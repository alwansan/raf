#!/usr/bin/env python3
"""Exact source-only direct kill predicate component and coordinate ancestry.
Static conservative lane walk, no runtime discard or numerical cause claim.
"""
import argparse,contextlib,json,re
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_discard_texture_source as source
need=source.need
BASE=source.BASE
PROOF=BASE/"p05-top-route0-source-binding-actual-49385752761.json"
PRIOR=BASE/"p05-top-route0-discard-texture-source-actual-49377814903.json"
prov=source.old.prov

def previous():
    source.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49385752761 and r["head"]=="7f6da296a948c0d2858e47a46ee9f316d7bf3adf" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["strict_binding_gate_pass"] and r["artifact_api_and_upload_log_digest_agree"],"binding_receipt")
    need(q["all_source_binding_witnesses_pass"] and q["exact_float_targets_created"]==15 and q["source_bytes"]==q["source_texels"]==196608 and q["material_count"]==q["texture_count"]==3 and q["authored_shell_only"] and not q["original_shader_execution_verified"] and all(x["alpha"]["direct_bad"]==0 and all(x[k] for k in ("source_st_gpu_exact","source_scalar_gpu_exact","perturbed_st_gpu_exact","perturbed_scalar_gpu_exact")) for x in q["rows"]),"binding_scope")
    v=json.loads(PRIOR.read_text());p=v["observed"]
    need(v["run"]==49377814903 and v["conclusion"]=="success" and v["actual_observed"] and v["independent_aggregate_pass"] and v["cleanup_pass"] and p["all_three_static_payloads_verified"] and p["distinct_saved_uv_transforms"]==1 and p["distinct_saved_float32_values"]==1 and all(x["uv_identity"] and x["unsaved_uniform_name_relation"]=="sampled_texture_scale_offset" for x in p["materials"]),"source_receipt")
    return p

LANEWISE=set(("OpFNegate OpSNegate OpIAdd OpFAdd OpISub OpFSub OpIMul OpFMul OpUDiv OpSDiv OpFDiv OpUMod OpSRem OpSMod OpFRem OpFMod OpFConvert OpSConvert OpUConvert OpConvertFToS OpConvertFToU OpConvertSToF OpConvertUToF OpBitcast OpLogicalNot OpLogicalAnd OpLogicalOr OpLogicalEqual OpLogicalNotEqual OpIEqual OpINotEqual OpUGreaterThan OpSGreaterThan OpUGreaterThanEqual OpSGreaterThanEqual OpULessThan OpSLessThan OpULessThanEqual OpSLessThanEqual OpFOrdEqual OpFUnordEqual OpFOrdNotEqual OpFUnordNotEqual OpFOrdLessThan OpFUnordLessThan OpFOrdGreaterThan OpFUnordGreaterThan OpFOrdLessThanEqual OpFUnordLessThanEqual OpFOrdGreaterThanEqual OpFUnordGreaterThanEqual OpBitwiseAnd OpBitwiseOr OpBitwiseXor OpNot OpShiftRightLogical OpShiftRightArithmetic OpShiftLeftLogical OpIsNan OpIsInf OpCopyObject").split())
EXT=set(("Round RoundEven Trunc FAbs SAbs FSign SSign Floor Ceil Fract Radians Degrees Sin Cos Tan Asin Acos Atan Sinh Cosh Tanh Asinh Acosh Atanh Atan2 Pow Exp Log Exp2 Log2 Sqrt InverseSqrt FMin UMin SMin FMax UMax SMax FClamp UClamp SClamp FMix Step SmoothStep Fma NMin NMax NClamp").split())
def trace(dis,image,fields):
    defs={};variables={};members={};constants={};samples=[];branches=[];kills=set();block=None;stores={}
    for line in dis.splitlines():
        line=line.strip()
        if not line or line.startswith(";"):continue
        m=prov.LINE.fullmatch(line);need(m is not None,"parse")
        ident,op,raw=m.groups();raw=raw or "";args=raw.split()
        if ident:need(ident not in defs,"duplicate");defs[ident]=(op,args)
        if op=="OpVariable":variables[ident]=args[1]
        elif op=="OpMemberName":
            n=re.fullmatch(r'(%\d+)\s+(\d+)\s+"([^"\\]*)"',raw)
            if n:members[n[1],int(n[2])]=n[3]
        elif op=="OpConstant" and len(args)==2 and re.fullmatch(r"\d+",args[1]):constants[ident]=int(args[1])
        elif op=="OpLabel":block=ident
        elif op=="OpKill":kills.add(block)
        elif op=="OpBranchConditional":branches.append(args)
        elif op=="OpStore":stores.setdefault(args[0],[]).append(args[1])
        if ident and op.startswith(prov.SAMPLES):samples.append(ident)
    direct=[b for b in branches if len(b)>=3 and any(x in kills for x in b[1:3])]
    need(len(kills)==len(direct)==1 and (direct[0][1] in kills)!=(direct[0][2] in kills),"direct_population")
    condition=direct[0][0]
    def width(x):
        if x not in defs:return 0
        op,args=defs[x]
        if op.startswith("OpType"):t=x
        elif args:t=args[0]
        else:return 0
        op,args=defs.get(t,("",[]))
        if op in ("OpTypeBool","OpTypeFloat","OpTypeInt"):return 1
        if op=="OpTypeVector" and len(args)==2 and args[1] in ("2","3","4"):return int(args[1])
        return 0
    need(width(condition)==1,"scalar_condition")
    def pointer(x):
        path=[];seen=set()
        while x not in variables:
            if x in seen or x not in defs:return None,None
            seen.add(x);op,a=defs[x]
            if op not in ("OpAccessChain","OpInBoundsAccessChain","OpCopyObject") or len(a)<2:return None,None
            if op!="OpCopyObject":path[0:0]=[constants.get(i) for i in a[2:]]
            x=a[1]
        return x,path
    def walk(seeds):
        todo=list(seeds);seen=set();unsupported=set();sample_lanes={};uniform_lanes={};input_lanes={};merges=0
        def push(x,l):
            w=width(x)
            if not 0<=l<w:unsupported.add("operand_shape")
            else:todo.append((x,l))
        def all_lanes(x):
            w=width(x)
            if not w:unsupported.add("operand_shape")
            for i in range(w):push(x,i)
        def lane(x,l,outw):
            w=width(x)
            if w==outw:push(x,l)
            elif w==1:push(x,0)
            else:unsupported.add("operand_shape")
        while todo:
            x,l=todo.pop()
            if (x,l) in seen:continue
            seen.add((x,l));need(len(seen)<=16384,"lane_budget")
            if x not in defs:unsupported.add("undefined_operand");continue
            op,a=defs[x];w=width(x)
            if not 0<=l<w:unsupported.add("result_shape");continue
            if x in samples:sample_lanes.setdefault(x,set()).add(l);continue
            if op in ("OpConstant","OpConstantTrue","OpConstantFalse","OpConstantNull","OpSpecConstant","OpSpecConstantTrue","OpSpecConstantFalse","OpUndef"):
                if op.startswith("OpSpec") or op=="OpUndef":unsupported.add("specialization_or_undef")
                continue
            if op=="OpLoad":
                root,path=pointer(a[1])
                if root is None or any(i is None for i in path):unsupported.add("unresolved_pointer");continue
                kind=variables[root]
                if kind=="Input":
                    if len(path)>1:unsupported.add("input_aggregate")
                    else:input_lanes.setdefault(root,set()).add(l if not path else path[0]+l)
                elif kind=="Uniform":
                    ptype=defs[root][1][0];pt=defs.get(ptype,("",[]))
                    name=members.get((pt[1][-1],path[0])) if pt[0]=="OpTypePointer" and path else None
                    if name not in fields or len(path)>2:unsupported.add("uniform_member_unproved")
                    else:uniform_lanes.setdefault(name,set()).add(l if len(path)==1 else path[1]+l)
                elif kind in ("Function","Private"):
                    # Exact pointer only; no assumption that another access-chain
                    # alias or store reaching this load is absent.
                    v=stores.get(a[1],[])
                    unsupported.add("local_memory_alias_or_reaching_store")
                    for i in v:lane(i,l,w)
                else:unsupported.add("load_storage")
                continue
            if op in LANEWISE:
                for i in a[1:]:lane(i,l,w)
            elif op=="OpExtInst" and len(a)>=4 and a[2] in EXT:
                for i in a[3:]:lane(i,l,w)
            elif op in ("OpCompositeConstruct","OpConstantComposite"):
                k=l
                for i in a[1:]:
                    n=width(i)
                    if not n:unsupported.add("composite_shape");break
                    if k<n:push(i,k);break
                    k-=n
                else:unsupported.add("composite_shape")
            elif op=="OpCompositeExtract" and len(a)==3 and a[2].isdigit() and w==1:
                push(a[1],int(a[2]))
            elif op=="OpCompositeInsert" and len(a)==4 and a[3].isdigit() and width(a[1])==1:
                push(a[1],0) if l==int(a[3]) else push(a[2],l)
            elif op=="OpVectorShuffle" and len(a)==3+w and a[3+l].isdigit():
                k=int(a[3+l]);n=width(a[1])
                if k<n:push(a[1],k)
                else:push(a[2],k-n)
            elif op=="OpVectorTimesScalar" and len(a)==3:
                push(a[1],l);push(a[2],0)
            elif op in ("OpDot","OpAny","OpAll"):
                for i in a[1:]:all_lanes(i)
            elif op=="OpSelect" and len(a)==4:
                merges+=1
                for i in a[1:]:lane(i,l,w)
            elif op=="OpPhi" and len(a)>=3 and len(a)%2==1:
                merges+=1
                for i in a[1::2]:lane(i,l,w)
            else:
                # The only emitted opcode text is an instruction-class token,
                # never source identifiers, IDs, operands or literal values.
                unsupported.add("opcode_"+op if re.fullmatch(r"Op[A-Za-z0-9]+",op) else "other_opcode")
                # Conservatively follow data-shaped operands where recognizable.
                for i in a[1:]:
                    if width(i):all_lanes(i)
        def member_class(name):return "sampled_texture_ST" if name==image+"_ST" else "saved_scalar" if name in fields else "other"
        return dict(visited_lane_nodes=len(seen),unsupported_categories=sorted(unsupported),merge_lane_nodes=merges,
                    sample_components=[dict(ordinal=samples.index(x),lanes=sorted(v),result_width=width(x)) for x,v in sorted(sample_lanes.items(),key=lambda row:samples.index(row[0]))],
                    uniform_components=sorted([dict(member_class=member_class(x),lanes=sorted(v)) for x,v in uniform_lanes.items()],key=lambda x:x["member_class"]),
                    input_variable_count=len(input_lanes),input_lane_count=sum(len(v) for v in input_lanes.values()),
                    complete_supported_lane_walk=not unsupported)
    result=walk([(condition,0)])
    coords=[];extra=[]
    for r in result["sample_components"]:
        x=samples[r["ordinal"]];op,a=defs[x]
        if len(a)<3:extra.append("sample_operand_unproved");continue
        cw=width(a[2])
        if not cw:extra.append("coordinate_shape_unproved");continue
        if len(a)>3:extra.append("additional_sample_operands_present")
        coords.append(dict(ordinal=r["ordinal"],sample_opcode=op,coordinate_width=cw,coordinate=walk([(a[2],i) for i in range(cw)])))
    op=defs[condition][0];need(re.fullmatch(r"Op[A-Za-z0-9]+",op) is not None,"condition_opcode")
    exact=result["complete_supported_lane_walk"] and len(result["sample_components"])==1 and result["sample_components"][0]["ordinal"]==0
    lanes=result["sample_components"][0]["lanes"] if exact else []
    component=("rgba"[lanes[0]] if len(lanes)==1 and 0<=lanes[0]<4 and result["sample_components"][0]["result_width"]==4 else "multiple_or_non_rgba") if exact else "unproved"
    return dict(direct_condition_opcode=op,kill_branch_polarity="true" if direct[0][1] in kills else "false",sample_results_in_module=len(samples),
                direct_condition=result,sampled_value_component_class=component,sampled_value_lane_slice_complete=exact,
                sample_coordinates=coords,coordinate_scope_limitations=sorted(set(extra)),static_lane_union_not_path_or_value_proof=True)

def actual(a):
    prior=previous();reports=[];old=source.old.focus
    def focus(dis,record):
        q,image,sampler,fields=old(dis,record)
        need(image is not None and image==sampler and len(fields)==2 and image+"_ST" in fields and not reports,"exact_names")
        reports.append(trace(dis,image,fields))
        return q,image,sampler,fields
    with patch.object(source.old,"focus",side_effect=focus):q=source.actual(a)
    need(q==prior and len(reports)==1,"exact_source_replay")
    return dict(status="OBSERVED_P05_ROUTE0_PREDICATE_COMPONENTS",prior_binding_run=49385752761,prior_source_run=49377814903,
                exact_source_replay=True,exact_host_module_replay=True,**reports[0],source_only=True,source_identifiers_published=False,source_payloads_published=False,numeric_values_published=False,actual_shader_runtime_verified=False,actual_discard_cause_verified=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous()
    fixture="""%1 = OpTypeFloat 32
%2 = OpTypeVector %1 4
%3 = OpTypeVector %1 2
%4 = OpTypeBool
%5 = OpTypeInt 32 0
%6 = OpConstant %5 0
%7 = OpConstant %5 1
%8 = OpTypeStruct %2 %1
OpMemberName %8 0 "A_ST"
OpMemberName %8 1 "B"
%9 = OpTypePointer Uniform %8
%10 = OpVariable %9 Uniform
%11 = OpTypePointer Uniform %1
%12 = OpTypePointer Input %3
%13 = OpVariable %12 Input
%14 = OpAccessChain %11 %10 %7
%15 = OpLoad %1 %14
%16 = OpLoad %3 %13
%17 = OpImageSampleImplicitLod %2 %99 %16
%18 = OpCompositeExtract %1 %17 3
%19 = OpFOrdLessThan %4 %18 %15
%20 = OpLabel
OpBranchConditional %19 %21 %22
%21 = OpLabel
OpKill
%22 = OpLabel
OpReturn
"""
    q=trace(fixture,"A",["A_ST","B"])
    need(q["sampled_value_lane_slice_complete"] and q["sampled_value_component_class"]=="a" and q["kill_branch_polarity"]=="true" and q["direct_condition"]["uniform_components"]==[dict(member_class="saved_scalar",lanes=[0])] and q["sample_coordinates"][0]["coordinate"]["input_lane_count"]==2,"fixture_alpha")
    q=trace(fixture.replace("%17 3","%17 0").replace("%19 %21 %22","%19 %22 %21"),"A",["A_ST","B"])
    need(q["sampled_value_component_class"]=="r" and q["kill_branch_polarity"]=="false","fixture_red")
    q=trace(fixture.replace("OpCompositeExtract","OpUnknownFixture"),"A",["A_ST","B"])
    need(not q["sampled_value_lane_slice_complete"] and q["sampled_value_component_class"]=="unproved","fixture_unsupported")
    print("GT_P05_ROUTE0_PREDICATE_COMPONENTS_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-route0-predicate-components-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ROUTE0_PREDICATE_COMPONENTS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"binding_receipt","binding_scope","source_receipt","parse","duplicate","direct_population","scalar_condition","lane_budget","condition_opcode","exact_names","exact_source_replay","paths"}
        print("GT_P05_ROUTE0_PREDICATE_COMPONENTS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
