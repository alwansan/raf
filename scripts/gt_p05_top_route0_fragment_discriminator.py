#!/usr/bin/env python3
"""Exact fixed route 0 fragment discriminator after positive marker draw.
Preflight only. A later isolated draw is required for discard or value evidence.
"""
import argparse, contextlib, json, re, tempfile
from pathlib import Path
from scripts import gt_p05_top_fixed_fragment_value_preflight as value
from scripts.restore_builtin_shaders import exported_shader_identity
mesh, frag = value.mesh, value.frag
BASE, need = value.BASE, value.need
RECEIPT = BASE / "p05-top-mesh-route-pair-draw-partial-49294297660.json"
ROUTE = 0
KINDS = ("original", "constant_marker", "discard_bypass", "value_sentinel")
ENTRIES = ("gt_fs_main", "gt_visibility_marker_fs", "gt_fs_main", value.ENTRY)
NAME = "Hidden/GT/P05VaryingFixed0A"

def previous():
    dep, _ = value.previous()
    r = json.loads(RECEIPT.read_text())
    q, s, ed = r["observed"], r["source_stage"], r["editor_phase"]
    need(r["run"] == 49294297660 and r["head"] == "64826d7f815932c03f9c8628e39dca8e45d1807f"
         and r["conclusion"] == "failure" and r["actual_observed"] and r["host_preflight_pass"]
         and r["source_stage_pass"] and r["full_export_pass"] and r["unity_step_timed_out"]
         and r["unity_timeout_minutes"] == 40 and r["artifact_api_and_upload_log_digest_agree"]
         and r["independent_partial_aggregate_pass"] and not r["strict_full_gate_pass"] and r["cleanup_pass"],
         "partial_receipt")
    need(ed["draws"] == 52 and ed["current_draw"] == 53 and ed["checkpoint"] == 91 and ed["views"] == 1
         and not ed["complete"] and q["partial_classification"] and q["completed_views"] == 1 and q["draw_count"] == 30
         and q["all_staged_files_unchanged"] and q["original_mesh_material_object_identity_verified"]
         and s["original_vertex_count"] == 10648 and s["original_index_count"] == 15972
         and s["sweep_specs"] == [{"route_ordinal":0,"pinned":False,"label":"r00a"},
                                  {"route_ordinal":1,"pinned":False,"label":"r01a"}], "partial_scope")
    view = q["views"][0]; row = view["rows"][0]
    need(view["view_ordinal"] == 0 and view["positive_control_valid"] and view["control_repeats_byte_exact"]
         and row["route_ordinal"] == 0 and not row["pinned"] and row["repeated_readbacks_byte_exact"]
         and row["marker"]["classification"] == "fixed_vertex_marker_visible"
         and row["marker"]["coverage_masks_equal"] and row["original"]["coverage_masks_equal"]
         and all(c["covered"] == c["marker"] == 181 for c in row["marker"]["counts_by_background"])
         and row["original"]["classification"] == "no_original_coverage"
         and all(c["covered"] == 0 for c in row["original"]["counts_by_background"])
         and not q["actual_runtime_native_route_verified"] and not q["fragment_invocation_count_verified"]
         and not any(q[k] for k in ("game","device","production","XAPK")), "positive_marker_scope")
    expected = s["marker_preflight"]["sweep_rows"][0]
    need(expected == r["host_preflight"]["sweep_rows"][0] and expected["route_ordinal"] == 0
         and not expected["pinned"] and expected["fixed_marker_dynamic_vertex_equal"]
         and expected["marker_fragment_vulkan11_valid"], "fixed_host_receipt")
    return dep, r, expected

def route_zero(state,request):
    text = state.decode("utf-8")
    need(exported_shader_identity(text) == mesh.vis.STATE_NAME,"state_name")
    block = mesh.block0(text)
    body = mesh.body_rows(text,request)[ROUTE]["body"]
    need(not any(re.search(r"\b"+re.escape(k)+r"\b",body) for k in mesh.native.pragma.PUBLIC),"fixed_keywords")
    program = "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main",
                          "#pragma fragment gt_fs_main","#pragma use_dxc vulkan",body,"ENDHLSL"])
    changed = text[:block.start()] + program + text[block.end():]
    out = mesh.unity.renamed(changed,mesh.vis.STATE_NAME,NAME)
    need(mesh.block0(out).group()==program and "multi_compile" not in program and
         mesh.unity.renamed(out,NAME,mesh.vis.STATE_NAME)==changed,"fixed_body")
    return out.encode()

def replace_block(text,block,body,label):
    changed = text[:block.start()] + body + text[block.end():]
    out = mesh.unity.renamed(changed,NAME,label)
    need(mesh.unity.renamed(out,label,NAME)==changed and mesh.block0(out).group()==body,"clone_reverse")
    return out.encode()

def clones(raw):
    text=raw.decode("utf-8");block=mesh.block0(text);body=block.group()
    need(exported_shader_identity(text)==NAME and value.TOKEN not in text and value.ENTRY not in text
         and mesh.split.MARKER not in text and "gt_visibility_marker_fs" not in text
         and body.count("#pragma fragment gt_fs_main")==1 and body.endswith("\nENDHLSL"),"source_identity")
    marker=body.replace("#pragma fragment gt_fs_main","#pragma fragment gt_visibility_marker_fs",1)
    marker=marker.replace("\nENDHLSL","\n"+mesh.split.MARKER+"\nENDHLSL",1)
    need(marker.replace("#pragma fragment gt_visibility_marker_fs","#pragma fragment gt_fs_main",1)
         .replace("\n"+mesh.split.MARKER+"\nENDHLSL","\nENDHLSL",1)==body,"marker_reverse")
    bypass,n=re.subn(r"\bdiscard\s*;",value.TOKEN,body)
    need(n==1 and bypass.replace(value.TOKEN,"discard;")==body and not re.search(r"\bdiscard\s*;",bypass),
         "discard_delta")
    sentinel=value.classify_wrapper(bypass)
    return [raw,replace_block(text,block,marker,"Hidden/GT/P05FixedRouteMarker0A"),
            replace_block(text,block,bypass,"Hidden/GT/P05Route0DiscardBypass"),
            replace_block(text,block,sentinel,"Hidden/GT/P05Route0ValueSentinel")]

def compile_shader(raw,root,stage,entry):
    body=mesh.block0(raw.decode()).group()
    code=re.sub(r"(?m)^#pragma [^\n]*\n","",body[len("HLSLPROGRAM\n"):-len("\nENDHLSL")])
    src=root/"route.hlsl";out=root/"route.spv";stripped=root/"stripped.spv"
    src.write_text(code);out.unlink(missing_ok=True);stripped.unlink(missing_ok=True)
    flag="VERTEX" if stage=="vert" else "FRAGMENT"
    frag.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",stage,"-e",entry,
              "-DSHADER_STAGE_"+flag+"=1","-o",str(out),str(src)])
    frag.run(["spirv-val","--target-env","vulkan1.1",str(out)])
    frag.run(["spirv-opt","--strip-debug",str(out),"-o",str(stripped)])
    return stripped.read_bytes(),frag.run(["spirv-dis","--raw-id",str(out)]).decode("utf-8")

def actual(a):
    dep,r,expected=previous()
    s=mesh.retry.stage(a)
    need(s==dep["source_stage"],"exact_pinned_stage_replay")
    raw=[(a.project/("Assets/GTNative%d.shader"%i)).read_bytes() for i in (0,1)]
    req=(a.project/"GTNativeRequests.json").read_bytes()
    need([mesh.sha(x) for x in raw]==s["shader_sha256"] and mesh.sha(req)==s["request_sha256"],"source_hash")
    state,pstate,_=mesh.state_candidates(*raw,json.loads(req))
    pre=r["source_stage"]["fixed_host_preflight"]
    need(mesh.sha(state)==pre["state_sha256"] and mesh.sha(pstate)==pre["pinned_state_sha256"],"state_replay")
    fixed=route_zero(state,json.loads(req));arms=clones(fixed)
    need(mesh.sha(arms[0])==expected["fixed_sha256"] and mesh.sha(arms[1])==expected["marker_sha256"],"observed_draw_shader_replay")
    rows=[];vertex=[]
    with tempfile.TemporaryDirectory(prefix="gt-route0-discriminator-",dir=a.work) as td:
        root=Path(td)
        for data,kind,entry in zip(arms,KINDS,ENTRIES,strict=True):
            vs,_=compile_shader(data,root,"vert","gt_vs_main")
            fs,dis=compile_shader(data,root,"frag",entry)
            q=frag.census(dis)
            vertex.append(vs)
            flags=all(re.search(r"\b"+op+r"\b",dis) for op in ("OpBitcast","OpBitwiseAnd")) and bool(re.search(r"\bOpI(?:Equal|NotEqual)\b",dis))
            rows.append(dict(kind=kind,shader_sha256=mesh.sha(data),vertex_sha256=mesh.sha(vs),
                             fragment_sha256=mesh.sha(fs),vulkan11_valid=True,termination=q["termination"],
                             kill=q["kill"],image_samples=q["image_samples"],integer_bit_classification_ops_present=flags))
    need(len(set(vertex))==1,"vertex_module_parity")
    need([x["termination"] for x in rows]==[1,0,0,0] and [x["kill"] for x in rows]==[1,0,0,0]
         and rows[1]["image_samples"]==0 and rows[2]["image_samples"]>0 and rows[3]["image_samples"]>0
         and rows[3]["integer_bit_classification_ops_present"],"fragment_discriminator")
    return dict(status="OBSERVED_P05_TOP_ROUTE0_FRAGMENT_DISCRIMINATOR",prior_partial_run=49294297660,
                source_route_ordinal=0,pinned=False,prior_completed_view=0,prior_marker_pixels_both_backgrounds=181,
                prior_original_pixels_both_backgrounds=0,exact_pinned_stage_replay=True,
                exact_observed_draw_shader_replay=True,prior_fixed_sha256=expected["fixed_sha256"],
                prior_marker_sha256=expected["marker_sha256"],all_four_vertex_modules_debug_stripped_equal=True,
                single_discard_reversible_delta=True,sentinel_reads_source_color=True,rows=rows,
                marker_meanings={"red":"any_rgba_nonfinite","blue":"finite_rgb_signed_zero","cyan":"finite_rgb_nonzero"},
                host_compiler_only=True,diagnostic_only=True,unity_executed=False,actual_discard_execution_verified=False,
                actual_fragment_invocation_verified=False,actual_numeric_value_verified=False,
                actual_visibility_verified=False,actual_runtime_binding_verified=False,
                production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();value.selftest()
    b="\n".join(["HLSLPROGRAM","#pragma fragment gt_fs_main",
        "struct gt_fs_SPIRV_Cross_Input { float4 position : SV_Position; };",
        "struct gt_fs_SPIRV_Cross_Output { float4 col : SV_Target0; };",
        "gt_fs_SPIRV_Cross_Output gt_fs_main(gt_fs_SPIRV_Cross_Input input) { "+value.TOKEN+" }","ENDHLSL"])
    need("asuint(gt_diag_result.col)" in value.classify_wrapper(b),"sentinel_fixture")
    for bad in (b.replace("float4 col","float3 col"),b.replace(value.TOKEN,"discard;"),b.replace("SV_Target0","SV_Target1")):
        try:value.classify_wrapper(bad)
        except ValueError:pass
        else:raise AssertionError("bad sentinel admitted")
    print("GT_P05_TOP_ROUTE0_FRAGMENT_DISCRIMINATOR_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fixed-fragment-value-preflight-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ROUTE0_FRAGMENT_DISCRIMINATOR_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"partial_receipt","partial_scope","positive_marker_scope","fixed_host_receipt","state_name","fixed_keywords",
               "fixed_body","clone_reverse","source_identity","marker_reverse","discard_delta","exact_pinned_stage_replay",
               "source_hash","state_replay","observed_draw_shader_replay","vertex_module_parity","fragment_discriminator",
               "paths","tool_exit","fragment_signature","output_struct","output_field","program_end","wrapper_reverse"}
        print("GT_P05_TOP_ROUTE0_FRAGMENT_DISCRIMINATOR_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
