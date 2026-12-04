"""Prove original varying identity without relying on compiler debug names.

A source-declared original register pin is replaced with a unique reversible
location permutation. Independently parse compiled SPIR-V entry interface,
storage classes and OpDecorate Location, invert only those exact operands,
and compare non-debug binaries. This proves CPU compiled location wiring,
not Unity support for explicit attributes or original runtime pixels.
"""
import argparse,contextlib,json,re,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.gt_original_921_shaderlab import combine_stages
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_recover_graphics_programs import command
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate

need=gate.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="OBSERVED_COMBINED_PIN_BINARY_WITNESS"
PIN=re.compile(r"(?m)^( +\[\[vk::location\()(\d+)(\)\]\] [^\n]+ ([ov])(\d+) : TEXCOORD(\d+);)$")
MAGIC=0x07230203
OP_ENTRY_POINT=15
OP_VARIABLE=59
OP_DECORATE=71
OP_MEMBER_DECORATE=72
LOCATION=30
INPUT=1
OUTPUT=3

def location_permutation(location):
    need(type(location) is int and 0<=location<32,"location_outside_permutation_domain")
    return 31-location

# combine_stages prefixes static globals throughout their stage, including
# corresponding struct fields. Restrict the new join to the two exact
# generated interface structs and the only permissible stage prefix.
STRUCT=re.compile(r"\bstruct\s+(gt_vs_SPIRV_Cross_Output|gt_fs_SPIRV_Cross_Input)\s*\{([^{}]*)\}")
COMBINED_PIN=re.compile(r"(?m)^( +\[\[vk::location\()(\d+)(\)\]\] [^\n]+ ((?:gt_(?:vs|fs)_)?)([ov])(\d+) : TEXCOORD(\d+);)$")

def combined_pin_spans(text,original):
    spans=[];seen=[set(),set()];seen_struct=set();stats=Counter()
    for s in STRUCT.finditer(text):
        i=0 if s[1]=="gt_vs_SPIRV_Cross_Output" else 1
        need(i not in seen_struct,"combined_interface_struct_duplicate")
        seen_struct.add(i)
        prefix="gt_vs_" if i==0 else "gt_fs_";direction="o" if i==0 else "v"
        for m in COMBINED_PIN.finditer(s[2]):
            loc,field,semantic=int(m[2]),int(m[6]),int(m[7])
            need(m[4] in ("",prefix) and m[5]==direction and loc==field==semantic
                 and loc in original[i] and loc not in seen[i],"combined_source_pin_identity")
            seen[i].add(loc)
            spans.append((s.start(2)+m.start(2),s.start(2)+m.end(2),loc))
            stats["stage_prefixed_source_pins" if m[4] else "unprefixed_source_pins"]+=1
    need(seen==[set(original[0]),set(original[1])] and text.count("[[vk::location(")==len(spans),"combined_source_pin_population")
    need(0 in seen_struct and (1 in seen_struct or not original[1]),"combined_interface_struct_presence")
    return sorted(spans),stats

def perturb(text,original):
    spans,_=combined_pin_spans(text,original)
    changed=text
    for a,b,loc in reversed(spans):
        changed=changed[:a]+str(location_permutation(loc))+changed[b:]
    # Restore only the numeric operands in exactly the matched declarations.
    restored=COMBINED_PIN.sub(lambda m:m[1]+str(location_permutation(int(m[2])))+m[3],changed)
    need(restored==text,"source_permutation_not_reversible")
    return changed

def words(raw):
    need(type(raw) is bytes and 20<=len(raw)<=2*1024*1024 and len(raw)%4==0,"spirv_binary_size")
    w=list(struct.unpack("<"+"I"*(len(raw)//4),raw))
    need(w[0]==MAGIC and 0<w[3]<=10000000 and w[4]==0,"spirv_header")
    return w

def instructions(w):
    pos=5
    while pos<len(w):
        count=w[pos]>>16;opcode=w[pos]&65535
        need(count>=1 and pos+count<=len(w),"spirv_instruction_extent")
        yield pos,opcode,w[pos+1:pos+count]
        pos+=count
    need(pos==len(w),"spirv_instruction_tail")

def entry_name_and_interfaces(ops):
    need(len(ops)>=3,"entry_point_shape")
    raw=b"".join(struct.pack("<I",x) for x in ops[2:])
    end=raw.find(b"\0");need(end>=0,"entry_name_termination")
    n=(end+4)//4
    name=raw[:end].decode("ascii")
    return ops[0],name,ops[2+n:]

def location_operands(w,stage,entry):
    entries=[];variables={};decorations={}
    for pos,op,args in instructions(w):
        if op==OP_ENTRY_POINT:
            entries.append(entry_name_and_interfaces(args))
        elif op==OP_VARIABLE:
            need(len(args) in (3,4) and args[1] not in variables,"variable_shape")
            variables[args[1]]=args[2]
        elif op==OP_DECORATE and len(args)>=2 and args[1]==LOCATION:
            need(len(args)==3 and args[0] not in decorations,"location_decoration_shape")
            decorations[args[0]]=(pos+3,args[2])
        elif op==OP_MEMBER_DECORATE and len(args)>=3 and args[2]==LOCATION:
            raise ValueError("member_location_decoration_unproven")
    need(len(entries)==1,"single_entry_point")
    model,name,ids=entries[0]
    need(model==(0 if stage==1 else 4) and name==entry and len(ids)==len(set(ids)),"entry_identity")
    storage=OUTPUT if stage==1 else INPUT
    result={}
    for ident in ids:
        need(ident in variables,"entry_interface_variable")
        if variables[ident]!=storage or ident not in decorations:continue
        pos,loc=decorations[ident]
        need(loc not in result,"duplicate_interface_location")
        result[loc]=(ident,pos)
    # Reject any target-class location variable excluded from entry interface.
    need(all(ident in ids for ident in decorations if variables.get(ident)==storage),"nonentry_target_location")
    return result

def inverse_binary(raw,stage,entry,allowed):
    w=words(raw);locs=location_operands(w,stage,entry);seen=set()
    for loc,(ident,pos) in locs.items():
        original=location_permutation(loc)
        need(original in allowed and original not in seen,"binary_permuted_location_outside_source")
        seen.add(original);w[pos]=original
    return struct.pack("<"+"I"*len(w),*w),seen

def compile_one(source,stage,folder,tag):
    entry="gt_vs_main" if stage==1 else "gt_fs_main";suffix="vert" if stage==1 else "frag"
    h=folder/(tag+".hlsl");b=folder/(tag+".spv");norm=folder/(tag+"-normalized.spv")
    h.write_text(source,encoding="utf8")
    need(command(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entry,
        "-DSHADER_STAGE_"+("VERTEX" if stage==1 else "FRAGMENT")+"=1","-o",str(b),str(h)]),"compile")
    need(command(["spirv-val","--target-env","vulkan1.1",str(b)]),"validate")
    need(command(["spirv-opt","--strip-debug",str(b),"-o",str(norm)]),"normalize")
    r=read_reflection(b);need([x.get("name") for x in r.get("entryPoints",[])]==[entry],"reflection_entry")
    return norm.read_bytes(),candidate.interface(r,"outputs" if stage==1 else "inputs"),entry

def witness(text,original,root):
    _,stats=combined_pin_spans(text,original);changed=perturb(text,original);interfaces=[]
    with tempfile.TemporaryDirectory(prefix="binary-location-",dir=root) as tmp:
        folder=Path(tmp)
        for i,stage in enumerate((1,0)):
            raw,ref,entry=compile_one(text,stage,folder,"base-"+str(stage))
            drift,ref2,entry2=compile_one(changed,stage,folder,"permuted-"+str(stage))
            need(entry==entry2,"entry_drift")
            original_locations=location_operands(words(raw),stage,entry)
            shifted_locations=location_operands(words(drift),stage,entry)
            need(set(original_locations)==set(ref) and set(shifted_locations)==set(ref2),"binary_reflection_join")
            need(set(ref)<=original[i],"baseline_location_outside_source")
            stats["declared_source_locations"]+=len(original[i])
            stats["compiled_source_locations"]+=len(ref)
            stats["declared_locations_not_reflected"]+=len(original[i]-set(ref))
            need(ref2=={location_permutation(k):v for k,v in ref.items()},"permuted_location_type_drift")
            reversed_binary,seen=inverse_binary(drift,stage,entry,original[i])
            need(seen==set(ref),"inverse_location_population")
            stats["location_permutation_verified_stages"]+=1
            if reversed_binary!=raw:return "inverse_non_debug_binary_drift",stats
            stats["inverse_non_debug_binary_equal_stages"]+=1
            stats["source_location_operands_verified"]+=len(seen)
            interfaces.append(ref)
    stats["fragment_input_locations"]+=len(interfaces[1])
    if not all(interfaces[0].get(k)==v for k,v in interfaces[1].items()):return "original_pair_location_type_unproven",stats
    stats["matched_original_fragment_input_locations"]+=len(interfaces[1])
    return "exact_binary_location_pair_verified",stats

def authored_combined():
    # These declarations intentionally exercise the actual helper's global
    # prefixing, not a simplified hand-written precombined interface.
    v="""static float4 o0;
static float4 o3;
struct SPIRV_Cross_Output {
    float4 pos : SV_POSITION;
    [[vk::location(0)]] float4 o0 : TEXCOORD0;
    [[vk::location(3)]] float4 o3 : TEXCOORD3;
};
SPIRV_Cross_Output gt_vs_main(float4 p : POSITION) {
    o0=p+1; o3=p+2; SPIRV_Cross_Output o; o.pos=p; o.o0=o0; o.o3=o3; return o;
}
"""
    f="""static float4 v3;
struct SPIRV_Cross_Input {
    [[vk::location(3)]] float4 v3 : TEXCOORD3;
};
float4 gt_fs_main(SPIRV_Cross_Input i) : SV_Target { v3=i.v3; return v3; }
"""
    return combine_stages(v,f)

def calibrate(root):
    source=authored_combined()
    _,prefixes=combined_pin_spans(source,({0,3},{3}))
    need(prefixes["stage_prefixed_source_pins"]==3,"authored_combined_prefix_calibration")
    state,c=witness(source,({0,3},{3}),root)
    need(state=="exact_binary_location_pair_verified" and c["source_location_operands_verified"]==3
         and c["matched_original_fragment_input_locations"]==1,"authored_binary_calibration")
    return True

def actual(a,out):
    p=json.loads((BASE/"direct-array-varying-binary-actual-47373169216.json").read_text());q=p["observed"]
    need(p["actual_run"]==47373169216 and p["conclusion"]=="success"
         and q["binary_pair_states"]=={"witness_unproven:source_pin_population":401}
         and q["authored_binary_calibration"] is True,"prior_observer_receipt")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="source_free_binary_calibration"
    with tempfile.TemporaryDirectory(prefix="gt-direct-array-combined-pin-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);out["authored_binary_calibration"]=calibrate(root)
        out["phase"]="stage_original_owners";source=root/"source";acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="source_cohort";cohort,codes=abi.load_cohort(source,known)
        out["phase"]="regenerate_private_prerequisites";dirs=abi.regenerate(codes,root/"programs");out["private_program_prerequisites_regenerated"]=450
        out["phase"]="exact_binary_varying_witness";states=Counter();counts=Counter();shaders=Counter();weighted=Counter()
        allowed={"combined_source_pin_identity","combined_source_pin_population","combined_interface_struct_duplicate","combined_interface_struct_presence","source_permutation_not_reversible","location_outside_permutation_domain",
                 "compile","validate","normalize","reflection_entry","binary_reflection_join","baseline_location_outside_source",
                 "permuted_location_type_drift","inverse_location_population","binary_permuted_location_outside_source",
                 "member_location_decoration_unproven","duplicate_interface_location","nonentry_target_location"}
        for _,(parsed,table,rows,pairs,consumers,_,_) in sorted(cohort.items()):
            pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs);packet,_=keyword_routes(parsed,pairlist,orphans,passes)
            routes=candidate.exact_route_pairs(parsed,rows,pairs,packet);cache={};local=Counter()
            for group in routes.values():
                for v,f in group:
                    try:
                        _,text,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                        state,c=witness(text,original,root);counts.update(c)
                    except Exception as exc:
                        why=str(exc) if type(exc) is ValueError and str(exc) in allowed else "other_private_rejection"
                        state="witness_unproven:"+why
                    states[state]+=1;local[state]+=1
            label="all_binary_location_pairs_verified" if local["exact_binary_location_pair_verified"]==len(pairs) else "binary_location_pairs_unproven"
            shaders[label]+=1;weighted[label]+=consumers
        need(sum(states.values())==401 and sum(shaders.values())==5 and sum(weighted.values())==28,"source_scope_partition")
        out.update(binary_pair_states=dict(states),binary_witness_counts=dict(counts),shader_binary_states=dict(shaders),
            weighted_array_slot_binary_states=dict(weighted),all_binary_pairs_verified=states["exact_binary_location_pair_verified"]==401)
        out["phase"]="source_rehash";need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def module(self,stage=1,loc=3):
        def ins(op,*a):return [((len(a)+1)<<16)|op,*a]
        name=b"gt_vs_main\0" if stage==1 else b"gt_fs_main\0"
        name+=b"\0"*((-len(name))%4);n=struct.unpack("<"+"I"*(len(name)//4),name)
        w=[MAGIC,0x10300,0,100,0]+ins(OP_ENTRY_POINT,0 if stage==1 else 4,1,*n,2,3)+ins(OP_VARIABLE,4,2,OUTPUT)+ins(OP_VARIABLE,4,3,INPUT)+ins(OP_DECORATE,2,LOCATION,loc)+ins(OP_DECORATE,3,LOCATION,5)
        return struct.pack("<"+"I"*len(w),*w)
    def test_perm(self):
        self.assertEqual({location_permutation(i) for i in range(32)},set(range(32)))
        self.assertTrue(all(location_permutation(location_permutation(i))==i for i in range(32)))
    def test_source(self):
        s=authored_combined()
        spans,stats=combined_pin_spans(s,({0,3},{3}))
        self.assertEqual(stats["stage_prefixed_source_pins"],3)
        self.assertEqual(len(spans),3)
        self.assertEqual(perturb(s,({0,3},{3})),s.replace("location(3)","location(28)").replace("location(0)","location(31)"))
    def test_bad_source(self):
        s=authored_combined().replace("location(3)","location(2)",1)
        with self.assertRaisesRegex(ValueError,"combined_source_pin_identity"):perturb(s,({0,3},{3}))
    def test_wrong_stage_prefix(self):
        s=authored_combined().replace("gt_vs_o3 : TEXCOORD3","gt_fs_o3 : TEXCOORD3")
        with self.assertRaisesRegex(ValueError,"combined_source_pin_identity"):perturb(s,({0,3},{3}))
    def test_outside_struct(self):
        s=authored_combined()+"\n    [[vk::location(3)]] float4 o3 : TEXCOORD3;\n"
        with self.assertRaisesRegex(ValueError,"combined_source_pin_population"):perturb(s,({0,3},{3}))
    def test_unprefixed(self):
        s=authored_combined().replace("gt_vs_o0","o0").replace("gt_vs_o3","o3").replace("gt_fs_v3","v3")
        _,c=combined_pin_spans(s,({0,3},{3}))
        self.assertEqual(c["unprefixed_source_pins"],3)
    def test_inverse_exact(self):
        raw=self.module(loc=28);result,seen=inverse_binary(raw,1,"gt_vs_main",{3})
        self.assertEqual(result,self.module(loc=3));self.assertEqual(seen,{3})
    def test_wrong_storage(self):
        raw=self.module(stage=0,loc=28)
        self.assertEqual(set(location_operands(words(raw),0,"gt_fs_main")),{5})
    def test_outside_domain(self):
        with self.assertRaisesRegex(ValueError,"location_outside_permutation_domain"):location_permutation(32)
    def test_wrong_original(self):
        with self.assertRaisesRegex(ValueError,"binary_permuted_location_outside_source"):inverse_binary(self.module(loc=28),1,"gt_vs_main",{4})
    def test_malformed_instruction(self):
        with self.assertRaisesRegex(ValueError,"spirv_instruction_extent"):list(instructions([MAGIC,0,0,1,0,0]))
    def test_bad_entry(self):
        with self.assertRaisesRegex(ValueError,"entry_identity"):location_operands(words(self.module()),1,"wrong")

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_COMBINED_PIN_BINARY_WITNESS",phase="start",assetripper_used=False,nuget_used=False,
        same_export_rejoin=False,unity=False,production=False,device=False,XAPK=False,shaderlab_installed=False,
        original_identifiers_exported=False,original_payload_exported=False,unity_varying_support_verified=False)
    try:
        with (a.out.parent/"gt-direct-array-combined-pin-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_COMBINED_PIN "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
