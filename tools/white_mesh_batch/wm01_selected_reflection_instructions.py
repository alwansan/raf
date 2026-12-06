"""Selected source-derived fragment reflection instruction and merged CB audit.

Admit original DXBC, strict resource register name rebind with normalized
SPIR-V identity, and exact merged shared/variant CB reflection offsets.
Analyze translated SPIR-V image instructions, not original engine bindings.
Publish only fixed Unity builtin labels and aggregate instruction counts.
"""
import argparse,contextlib,json,re,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_selected_reflection_contract as prior
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.gt_resource_register_contract import texture_sampler_bindings
from scripts.gt_original_921_resource_rebind import verify_rebound_resources
from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
from scripts.gt_original_921_cb_hlsl import verify_named_constant_buffers
from scripts.w1_recover_graphics_programs import translate
need=prior.need
CUBES=prior.CUBES
NUMERIC=prior.NUMERIC
IMAGE_OPS={"OpImageSampleImplicitLod","OpImageSampleExplicitLod","OpImageSampleDrefImplicitLod","OpImageSampleDrefExplicitLod","OpImageSampleProjImplicitLod","OpImageSampleProjExplicitLod","OpImageSampleProjDrefImplicitLod","OpImageSampleProjDrefExplicitLod","OpImageFetch","OpImageGather","OpImageDrefGather","OpImageRead","OpImageQueryLod","OpImageQuerySizeLod","OpImageQuerySize","OpImageQueryLevels","OpImageQuerySamples"}
def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47607690121.json").read_text());q=r["observation"]
    need(r["run_id"]==47607690121 and r["job_id"]==145949961820 and r["head_sha"]=="8315d84f8e6f0132a7e30afd308aa04eb020f476" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SELECTED_SOURCE_REFLECTION_PARAMETER_CONTRACT" and q["lane_pairs"]==80 and q["selected_projected_key_ordinal"]==20 and q["unique_parameter_blobs_parsed"]==52)
    need(q["lane_binding_census"]["fragment"]["cube_presence"]==dict.fromkeys(CUBES,80))
    s=json.loads(Path("clients/WHITE_MESH/actual-47606856677.json").read_text());v=s["observation"]
    need(s["run_id"]==47606856677 and s["head_sha"]=="bb27bd18df70913d9100ca87a773e97c2fc1250a" and s["conclusion"]=="success" and v["same_coordinate_exact"]==48 and v["clean_exit"] is True)
    return q
def image_ops(text):
    need(type(text) is str and 0<len(text)<=4*1024**2)
    # Track only exact known image variable names through direct SSA dataflow.
    # Unknown chains (including calls or memory stores) are not treated as
    # evidence of absence. Non-cube named texture variables are distinguished.
    names={};defs={};ops=[]
    for line in text.splitlines():
        m=re.fullmatch(r'\s*OpName (%\d+) "([^"]*)"\s*',line)
        if m:names[m[1]]=m[2];continue
        m=re.fullmatch(r"\s*(%\d+) = (Op\w+)\s*(.*?)\s*",line)
        if not m:continue
        dest,op,args=m.groups();a=args.split();need(dest not in defs);defs[dest]=(op,a)
        if op in IMAGE_OPS:
            need(len(a)>=2 and re.fullmatch(r"%\d+",a[1]) is not None);ops.append((op,a[1]))
    seeds={}
    for k,(op,a) in defs.items():
        if op=="OpVariable" and len(a)>=2 and a[1]=="UniformConstant":
            n=names.get(k);seeds[k]=n if n in CUBES else "other_named" if n else "unknown"
    memo={}
    def origin(k,vis):
        if k in seeds:return seeds[k]
        if k in memo:return memo[k]
        if k in vis or k not in defs or len(vis)>32:return "unknown"
        op,a=defs[k]
        if op in ("OpLoad","OpCopyObject","OpSampledImage","OpImage") and len(a)>=2:
            r=origin(a[1],vis|{k})
        elif op=="OpSelect" and len(a)==4:
            v={origin(x,vis|{k}) for x in a[2:]};r=next(iter(v)) if len(v)==1 else "unknown"
        elif op=="OpPhi" and len(a)>=3 and len(a)%2==1:
            v={origin(x,vis|{k}) for x in a[1::2]};r=next(iter(v)) if len(v)==1 else "unknown"
        else:r="unknown"
        memo[k]=r;return r
    counts={n:Counter() for n in (*CUBES,"other_named","unknown")}
    for op,k in ops:counts[origin(k,set())][op]+=1
    return dict(image_instructions=len(ops),known_image_variables={n:sum(x==n for x in seeds.values()) for n in CUBES},
        image_instruction_counts={n:dict(c) for n,c in counts.items()},unresolved_image_instructions=sum(counts["unknown"].values()))
def cb_profile(buffers,source):
    names=[m["name"] for b in buffers for m in b["members"]]+[m["name"] for b in buffers for s in b["structs"] for m in s["members"]]
    # Count lexical uses outside actual cbuffer declaration spans; these
    # are source-derived recovered HLSL references, not dynamic GPU reads.
    starts=list(re.finditer(r"\bcbuffer\s+\w+\s*(?::[^{}]+)?\s*\{",source))
    spans=[]
    for m in starts:
        at=m.end();depth=1
        while at<len(source) and depth:
            depth+=(source[at]=="{")-(source[at]=="}");at+=1
        need(depth==0);spans.append((m.start(),at))
    need(len(spans)==len(buffers))
    body=source
    for a,b in reversed(spans):body=body[:a]+" "+body[b:]
    return {n:dict(merged_member_records=names.count(n),recovered_body_identifier_references=len(re.findall(r"\b"+re.escape(n)+r"\b",body))) for n in NUMERIC}
def hook(parsed,table,distinct,routes,root,measurements,out):
    old=history();need(len(routes)==7 and measurements[0]["light_mode"]=="ForwardBase")
    rows=prior.projected(parsed,routes[0]);_,v,f=rows[20]
    cache={};need(prior.pair_observe(table,v,f,cache)==old["selected_binding_metadata"])
    p=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]][0]
    out["phase"]="selected_fragment_translation"
    folder=root/"selected-reflection-program";folder.mkdir(mode=0o700)
    raw=distinct[f["ident"]];r=translate(raw,0,folder)
    need(r["dxbc_sha256"]==f["ident"][1] and r["vulkan11_valid"] and r["hlsl_recovered"] and r["roundtrip_vulkan11_valid"])
    d={};prior.parse_parameter_blob(table[f["parameter_index"]][1],private_layout=d)
    source=(folder/"private.hlsl").read_text();names=original_name_registry(p["m_NameIndices"]);common=p["progFragment"]["m_CommonParameters"]
    out["phase"]="resource_rebind";bindings=texture_sampler_bindings(source,common,names,d["resources"])
    bound=root/"selected-reflection-bound";verify_rebound_resources(folder,0,bindings,bound)
    out["phase"]="image_instruction_census"
    dis=subprocess.run(["spirv-dis","--raw-id",str(bound/"resource-bound.spv")],capture_output=True,timeout=30,check=False)
    need(dis.returncode==0 and 0<len(dis.stdout)<=4*1024**2)
    stats=image_ops(dis.stdout.decode())
    expected={n:sum(x["kind"]=="t" and x["source_texture_name"]==n for x in bindings) for n in CUBES}
    need(stats["known_image_variables"]==expected)
    out.update(verified_original_resource_rebind=True,source_texture_binding_counts=expected,translated_spirv=stats)
    out["phase"]="shared_variant_cb_offsets"
    buffers=bind_constant_buffers(source,common,names,d)
    for b in buffers:b["original_named_lanes"]=constant_buffer_lanes(b)
    offsets=verify_named_constant_buffers(bound,0,buffers)
    out.update(merged_constant_buffer_offsets_exact=True,reflected_member_offsets=offsets,merged_numeric=cb_profile(buffers,(bound/"named-constant-buffers.hlsl").read_text()),
        selected_lane=0,selected_projected_key_ordinal=20,lane_pairs=len(rows),translated_original_fragment_verified=True,
        actual_engine_resource_binding_verified=False,original_runtime_hdr_values_verified=False,original_game_dynamic_sampling_verified=False)
def run(a,o):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
    # Reuse the prior authenticated graph and identical projected-key planner.
    old=prior.hook
    prior.hook=hook
    try:prior.run(a,o)
    finally:prior.hook=old
    need(o["source_owners_rehashed"] is True and o["merged_constant_buffer_offsets_exact"] is True)
    o.update(status="OBSERVED_SELECTED_REFLECTION_INSTRUCTIONS",phase="complete")
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SELECTED_REFLECTION_INSTRUCTIONS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_image_trace(self):
        s='''OpName %1 "unity_SpecCube0"
%1 = OpVariable %9 UniformConstant
%2 = OpLoad %10 %1
%3 = OpSampledImage %11 %2 %8
%4 = OpImageSampleExplicitLod %12 %3 %7 Lod %6
%5 = OpImageSampleImplicitLod %12 %99 %7'''
        q=image_ops(s)
        self.assertEqual(q["image_instruction_counts"][CUBES[0]],{"OpImageSampleExplicitLod":1})
        self.assertEqual(q["unresolved_image_instructions"],1)
    def test_common_cb_profile(self):
        b=[dict(members=[dict(name=NUMERIC[0])],structs=[])]
        q=cb_profile(b,"cbuffer C : register(b0) {float4 unity_SpecCube0_HDR;}; float x(){return unity_SpecCube0_HDR.x;}")
        self.assertEqual(q[NUMERIC[0]],dict(merged_member_records=1,recovered_body_identifier_references=1))
        self.assertEqual(q[NUMERIC[1]],dict(merged_member_records=0,recovered_body_identifier_references=0))
if __name__=="__main__":raise SystemExit(main())
