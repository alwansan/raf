"""Actual Unity Android serialization discriminator for exact source properties
and pass states. Authored diagnostic vertex/fragment only; never a recovered
shader candidate, never a runtime or original game result.
"""
import argparse,contextlib,copy,hashlib,json,re
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_layout_repair as repair

STAGED="PREPARED_WM01_ADDITIONAL_SHADER_LAYOUT_IMPORT_PROBE"
OBSERVED="OBSERVED_WM01_ADDITIONAL_SHADER_LAYOUT_IMPORT_PROBE"
PRIVATE=Path("wm01-multi-layout-private")
PROJECT=Path("wm01-multi-layout-project")
PROGRAM="""HLSLPROGRAM
#pragma vertex wm01_authored_vert
#pragma fragment wm01_authored_frag
#pragma target 3.5
#pragma only_renderers vulkan
float4 wm01_authored_vert(float4 p:POSITION):SV_POSITION { return p; }
float4 wm01_authored_frag():SV_Target { return float4(0.25,0.5,0.75,1); }
ENDHLSL"""

def history():
    repair.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47417316984.json").read_text());q=a["observation"]
    direct.need(a["run"]==47417316984 and a["job"]==145336378420 and a["head"]=="eac76d6ff7e83a66c990c106c4ccf9afc62025fc" and a["conclusion"]=="success" and a["authored_controls"]==57 and a["artifact"]["id"]==15885512755
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_LAYOUT_REPAIR_CENSUS" and q["source_owners_rehashed"] is True
        and q["multi_layout_repair_measurement_complete"] is True and q["multi_layout_repair_source_unchanged"] is True
        and q["multi_layout_repair_properties_serialized"]==27 and q["multi_layout_repair_property_failures"]=={} and q["multi_layout_repair_flag_prefix_counts"]=={"8":2,"32":1}
        and q["multi_layout_repair_pass_lod_relations"]=={"equal_parent":7} and q["multi_layout_repair_remaining_states_serializable"]==7
        and all(q[k] is False for k in ("multi_layout_repair_pass_lod_equivalence_verified","multi_layout_repair_unity_import_verified","multi_layout_repair_shaderlab_composed","multi_layout_repair_production_authorized","game_runtime","XAPK")),"multi_layout_import_history")

def digest(data):return hashlib.sha256(data).hexdigest()
def packed(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def layout_snapshot(parsed):
    return dict(name=parsed["m_Name"],properties=parsed["m_PropInfo"]["m_Props"],
        subshaders=[dict(lod=s["m_LOD"],tags=s["m_Tags"],passes=[dict(type=p["m_Type"],state=p["m_State"]) for p in s["m_Passes"]]) for s in parsed["m_SubShaders"]],
        fallback=parsed.get("m_FallbackName",""),custom_editor=parsed.get("m_CustomEditorName",""))

def make_probe(parsed,*,program=PROGRAM):
    from scripts.w1_depth_shaderlab import quoted,tags,render_state
    before=packed(layout_snapshot(parsed))
    props=parsed["m_PropInfo"]["m_Props"]
    direct.need(len(props)==27 and len({p["m_Name"] for p in props})==27,"multi_layout_import_stage")
    lines=["// AUTHORED DIAGNOSTIC PROGRAMS ONLY - never a recovered shader", "Shader "+quoted(parsed["m_Name"])+" {","Properties {"]
    lines.extend(repair.serialize_row(parsed,p) for p in props);lines.append("}")
    n=0
    for sub in parsed["m_SubShaders"]:
        lod=sub["m_LOD"];lines.extend(["SubShader {","LOD "+str(lod),tags(sub["m_Tags"])])
        for p in sub["m_Passes"]:
            state=p["m_State"]
            direct.need(p["m_Type"]==0 and repair.lod_relation(lod,state["m_LOD"])=="equal_parent","multi_layout_import_lod")
            candidate=copy.deepcopy(state);candidate["m_LOD"]=0
            # ShaderLab supports SubShader LOD. Test actual compiler-emitted
            # pass-local LOD on the resulting serialized shader, not assumed.
            lines.extend(["Pass {",render_state(candidate,allow_selective_color_mask=True),program,"}"]);n+=1
        lines.append("}")
    for field,directive in (("m_FallbackName","Fallback"),("m_CustomEditorName","CustomEditor")):
        if parsed.get(field):lines.append(directive+" "+quoted(parsed[field]))
    lines.append("}")
    raw=("\n".join(lines)+"\n").encode()
    direct.need(n==7 and 0<len(raw)<=2*1024**2 and packed(layout_snapshot(parsed))==before,"multi_layout_import_stage")
    return raw,json.loads(before)

def stage(parsed,run,out,*,fog_probe=False):
    direct.need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not PRIVATE.exists() and not PROJECT.exists()
        and out["multi_layout_repair_property_table_representable"] is True and out["multi_layout_repair_pass_lod_relations"]=={"equal_parent":7}
        and out["multi_layout_repair_remaining_states_serializable"]==7,"multi_layout_import_stage")
    program=PROGRAM
    if fog_probe:
        from tools.white_mesh_batch.wm01_direct_multi_fog_probe import history as fog_history,cg_program
        fog_history();program=cg_program(PROGRAM)
    raw,expected=make_probe(parsed,program=program)
    PRIVATE.mkdir(mode=0o700);(PRIVATE/"candidate.shader").write_bytes(raw)
    (PRIVATE/"packet.json").write_bytes(packed(dict(schema=1,run=run,candidate_sha=digest(raw),expected=expected,program_mode="CGPROGRAM" if fog_probe else "HLSLPROGRAM")))
    editor=PROJECT/"Assets/Editor";editor.mkdir(parents=True)
    (editor/"Wm01MultiLayoutImport.cs").write_bytes(Path(__file__).with_name("Wm01MultiLayoutImport.cs").read_bytes())
    (PROJECT/"Packages").mkdir();(PROJECT/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (PROJECT/"ProjectSettings").mkdir();(PROJECT/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    out.update(multi_layout_import_stage_ready=True,multi_layout_import_run_id=run,multi_layout_import_authored_programs_only=True,multi_layout_import_program_mode="CGPROGRAM" if fog_probe else "HLSLPROGRAM")

def stage_gate(q,run):
    direct.need(q["status"]==STAGED and q["phase"]=="complete" and q["source_owners_rehashed"] is True and q["multi_state_layout_shader_owner_rehashed"] is True
        and q["multi_layout_import_run_id"]==run and q["multi_layout_import_stage_ready"] is True and q["multi_layout_import_authored_programs_only"] is True
        and q["multi_layout_repair_properties_serialized"]==27 and q["multi_layout_repair_pass_lod_relations"]=={"equal_parent":7}
        and q["multi_layout_repair_remaining_states_serializable"]==7 and q["multi_layout_repair_source_unchanged"] is True
        and all(q[k] is False for k in ("multi_layout_repair_pass_lod_equivalence_verified","multi_layout_repair_shaderlab_composed","game_runtime","XAPK","original_payload_exported")),"multi_layout_import_stage")

def compare(expected,actual):
    # All comparisons use original serialized values, not inferred defaults.
    ep=expected["properties"];ap=actual["properties"]
    direct.need(len(ep)==27 and sum(len(s["passes"]) for s in expected["subshaders"])==7,"multi_layout_import_stage")
    prop_exact=sum(packed(x)==packed(y) for x,y in zip(ep,ap))
    es=expected["subshaders"];ass=actual["subshaders"]
    topology=len(es)==len(ass) and all(len(x["passes"])==len(y["passes"]) for x,y in zip(es,ass))
    pairs=[(x,y) for a,b in zip(es,ass) for x,y in zip(a["passes"],b["passes"])]
    lod=sum(x["state"]["m_LOD"]==y["state"]["m_LOD"] for x,y in pairs)
    remainder=sum(packed({k:v for k,v in x["state"].items() if k!="m_LOD"})==packed({k:v for k,v in y["state"].items() if k!="m_LOD"}) for x,y in pairs)
    state_exact=sum(packed(x)==packed(y) for x,y in pairs)
    header=expected["name"]==actual["name"] and expected["fallback"]==actual["fallback"] and expected["custom_editor"]==actual["custom_editor"] and topology and all(packed({k:v for k,v in x.items() if k!="passes"})==packed({k:v for k,v in y.items() if k!="passes"}) for x,y in zip(es,ass))
    exact=header and len(ap)==27 and prop_exact==27 and topology and state_exact==7
    return dict(imported_properties=len(ap),exact_property_rows=prop_exact,imported_passes=sum(len(x["passes"]) for x in ass),
        pass_topology_exact=topology,exact_pass_lod_rows=lod,exact_pass_non_lod_state_rows=remainder,exact_pass_state_and_type_rows=state_exact,exact_shader_and_subshader_headers=header,serialized_layout_exact=exact)

def read(path,limit):
    direct.need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=limit,"multi_layout_import_stage")
    return path.read_bytes()

def verify(a,out):
    import UnityPy
    history();q=json.loads(read(a.stage_receipt,1024**2));stage_gate(q,a.run_id)
    raw=read(a.private/"candidate.shader",2*1024**2);packet_bytes=read(a.private/"packet.json",8*1024**2);packet=json.loads(packet_bytes)
    direct.need(packet["schema"]==1 and packet["run"]==a.run_id and packet["candidate_sha"]==digest(raw),"multi_layout_import_stage")
    mode="CGPROGRAM" if a.fog_probe else "HLSLPROGRAM"
    direct.need(packet.get("program_mode")==q.get("multi_layout_import_program_mode")==mode,"multi_layout_import_stage")
    direct.need(read(a.private/"editor-output-private",128).decode().strip()==a.run_id,"multi_layout_import_stage")
    child=read(a.private/"editor-exit-code",32).decode().strip();out["editor_exit_zero"]=child=="0"
    receipt=json.loads(read(a.project/"ProbeResults/build-safe.json",65536))
    direct.need(receipt["runId"]==a.run_id and receipt["candidateSha"]==digest(raw) and receipt["packetSha"]==digest(packet_bytes),"multi_layout_import_stage")
    out.update(editor_imported=receipt["imported"],editor_shader_has_error=receipt["shaderError"],editor_vulkan_only=receipt["vulkanOnly"],editor_property_count=receipt["propertyCount"])
    direct.need(child=="0" and receipt["success"] is True and receipt["imported"] is True and receipt["shaderError"] is False and receipt["vulkanOnly"] is True and receipt["propertyCount"]==27,"multi_layout_import_editor")
    direct.need(read(a.project/"Assets/Wm01LayoutProbe.shader",2*1024**2)==raw,"multi_layout_import_stage")
    bundle=read(a.project/"ProbeResults/Private/wm01-multi-layout",64*1024**2)
    direct.need(receipt["bundleSha"]==digest(bundle),"multi_layout_import_stage")
    out["phase"]="serialized_shader_layout"
    expected=packet["expected"];matches=[]
    for o in UnityPy.load(bundle).objects:
        if o.type.name=="Shader":
            tree=o.read_typetree();p=tree["m_ParsedForm"]
            if p["m_Name"]==expected["name"]:matches.append(tree)
    direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_layout_import_platform")
    actual=layout_snapshot(matches[0]["m_ParsedForm"])
    out.update(compare(expected,actual))
    if a.diff_census:
        from tools.white_mesh_batch.wm01_direct_multi_state_diff import history as diff_history,census
        diff_history()
        out.update(census(expected,actual))
    if a.fog_probe:
        from tools.white_mesh_batch.wm01_direct_multi_fog_probe import history as fog_history,census as fog_census
        fog_history();out.update(fog_census(expected,actual))
    out.update(status=OBSERVED,phase="complete",private_bundle_bytes=len(bundle),actual_vulkan_serialization_observed=True,
        pass_lod_serialized_equivalence_verified=out["exact_pass_lod_rows"]==7 and out["pass_topology_exact"],full_original_shader_recovered=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("private","project","stage-receipt","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);p.add_argument("--diff-census",action="store_true");p.add_argument("--fog-probe",action="store_true");a=p.parse_args()
    if a.fog_probe and not a.diff_census:p.error("--fog-probe requires --diff-census")
    out=dict(status="INCONCLUSIVE",phase="start",authored_diagnostic_programs_only=True,original_payload_exported=False,game_runtime=False,XAPK=False,full_original_shader_recovered=False)
    try:
        with (a.private/"verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in {"multi_layout_import_history","multi_layout_import_stage","multi_layout_import_editor","multi_layout_import_platform","multi_state_diff_history","multi_state_diff_topology","multi_state_diff_population","multi_fog_probe_history","multi_fog_probe_schema"} else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_MULTI_LAYOUT_IMPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==OBSERVED else 2
if __name__=="__main__":raise SystemExit(main())
