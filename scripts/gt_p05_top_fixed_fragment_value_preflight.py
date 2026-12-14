#!/usr/bin/env python3
"""Source-only preflight for a new original-mesh fixed-route numeric sentinel.
Keep exact pinned vertex and fragment bodies, disable one discard only in
diagnostic clones, and classify the returned RGBA bits. No GPU draw here.
"""
import argparse,contextlib,json,re,tempfile,traceback
from pathlib import Path
from scripts import gt_p05_top_mesh_varying_draw as mesh
from scripts import gt_p05_top_fragment_termination_audit as frag
from scripts.restore_builtin_shaders import exported_shader_identity
need=mesh.need
BASE=mesh.BASE
DEP=BASE/"p05-top-fragment-unity-resource-dependency-actual-49205990983.json"
MESH=BASE/"p05-top-mesh-varying-draw-actual-49185852704.json"
ROUTES=[2,5]
TOKEN="/* GT_FIXED_VALUE_DISCARD_BYPASS */ ;"
ENTRY="gt_fixed_value_classify_fs"
KINDS=("pinned_original","pinned_discard_bypass","pinned_value_sentinel")

def previous():
    d=json.loads(DEP.read_text());q=d["observed"]
    need(d["run"]==49205990983 and d["head"]=="87156fcf0248032dfc825d3ea94e506d783e18cd" and d["conclusion"]=="success" and d["independent_aggregate_pass"] and d["cleanup_pass"] and q["exact_prior_exit_path_replay"],"dependency_receipt")
    need(len(q["arms"])==2 and all(len(a["rows"])==16 and all(a["rows"][i]["observation"]["color_store_ancestry"]["descriptor_roots"]==14 and a["rows"][i]["observation"]["shared_guard_color_descriptor_roots"]==3 and a["rows"][i]["observation"]["color_store_ancestry"]["set_binding_collision_groups"]==0 for i in ROUTES) for a in q["arms"]),"dependency_scope")
    m=json.loads(MESH.read_text());v=m["observed"]
    need(m["run"]==49185852704 and m["head"]=="2a12c4ce93f71eeb6100049ffa20733dd700f839" and m["conclusion"]=="success" and m["independent_aggregate_pass"] and m["cleanup_pass"] and not m["visual_repair_verified"] and v["draw_count"]==114 and v["fixed_route_new_rgb_coverage_views"]=={"fixed2":0,"fixed5":0} and all(r["positive_control_valid"] for r in v["views"]),"mesh_receipt")
    return q,v

def program(text):
    m=mesh.block0(text);return m,m.group()

def classify_wrapper(block):
    # Recognize only the one float4 color output and single source input.
    # Never infer a field or fabricate a source signature.
    outs=list(re.finditer(r"(?ms)^\s*struct\s+gt_fs_SPIRV_Cross_Output\s*\{([^{}]*)\};",block))
    need(len(outs)==1,"output_struct")
    field=re.fullmatch(r"\s*float4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;\s*",outs[0][1],flags=re.I)
    need(field is not None,"output_field")
    sig=re.findall(r"(?m)^[ \t]*gt_fs_SPIRV_Cross_Output\s+gt_fs_main\s*\(\s*gt_fs_SPIRV_Cross_Input\s+[A-Za-z_]\w*\s*\)",block)
    need(len(sig)==1 and TOKEN in block and ENTRY not in block and block.count("#pragma fragment gt_fs_main")==1,"fragment_signature")
    wrapper=(
        "float4 "+ENTRY+"(gt_fs_SPIRV_Cross_Input gt_diag_input) : SV_Target0 {\n"
        "    gt_fs_SPIRV_Cross_Output gt_diag_result = gt_fs_main(gt_diag_input);\n"
        "    uint4 gt_diag_bits = asuint(gt_diag_result."+field[1]+");\n"
        "    uint4 gt_diag_exp = gt_diag_bits & uint4(0x7f800000u,0x7f800000u,0x7f800000u,0x7f800000u);\n"
        "    bool gt_diag_nonfinite = any(gt_diag_exp == uint4(0x7f800000u,0x7f800000u,0x7f800000u,0x7f800000u));\n"
        "    bool gt_diag_rgb_zero = all((gt_diag_bits.xyz & uint3(0x7fffffffu,0x7fffffffu,0x7fffffffu)) == uint3(0u,0u,0u));\n"
        "    return gt_diag_nonfinite ? float4(1,0,0,1) : (gt_diag_rgb_zero ? float4(0,0,1,1) : float4(0,1,1,1));\n"
        "}\n")
    need(block.endswith("\nENDHLSL"),"program_end")
    changed=block.replace("#pragma fragment gt_fs_main","#pragma fragment "+ENTRY,1)
    changed=changed[:-len("ENDHLSL")]+wrapper+"ENDHLSL"
    need(changed.replace(wrapper,"",1).replace("#pragma fragment "+ENTRY,"#pragma fragment gt_fs_main",1)==block,"wrapper_reverse")
    return changed

def clones(raw,i):
    text=raw.decode("utf-8");m,b=program(text);name=exported_shader_identity(text)
    need(name=="Hidden/GT/P05VaryingFixed%dB"%i and TOKEN not in text and ENTRY not in text,"source_identity")
    c,n=re.subn(r"\bdiscard\s*;",TOKEN,b)
    need(n==1 and c.replace(TOKEN,"discard;")==b and not re.search(r"\bdiscard\s*;",c),"discard_delta")
    marker=classify_wrapper(c)
    result=[raw]
    for k,body in (("Bypass",c),("Sentinel",marker)):
        t=text[:m.start()]+body+text[m.end():]
        t=mesh.unity.renamed(t,name,"Hidden/GT/P05FixedValue%d%s"%(i,k))
        need(mesh.block0(t).group()==body,"clone_layout")
        result.append(t.encode())
    return result

def compile_arm(raw,root,kind):
    _,b=program(raw.decode());src=root/"fixed.hlsl";spv=root/"fixed.spv"
    code=re.sub(r"(?m)^#pragma [^\n]*\n","",b[len("HLSLPROGRAM\n"):-len("\nENDHLSL")])
    src.write_text(code);spv.unlink(missing_ok=True)
    entry=ENTRY if kind=="pinned_value_sentinel" else "gt_fs_main"
    frag.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","frag","-e",entry,"-DSHADER_STAGE_FRAGMENT=1","-o",str(spv),str(src)])
    q=frag.inspect(spv)
    dis=frag.run(["spirv-dis","--raw-id",str(spv)]).decode("utf-8")
    flags=all(re.search(r"\b"+op+r"\b",dis) for op in ("OpBitcast","OpBitwiseAnd")) and bool(re.search(r"\bOpI(?:Equal|NotEqual)\b",dis))
    return dict(kind=kind,vulkan11_valid=True,termination=q["termination"],kill=q["kill"],image_samples=q["image_samples"],integer_bit_classification_ops_present=flags,shader_sha256=mesh.sha(raw))

def actual(a):
    dep,old=previous();s=mesh.retry.stage(a)
    need(s==dep["source_stage"],"exact_pinned_stage_replay")
    raw=[(a.project/("Assets/GTNative%d.shader"%i)).read_bytes() for i in (0,1)]
    req=(a.project/"GTNativeRequests.json").read_bytes()
    need([mesh.sha(x) for x in raw]==s["shader_sha256"] and mesh.sha(req)==s["request_sha256"],"source_hash")
    _,_,fixed=mesh.state_candidates(*raw,json.loads(req))
    expected=old["source_stage"]["fixed_host_preflight"]["fixed_sha256"]
    need([mesh.sha(x) for x in fixed]==expected and len(fixed)==4,"exact_fixed_draw_shader_replay")
    rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-fixed-value-",dir=a.work) as td:
        root=Path(td)
        for j,i in enumerate(ROUTES):
            shaders=clones(fixed[2*j+1],i)
            results=[compile_arm(raw,root,k) for raw,k in zip(shaders,KINDS,strict=True)]
            need([r["termination"] for r in results]==[1,0,0] and [r["kill"] for r in results]==[1,0,0] and results[2]["integer_bit_classification_ops_present"] and results[2]["image_samples"]>0,"diagnostic_preflight")
            rows.append(dict(route_ordinal=i,prior_fixed_pinned_sha256=expected[2*j+1],source_vertex_and_other_passes_preserved=True,single_discard_reversible_delta=True,source_output_read_by_sentinel=True,arms=results))
    return dict(status="OBSERVED_P05_TOP_FIXED_FRAGMENT_VALUE_PREFLIGHT",prior_dependency_run=49205990983,prior_mesh_run=49185852704,exact_pinned_stage_replay=True,exact_fixed_draw_shader_replay=True,focused_route_ordinals=ROUTES,rows=rows,host_compiler_only=True,diagnostic_only=True,marker_meanings={"red":"any_rgba_nonfinite","blue":"finite_rgb_signed_zero","cyan":"finite_rgb_nonzero"},actual_fragment_invocation_verified=False,actual_numeric_value_verified=False,actual_visibility_verified=False,actual_runtime_binding_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    b="\n".join(["HLSLPROGRAM","#pragma fragment gt_fs_main","struct gt_fs_SPIRV_Cross_Input { float4 position : SV_Position; };","struct gt_fs_SPIRV_Cross_Output { float4 col : SV_Target0; };","gt_fs_SPIRV_Cross_Output gt_fs_main(gt_fs_SPIRV_Cross_Input input) { "+TOKEN+" }","ENDHLSL"])
    c=classify_wrapper(b)
    need("asuint(gt_diag_result.col)" in c and "0x7f800000u" in c and "0x7fffffffu" in c and "#pragma fragment "+ENTRY in c,"wrapper_fixture")
    for bad in (b.replace("float4 col","float3 col"),b.replace("SV_Target0","SV_Target1"),b.replace(TOKEN,"discard;"),b.replace("gt_fs_SPIRV_Cross_Input input","float4 input")):
        try:classify_wrapper(bad)
        except ValueError:pass
        else:raise AssertionError("invalid diagnostic source admitted")
    print("GT_P05_TOP_FIXED_FRAGMENT_VALUE_PREFLIGHT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fixed-fragment-value-preflight-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FIXED_FRAGMENT_VALUE_PREFLIGHT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"dependency_receipt","dependency_scope","mesh_receipt","output_struct","output_field","fragment_signature","program_end","wrapper_reverse","source_identity","discard_delta","clone_layout","exact_pinned_stage_replay","source_hash","exact_fixed_draw_shader_replay","diagnostic_preflight","paths"}
        print("GT_P05_TOP_FIXED_FRAGMENT_VALUE_PREFLIGHT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_top_fixed_fragment_value_preflight.py","gt_p05_top_mesh_varying_draw.py","gt_p05_top_varying_unity_verify_retry.py"}]
        print("GT_P05_TOP_FIXED_FRAGMENT_VALUE_PREFLIGHT_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
