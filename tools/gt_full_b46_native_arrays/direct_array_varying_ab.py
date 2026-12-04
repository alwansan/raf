"""Exact original varying identity A/B for combined source array programs.

A is the prior Unity-oriented semantic-only source. B retains authenticated
vk::location annotations; C uses the unmodified A source with glslang's
HLSL IO mapping mode. No change to resource/CB math, no dummy varying or
fallback. Compare locations AND original register-coded member identities,
not just equal types at a coincidental location. No Unity admission.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_shaderlab import combine_stages,paired_uniform_layouts,unity_resource_bindings,unity_varying_semantics
from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers
from scripts.gt_original_921_semantics import restore_vertex_inputs,pin_varying_locations
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.w1_recover_graphics_programs import command
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate

need=gate.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="OBSERVED_COMBINED_ORIGINAL_VARYING_AB"
MEMBER=re.compile(r"(?:^|[.])([ov])(\d+)$")
PIN=re.compile(r"(?m)^ +\[\[vk::location\((\d+)\)\]\] [^\n]+ ([ov])(\d+) : TEXCOORD(\d+);$")

def declared(source,stage):
    result=set()
    for m in PIN.finditer(source):
        loc,member,semantic=int(m[1]),int(m[3]),int(m[4])
        need(loc==member==semantic and m[2]==("o" if stage==1 else "v") and loc not in result,"source_varying_pin")
        result.add(loc)
    need(source.count("[[vk::location(")==len(result),"source_pin_population")
    return result

def pair_sources(parsed,table,rows,v,f,dirs,codes,cache):
    data=[candidate.stage_source(parsed,table,rows,key,dirs,cache) for key in (v,f)]
    layouts=paired_uniform_layouts([r[1] for r in data]);pinned=[];ordinary=[];original=[]
    for i,(key,label) in enumerate(zip((v,f),("vs","fs"),strict=True)):
        s=rebind_constant_buffers(data[i][0],layouts[i])
        if label=="vs":s,_=restore_vertex_inputs(s,codes[rows[key][2]])
        s=pin_varying_locations(s,key[2]);original.append(declared(s,key[2]))
        s,n=re.subn(r"\bmain(?=\s*\()",f"gt_{label}_main",s);need(n==1,"entrypoint_identity")
        pinned.append(unity_resource_bindings(s,label))
        ordinary.append(unity_resource_bindings(unity_varying_semantics(s),label))
    need(original[1]<=original[0],"declared_original_varying_pair")
    a=combine_stages(*ordinary);b=combine_stages(*pinned)
    need(unity_varying_semantics(b)==a,"pinned_only_source_change")
    need(a==candidate.prepare_pair(parsed,table,rows,v,f,dirs,codes,cache),"prior_candidate_exact_reproduction")
    return a,b,original

def reflected(r,side,allowed):
    locs=candidate.interface(r,side);by_member={};unknown=0
    expected="o" if side=="outputs" else "v"
    for item in r.get(side,[]):
        name=item.get("name")
        m=MEMBER.search(name) if type(name) is str else None
        if not m or m[1]!=expected:
            unknown+=1;continue
        key=int(m[2])
        need(key in allowed and key not in by_member,"reflected_original_member")
        by_member[key]=(item["location"],item["type"])
    return locs,by_member,unknown

def match_interfaces(v,f,original):
    vloc,vm,vu=reflected(v,"outputs",original[0]);floc,fm,fu=reflected(f,"inputs",original[1])
    old=all(vloc.get(k)==kind for k,kind in floc.items())
    counts=Counter(fragment_inputs=len(floc),vertex_outputs=len(vloc),unidentified_vertex_outputs=vu,unidentified_fragment_inputs=fu)
    for k,(location,kind) in fm.items():
        if k not in vm:counts["original_member_absent_in_vertex"]+=1
        elif vm[k][1]!=kind:counts["original_member_type_drift"]+=1
        elif vm[k][0]!=location:counts["original_member_location_drift"]+=1
        else:counts["original_member_pair_equal"]+=1
        if location!=k:counts["fragment_original_location_drift"]+=1
    for k,(location,kind) in vm.items():
        if location!=k:counts["vertex_original_location_drift"]+=1
    strict=(not vu and not fu and counts["original_member_pair_equal"]==len(floc))
    pinned=(strict and not counts["fragment_original_location_drift"] and not counts["vertex_original_location_drift"])
    return old,strict,pinned,counts

def compile_pair(text,root,original,*,iomap=False):
    with tempfile.TemporaryDirectory(prefix="varying-ab-",dir=root) as tmp:
        p=Path(tmp);source=p/"combined.hlsl";source.write_text(text,encoding="utf8");refs=[]
        for suffix,macro,entry in (("vert","VERTEX","gt_vs_main"),("frag","FRAGMENT","gt_fs_main")):
            binary=p/(suffix+".spv")
            cmd=["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entry,"-DSHADER_STAGE_"+macro+"=1"]
            if iomap:cmd.append("--hlsl-iomap")
            need(command([*cmd,"-o",str(binary),str(source)]),"ab_compile")
            need(command(["spirv-val","--target-env","vulkan1.1",str(binary)]),"ab_spirv_validation")
            r=read_reflection(binary)
            need([x.get("name") for x in r.get("entryPoints",[])]==[entry],"ab_entrypoint")
            refs.append(r)
        return match_interfaces(*refs,original)

def calibrate(root):
    # Two intentionally sparse original locations, fragment reads only o3.
    a="""struct O { float4 pos : SV_POSITION; float4 o0 : TEXCOORD0; float4 o3 : TEXCOORD3; };
struct I { float4 v3 : TEXCOORD3; };
O gt_vs_main(float4 p : POSITION) { O o; o.pos=p; o.o0=p+1; o.o3=p+2; return o; }
float4 gt_fs_main(I i) : SV_Target { return i.v3; }
"""
    # Independent explicit-location control; no changed expressions.
    b=a.replace("float4 o0 :","[[vk::location(0)]] float4 o0 :").replace("float4 o3 :","[[vk::location(3)]] float4 o3 :").replace("float4 v3 :","[[vk::location(3)]] float4 v3 :")
    _,s,p,c=compile_pair(b,root,({0,3},{3}))
    need(s and p and c["original_member_pair_equal"]==1,"authored_pin_calibration")
    return True

def profile(result):
    old,strict,pinned,counts=result
    return "original_locations_exact" if pinned else "member_identity_and_location_match" if strict else "member_identity_or_location_unproven"

def actual(a,out):
    r=json.loads((BASE/"direct-array-shaderlab-candidate-actual-47369373258.json").read_text());q=r["observed"]
    need(r["actual_run"]==47369373258 and r["conclusion"]=="success" and q["candidate_step_counts"]["both_combined_entrypoints_vulkan_valid"]==401
         and q["pair_candidate_states"]=={"both_entries_and_varyings_verified":159,"combined_varying_location_unproven":242},"prior_combined_receipt")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="stage_original_owners"
    with tempfile.TemporaryDirectory(prefix="gt-direct-array-varying-ab-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);out["authored_pin_calibration"]=calibrate(root)
        source=root/"source";acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="rejoin_direct_cohort";cohort,codes=abi.load_cohort(source,known)
        out["phase"]="regenerate_private_prerequisites";dirs=abi.regenerate(codes,root/"programs")
        out["private_program_prerequisites_regenerated"]=450
        out["phase"]="exact_original_varying_ab"
        before=Counter();astates=Counter();bstates=Counter();cstates=Counter();acounts=Counter();bcounts=Counter();ccounts=Counter();cross=Counter();shaders=Counter();weighted=Counter()
        for _,(parsed,table,rows,pairs,consumers,_,_) in sorted(cohort.items()):
            pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
            packet,_=keyword_routes(parsed,pairlist,orphans,passes)
            routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
            cache={};local=Counter()
            for scope,group in routes.items():
                for v,f in group:
                    x,y,original=pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                    av=compile_pair(x,root,original)
                    before["legacy_type_location_pass" if av[0] else "legacy_type_location_unproven"]+=1
                    astates[profile(av)]+=1;acounts.update(av[3])
                    try:
                        bv=compile_pair(y,root,original);bstate=profile(bv);bcounts.update(bv[3])
                    except Exception:bstate="pinned_compile_or_reflection_unproven"
                    bstates[bstate]+=1;local[bstate]+=1;cross[profile(av)+"__"+bstate]+=1
                    if av[2]:
                        cstates["already_original_locations_exact_not_replayed"]+=1;continue
                    try:
                        cv=compile_pair(x,root,original,iomap=True);cstates[profile(cv)]+=1;ccounts.update(cv[3])
                    except Exception:cstates["iomap_compile_or_reflection_unproven"]+=1
            label="all_combined_pinned_locations_verified" if local["original_locations_exact"]==len(pairs) else "combined_pinned_locations_unproven"
            shaders[label]+=1;weighted[label]+=consumers
        need(before=={"legacy_type_location_pass":159,"legacy_type_location_unproven":242} and sum(astates.values())==sum(bstates.values())==sum(cstates.values())==401
             and sum(shaders.values())==5 and sum(weighted.values())==28,"ab_scope_partition")
        out.update(legacy_reproduced=dict(before),semantic_only_states=dict(astates),pinned_location_states=dict(bstates),
            semantic_only_iomap_states=dict(cstates),semantic_only_counts=dict(acounts),pinned_location_counts=dict(bcounts),
            semantic_only_iomap_counts=dict(ccounts),semantic_to_pinned_partition=dict(cross),shader_pinned_states=dict(shaders),
            weighted_array_slot_pinned_states=dict(weighted),all_combined_pinned_pairs_exact=bstates["original_locations_exact"]==401)
        out["phase"]="source_rehash"
        need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def r(self,side,items):return {side:[{"name":name,"location":loc,"type":typ} for name,loc,typ in items]}
    def test_correct_sparse_identity(self):
        v=self.r("outputs",[("@entryPointOutput.o0",0,"vec4"),("@entryPointOutput.o3",3,"vec4")])
        f=self.r("inputs",[("i.v3",3,"vec4")])
        self.assertEqual(match_interfaces(v,f,({0,3},{3}))[:3],(True,True,True))
    def test_equal_type_false_positive(self):
        v=self.r("outputs",[("o0",0,"vec4"),("o3",1,"vec4")]);f=self.r("inputs",[("v3",0,"vec4")])
        self.assertEqual(match_interfaces(v,f,({0,3},{3}))[:3],(True,False,False))
    def test_equal_remapped_member(self):
        v=self.r("outputs",[("o3",1,"vec4")]);f=self.r("inputs",[("v3",1,"vec4")])
        self.assertEqual(match_interfaces(v,f,({3},{3}))[:3],(True,True,False))
    def test_wrong_type(self):
        v=self.r("outputs",[("o3",3,"vec4")]);f=self.r("inputs",[("v3",3,"vec2")])
        self.assertEqual(match_interfaces(v,f,({3},{3}))[:3],(False,False,False))
    def test_unknown_name(self):
        v=self.r("outputs",[("o3",3,"vec4")]);f=self.r("inputs",[("private",3,"vec4")])
        self.assertEqual(match_interfaces(v,f,({3},{3}))[:3],(True,False,False))
    def test_unknown_original_member(self):
        with self.assertRaisesRegex(ValueError,"reflected_original_member"):reflected(self.r("inputs",[("v4",3,"vec4")]),"inputs",{3})
    def test_pin_shape(self):
        self.assertEqual(declared("    [[vk::location(3)]] float4 o3 : TEXCOORD3;\n",1),{3})
    def test_pin_drift(self):
        with self.assertRaisesRegex(ValueError,"source_varying_pin"):declared("    [[vk::location(2)]] float4 o3 : TEXCOORD3;\n",1)
    def test_empty_fragment(self):
        self.assertEqual(match_interfaces(self.r("outputs",[("o3",3,"vec4")]),{},({3},set()))[:3],(True,True,True))

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_COMBINED_ORIGINAL_VARYING_AB",phase="start",assetripper_used=False,nuget_used=False,
        same_export_rejoin=False,unity=False,production=False,device=False,XAPK=False,shaderlab_installed=False,
        original_identifiers_exported=False,original_payload_exported=False,unity_varying_support_verified=False)
    try:
        with (a.out.parent/"gt-direct-array-varying-ab-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_VARYING_AB "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
