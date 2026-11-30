"""Strict component-aware *structural* source-sample flow on private validated SPIR-V.

No numerical causality, shader execution or original Android/game claim. A bit
denotes a possible component def-use dependency, not its value or influence
under all inputs. Unresolved memory, unsupported producers, and cyclic SSA
fail closed. No source identifiers, instruction text or module bytes emitted.
"""
from collections import Counter
from functools import lru_cache
import re,shlex

ID=re.compile(r"%[0-9]+\Z")
MAX_TEXT=2*1024*1024
MAX_ROWS=24000
SAMPLES={"OpImageSampleImplicitLod","OpImageSampleExplicitLod",
         "OpImageSampleProjImplicitLod","OpImageSampleProjExplicitLod"}
UNARY={"OpCopyObject","OpFNegate","OpSNegate","OpNot","OpLogicalNot",
       "OpConvertFToU","OpConvertFToS","OpConvertSToF","OpConvertUToF",
       "OpFConvert","OpSConvert","OpUConvert","OpBitcast","OpDPdx","OpDPdy",
       "OpFwidth","OpDPdxFine","OpDPdyFine","OpFwidthFine","OpDPdxCoarse",
       "OpDPdyCoarse","OpFwidthCoarse","OpQuantizeToF16"}
BINARY={"OpFAdd","OpFSub","OpFMul","OpFDiv","OpFRem","OpFMod","OpIAdd","OpISub",
        "OpIMul","OpUDiv","OpSDiv","OpUMod","OpSRem","OpSMod","OpBitwiseAnd",
        "OpBitwiseOr","OpBitwiseXor","OpShiftRightLogical","OpShiftRightArithmetic",
        "OpShiftLeftLogical","OpLogicalAnd","OpLogicalOr","OpLogicalEqual",
        "OpLogicalNotEqual","OpIEqual","OpINotEqual","OpULessThan","OpSLessThan",
        "OpUGreaterThan","OpSGreaterThan","OpULessThanEqual","OpSLessThanEqual",
        "OpUGreaterThanEqual","OpSGreaterThanEqual","OpFOrdEqual","OpFUnordEqual",
        "OpFOrdNotEqual","OpFUnordNotEqual","OpFOrdLessThan","OpFUnordLessThan",
        "OpFOrdGreaterThan","OpFUnordGreaterThan","OpFOrdLessThanEqual",
        "OpFUnordLessThanEqual","OpFOrdGreaterThanEqual","OpFUnordGreaterThanEqual"}
LANE_EXT={"Round","RoundEven","Trunc","FAbs","SAbs","FSign","SSign","Floor","Ceil","Fract",
          "Radians","Degrees","Sin","Cos","Tan","Asin","Acos","Atan","Sinh","Cosh","Tanh",
          "Asinh","Acosh","Atanh","Atan2","Pow","Exp","Log","Exp2","Log2","Sqrt","InverseSqrt",
          "FMin","UMin","SMin","FMax","UMax","SMax","FClamp","UClamp","SClamp","FMix",
          "Step","SmoothStep","Fma","NMin","NMax","NClamp"}
CROSS_EXT={"Length","Distance","Cross","Normalize","FaceForward","Reflect","Refract"}
CONST={"OpConstant","OpConstantTrue","OpConstantFalse","OpConstantNull",
       "OpSpecConstant","OpSpecConstantTrue","OpSpecConstantFalse"}

class FlowError(ValueError):
    pass
def need(ok,reason):
    if not ok:raise FlowError(reason)
def combine(masks):
    result=0
    for m in masks:result|=m
    return result
def literal(s):
    need(type(s) is str and s.isascii() and s.isdecimal(),"index_literal")
    return int(s)

def parse(text):
    need(type(text) is str and 0<len(text.encode())<=MAX_TEXT,"module_budget")
    defs={};rows=[];names={};loc={};components={};builtins=set()
    for line in text.splitlines():
        s=line.strip()
        if not s or s.startswith(";"):continue
        x=shlex.split(s,comments=False,posix=True)
        need(bool(x),"instruction_shape")
        if len(x)>=3 and ID.fullmatch(x[0]) and x[1]=="=":
            dst,op,args=x[0],x[2],tuple(x[3:])
            need(dst not in defs,"duplicate_id");defs[dst]=(op,args)
        else:dst,op,args=None,x[0],tuple(x[1:])
        need(re.fullmatch(r"Op[A-Za-z0-9]+",op) is not None,"instruction_shape")
        rows.append((dst,op,args));need(len(rows)<=MAX_ROWS,"module_budget")
        if op=="OpName":
            need(len(args)==2 and args[0] not in names,"name_shape");names[args[0]]=args[1]
        if op=="OpDecorate" and len(args)>=2:
            if args[1]=="Location":
                need(len(args)==3 and args[0] not in loc,"location_shape");loc[args[0]]=literal(args[2])
            elif args[1]=="Component":
                need(len(args)==3 and args[0] not in components,"component_shape");components[args[0]]=literal(args[2])
            elif args[1]=="BuiltIn":builtins.add(args[0])
            elif args[1]=="Index":
                need(len(args)==3 and literal(args[2])==0,"output_index_shape")
    return defs,rows,names,loc,components,builtins

def analyze(text,expected_pairs,target_pair,*,private_masks=None,shape=None):
    """Return public-safe category counts/masks only. Resource pair identities
    are privately passed from exact original DXBC sample operands and named
    binding tables; debug names alone do not establish source identity."""
    defs,rows,names,loc,components,builtins=parse(text)
    if shape is None:shape={}
    need(type(expected_pairs) is Counter and sum(expected_pairs.values())>0 and
         expected_pairs[target_pair]>0,"source_pair_population")
    def get(x):
        need(x in defs,"unknown_id");return defs[x]
    def width_type(t):
        op,a=get(t)
        if op=="OpTypeVector":
            need(len(a)==2 and 2<=literal(a[1])<=4 and width_type(a[0])==1,"vector_type")
            return literal(a[1])
        if op=="OpTypeFloat" or op=="OpTypeInt":
            need(bool(a) and a[0]=="32","scalar_type");return 1
        if op=="OpTypeBool":return 1
        raise FlowError("unsupported_value_type")
    def width(x):
        op,a=get(x);need(bool(a),"value_type");return width_type(a[0])
    @lru_cache(None)
    def pointer(x):
        op,a=get(x)
        if op=="OpVariable":
            need(len(a)>=2,"pointer_shape")
            return x,a[1],()
        if op in ("OpAccessChain","OpInBoundsAccessChain"):
            need(len(a)>=3,"pointer_shape")
            root,storage,indices=pointer(a[1])
            return root,storage,indices+tuple(a[2:])
        raise FlowError("unresolved_pointer")
    def resource(x):
        op,a=get(x);need(op=="OpLoad" and len(a)==2,"sample_resource_load")
        root,storage,indices=pointer(a[1])
        need(storage=="UniformConstant" and not indices and root in names,"sample_resource_pointer")
        return names[root]
    def pair(x):
        op,a=get(x);need(op=="OpSampledImage" and len(a)==3,"sample_pair_shape")
        return resource(a[1]),resource(a[2])
    entries=[a for _,op,a in rows if op=="OpEntryPoint"]
    funcs=[x for x,op,a in rows if op=="OpFunction"]
    need(len(entries)==1 and len(entries[0])>=3 and entries[0][0]=="Fragment" and
         len(funcs)==1 and funcs[0]==entries[0][1],"fragment_entry_shape")
    need(not any(op=="OpFunctionCall" for _,op,_ in rows),"unresolved_function_call")
    def pointed_type(x):
        _,a=get(x);need(bool(a),"output_pointer_type")
        op,p=get(a[0])
        need(op=="OpTypePointer" and len(p)==2 and p[0]=="Output","output_pointer_type")
        return p[1]
    def static_component(x):
        op,a=get(x)
        need(op=="OpConstant" and len(a)==2,"color_store_dynamic_component")
        typ,t=get(a[0])
        need(typ=="OpTypeInt" and len(t)==2 and t[0]=="32","color_store_index_type")
        i=literal(a[1]);need(0<=i<4,"color_store_index_range")
        return i
    # Location 0 may be one vector or explicitly component-decorated scalar /
    # vector variables. Never infer output channels from names or store order.
    outputs={};declared=set()
    for x,op,a in rows:
        if op!="OpVariable" or len(a)<2 or a[1]!="Output":continue
        if x in builtins:continue
        need(x in loc,"output_location_unknown")
        if loc[x]!=0:continue
        count=width_type(pointed_type(x));first=components.get(x,0)
        lanes=tuple(range(first,first+count))
        need(first>=0 and lanes[-1]<4 and not (declared&set(lanes)),"color_output_component_overlap")
        outputs[x]=lanes;declared.update(lanes)
    shape.update(location_zero_variables=len(outputs),declared_color_channels=len(declared),
                 whole_color_stores=0,component_color_stores=0,auxiliary_output_stores=0,
                 covered_color_channels=0)
    need(bool(outputs),"color_output_population")
    need(declared==set(range(4)),"color_output_rgba_not_declared")
    samples={}
    for x,op,a in rows:
        if op.startswith("OpImageSample") or op.startswith("OpImageSparseSample"):
            need(op in SAMPLES and len(a)>=3 and width(x)==4,"unsupported_sample")
            samples[x]=pair(a[1])
        elif op in ("OpImageFetch","OpImageRead","OpImageGather","OpImageDrefGather",
                    "OpImageSparseFetch","OpImageSparseRead","OpImageSparseGather","OpImageWrite"):
            raise FlowError("unsupported_image_operation")
    need(Counter(samples.values())==expected_pairs,"sample_pair_population_drift")
    active=set();memo={};seen_ops=set()
    def value(x):
        if x in memo:return memo[x]
        need(x not in active and len(active)<256,"cyclic_or_deep_ssa")
        active.add(x)
        try:
            op,a=get(x);n=width(x);seen_ops.add(op)
            def lane(values):
                m=0
                for v in values:
                    need(len(v) in (1,n),"lane_width")
                return tuple(combine(v[0] if len(v)==1 else v[i] for v in values) for i in range(n))
            def args(ids):return [value(y) for y in ids]
            if op in CONST:result=(0,)*n
            elif op in ("OpConstantComposite","OpSpecConstantComposite","OpCompositeConstruct"):
                result=tuple(m for v in args(a[1:]) for m in v)
            elif op=="OpLoad":
                need(len(a)>=2,"load_shape")
                _,storage,indices=pointer(a[1])
                need(storage in ("Input","Uniform","UniformConstant","PushConstant"),"unresolved_mutable_load")
                m=combine(combine(value(y)) for y in indices)
                result=(m,)*n
            elif x in samples:
                # Coordinate/LOD dependency is separate from the sampled
                # channels themselves. Literal image-operand flags are not IDs.
                extra=args(tuple(y for y in a[2:] if ID.fullmatch(y)))
                m=combine(combine(v) for v in extra)
                result=tuple(m|((1<<i) if samples[x]==target_pair else 0) for i in range(n))
            elif op=="OpVectorShuffle":
                seq=value(a[1])+value(a[2]);result=tuple(seq[literal(i)] for i in a[3:])
            elif op=="OpCompositeExtract":
                need(len(a)==3,"composite_index_depth")
                seq=value(a[1]);result=(seq[literal(a[2])],)
            elif op=="OpCompositeInsert":
                need(len(a)==4,"composite_index_depth")
                src=value(a[1]);seq=list(value(a[2]));at=literal(a[3])
                need(len(src)==1 and at<len(seq),"composite_insert_shape")
                seq[at]=src[0];result=tuple(seq)
            elif op in UNARY:
                need(len(a)==2 and width(a[1])==n,"unary_shape");result=value(a[1])
            elif op in BINARY or op=="OpVectorTimesScalar":
                need(len(a)==3,"binary_shape");result=lane(args(a[1:]))
            elif op in ("OpDot","OpAny","OpAll"):
                result=(combine(combine(v) for v in args(a[1:])),)*n
            elif op=="OpSelect":
                need(len(a)==4,"select_shape");result=lane(args(a[1:]))
            elif op=="OpPhi":
                need(len(a)>=3 and len(a)%2==1,"phi_shape");result=lane(args(a[1::2]))
            elif op=="OpExtInst":
                need(len(a)>=4 and get(a[1])==("OpExtInstImport",("GLSL.std.450",)),"extension_set")
                if a[2] in LANE_EXT:result=lane(args(a[3:]))
                elif a[2] in CROSS_EXT:result=(combine(combine(v) for v in args(a[3:])),)*n
                else:raise FlowError("unsupported_extended_producer")
            else:raise FlowError("unsupported_value_producer")
            need(len(result)==n and all(type(m) is int and 0<=m<=15 for m in result),"value_width")
            memo[x]=result;return result
        finally:active.remove(x)
    color=[0]*4;written=set();auxiliary=[]
    for _,op,a in rows:
        if op=="OpStore":
            need(len(a)>=2,"color_store_shape")
            root,storage,indices=pointer(a[0])
            if storage!="Output":continue
            if root not in outputs:
                # Do not silently discard additional output or depth writes.
                # Their structural dependencies are a separate observation.
                shape["auxiliary_output_stores"]+=1
                need(root in builtins or root in loc,"output_location_unknown")
                auxiliary.append(combine(value(a[1])))
                continue
            lanes=outputs[root]
            if not indices:
                shape["whole_color_stores"]+=1
                need(width(a[1])==len(lanes) and get(a[1])[1][0]==pointed_type(root),
                     "color_store_vector_width")
            else:
                shape["component_color_stores"]+=1
                need(len(indices)==1 and len(lanes)>1,"color_store_component_depth")
                at=static_component(indices[0])
                need(at<len(lanes) and width(a[1])==1,"color_store_component_width")
                kind,t=get(pointed_type(root))
                need(kind=="OpTypeVector" and get(a[1])[1][0]==t[0] and pointed_type(a[0])==t[0],
                     "color_store_component_type")
                lanes=(lanes[at],)
            for lane_index,mask in zip(lanes,value(a[1])):
                written.add(lane_index);color[lane_index]|=mask
            shape["covered_color_channels"]=len(written)
        if op in ("OpCopyMemory","OpCopyMemorySized","OpAtomicStore"):
            raise FlowError("unsupported_memory_write")
    need(bool(written),"color_store_missing")
    need(written==declared,"color_store_rgba_incomplete")
    color=tuple(color)
    # Union of *all syntactic stores*, including overwritten stores or different
    # branches: no last-writer, path-completeness or guaranteed execution claim.
    if private_masks is not None:
        need(type(private_masks) is list and not private_masks,"private_mask_output")
        private_masks.extend(color)
    controls=[]
    for _,op,a in rows:
        if op in ("OpBranchConditional","OpSwitch"):
            controls.extend(value(a[0]))
    cm=combine(controls)
    am=combine(auxiliary)
    return dict(output_color_stores=shape["whole_color_stores"]+shape["component_color_stores"],
                output_store_shape=dict(shape),syntactic_rgba_store_coverage=True,
                target_alpha_reaches_auxiliary_output=bool(am&8),
                target_rgb_reaches_auxiliary_output=bool(am&7),
                sample_instructions=len(samples),
                exact_target_sample_instructions=expected_pairs[target_pair],
                target_alpha_reaches_output_alpha=bool(color[3]&8),
                target_alpha_reaches_output_rgb_channels=sum(bool(x&8) for x in color[:3]),
                target_rgb_reaches_output_alpha=bool(color[3]&7),
                target_rgb_reaches_output_rgb_channels=sum(bool(x&7) for x in color[:3]),
                target_alpha_reaches_control_condition=bool(cm&8),
                target_rgb_reaches_control_condition=bool(cm&7),
                fragment_control_conditions=len(controls),
                dataflow_covered=True)
