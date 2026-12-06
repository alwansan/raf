"""Conservative static SPIR-V output dependency census.

Follow only recognized SSA operations and exact uniform root/member access
chains. Local memory, unrecognized operations, function calls and dynamic
top-level member indices are explicit unresolved frontiers. Branch conditions
are a separate module-wide census, not claimed to control a particular store.
No source identifiers, coordinates or arithmetic bodies are emitted.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_source_perturbation_runtime as recent
from tools.white_mesh_batch import wm01_skybox_matrix_access as audit
from tools.white_mesh_batch import wm01_skybox_stage_tagged_uniforms as tagged
from scripts.t3_spirv_interface_name_drift import read_reflection
need=tagged.need
ROOT=tagged.ROOT;SIDES=tagged.SIDES;prior=tagged.prior;binding=tagged.binding
# Whitelist pure typed SSA operations. Literal indices/masks have no percent
# prefix in spirv-dis --raw-id; OpPhi labels are not value operands.
PURE=set(("CopyObject CompositeConstruct CompositeExtract CompositeInsert VectorShuffle VectorExtractDynamic "
    "VectorInsertDynamic Transpose SNegate FNegate IAdd FAdd ISub FSub IMul FMul UDiv SDiv FDiv UMod SRem SMod "
    "FRem FMod VectorTimesScalar MatrixTimesScalar VectorTimesMatrix MatrixTimesVector MatrixTimesMatrix OuterProduct Dot "
    "IAddCarry ISubBorrow UMulExtended SMulExtended Any All IsNan IsInf IsFinite IsNormal SignBitSet LessOrGreater "
    "Ordered Unordered LogicalEqual LogicalNotEqual LogicalOr LogicalAnd LogicalNot Select IEqual INotEqual "
    "UGreaterThan SGreaterThan UGreaterThanEqual SGreaterThanEqual ULessThan SLessThan ULessThanEqual SLessThanEqual "
    "FOrdEqual FUnordEqual FOrdNotEqual FUnordNotEqual FOrdLessThan FUnordLessThan FOrdGreaterThan FUnordGreaterThan "
    "FOrdLessThanEqual FUnordLessThanEqual FOrdGreaterThanEqual FUnordGreaterThanEqual ShiftRightLogical ShiftRightArithmetic "
    "ShiftLeftLogical BitwiseOr BitwiseXor BitwiseAnd Not BitFieldInsert BitFieldSExtract BitFieldUExtract BitReverse BitCount "
    "ConvertFToU ConvertFToS ConvertSToF ConvertUToF UConvert SConvert FConvert QuantizeToF16 Bitcast "
    "SampledImage Image ImageSampleImplicitLod ImageSampleExplicitLod ImageSampleDrefImplicitLod ImageSampleDrefExplicitLod "
    "ImageSampleProjImplicitLod ImageSampleProjExplicitLod ImageSampleProjDrefImplicitLod ImageSampleProjDrefExplicitLod "
    "ImageFetch ImageGather ImageDrefGather ImageRead ImageQueryFormat ImageQueryOrder ImageQuerySizeLod ImageQuerySize "
    "ImageQueryLod ImageQueryLevels ImageQuerySamples DPdx DPdy Fwidth DPdxFine DPdyFine FwidthFine DPdxCoarse DPdyCoarse FwidthCoarse").split())
IMAGE=set(x for x in PURE if x.startswith("Image") and x!="Image")

def parse(text):
    defs={};dec=defaultdict(dict);offs={};constants={};roots={};ptrtypes={};stores=[];conditions=[];hist=Counter()
    for line in text.splitlines():
        a=line.split(";",1)[0].split()
        if not a:continue
        result=None
        if len(a)>=3 and a[1]=="=":result=a[0];a=a[2:]
        op,*v=a;hist[op]+=1
        if result is not None:
            need(result not in defs);defs[result]=(op,v)
        if op=="OpDecorate" and len(v)>=3 and v[1] in ("DescriptorSet","Binding","Location","BuiltIn"):
            dec[v[0]][v[1]]=v[2] if v[1]=="BuiltIn" else int(v[2])
        elif op=="OpMemberDecorate" and len(v)==4 and v[2]=="Offset":offs[(v[0],int(v[1]))]=int(v[3])
        elif op=="OpTypePointer" and len(v)==2:ptrtypes[result]=tuple(v)
        elif op=="OpVariable" and len(v)>=2:roots[result]=(v[0],v[1])
        elif op=="OpConstant" and len(v)==2:
            try:constants[result]=int(v[1],0)
            except ValueError:pass
        elif op=="OpStore" and len(v)>=2:stores.append((v[0],v[1]))
        elif op in ("OpBranchConditional","OpSwitch") and v:conditions.append(v[0])
    def ptr(p,seen=frozenset()):
        if p in seen or len(seen)>32:return None
        if p in roots:return p,()
        op,v=defs.get(p,("",[]))
        if op=="OpCopyObject" and len(v)==2:return ptr(v[1],seen|{p})
        if op in ("OpAccessChain","OpInBoundsAccessChain") and len(v)>=3:
            q=ptr(v[1],seen|{p})
            if q is not None:return q[0],q[1]+tuple(v[2:])
        return None
    return defs,dec,offs,constants,roots,ptrtypes,stores,conditions,hist,ptr

def analyze(text,member_keys):
    defs,dec,offs,constants,roots,ptrtypes,stores,conditions,hist,ptr=parse(text)
    def walk(seeds):
        seen=set();members=set();input_roots=set();resources=set();unknown=Counter();ops=Counter();image_sites=set()
        stack=list(seeds)
        while stack:
            x=stack.pop()
            if x in seen:continue
            seen.add(x);need(len(seen)<=200000)
            op,v=defs.get(x,("",[]));kind=op.removeprefix("Op");ops[kind or "undefined"]+=1
            if op in ("OpConstant","OpConstantNull","OpConstantTrue","OpConstantFalse"):continue
            if op=="OpConstantComposite":stack.extend(v[1:]);continue
            if op=="OpUndef":unknown["undef"]+=1;continue
            if op=="OpLoad" and len(v)>=2:
                q=ptr(v[1])
                if q is None:unknown["unresolved_pointer_load"]+=1;continue
                r,ix=q;typ,storage=roots[r];d=dec[r]
                stack.extend(i for i in ix if i not in constants)
                if storage=="Uniform":
                    if not ix or ix[0] not in constants or typ not in ptrtypes or (ptrtypes[typ][1],constants[ix[0]]) not in offs or not {"DescriptorSet","Binding"}<=set(d):
                        unknown["unresolved_uniform_member"]+=1;continue
                    key=((d["DescriptorSet"],d["Binding"]),offs[(ptrtypes[typ][1],constants[ix[0]])])
                    if key not in member_keys:unknown["unmapped_uniform_member"]+=1;continue
                    members.add(member_keys[key])
                elif storage=="UniformConstant":resources.add(r)
                elif storage=="Input":input_roots.add(r)
                else:unknown["memory_"+storage if storage in ("Function","Private","Output","Workgroup","PushConstant") else "memory_other"]+=1
                continue
            if op=="OpPhi":
                if len(v)<3 or len(v)%2!=1:unknown["malformed_phi"]+=1;continue
                stack.extend(v[1::2]);continue
            if op=="OpExtInst":
                # Import ID and extended opcode are not value operands.
                if len(v)<3:unknown["malformed_extinst"]+=1;continue
                stack.extend(i for i in v[3:] if i.startswith("%"));continue
            if kind in PURE:
                if kind in IMAGE:image_sites.add(x)
                stack.extend(i for i in v[1:] if i.startswith("%"));continue
            unknown[kind if kind in ("FunctionCall","FunctionParameter","Variable","SpecConstant","SpecConstantOp") else "other_operation"]+=1
        return dict(members=members,input_roots=input_roots,resources=resources,
            unknown=dict(unknown),op_counts=dict(ops),ssa_nodes=len(seen),image_sites=len(image_sites))
    output=[];unresolved=0
    for p,val in stores:
        q=ptr(p)
        if q is None:unresolved+=1;continue
        if roots[q[0]][1]=="Output":output.append(val)
    # No CFG reachability, control-dependence, or local-memory approximation.
    return dict(output_store_count=len(output),unresolved_store_pointers=unresolved,
        module_branch_condition_count=len(conditions),module_load_count=hist["OpLoad"],
        output=walk(output),branch=walk(conditions))

def mapping(ref,side,table,bind,blocks,shapes,saved):
    old={};live={};classes={}
    for name,(coord,off,m,cls) in prior.original_inventory(ref,saved).items():
        typ=m["type"];need(not m.get("array") and typ in shapes)
        old[(coord,off)]=name;classes[name]=cls
        if typ=="uint":
            hits=[]
            for g,sh,off2 in table.get(name,[]):
                if tuple(sh)!=shapes["uint"] or len(bind.get(g,()))!=1:continue
                for d,b in blocks.items():
                    if tagged.encoded(side,d)!=next(iter(bind[g])):continue
                    mm=b["members"].get(off2,[])
                    if len(mm)==1 and mm[0]["type"]=="uint" and not mm[0].get("array"):hits.append((d,off2))
        else:hits=[h for row in table.get(name,[]) for h in tagged.candidates(row,bind,blocks,side,typ,shapes)]
        need(len(hits)==1 and hits[0] not in live);live[hits[0]]=name
    need(len(old)==len(live)==len(classes)==(15 if side=="vertex" else 30))
    return old,live,classes

def safe(q,classes):
    out={k:v for k,v in q.items() if k not in ("output","branch")}
    for k in ("output","branch"):
        x=q[k];out[k]={i:v for i,v in x.items() if i not in ("members","input_roots","resources")}
        out[k].update(named_members=len(x["members"]),member_classes=dict(Counter(classes[n] for n in x["members"])),
            input_roots=len(x["input_roots"]),resource_roots=len(x["resources"]))
    return out

def compare(orig,actual,classes):
    out={}
    for k in ("output","branch"):
        x=orig[k]["members"];y=actual[k]["members"]
        out[k]=dict(common=len(x&y),original_only=len(x-y),actual_only=len(y-x),
            original_only_classes=dict(Counter(classes[n] for n in x-y)),
            actual_only_classes=dict(Counter(classes[n] for n in y-x)))
    return out

def verify(a,o):
    old=recent.history();q={};audit.audit(a,q)
    need(q["source_tables"]==old["source_tables"] and q["authored_matrix_controls"]==old["authored_matrix_controls"])
    cal,shapes=tagged.stage.calibrate(tagged.combined.tables_for("binding_control"));need(cal["stage_anchor_calibrated"])
    shapes["uint"]=(1,1,1,False,0)
    packet=binding.native.load(ROOT/"input.json");saved={x["name"] for x in packet["colors"]+packet["floats"]}
    tables=tagged.combined.tables_for("raw_default")["vertex"];binds=prior.binding_tables("raw_default")
    o["phase"]="bounded_output_dependency";o["stages"]={}
    for s,m,suffix in zip(SIDES,(0,4),("vert","frag")):
        orig=ROOT/"compiler-baseline"/(suffix+".spv");live=binding.stage_binary(ROOT/"audit-raw_default",m)
        ref=read_reflection(orig);blocks=prior.reflected_blocks(read_reflection(live));rows=[]
        for (t,n),b in zip(tables,binds,strict=True):
            need(not n);x,y,cls=mapping(ref,s,t,b,blocks,shapes,saved)
            ox=analyze(prior.disassemble(orig),x);ay=analyze(prior.disassemble(live),y)
            rows.append(dict(original=safe(ox,cls),actual=safe(ay,cls),comparison=compare(ox,ay,cls),
                mapped_members=len(x)))
        need(len(rows)==3);o["stages"][s]=rows
    o.update(status="OBSERVED_SKYBOX_OUTPUT_SLICE",phase="complete",measurement_complete=True,
        source_uint_structural_candidate_admitted=True,source_member_candidates=45,
        complete_control_dependency_verified=False,arithmetic_equivalence_verified=False,
        actual_uniform_delivery_verified=False,original_numeric_values_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--layout",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
        original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_OUTPUT_SLICE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_OUTPUT_SLICE" else 2

class Controls(unittest.TestCase):
    def test_history(self):recent.history()
    def fixture(self):
        return """OpDecorate %10 DescriptorSet 1
OpDecorate %10 Binding 0
OpMemberDecorate %4 0 Offset 16
OpMemberDecorate %4 1 Offset 32
%5 = OpTypePointer Uniform %4
%10 = OpVariable %5 Uniform
%20 = OpVariable %6 Output
%21 = OpVariable %7 Function
%1 = OpConstant %2 0
%2 = OpConstant %3 1
%11 = OpAccessChain %7 %10 %1
%12 = OpAccessChain %7 %10 %2
%13 = OpLoad %6 %11
%14 = OpLoad %6 %12
%15 = OpFAdd %6 %13 %13
%16 = OpLoad %6 %21
%17 = OpFAdd %6 %15 %16
OpStore %20 %17
OpBranchConditional %14 %30 %31
"""
    def test_output_and_branch(self):
        q=analyze(self.fixture(),{((1,0),16):"A",((1,0),32):"B"})
        self.assertEqual(q["output"]["members"],{"A"});self.assertEqual(q["branch"]["members"],{"B"})
        self.assertEqual(q["output"]["unknown"],{"memory_Function":1})
        self.assertEqual(q["output_store_count"],1)
    def test_unknown_not_inferred(self):
        q=analyze(self.fixture().replace("OpFAdd %6 %15 %16","OpFunctionCall %6 %15 %16"),{((1,0),16):"A",((1,0),32):"B"})
        self.assertFalse(q["output"]["members"]);self.assertEqual(q["output"]["unknown"],{"FunctionCall":1})
    def test_no_private_names(self):
        q=analyze(self.fixture(),{((1,0),16):"privateA",((1,0),32):"privateB"})
        x=safe(q,{"privateA":"saved_material","privateB":"unresolved_owner"})
        self.assertNotIn("privateA",json.dumps(x));self.assertEqual(x["output"]["named_members"],1)

if __name__=="__main__":raise SystemExit(main())
