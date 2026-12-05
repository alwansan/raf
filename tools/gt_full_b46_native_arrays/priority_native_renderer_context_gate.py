"""Private source-math draw context A/B. One exact Pass0; no replacement shader math."""
import argparse,contextlib,json,re,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_explicit_draw_gate as explicit
from tools.gt_full_b46_native_arrays import priority_native_color_effect_gate as color
from tools.gt_full_b46_native_arrays import priority_native_engine_camera_gate as engine_camera
from tools.gt_full_b46_native_arrays import priority_native_translated_marker_camera as translated_marker

need=explicit.need
HEADER=re.compile(r'(?m)^Shader "(?:[^"\\\r\n]|\\["\\])*" \{')
PASS=re.compile(r"(?m)^Pass \{\n")
TAG_PAIR=re.compile(r'"((?:[^"\\\r\n]|\\["\\])*)"\s*=\s*"((?:[^"\\\r\n]|\\["\\])*)"')
def pass_tag_pair(tag):
    need(tag.startswith("Tags {") and tag.endswith("}"),"context_pass_tags")
    inner=tag[len("Tags {"):-1]
    pairs=list(TAG_PAIR.finditer(inner));pos=0
    for pair in pairs:
        need(not inner[pos:pair.start()].strip(),"context_pass_tag_syntax")
        pos=pair.end()
    need(not inner[pos:].strip(),"context_pass_tag_syntax")
    modes=[p for p in pairs if p.group(1).casefold()=="lightmode"]
    need(len(modes)<=1,"context_pass_tag_cardinality")
    if not modes:
        return "untagged",tag[:-1]+' "LightMode" = "ForwardBase" }'
    p=modes[0];start=len("Tags {")+p.start();end=len("Tags {")+p.end()
    if p.groups()==("LightMode","ForwardBase"):
        return "forward_base",tag[:start]+tag[end:]
    mode="forward_base_spelling_variant" if p.group(2).casefold()=="forwardbase" else "other_source_tag"
    return mode,tag[:start]+'"LightMode" = "ForwardBase"'+tag[end:]
def single_passes(text):
    hits=list(PASS.finditer(text))
    need(len(hits)==4 and len(HEADER.findall(text[:hits[0].start()]))==1,"context_wrapper_scope")
    prefix=text[:hits[0].start()];body=text[hits[0].start():hits[1].start()]
    need(body.endswith("ENDHLSL\n}\n") and body.count("\nHLSLPROGRAM\n")==1,"context_pass_scope")
    state,math=body.split("\nHLSLPROGRAM\n",1)
    tags=list(re.finditer(r"(?m)^Tags \{[^\r\n]*\}$",state))
    need(len(tags)==1,"context_pass_tags")
    tag=tags[0]
    # Keep all source tags and states in A; only the LightMode pair in B is
    # a counterfactual. An unusual source spelling is not a source error.
    mode,alt=pass_tag_pair(tag[0])
    alt_state=state[:tag.start()]+alt+state[tag.end():]
    out=[]
    for i,s in enumerate((state,alt_state)):
        name="Hidden/GT/NativePass0Context"+str(i)
        p,n=HEADER.subn(lambda _: 'Shader "'+name+'" {',prefix)
        need(n==1,"context_wrapper_header")
        out.append(p+s+"\nHLSLPROGRAM\n"+math+"}\nFallback Off\n}\n")
    need(all(x.split("\nHLSLPROGRAM\n",1)[1].startswith(math) for x in out),"context_math_unchanged")
    return mode,out
def full_comparison(row,valid,reference_valid):
    need(type(row["isolatedComparisonObserved"]) is bool,"context_full_compare")
    fields=("isolatedRgbChangedA","isolatedRgbChangedB","isolatedRgbaChangedA","isolatedRgbaChangedB")
    need(all(type(row[k]) is int and 0<=row[k]<=4096 for k in fields),"context_full_compare")
    need(row["isolatedRgbChangedA"]<=row["isolatedRgbaChangedA"] and row["isolatedRgbChangedB"]<=row["isolatedRgbaChangedB"],"context_full_compare")
    if not (valid and reference_valid and row["isolatedComparisonObserved"]):return "unproved"
    return "exact_rgba_both_lights" if not any(row[k] for k in fields) else "rgb_difference" if row["isolatedRgbChangedA"] or row["isolatedRgbChangedB"] else "alpha_only_difference"
def lit_effect_state(row,full_camera_valid):
    state=color.effect_state(row)
    if state in ("different_authored_rgb_inputs_change_output","replacement_effect_without_rgb_separation","no_rgb_effect_observed"):
        if not full_camera_valid:return "camera_baseline_unproved"
        if row["outsideGeometryRgbChanged"]:return "outside_geometry_change"
    return state
def stage(a,out):
    previous=explicit.read("priority-native-color-effect-actual-47520229227.json")
    q=previous["observed"]
    need(previous["actual_run"]==47520229227 and previous["full_diagnostic_gate_pass"] is True and q["all_color_diagnostic_controls_exact"] is True and q["color_route_counts"]["black_pixels"]==7616 and q["color_route_counts"]["chromatic_pixels"]==0 and q["color_route_counts"]["valid_no_coverage"]==12 and q["color_slot_effect_states"]=={"no_rgb_effect_observed":7,"not_visited":0,"replacement_effect_without_rgb_separation":1},"context_prior")
    prev=explicit.read("priority-native-renderer-context-actual-47525500138.json")
    p=prev["observed"]
    need(prev["actual_run"]==47525500138 and p["all_context_controls_exact"] is True and p["context_counts"]=={"chromatic_contexts":6,"light_response_contexts":6,"mesh_exact":3,"not_visited":0,"original_direct_isolation_exact":3,"shaders_exact":3,"valid_contexts":12} and p["original_pass_mode"]=="forward_base_spelling_variant","context_prior_camera_actual")
    last=explicit.read("priority-native-full-wrapper-camera-actual-47527145889.json")
    lp=last["observed"]
    need(last["actual_run"]==47527145889 and lp["full_wrapper_comparison_complete"] is True and lp["full_wrapper_counts"].get("exact_rgba_both_lights")==6 and lp["full_wrapper_counts"].get("chromatic")==3 and lp["all_context_controls_exact"] is True,"context_prior_full_wrapper")
    explicit.stage(a,out)
    dp=a.private/"priority-native-draw-private";pp=dp/"draw-geometry-plan.json";plan=json.loads(pp.read_text())
    folder=a.private/"expanded-native-join";native=json.loads((folder/"texture-join-plan.json").read_text())
    shader=folder/("shader-%03d.shader"%plan["shaderIndex"])
    need(explicit.digest(shader)==native["shaders"][plan["shaderIndex"]]["assetSha"],"context_source_wrapper")
    mode,wrappers=single_passes(shader.read_text(encoding="utf8"))
    plan["originalForwardBase"]=mode=="forward_base";plan["contextShaderShas"]=[]
    for i,text in enumerate(wrappers):
        path=dp/("context-%d.shader"%i);path.write_text(text,encoding="utf8");plan["contextShaderShas"].append(explicit.digest(path))
    slots=0
    for i,m in enumerate(plan["meshes"]):
        m["effectView"]=q["color_probe_rows"][i]["view"]
        mat=native["materials"][m["materialIndex"]]
        need((mat["guid"],mat["fileId"])==(m["materialGuid"],m["materialFileId"]),"context_lit_material_identity")
        m["probeSlots"]=[]
        for j,s in enumerate(mat["slots"]):
            if s["textureIndex"]<0:continue
            t=native["textures"][s["textureIndex"]]
            need(t["index"]==s["textureIndex"] and not t["isArray"] and t["depth"]==1 and t["format"] in (10,12,25) and t["rawBytes"]>0,"context_lit_texture_scope")
            m["probeSlots"].append(dict(ordinal=j,name=s["name"],guid=t["guid"],fileId=t["fileId"],format=t["format"],rawBytes=t["rawBytes"],rawSha=t["rawSha"],sourceUsage=t["sourceUsage"]))
            slots+=1
        need(len(m["probeSlots"])<=5,"context_lit_slot_scope")
    need(slots==8,"context_lit_slot_scope")
    need([m["effectView"] for m in plan["meshes"]]==[4,4,2],"context_view_scope")
    pp.write_text(json.dumps(plan,allow_nan=False,separators=(",",":")),encoding="utf8")
    controls=explicit.read("priority-native-engine-camera-controls-actual-47531127025.json")
    need(controls["actual_run"]==47531127025 and controls["source_free_controls_passed"]==7 and controls["job_conclusion"]=="success","context_engine_prior_controls")
    engine_camera.stage_engine_arms(a,out)
    plan["engineCameraPlanSha"]=explicit.digest(dp/"engine-camera-plan.json")
    plan["translatedMarkerPlanSha"]=translated_marker.stage(dp)
    out.update(translated_marker_camera_prepared=True,translated_marker_arms=2,translated_marker_routes=16)
    pp.write_text(json.dumps(plan,allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(context_prepared=True,original_pass_mode=mode,alternate_pass_mode="untagged" if mode=="forward_base" else "forward_base",context_witnesses=3,context_rows_expected=18,full_wrapper_contexts_expected=6,lit_texture_slots_expected=8,context_math_unchanged=True)
def dual_prior():
    a=json.loads((engine_camera.BASE/"priority-native-engine-camera-coverage-actual-47536693991.json").read_text())
    b=json.loads((engine_camera.BASE/"forwardbase-camera-keyword-canary-actual-47514825768.json").read_text())
    need(a["actual_run"]==47536693991 and a["observed"]["counts"]["zero_coverage"]==24 and a["observed"]["exact_common_coverage_separator_bits"]==["instancing_on"] and a["observed"]["original_runtime_keyword_route_verified"] is False,"context_dual_prior")
    need(b["actual_run"]==47514825768 and b["observed"]["synthetic_scope_complete"] is True and b["observed"]["observations"][11]["masks"]==[[19,19],[19,19]],"context_dual_canary")

def dual_state(q,trusted):
    flags=("attempted","supported","markerImported","markerNoError","nativeNoError","propertiesExact","restored")
    need(all(type(q[k]) is bool for k in flags),"context_dual_flags")
    ms=q["markerFrames"];ns=q["nativeFrames"]
    need(len(ms)<=3 and len(ns)<=3,"context_dual_population")
    for rows in (ms,ns):
        for i,r in enumerate(rows):
            need(r["index"]==i and all(type(r[k]) is int and 0<=r[k]<=4096 for k in ("left","right","outside","invalid")) and r["left"]+r["right"]<=4096,"context_dual_counts")
            need(all(type(r[k]) is bool for k in ("repeatExact","finite","forward","configurationExact")) and all(type(r[k]) is int and -1<=r[k]<=31 for k in ("vertexMask","fragmentMask")),"context_dual_rows")
    need(all(type(q[k]) is int and 0<=q[k]<=4096 for k in ("nativeRgbDelta","nativeRestoreDelta")),"context_dual_delta")
    def valid(r):
        return all(r[k] for k in ("repeatExact","finite","forward","configurationExact")) and r["left"]>0 and r["right"]>0 and r["outside"]==r["invalid"]==0
    marker_valid=trusted and all(q[k] for k in ("attempted","supported","markerImported","markerNoError","restored")) and len(ms)==3 and all(valid(r) and r["vertexMask"]==r["fragmentMask"]>=0 for r in ms) and all((r["left"],r["right"])==(ms[0]["left"],ms[0]["right"]) for r in ms) and ms[0]["vertexMask"]==ms[2]["vertexMask"] and not ms[0]["vertexMask"]&16 and ms[1]["vertexMask"]&16!=0
    native_valid=bool(marker_valid and q["nativeNoError"] and q["propertiesExact"] and len(ns)==3 and all(valid(r) for r in ns) and q["nativeRestoreDelta"]==0)
    state="marker_geometry_unproved" if not marker_valid else "native_dual_coverage_unproved" if not native_valid else "native_dual_rgb_changed" if q["nativeRgbDelta"] else "native_dual_rgb_equal"
    return dict(state=state,authored_marker_native_geometry_verified=bool(marker_valid),native_automatic_dual_coverage_verified=native_valid,original_runtime_keyword_route_verified=False,actual_native_shader_variant_marker_observed=False,observed=q)

def audit(a,out):
    dual_prior()
    st=json.loads(a.receipt.read_text());need(st["context_prepared"] is True and st["context_math_unchanged"] is True,"context_stage")
    need(st["original_pass_mode"] in ("untagged","forward_base","forward_base_spelling_variant","other_source_tag") and st["alternate_pass_mode"]==("untagged" if st["original_pass_mode"]=="forward_base" else "forward_base"),"context_pass_mode_pair")
    explicit.audit(a,out)
    dp=a.private/"priority-native-draw-private";plan=json.loads((dp/"draw-geometry-plan.json").read_text())
    raw=json.loads((a.private/"priority-native-draw-result.json").read_text())
    need(all(explicit.digest(dp/("context-%d.shader"%i))==sha for i,sha in enumerate(plan["contextShaderShas"])),"context_wrapper_unchanged")
    ep=json.loads((dp/"engine-camera-plan.json").read_text())
    need(st["engine_camera_prepared"] is True and ep["schema"]==1 and plan["engineCameraPlanSha"]==raw["enginePlanSha"]==explicit.digest(dp/"engine-camera-plan.json"),"context_engine_plan")
    need([x["file"] for x in ep["arms"]]==["engine-explicit.shader","engine-automatic.shader"] and all(explicit.digest(dp/x["file"])==x["sha256"] for x in ep["arms"]),"context_engine_wrapper_hash")
    routes=ep["routes"]
    need(len(routes)==16 and {x["mask"] for x in routes}==engine_camera.MASKS and all(x["ordinal"]==i and x["partition"]==("paired" if x["mask"] in engine_camera.PAIRED else "projected_candidate") for i,x in enumerate(routes)),"context_engine_routes")
    tp=json.loads((dp/"translated-marker-camera-plan.json").read_text())
    need(st["translated_marker_camera_prepared"] is True and tp["schema"]==1 and plan["translatedMarkerPlanSha"]==raw["translatedMarkerPlanSha"]==explicit.digest(dp/"translated-marker-camera-plan.json"),"context_translated_marker_plan")
    need(tp["routes"]==routes and [x["file"] for x in tp["arms"]]==["marker-explicit.shader","marker-automatic.shader"] and all(explicit.digest(dp/x["file"])==x["sha256"] for x in tp["arms"]),"context_translated_marker_hash")
    counts=Counter();full=Counter();effects=Counter();engine_counts=Counter();dual_counts=Counter();marker_counts=Counter();rows=[]
    for i,q in enumerate(raw["rows"]):
        need(q["index"]==i and type(q["contextMeshExact"]) is bool and type(q["contextShadersExact"]) is bool,"context_row")
        counts["mesh_exact"]+=int(q["contextMeshExact"]);counts["shaders_exact"]+=int(q["contextShadersExact"])
        cases=q["contexts"];need(len(cases)<=6,"context_case_scope")
        rr=[]
        for j,v in enumerate(cases):
            need((v["arm"],v["context"])==divmod(j,2) and type(v["frames"]) is int and 0<=v["frames"]<=5,"context_case_scope")
            flags=("propertiesExact","selectorExact","geometryExact","restoreExact","baselineExact","completed","lightRestoreExact")
            need(all(type(v[k]) is bool for k in flags),"context_flags")
            for k in ("lightRgbChanged","baselineRgbChanged","geometryPixels","coveredA","coveredB","outsideGeometry"):
                need(type(v[k]) is int and 0<=v[k]<=4096,"context_counts")
            valid=(v["completed"] and v["frames"]==5 and all(v[k] for k in flags if k!="baselineExact") and v["geometryPixels"]>0 and v["outsideGeometry"]==0 and v["a"] is not None and v["b"] is not None and color.color_stats(v["a"]) and color.color_stats(v["b"]) and v["coveredA"]<=v["a"]["rgb"] and v["coveredB"]<=v["b"]["rgb"])
            if v["arm"]<2:
                if valid:
                    counts["valid_contexts"]+=1
                    counts["chromatic_contexts"]+=int(v["a"]["chromatic"]>0 or v["b"]["chromatic"]>0)
                    counts["light_response_contexts"]+=int(v["lightRgbChanged"]>0)
                    if v["arm"]==0 and v["context"]==0:counts["original_direct_isolation_exact"]+=int(v["baselineExact"])
                need(v["isolatedComparisonObserved"] is False,"context_full_compare")
                rr.append(dict(v,valid=valid))
            else:
                comparison=full_comparison(v,valid,rr[v["context"]]["valid"])
                full["visited"]+=1;full["valid"]+=int(valid)
                full[comparison]+=1
                if valid:
                    full["chromatic"]+=int(v["a"]["chromatic"]>0 or v["b"]["chromatic"]>0)
                    full["light_response"]+=int(v["lightRgbChanged"]>0)
                    if v["context"]==0:full["direct_baseline_exact"]+=int(v["baselineExact"])
                rr.append(dict(v,valid=valid,full_wrapper_comparison=comparison))
        counts["not_visited"]+=max(0,4-len(cases))
        full["not_visited"]+=2-max(0,len(cases)-4)
        slots=plan["meshes"][i]["probeSlots"];es=q["litEffects"];need(len(es)<=len(slots),"context_lit_slot_scope")
        camera_valid=len(rr)==6 and rr[5]["valid"] and rr[5]["full_wrapper_comparison"]=="exact_rgba_both_lights" and rr[5]["a"]["chromatic"]>0
        er=[]
        for j,e in enumerate(es):
            need(e["slot"]==slots[j]["ordinal"],"context_lit_slot_scope")
            state=lit_effect_state(e,camera_valid);effects[state]+=1
            er.append(dict(slot_ordinal=e["slot"],format=slots[j]["format"],state=state,observed=e))
        effects["not_visited"]+=len(slots)-len(es)
        ec=q["engineComparison"]
        need(all(type(ec[k]) is bool for k in ("attempted","baselineRestoreExact","lightExact","armsUnchanged")) and len(ec["candidates"])<=16,"context_engine_row")
        need([x["mask"] for x in ec["candidates"]]==[x["mask"] for x in routes[:len(ec["candidates"])]],"context_engine_candidate_order")
        result=engine_camera.compare_population(ec["engine"],ec["candidates"])
        trusted=bool(camera_valid and ec["attempted"] and ec["baselineRestoreExact"] and ec["lightExact"] and ec["armsUnchanged"])
        if not trusted:
            result["state"]="comparison_unproved";result["all_candidate_comparisons_complete"]=False
        engine_counts[result["state"]]+=1
        engine_counts["complete_witnesses"]+=int(result["all_candidate_comparisons_complete"])
        engine_counts["valid_candidates"]+=result["valid_candidates"] if trusted else 0
        dual=dual_state(q["dualInstancing"],bool(trusted and q["contextMeshExact"] and q["contextShadersExact"]));dual_counts[dual["state"]]+=1
        marker=translated_marker.observe(q["dualInstancing"],routes,dual["native_automatic_dual_coverage_verified"]);marker_counts[marker["state"]]+=1;marker_counts["explicit_calibrations"]+=marker["explicit_calibrated"]
        rows.append(dict(translated_route_marker=marker,dual_instancing=dual,witness=i,mesh_exact=q["contextMeshExact"],shaders_exact=q["contextShadersExact"],contexts=rr,lit_texture_effects=er,engine_camera_comparison=dict(result,baseline_controls_exact=trusted,attempted=ec["attempted"],engine=ec["engine"],candidates=ec["candidates"])))
    counts["not_visited"]+=4*(3-len(raw["rows"]))
    full["not_visited"]+=2*(3-len(raw["rows"]))
    engine_counts["not_visited"]+=3-len(raw["rows"])
    dual_counts["not_visited"]+=3-len(raw["rows"])
    marker_counts["not_visited"]+=3-len(raw["rows"])
    effects["not_visited"]+=sum(len(m["probeSlots"]) for m in plan["meshes"][len(raw["rows"]):])
    need(sum(effects.values())==8,"context_lit_partition")
    valid_effects=sum(effects[k] for k in ("different_authored_rgb_inputs_change_output","replacement_effect_without_rgb_separation","no_rgb_effect_observed"))
    complete=out["all_three_isolated_explicit_math_draw_witnesses_exact"] and counts["mesh_exact"]==counts["shaders_exact"]==counts["original_direct_isolation_exact"]==3 and counts["valid_contexts"]==12
    out.update(status="OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT",phase="complete",original_pass_mode=st["original_pass_mode"],alternate_pass_mode=st["alternate_pass_mode"],context_counts=dict(counts),context_rows=rows,all_context_controls_exact=complete,full_wrapper_counts=dict(full),full_wrapper_comparison_complete=complete and full["valid"]==6 and full["direct_baseline_exact"]==3 and full["unproved"]==0,dual_instancing_counts=dict(dual_counts),translated_route_marker_counts=dict(marker_counts),instrumented_translated_automatic_route_all_witnesses=complete and marker_counts["instrumented_automatic_route_observed"]==3,actual_native_shader_variant_marker_observed=False,engine_camera_counts=dict(engine_counts),engine_camera_comparisons_complete=complete and engine_counts["complete_witnesses"]==3 and engine_counts["valid_candidates"]==48,lit_texture_effect_states=dict(effects),lit_texture_controls_complete=complete and full["valid"]==6 and full["exact_rgba_both_lights"]==6 and valid_effects==8,original_runtime_keyword_route_verified=False,original_scene_lighting_verified=False,actual_original_color_equivalence_verified=False)
class Controls(unittest.TestCase):
    def test_dual_prior(self):dual_prior()
    def test_dual_marker_and_native_partition(self):
        def f(i,m):return dict(index=i,left=12,right=14,outside=0,invalid=0,vertexMask=m,fragmentMask=m,repeatExact=True,finite=True,forward=True,configurationExact=True)
        q=dict.fromkeys(("attempted","supported","markerImported","markerNoError","nativeNoError","propertiesExact","restored"),True)
        q.update(markerFrames=[f(0,3),f(1,19),f(2,3)],nativeFrames=[f(0,-1),f(1,-1),f(2,-1)],nativeRgbDelta=2,nativeRestoreDelta=0)
        self.assertEqual(dual_state(q,True)["state"],"native_dual_rgb_changed")
        q["nativeFrames"][1]["left"]=0
        self.assertEqual(dual_state(q,True)["state"],"native_dual_coverage_unproved")
        q["markerFrames"][1]["vertexMask"]=3
        self.assertEqual(dual_state(q,True)["state"],"marker_geometry_unproved")

    def test_lit_texture_requires_camera_and_geometry(self):
        c=dict(rgb=1,black=0,white=0,gray=0,chromatic=1,magenta=0,nonfinite=0)
        q=dict(state="observed",inputIdentity=True,alternateExact=True,gpuControl=True,slotIsolation=True,restored=True,frames=4,bRgbChanged=1,cRgbChanged=1,bcRgbChanged=1,restoreDifferences=0,outsideGeometryRgbChanged=0,a=c,b=c,c=c)
        self.assertEqual(lit_effect_state(q,True),"different_authored_rgb_inputs_change_output")
        self.assertEqual(lit_effect_state(q,False),"camera_baseline_unproved")
        q["outsideGeometryRgbChanged"]=1
        self.assertEqual(lit_effect_state(q,True),"outside_geometry_change")
    def test_full_wrapper_comparison(self):
        q=dict(isolatedComparisonObserved=True,isolatedRgbChangedA=0,isolatedRgbChangedB=0,isolatedRgbaChangedA=0,isolatedRgbaChangedB=0)
        self.assertEqual(full_comparison(q,True,True),"exact_rgba_both_lights")
        q["isolatedRgbaChangedB"]=1
        self.assertEqual(full_comparison(q,True,True),"alpha_only_difference")
        q["isolatedRgbChangedB"]=1
        self.assertEqual(full_comparison(q,True,True),"rgb_difference")
        self.assertEqual(full_comparison(q,True,False),"unproved")
        q["isolatedRgbChangedA"]=1
        with self.assertRaises(ValueError):full_comparison(q,True,True)
    def test_pass_isolation(self):
        src='Shader "Original" {\nProperties { }\nSubShader {\n'+('Pass {\nTags { }\nHLSLPROGRAM\nfloat4 x;\nENDHLSL\n}\n'*4)+'}\n}\n'
        mode,out=single_passes(src);self.assertEqual(mode,"untagged")
        self.assertEqual(out[0].count("\nPass {\n"),1);self.assertIn('"LightMode" = "ForwardBase"',out[1])
        self.assertEqual(out[0].split("HLSLPROGRAM\n")[1],out[1].split("HLSLPROGRAM\n")[1])
        mode,out=single_passes(src.replace("Tags { }",'Tags { "LightMode" = "ForwardBase" }'))
        self.assertEqual(mode,"forward_base");self.assertNotIn('"LightMode"',out[1])
    def test_spelling_variant_preserves_original(self):
        src='Shader "Original" {\nSubShader {\n'+('Pass {\nTags { "Other" = "unchanged" "LIGHTMODE" = "FORWARDBASE" }\nHLSLPROGRAM\nx;\nENDHLSL\n}\n'*4)+'}\n}\n'
        mode,out=single_passes(src)
        self.assertEqual(mode,"forward_base_spelling_variant")
        self.assertIn('"LIGHTMODE" = "FORWARDBASE"',out[0]);self.assertIn('"LightMode" = "ForwardBase"',out[1])
        self.assertTrue(all('"Other" = "unchanged"' in s for s in out))
        self.assertEqual(out[0].split("HLSLPROGRAM\n")[1],out[1].split("HLSLPROGRAM\n")[1])
    def test_other_source_mode_is_not_original_error(self):
        for value in ("Deferred","ShadowCaster",""):
            src='Shader "Original" {\nSubShader {\n'+('Pass {\nTags { "LightMode" = "'+value+'" }\nHLSLPROGRAM\nx;\nENDHLSL\n}\n')*4+'}\n}\n'
            mode,out=single_passes(src)
            self.assertEqual(mode,"other_source_tag");self.assertIn('"LightMode" = "'+value+'"',out[0]);self.assertIn('"LightMode" = "ForwardBase"',out[1])
    def test_duplicate_mode_rejected(self):
        with self.assertRaisesRegex(ValueError,"context_pass_tag_cardinality"):
            pass_tag_pair('Tags { "LightMode" = "Deferred" "LIGHTMODE" = "ForwardBase" }')
    def test_invalid_tag_syntax_rejected(self):
        with self.assertRaisesRegex(ValueError,"context_pass_tag_syntax"):
            pass_tag_pair('Tags { "LightMode" = "ForwardBase" stray }')
        self.assertEqual(pass_tag_pair('Tags { "Other" = "LightMode" }')[0],"untagged")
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
