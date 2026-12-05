"""Inspect the exact original Shader48 linked to the selected 16 materials.
Same-instance GUID and fileID bind the actual ShaderLab. No names, source
programs or private values leave the runner. Structural evidence is not
shader equivalence, engine selection, Unity compilation or rendered pixels.
"""
import json,re,unittest
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

def need(ok,code):gate.need(ok,code)

def source_profile(parsed):
    need(type(parsed) is dict and type(parsed.get("m_SubShaders")) is list and 0<len(parsed["m_SubShaders"])<=128,"shader_source_subshaders")
    rows=[];normal=0
    for sub in parsed["m_SubShaders"]:
        need(type(sub) is dict and type(sub.get("m_Passes")) is list and 0<len(sub["m_Passes"])<=256,"shader_source_passes")
        rows.append(len(sub["m_Passes"]))
        for p in sub["m_Passes"]:
            need(type(p) is dict and type(p.get("m_Type")) is int,"shader_source_pass")
            normal+=int(p["m_Type"]==0)
    props=parsed["m_PropInfo"]["m_Props"]
    need(type(props) is list and len(props)<=4096,"shader_source_properties")
    return dict(source_subshader_count=len(rows),source_pass_count=sum(rows),source_normal_pass_count=normal,source_authored_property_count=len(props)),rows

def inspect_text(parsed,text):
    from scripts.b49_shaderlab_pass_contract import pass_coverage,remove_comments
    from scripts.t3_particle108_source_propstate import serialize_properties
    from scripts.t3_particle108_shaderlab_property_parity import compare
    out,rows=source_profile(parsed)
    name=parsed.get("m_Name")
    need(type(name) is str and bool(name),"shader_source_name")
    names=re.findall(r'\bShader\s+("(?:\\.|[^"\\])*")\s*\{',remove_comments(text))
    name_match=False
    if len(names)==1:
        try:name_match=json.loads(names[0])==name
        except ValueError:pass
    q=pass_coverage(text)
    dummy="//DummyShaderTextExporter" in text
    no_program="// No subprograms found" in text
    out.update(exported_shader_name_matches_source=name_match,
        actual_shaderlab_dummy_marker=dummy,actual_shaderlab_no_subprogram_marker=no_program,
        actual_shaderlab_subshader_count=len(q["subshader_pass_counts"]),
        actual_shaderlab_pass_count=q["pass_count"],
        actual_shaderlab_programmed_pass_count=q["passes_with_complete_program"],
        actual_shaderlab_balanced=q["pass_braces_balanced"],
        actual_shaderlab_source_pass_topology_exact=q["pass_braces_balanced"] and rows==q["subshader_pass_counts"],
        actual_shaderlab_all_passes_programmed=q["all_passes_programmed"])
    try:
        fragment,_=serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=True,
            allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
        out["authored_property_source_serialization_supported"]=True
        try:
            prop=compare(fragment,text)
            out.update(authored_property_comparison_observed=True,
                authored_property_names_types_exact=prop["original_authored_property_names_types_exact"],
                authored_property_defaults_exact=prop["original_authored_property_defaults_semantically_equal"],
                authored_property_counts=prop["counts"])
        except (ValueError,TypeError,KeyError,OverflowError,RuntimeError):
            out["authored_property_comparison_observed"]=False
    except (ValueError,TypeError,KeyError,OverflowError,RuntimeError):
        out["authored_property_source_serialization_supported"]=False
        out["authored_property_comparison_observed"]=False
    if dummy:state="DUMMY_SHADERLAB_EXPORT"
    elif no_program:state="NO_SUBPROGRAMS"
    elif not name_match:state="SHADER_NAME_MISMATCH"
    elif not out["actual_shaderlab_source_pass_topology_exact"]:state="PASS_TOPOLOGY_MISMATCH"
    elif not q["all_passes_programmed"]:state="INCOMPLETE_PROGRAM_STRUCTURE"
    else:state="PROGRAM_STRUCTURE_PRESENT_EQUIVALENCE_UNPROVED"
    out.update(shader_export_classification=state,actual_shader_asset_payload_verified=False,
        original_program_equivalence_verified=False,actual_engine_route_verified=False)
    return out

def audit(root,plan,w1,project):
    import UnityPy
    from tools.gt_top_resource_closure import probe
    from tools.gt_shader_fanout import audit as native
    from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
    keys={tuple(row["shader"]) for row in plan["rows"]}
    need(len(keys)==1,"shader_closure_scope");owner,pid=next(iter(keys))
    requested={(48,owner,pid)}
    trace,bad,_=gate.trace_index(w1,{48},requested)
    need(not bad and set(trace)==requested,"shader_closure_trace")
    guid,fid=trace[(48,owner,pid)]
    exact=[]
    for row in w1["objects"]:
        if row.get("class_id")!=48:continue
        try:key=(48,*gate.trace_source(row["source"]))
        except (ValueError,TypeError,KeyError):continue
        if key in requested:exact.append(row)
    need(len(exact)==1 and exact[0]["export"]["type"]==3 and fid==4800000,"shader_closure_importer_identity")
    paths=probe.file_index(project,{guid})
    need(set(paths)=={guid},"shader_closure_physical_target")
    path,meta=paths[guid]
    need(path.suffix.lower()==".shader" and len(re.findall(r"(?m)^ShaderImporter:[ \t]*$",meta))==1,"shader_closure_importer_identity")
    env=UnityPy.load(str(root/"Raft_Data"/owner))
    obj=env.file.objects.get(pid)
    need(obj is not None and obj.type.name=="Shader","shader_closure_source_type")
    tree=obj.read_typetree(check_read=False);parsed=tree["m_ParsedForm"]
    text=native.snapshot(path,32*1024*1024).decode("utf-8-sig")
    out=inspect_text(parsed,text)
    # Enumerate exact original compiled stage identities in this single shader
    # without exposing code, names, hashes or route labels.
    try:
        subs,passes,rows,codes,pairs=direct.program_inventory(tree)
        need(subs==out["source_subshader_count"] and passes==out["source_pass_count"],"shader_source_program_topology")
        out.update(original_program_inventory_observed=True,original_compiled_stage_rows=len(rows),
            original_distinct_stage_programs=len(codes),original_paired_stage_routes=len(pairs))
    except (ValueError,KeyError,TypeError,OverflowError,RuntimeError,NotImplementedError):
        out["original_program_inventory_observed"]=False
    out.update(actual_shader_closure_observed=True,exact_shader_importer_identity=True,
        traced_material_population=len({tuple(row["material"]) for row in plan["rows"]}),traced_renderer_slots=len(plan["rows"]))
    return out

class Controls(unittest.TestCase):
    def parsed(self):
        return dict(m_Name="Test",m_SubShaders=[dict(m_Passes=[dict(m_Type=0)])],m_PropInfo=dict(m_Props=[]))
    def test_dummy_not_admitted(self):
        q=inspect_text(self.parsed(),'//DummyShaderTextExporter\nShader "Test" { SubShader { Pass {} } }')
        self.assertEqual(q["shader_export_classification"],"DUMMY_SHADERLAB_EXPORT")
        self.assertFalse(q["actual_shader_asset_payload_verified"])
    def test_program_structure_not_equivalence(self):
        q=inspect_text(self.parsed(),'Shader "Test" { SubShader { Pass { HLSLPROGRAM\nfloat4 sample() { return 1; }\nENDHLSL } } }')
        self.assertEqual(q["shader_export_classification"],"PROGRAM_STRUCTURE_PRESENT_EQUIVALENCE_UNPROVED")
        self.assertFalse(q["original_program_equivalence_verified"])
    def test_wrong_topology(self):
        q=inspect_text(self.parsed(),'Shader "Test" { SubShader { Pass {} Pass {} } }')
        self.assertEqual(q["shader_export_classification"],"PASS_TOPOLOGY_MISMATCH")
