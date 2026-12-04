"""Source-free real Unity 2021.3 Android Vulkan varying-location experiment.
Compare a gapped semantic control with explicit location attributes. Never
attribute this authored experiment to original source shader or game.
"""
import argparse,contextlib,hashlib,json,subprocess
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned

MODES=("semantic","pinned")
EXPECTED={"3":"vec2","7":"vec4"}
def history():
    pinned.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47425740417.json").read_text());q=a["observation"]
    direct.need(a["run"]==47425740417 and a["job"]==145365648498 and a["head"]=="54db5a0707fcd01ce3ab43097b1983e4f4e98969" and a["conclusion"]=="success" and a["authored_controls"]==80 and a["artifact"]["id"]==15890432133
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_PINNED_VARYING_CENSUS" and q["source_owners_rehashed"] is True and q["multi_parameter_bindings_all_exact"] is True
        and q["multi_pinned_varyings_measurement_complete"] is True and q["multi_pinned_varyings_all_exact_interstage"] is True and q["multi_pinned_varyings_compatible_delta"]==126
        and all(v==524 for v in q["multi_pinned_varyings_totals"].values())
        and all(all(v==n for v in row.values()) for row,n in zip(q["multi_pinned_varyings_per_pass"],pinned.PASS_COUNTS,strict=True))
        and all(q[k] is False for k in ("multi_pinned_varyings_unity_compatible_syntax","multi_pinned_varyings_actual_unity_verified","multi_pinned_varyings_production_authorized","multi_pinned_varyings_runtime_equivalence_verified","game_runtime","XAPK")),"varying_history")

def source(mode):
    direct.need(mode in MODES,"varying_mode")
    # VS writes all three values; FS deliberately omits the middle semantic.
    # Input/outputs need not share struct declarations. Gaps discriminate
    # independent dense allocation from explicit original register locations.
    a=lambda n:("[[vk::location("+str(n)+")]] " if mode=="pinned" else "")
    return """Shader "Hidden/WM01/VaryingProbe" {
SubShader { Pass {
HLSLPROGRAM
#pragma target 5.0
#pragma only_renderers vulkan
#pragma use_dxc vulkan
#pragma vertex vert
#pragma fragment frag
struct A { float4 p : POSITION; float2 uv : TEXCOORD0; };
struct V { float4 p : SV_POSITION;
"""+a(3)+"""float2 u : TEXCOORD3;
"""+a(5)+"""float2 unusedByFragment : TEXCOORD5;
"""+a(7)+"""float4 c : TEXCOORD7;
};
struct F { float4 p : SV_POSITION;
"""+a(3)+"""float2 u : TEXCOORD3;
"""+a(7)+"""float4 c : TEXCOORD7;
};
V vert(A a) { V o; o.p=a.p; o.u=a.uv; o.unusedByFragment=a.p.xy; o.c=float4(a.uv,a.p.xy); return o; }
float4 frag(F f) : SV_Target { return f.c + float4(f.u,0,0); }
ENDHLSL
} }
}
"""

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def stage(a,out):
    history();p=a.project
    direct.need(not p.exists() and not a.private.exists(),"varying_fresh")
    a.private.mkdir(mode=0o700);(p/"Assets/Editor").mkdir(parents=True)
    shader=p/"Assets/VaryingProbe.shader";shader.write_text(source(a.mode))
    (p/"Assets/Editor/Wm01UnityVaryingProbe.cs").write_bytes(Path(__file__).with_name("Wm01UnityVaryingProbe.cs").read_bytes())
    (p/"Packages").mkdir();(p/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (p/"ProjectSettings").mkdir();(p/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (a.private/"stage.json").write_text(json.dumps(dict(run=a.run_id,mode=a.mode,shader_sha=sha(shader)))+"\n")
    out.update(status="PREPARED_AUTHORED_UNITY_VARYING_PROBE",mode=a.mode)

def reflect_modules(tree,decoder,tmp):
    from scripts.w1_recover_graphics_programs import decoded_platforms,records,command
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
    from scripts.t3_spirv_interface_name_drift import read_reflection
    direct.need(list(tree["platforms"])==[18],"varying_platform")
    (platform,segments),=list(decoded_platforms(tree));entries=records(segments)
    passes=[p for s in tree["m_ParsedForm"]["m_SubShaders"] for p in s["m_Passes"]]
    direct.need(len(passes)==1 and platform==18,"varying_platform")
    p=passes[0];rows=stage_variants(p["progVertex"])+stage_variants(p["progFragment"])
    seen=set();models={0:[],4:[]}
    for _,_,row in rows:
        ix=row["m_BlobIndex"]
        if type(ix) is not int or not 0<=ix<len(entries):continue
        if ix in seen:continue
        seen.add(ix)
        for raw in unity_vulkan_modules(entries[ix][1]):
            if raw[:4]==b"LOMS":
                r=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15)
                direct.need(r.returncode==0,"varying_decode");raw=r.stdout
            digest=hashlib.sha256(raw).hexdigest();path=tmp/(digest+".spv")
            if path.exists():continue
            path.write_bytes(raw)
            direct.need(command(["spirv-val","--target-env","vulkan1.1",str(path)]),"varying_spirv_invalid")
            r=read_reflection(path)
            for model in spirv_execution_models(raw):
                direct.need(model in models,"varying_stage")
                side="outputs" if model==0 else "inputs"
                shape={str(x["location"]):x["type"] for x in r.get(side,[])}
                direct.need(len(shape)==len(r.get(side,[])),"varying_stage")
                models[model].append(shape)
    return models

def classify(v,f):
    exact=bool(v and f) and all(x==EXPECTED for x in f) and all(all(x.get(k)==t for k,t in EXPECTED.items()) for x in v)
    compatible=bool(v and f) and all(all(all(o.get(k)==t for k,t in i.items()) for o in v) for i in f)
    # Compare exact maps of every distinct module; a compatible dense map
    # does not establish the authored explicit location contract.
    return dict(vertex_module_count=len(v),fragment_module_count=len(f),vertex_output_location_shapes=v,fragment_input_location_shapes=f,
        exact_explicit_locations=exact,interstage_compatible=compatible)

def verify(a,out):
    import UnityPy
    history()
    stage=json.loads((a.private/"stage.json").read_text());shader=a.project/"Assets/VaryingProbe.shader"
    direct.need(stage==dict(run=a.run_id,mode=a.mode,shader_sha=sha(shader)) and shader.read_text()==source(a.mode),"varying_commitment")
    direct.need((a.private/"editor-output-private").read_text().strip()==a.run_id,"varying_guard")
    child=(a.private/"editor-exit-code").read_text().strip()
    receipt=json.loads((a.project/"ProbeResults/build-safe.json").read_text())
    direct.need(receipt["runId"]==a.run_id and receipt["shaderSha"]==stage["shader_sha"] and receipt["vulkanOnly"] is True and child=="0","varying_commitment")
    out.update(mode=a.mode,imported=receipt["imported"],shader_error=receipt["shaderError"],bundle_built=receipt["bundleBuilt"],compiler_error_count=receipt["errors"])
    # A reported compiler rejection is an observation, not a successful build.
    if receipt["bundleBuilt"] is False:
        direct.need(receipt["shaderError"] is True and receipt["errors"]>0,"varying_editor_inconclusive")
        out.update(status="OBSERVED_AUTHORED_UNITY_VARYING_PROBE",compiler_rejected=True,exact_explicit_locations=False,interstage_compatible=False);return
    direct.need(receipt["shaderError"] is False and receipt["errors"]==0 and receipt["imported"] is True,"varying_editor_inconclusive")
    bundle=a.project/"ProbeResults/Private/wm01-varying"
    direct.need(0<bundle.stat().st_size<=64*1024**2 and sha(bundle)==receipt["bundleSha"],"varying_commitment")
    matches=[o.read_typetree() for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    matches=[t for t in matches if t["m_ParsedForm"]["m_Name"]=="Hidden/WM01/VaryingProbe"]
    direct.need(len(matches)==1,"varying_platform")
    tmp=a.private/"spv";tmp.mkdir(mode=0o700)
    models=reflect_modules(matches[0],a.decoder,tmp)
    direct.need(bool(models[0]) and bool(models[4]),"varying_stage")
    out.update(classify(models[0],models[4]))
    out.update(status="OBSERVED_AUTHORED_UNITY_VARYING_PROBE",compiler_rejected=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"));p.add_argument("--mode",choices=MODES,required=True)
    for k in ("project","private","out","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",authored_only=True,original_shader_verified=False,game_runtime=False,XAPK=False)
    try:
        with contextlib.redirect_stdout(open("/dev/null","w")),contextlib.redirect_stderr(open("/dev/null","w")):
            (stage if a.action=="stage" else verify)(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in {"varying_history","varying_fresh","varying_platform","varying_decode","varying_spirv_invalid","varying_stage","varying_commitment","varying_guard","varying_editor_inconclusive"} else "other")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n");print("WM01_UNITY_VARYING_PROBE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
