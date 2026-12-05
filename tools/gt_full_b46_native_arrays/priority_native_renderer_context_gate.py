"""Private source-math draw context A/B. One exact Pass0; no replacement shader math."""
import argparse,contextlib,json,re,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_explicit_draw_gate as explicit
from tools.gt_full_b46_native_arrays import priority_native_color_effect_gate as color

need=explicit.need
HEADER=re.compile(r'(?m)^Shader "(?:[^"\\\r\n]|\\["\\])*" \{')
PASS=re.compile(r"(?m)^Pass \{\n")
LIGHT=re.compile(r'"LightMode"\s*=\s*"([^"]+)"',re.I)
def single_passes(text):
    hits=list(PASS.finditer(text))
    need(len(hits)==4 and len(HEADER.findall(text[:hits[0].start()]))==1,"context_wrapper_scope")
    prefix=text[:hits[0].start()];body=text[hits[0].start():hits[1].start()]
    need(body.endswith("ENDHLSL\n}\n") and body.count("\nHLSLPROGRAM\n")==1,"context_pass_scope")
    state,math=body.split("\nHLSLPROGRAM\n",1)
    tags=list(re.finditer(r"(?m)^Tags \{[^\r\n]*\}$",state))
    need(len(tags)==1,"context_pass_tags")
    tag=tags[0];modes=LIGHT.findall(tag[0]);need(len(modes)<=1,"context_pass_mode")
    # Preserve original tag in arm A, use only a tagged/un-tagged lighting
    # counterfactual in B. Never promote B to the source shader.
    mode="untagged" if not modes else "forward_base" if modes==["ForwardBase"] else "other"
    need(mode!="other","context_pass_mode")
    alt=(LIGHT.sub("",tag[0]) if modes else tag[0][:-1]+' "LightMode" = "ForwardBase" }')
    alt_state=state[:tag.start()]+alt+state[tag.end():]
    out=[]
    for i,s in enumerate((state,alt_state)):
        name="Hidden/GT/NativePass0Context"+str(i)
        p,n=HEADER.subn(lambda _: 'Shader "'+name+'" {',prefix)
        need(n==1,"context_wrapper_header")
        out.append(p+s+"\nHLSLPROGRAM\n"+math+"}\nFallback Off\n}\n")
    need(all(x.split("\nHLSLPROGRAM\n",1)[1].startswith(math) for x in out),"context_math_unchanged")
    return mode,out
def stage(a,out):
    previous=explicit.read("priority-native-color-effect-actual-47520229227.json")
    q=previous["observed"]
    need(previous["actual_run"]==47520229227 and previous["full_diagnostic_gate_pass"] is True and q["all_color_diagnostic_controls_exact"] is True and q["color_route_counts"]["black_pixels"]==7616 and q["color_route_counts"]["chromatic_pixels"]==0 and q["color_route_counts"]["valid_no_coverage"]==12 and q["color_slot_effect_states"]=={"no_rgb_effect_observed":7,"not_visited":0,"replacement_effect_without_rgb_separation":1},"context_prior")
    explicit.stage(a,out)
    dp=a.private/"priority-native-draw-private";pp=dp/"draw-geometry-plan.json";plan=json.loads(pp.read_text())
    folder=a.private/"expanded-native-join";native=json.loads((folder/"texture-join-plan.json").read_text())
    shader=folder/("shader-%03d.shader"%plan["shaderIndex"])
    need(explicit.digest(shader)==native["shaders"][plan["shaderIndex"]]["assetSha"],"context_source_wrapper")
    mode,wrappers=single_passes(shader.read_text(encoding="utf8"))
    plan["originalForwardBase"]=mode=="forward_base";plan["contextShaderShas"]=[]
    for i,text in enumerate(wrappers):
        path=dp/("context-%d.shader"%i);path.write_text(text,encoding="utf8");plan["contextShaderShas"].append(explicit.digest(path))
    for i,m in enumerate(plan["meshes"]):
        m["effectView"]=q["color_probe_rows"][i]["view"]
    need([m["effectView"] for m in plan["meshes"]]==[4,4,2],"context_view_scope")
    pp.write_text(json.dumps(plan,allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(context_prepared=True,original_pass_mode=mode,context_witnesses=3,context_rows_expected=12,context_math_unchanged=True)
def audit(a,out):
    st=json.loads(a.receipt.read_text());need(st["context_prepared"] is True and st["context_math_unchanged"] is True,"context_stage")
    explicit.audit(a,out)
    dp=a.private/"priority-native-draw-private";plan=json.loads((dp/"draw-geometry-plan.json").read_text())
    raw=json.loads((a.private/"priority-native-draw-result.json").read_text())
    need(all(explicit.digest(dp/("context-%d.shader"%i))==sha for i,sha in enumerate(plan["contextShaderShas"])),"context_wrapper_unchanged")
    counts=Counter();rows=[]
    for i,q in enumerate(raw["rows"]):
        need(q["index"]==i and type(q["contextMeshExact"]) is bool and type(q["contextShadersExact"]) is bool,"context_row")
        counts["mesh_exact"]+=int(q["contextMeshExact"]);counts["shaders_exact"]+=int(q["contextShadersExact"])
        cases=q["contexts"];need(len(cases)<=4,"context_case_scope")
        rr=[]
        for j,v in enumerate(cases):
            need((v["arm"],v["context"])==divmod(j,2) and type(v["frames"]) is int and 0<=v["frames"]<=5,"context_case_scope")
            flags=("propertiesExact","selectorExact","geometryExact","restoreExact","baselineExact","completed","lightRestoreExact")
            need(all(type(v[k]) is bool for k in flags),"context_flags")
            for k in ("lightRgbChanged","baselineRgbChanged","geometryPixels","coveredA","coveredB","outsideGeometry"):
                need(type(v[k]) is int and 0<=v[k]<=4096,"context_counts")
            valid=(v["completed"] and v["frames"]==5 and all(v[k] for k in flags if k!="baselineExact") and v["geometryPixels"]>0 and v["outsideGeometry"]==0 and v["a"] is not None and v["b"] is not None and color.color_stats(v["a"]) and color.color_stats(v["b"]) and v["coveredA"]<=v["a"]["rgb"] and v["coveredB"]<=v["b"]["rgb"])
            if valid:
                counts["valid_contexts"]+=1
                counts["chromatic_contexts"]+=int(v["a"]["chromatic"]>0 or v["b"]["chromatic"]>0)
                counts["light_response_contexts"]+=int(v["lightRgbChanged"]>0)
                if v["arm"]==0 and v["context"]==0:counts["original_direct_isolation_exact"]+=int(v["baselineExact"])
            rr.append(dict(v,valid=valid))
        counts["not_visited"]+=4-len(cases)
        rows.append(dict(witness=i,mesh_exact=q["contextMeshExact"],shaders_exact=q["contextShadersExact"],contexts=rr))
    counts["not_visited"]+=4*(3-len(raw["rows"]))
    complete=out["all_three_isolated_explicit_math_draw_witnesses_exact"] and counts["mesh_exact"]==counts["shaders_exact"]==counts["original_direct_isolation_exact"]==3 and counts["valid_contexts"]==12
    out.update(status="OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT",phase="complete",original_pass_mode=st["original_pass_mode"],context_counts=dict(counts),context_rows=rows,all_context_controls_exact=complete,original_runtime_keyword_route_verified=False,original_scene_lighting_verified=False,actual_original_color_equivalence_verified=False)
class Controls(unittest.TestCase):
    def test_pass_isolation(self):
        src='Shader "Original" {\nProperties { }\nSubShader {\n'+('Pass {\nTags { }\nHLSLPROGRAM\nfloat4 x;\nENDHLSL\n}\n'*4)+'}\n}\n'
        mode,out=single_passes(src);self.assertEqual(mode,"untagged")
        self.assertEqual(out[0].count("\nPass {\n"),1);self.assertIn('"LightMode" = "ForwardBase"',out[1])
        self.assertEqual(out[0].split("HLSLPROGRAM\n")[1],out[1].split("HLSLPROGRAM\n")[1])
        mode,out=single_passes(src.replace("Tags { }",'Tags { "LightMode" = "ForwardBase" }'))
        self.assertEqual(mode,"forward_base");self.assertNotIn('"LightMode"',out[1])
    def test_reject_unproved_mode(self):
        src='Shader "Original" {\nSubShader {\n'+('Pass {\nTags { "LightMode" = "Deferred" }\nHLSLPROGRAM\nx;\nENDHLSL\n}\n'*4)+'}\n}\n'
        with self.assertRaises(ValueError):single_passes(src)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    for k in ("zip2","project","decoder"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run-id");a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_RENDERER_CONTEXT",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("priority-native-context-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out.update(status="INCONCLUSIVE_PRIORITY_NATIVE_RENDERER_CONTEXT",phase="blocked",rejection="private_contract_unproved")
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"(?:context|color|draw)_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_PRIORITY_NATIVE_RENDERER_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
