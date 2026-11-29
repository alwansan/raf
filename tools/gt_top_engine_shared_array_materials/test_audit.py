import unittest
from copy import deepcopy
from tools.gt_top_engine_shared_array_materials import audit

class Shared(unittest.TestCase):
    def material(self):
        guid="1"*32
        body="\nMaterial:\n  m_Shader: {fileID: 4800000, guid: "+"2"*32+", type: 3}\n  m_SavedProperties:\n    m_TexEnvs:\n      _Array:\n        m_Texture: {fileID: 18700000, guid: "+guid+", type: 3}\n        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000"+body).encode()
        return raw,body,guid
    def test_one_byte(self):
        raw,b,g=self.material();fixed=audit.material_bytes(raw,b,"_Array",g,18700000)
        self.assertEqual(sum(x!=y for x,y in zip(raw,fixed)),1)
    def test_crlf_preserved(self):
        raw,b,g=self.material();raw=raw.replace(b"\n",b"\r\n");fixed=audit.material_bytes(raw,b,"_Array",g,18700000)
        self.assertEqual(sum(x!=y for x,y in zip(raw,fixed)),1);self.assertEqual(raw.count(b"\r\n"),fixed.count(b"\r\n"))
    def test_other_document(self):
        raw,b,g=self.material()
        with self.assertRaises(ValueError):audit.material_bytes(raw+b"--- !u!21 &2\nMaterial: {}\n",b,"_Array",g,18700000)
    def test_wrong_guid(self):
        raw,b,g=self.material()
        with self.assertRaises(ValueError):audit.material_bytes(raw,b,"_Array","3"*32,18700000)
    def fixture(self):
        mats=[dict(guid=str(i),graph_count=45 if i<13 else 46,slots=[dict(cls=187),dict(cls=28),dict(cls=28),dict(cls=28),dict(cls=0),dict(cls=0)]) for i in range(14)]
        cfg=dict(run_id="1",materials=mats,assets=[dict(guid=str(i+100)) for i in range(42)])
        phase=dict(materials=14,material_ids=14,shader_ids=14,instancing_matches=14,array_pointer_expected=14,yaml_exact=14,meta_exact=14,
            serialized_slots_and_uv=84,texture2d_runtime_exact=42,declared_numbers=50,runtime_numbers_exact=50,keywords_stable=14)
        er=dict(run_id="1",phase="complete",failure_category="",texture_identities=42,texture_files_exact=42,texture_metas_exact=42,
            native_array_identity=True,native_array_bytes_exact=True,native_array_sampler_exact=True,
            phases=[dict(name=n,**phase) for n in ("before","corrected","restored")])
        return cfg,er
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertTrue(r["shared_array_runtime_pptr_correction_verified"]);self.assertFalse(r["shared_renderer_actual_draws_verified"])
    def test_missing_reference(self):
        c,e=self.fixture();e["phases"][1]["array_pointer_expected"]=13
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_restore_failure(self):
        c,e=self.fixture();e["phases"][2]["yaml_exact"]=13
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_non_array_pointer(self):
        c,e=self.fixture();e["phases"][1]["texture2d_runtime_exact"]=41
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_bad_raw_array(self):
        c,e=self.fixture();e["native_array_bytes_exact"]=False
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_no_values(self):
        c,e=self.fixture();e["phases"][1]["declared_numbers"]=e["phases"][1]["runtime_numbers_exact"]=0
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def numeric_fixture(self):
        v=[.5,1.,0.,-.25];bits=[audit.signed_bits(x) for x in v]
        num=dict(name="synthetic",kind="color",value=v,source_bits=bits)
        row=dict(material_index=0,number_index=0,property_type="Color",serialized_state="exact_entry",
            json_bits=bits.copy(),legacy_bits=bits.copy(),typed_bits=bits.copy(),
            default_bits=[0]*4,serialized_bits=bits.copy())
        return num,row
    def test_numeric_exact(self):
        n,r=self.numeric_fixture();s=audit.classify_number(n,r)
        self.assertEqual(s["category"],"typed_runtime_exact");self.assertTrue(s["serialized_source_exact"])
    def test_vector_getter(self):
        n,r=self.numeric_fixture();r["property_type"]="Vector";r["legacy_bits"]=[0]*4
        self.assertEqual(audit.classify_number(n,r)["category"],"typed_getter_exact_legacy_differs")
    def test_json_loss(self):
        n,r=self.numeric_fixture();r["json_bits"]=[0]*4
        self.assertEqual(audit.classify_number(n,r)["category"],"source_bits_exact_json_differs")
    def test_signed_zero(self):
        n,r=self.numeric_fixture();r["typed_bits"][2]=-2**31
        self.assertEqual(audit.classify_number(n,r)["category"],"typed_runtime_signed_zero_only")
        self.assertFalse(audit.classify_number(n,r)["typed_source_exact"])
    def test_actual_drift(self):
        n,r=self.numeric_fixture();r["typed_bits"][0]+=1
        self.assertEqual(audit.classify_number(n,r)["category"],"runtime_drift_saved_exact")
    def test_default_match(self):
        n,r=self.numeric_fixture();r["typed_bits"]=[0]*4
        self.assertEqual(audit.classify_number(n,r)["category"],"runtime_default_match_saved_exact")
    def test_missing_serialized(self):
        n,r=self.numeric_fixture();r["serialized_state"]="missing";r["serialized_bits"]=[];r["typed_bits"][0]+=1
        self.assertEqual(audit.classify_number(n,r)["category"],"runtime_drift_saved_not_exact")
    def test_undeclared(self):
        n,r=self.numeric_fixture();r["property_type"]="undeclared";r["legacy_bits"]=r["typed_bits"]=r["default_bits"]=[]
        self.assertEqual(audit.classify_number(n,r)["category"],"undeclared")
    def test_incompatible(self):
        n,r=self.numeric_fixture();r["property_type"]="Float";r["typed_bits"]=r["default_bits"]=[]
        self.assertEqual(audit.classify_number(n,r)["category"],"incompatible_property_type")
    def test_source_bits_mismatch(self):
        n,r=self.numeric_fixture();n["source_bits"][0]+=1
        with self.assertRaises(ValueError):audit.classify_number(n,r)
    def phase_fixture(self):
        cfg,er=self.fixture()
        for m in cfg["materials"]:m["numbers"]=[self.numeric_fixture()[0]]
        for p in er["phases"]:
            p["numbers"]=[]
            for i in range(14):
                n,r=self.numeric_fixture();r["material_index"]=i
                if i==0:r["legacy_bits"]=[0]*4;r["property_type"]="Vector"
                p["numbers"].append(r)
            p["declared_numbers"]=14;p["runtime_numbers_exact"]=13
        return cfg,er
    def test_new_classification_preserves_old_failure(self):
        c,e=self.phase_fixture();r=audit.numeric_summary(c,e)
        self.assertEqual(r["status"],audit.NUMERIC_STATUS);self.assertFalse(r["legacy_strict_gate_passed"])
        self.assertTrue(r["all_declared_typed_runtime_numbers_bit_exact"])
        self.assertTrue(r["shared_array_pointer_only_controls_verified"])
        self.assertFalse(r["shared_array_runtime_pptr_correction_verified"])
    def test_missing_row(self):
        c,e=self.phase_fixture();e["phases"][1]["numbers"].pop()
        with self.assertRaises(ValueError):audit.numeric_summary(c,e)
    def test_unstable_values(self):
        c,e=self.phase_fixture();e["phases"][1]["numbers"][0]["typed_bits"][0]+=1
        self.assertNotEqual(audit.numeric_summary(c,e)["status"],audit.NUMERIC_STATUS)
    def test_counter_mismatch(self):
        c,e=self.phase_fixture();e["phases"][0]["runtime_numbers_exact"]=14
        with self.assertRaises(ValueError):audit.numeric_summary(c,e)
    def setter_fixture(self):
        c,e=self.phase_fixture()
        for m in c["materials"]:
            m["numbers"][0].update(source_type="Color",source_flags=0,source_range_bits=[])
        for p in e["phases"]:
            p["numbers"][0]["property_type"]="Color"
            p["numbers"][0]["typed_bits"][0]+=1
            p["setter_rows"]=[]
            for r in p["numbers"]:
                r.update(shader_flags=0,range_bits=[])
                if r["material_index"]>1:continue
                bits=c["materials"][r["material_index"]]["numbers"][0]["source_bits"]
                p["setter_rows"].append(dict(material_index=r["material_index"],number_index=0,
                    clone_initial=r["typed_bits"].copy(),clone_after_set=bits.copy(),fresh_after_set=bits.copy(),
                    original_after=r["typed_bits"].copy(),clone_after_restore=r["typed_bits"].copy(),
                    original_unchanged=True,clamp_bits=[],linear_bits=[0]*4,gamma_bits=[0]*4))
        return c,e
    def test_setter_diagnosis(self):
        c,e=self.setter_fixture();r=audit.setter_summary(c,e,audit.numeric_summary(c,e))
        self.assertEqual(r["status"],audit.CAUSAL_STATUS)
        self.assertEqual(r["setter_phase_counts"][0]["setter_outcomes"],{"clone_exact_fresh_exact":1})
        self.assertFalse(r["runtime_numeric_repair_verified"])
    def test_setter_missing_row(self):
        c,e=self.setter_fixture();e["phases"][1]["setter_rows"].pop()
        with self.assertRaises(ValueError):audit.setter_summary(c,e,audit.numeric_summary(c,e))
    def test_setter_mutation(self):
        c,e=self.setter_fixture();e["phases"][0]["setter_rows"][0]["original_unchanged"]=False
        with self.assertRaises(ValueError):audit.setter_summary(c,e,audit.numeric_summary(c,e))
    def test_setter_control_failure(self):
        c,e=self.setter_fixture();e["phases"][0]["setter_rows"][1]["fresh_after_set"][0]+=1
        with self.assertRaises(ValueError):audit.setter_summary(c,e,audit.numeric_summary(c,e))
    def test_setter_unstable(self):
        c,e=self.setter_fixture();e["phases"][1]["setter_rows"][0]["fresh_after_set"][0]+=1
        self.assertNotEqual(audit.setter_summary(c,e,audit.numeric_summary(c,e))["status"],audit.CAUSAL_STATUS)
    def test_safe_progress_allowlist(self):
        private={"run_id":"1","phase":"before","checkpoint":"setter_clone_write","failure_category":"ArgumentException",
                 "attempted_setters":2,"completed_setters":1,"phases":[{"name":"before","materials":1,
                 "numbers":[{"private_name":"SECRET","bits":[123]}],"setter_rows":[]}]}
        out=audit.safe_shared_progress(private,"1")
        self.assertEqual(out["checkpoint"],"setter_clone_write")
        self.assertEqual(out["phase_progress"][0]["numeric_rows"],1)
        self.assertNotIn("SECRET",str(out));self.assertNotIn("bits",str(out))
    def test_safe_progress_rejects_unbound(self):
        self.assertEqual(audit.safe_shared_progress({"run_id":"old"},"1"),{"receipt_state":"missing_or_unbound"})
    def test_safe_progress_unknown_and_bounds(self):
        out=audit.safe_shared_progress({"run_id":"1","phase":"private","checkpoint":"private","failure_category":"private",
            "attempted_setters":9999,"completed_setters":True},"1")
        self.assertEqual(out["phase"],"unknown");self.assertEqual(out["checkpoint"],"unknown")
        self.assertEqual(out["failure_category"],"unknown")
        self.assertIsNone(out["attempted_setters"]);self.assertIsNone(out["completed_setters"])
    def test_source_schema_counts(self):
        m=[{"numbers":[{"kind":"float","source_type":"Range"},{"kind":"float","source_type":"Texture"},
             {"kind":"color","source_type":"undeclared"},{"kind":"color","source_type":"Color"}]}]
        self.assertEqual(audit.source_saved_schema_census(m),{"compatible":2,"incompatible":1,"undeclared":1})
    def test_identity_progress_components(self):
        private={"run_id":"1","identity_observed":True,"identity_checkpoint":"identity_after_clone_write",
                 "identity_checks":7,"identity_yaml_exact":True,"identity_meta_exact":True,
                 "identity_keywords_exact":False,"identity_dirty_unchanged":"private"}
        out=audit.safe_shared_progress(private,"1")["identity"]
        self.assertEqual(out["checkpoint"],"identity_after_clone_write")
        self.assertEqual(out["checks"],7);self.assertTrue(out["yaml_exact"])
        self.assertFalse(out["keywords_exact"]);self.assertIsNone(out["dirty_unchanged"])
    def test_identity_progress_unobserved(self):
        self.assertEqual(audit.safe_shared_progress({"run_id":"1","identity_yaml_exact":True},"1")["identity"],{})
    def keyword_fixture(self):
        steps=[];n=1
        for p in (1,2):
            for op in audit.KEYWORD_OPERATIONS:
                add=int(p==1 and op=="keyword_serialized_slot" and n==1)
                steps.append(dict(pass_=p,operation=op,before_count=n,after_count=n+add,added=add,removed=0))
                steps[-1]["pass"]=steps[-1].pop("pass_");n+=add
        return [{"name":"before","keyword_reads":[dict(material_index=i,steps=deepcopy(steps),
            second_pass_slots_exact=True,second_pass_keywords_exact=True) for i in range(14)]}]
    def test_keyword_diagnosis_keeps_strict_failure(self):
        r=audit.keyword_read_summary(self.keyword_fixture(),complete=True)
        self.assertTrue(r["keyword_read_transitions_observed"])
        self.assertFalse(r["pre_read_keyword_identity_verified"])
        self.assertFalse(r["keyword_runtime_repair_verified"])
        self.assertEqual(r["keyword_read_phase_counts"][0]["changed_operations"],{"keyword_serialized_slot":14})
    def test_keyword_bad_delta(self):
        p=self.keyword_fixture();p[0]["keyword_reads"][0]["steps"][1]["added"]=9
        with self.assertRaises(ValueError):audit.keyword_read_summary(p,complete=True)
    def test_keyword_incomplete_second_pass(self):
        p=self.keyword_fixture();p[0]["keyword_reads"][0]["steps"].pop()
        with self.assertRaises(ValueError):audit.keyword_read_summary(p,complete=True)
    def test_keyword_partial_report(self):
        p=self.keyword_fixture();p[0]["keyword_reads"]=p[0]["keyword_reads"][:1]
        p[0]["keyword_reads"][0]["steps"]=p[0]["keyword_reads"][0]["steps"][:2]
        r=audit.keyword_read_summary(p,complete=False)
        self.assertFalse(r["keyword_read_diagnosis_complete"])
        self.assertEqual(r["keyword_read_phase_counts"][0]["counts"]["steps"],2)
    def color_fixture(self):
        c,e=self.setter_fixture()
        for p in e["phases"]:
            for s in p["setter_rows"]:
                r=p["numbers"][s["material_index"]]
                bits=c["materials"][s["material_index"]]["numbers"][0]["source_bits"]
                q=dict(original_vector=r["typed_bits"].copy(),clone_color_vector=bits.copy(),
                       fresh_color_vector=bits.copy(),vector_color=bits.copy(),vector_vector=bits.copy(),
                       color32_prediction=[0]*4)
                for k in ("clone_color","fresh_color","vector"):
                    q[k+"_saved_state"]="exact_entry";q[k+"_saved_bits"]=bits.copy()
                s["color_paths"]=[q]
        return c,e
    def test_color_path_and_ulp(self):
        c,e=self.color_fixture();r=audit.color_path_summary(c,e)
        self.assertEqual(r["status"],audit.COLOR_STATUS)
        self.assertEqual(r["color_path_phase_counts"][0]["rgb_ulp"],{"1_ulp":1,"exact":2})
        self.assertFalse(r["runtime_numeric_repair_verified"])
    def test_color_path_missing(self):
        c,e=self.color_fixture();e["phases"][0]["setter_rows"][0]["color_paths"]=[]
        with self.assertRaises(ValueError):audit.color_path_summary(c,e)
    def test_color_path_bad_saved(self):
        c,e=self.color_fixture();e["phases"][0]["setter_rows"][0]["color_paths"][0]["vector_saved_bits"]=[]
        with self.assertRaises(ValueError):audit.color_path_summary(c,e)
    def test_color_path_unstable(self):
        c,e=self.color_fixture();e["phases"][1]["setter_rows"][0]["color_paths"][0]["vector_color"][0]+=1
        self.assertNotEqual(audit.color_path_summary(c,e)["status"],audit.COLOR_STATUS)
    def test_ulp_signed_and_nonfinite(self):
        self.assertEqual(audit.ulp_bucket(0,-2**31),"signed_zero")
        self.assertEqual(audit.ulp_bucket(-1082130432,-1082130431),"1_ulp")
        self.assertEqual(audit.ulp_bucket(0,0x7f800000),"nonfinite")
    def test_color_path_list_schema(self):
        c,e=self.color_fixture();e["phases"][0]["setter_rows"][0]["color_paths"]=None
        with self.assertRaisesRegex(ValueError,"color_path_list_schema"):audit.color_path_summary(c,e)
    def test_color_path_duplicate(self):
        c,e=self.color_fixture();s=e["phases"][0]["setter_rows"][0];s["color_paths"]*=2
        with self.assertRaisesRegex(ValueError,"color_path_color_cardinality"):audit.color_path_summary(c,e)
    def test_noncolor_path_must_be_empty(self):
        c,e=self.color_fixture()
        for phase in e["phases"]:
            r=deepcopy(phase["numbers"][0]);r.update(material_index=0,number_index=1,property_type="Float")
            phase["numbers"].append(r)
            s=deepcopy(phase["setter_rows"][0]);s.update(number_index=1,color_paths=[])
            phase["setter_rows"].append(s)
        c["materials"][0]["numbers"].append({"source_bits":[0]})
        self.assertEqual(audit.color_path_summary(c,e)["color_path_phase_counts"][0]["counts"]["noncolor_empty_lists"],1)
        e["phases"][0]["setter_rows"][-1]["color_paths"]=[{}]
        with self.assertRaisesRegex(ValueError,"color_path_unexpected_noncolor"):audit.color_path_summary(c,e)
    def test_uniform_witness_schema_copy(self):
        original='Shader "Source" {\nProperties {\n_C ("C", Color) = (0,0,0,1)\n}\nSubShader {\nPass {}\n}\n}'
        result=audit.uniform_witness_shader(original,["_C"])
        self.assertIn('Properties {\n_C ("C", Color) = (0,0,0,1)\n}\n',result)
        self.assertEqual(result.count("HLSLPROGRAM"),2)
        self.assertIn("return _C;",result)
        self.assertNotIn('Shader "Source"',result)
    def test_uniform_witness_rejects_bad_name(self):
        original='Shader "Source" {\nProperties {\n_C ("C", Color) = (0,0,0,1)\n}\nSubShader {\nPass {}\n}\n}'
        with self.assertRaises(ValueError):audit.uniform_witness_shader(original,["_C;evil"])
    def test_gpu_control_rejects_invalid(self):
        c,e=self.color_fixture()
        for p in e["phases"]:
            for s in p["setter_rows"]:
                bits=c["materials"][s["material_index"]]["numbers"][0]["source_bits"]
                r=p["numbers"][s["material_index"]]
                s["color_paths"][0]["gpu"]=dict(schema_exact=True,saved_exact=True,all_pixels_equal=True,
                    source_getter_unchanged=True,saved_bits=bits,getter_bits=r["typed_bits"],pixel_bits=bits,
                    constant_bits=[0]*4,control_a=[0]*4,control_b=[0]*4)
        with self.assertRaisesRegex(ValueError,"gpu_control"):audit.gpu_color_summary(c,e)
    def test_shared_draw_image_schema(self):
        row={"sha":"1"*64,"visible":12,"nonfinite":0,"white_rgb":0,"magenta_rgb":0,"black_rgb":0,"other_rgb":12,"constant_visible_rgb":False}
        self.assertEqual(audit.shared_image_valid(row),row)
        for bad in (dict(row,visible=16385),dict(row,nonfinite=True),dict(row,sha="x"),dict(row,private="secret")):
            with self.assertRaises(ValueError):audit.shared_image_valid(bad)
    def test_shared_draw_view_population(self):
        row={"sha":"1"*64,"visible":12,"nonfinite":0,"white_rgb":0,"magenta_rgb":0,"black_rgb":0,"other_rgb":12,"constant_visible_rgb":False}
        self.assertEqual(len(audit.shared_views([row]*3)),3)
        with self.assertRaises(ValueError):audit.shared_views([row]*2)
    def test_shared_draw_controls_reject_clear_geometry(self):
        row={"sha":"1"*64,"visible":0,"nonfinite":0,"white_rgb":0,"magenta_rgb":0,"black_rgb":0,"other_rgb":0,"constant_visible_rgb":False}
        with self.assertRaisesRegex(ValueError,"shared_draw_geometry_control"):
            audit.material_draw_summary({},{"draw_clear":[row]*3,"draw_geometry_control":[row]*3})
    def test_safe_progress_lifetime(self):
        private={"run_id":"1","phase":"before","checkpoint":"numeric_default_getter",
            "scene_rebound":True,"default_material_created_after_calibration":True,
            "getter_defaults_alive":False,"getter_shader_same":False,"default_liveness_checks":4,
            "phases":[{"name":"before","materials":1,"numbers":[{}],"setter_rows":[],"material_draws":[]}]}
        r=audit.safe_shared_progress(private,"1")
        self.assertEqual(r["checkpoint"],"numeric_default_getter")
        self.assertEqual(r["lifetime"]["default_liveness_checks"],4)
        self.assertFalse(r["lifetime"]["getter_defaults_alive"])
        self.assertEqual(r["phase_progress"][0]["material_draws"],0)
    def test_safe_progress_lifetime_rejects_private_values(self):
        r=audit.safe_shared_progress({"run_id":"1","getter_defaults_alive":"private","default_liveness_checks":9999},"1")
        self.assertIsNone(r["lifetime"]["getter_defaults_alive"])
        self.assertIsNone(r["lifetime"]["default_liveness_checks"])
        self.assertNotIn("private",str(r))
    def test_shared_draw_rgb_conservation(self):
        row={"sha":"1"*64,"visible":5,"nonfinite":0,"white_rgb":2,"magenta_rgb":1,"black_rgb":0,"other_rgb":2,"constant_visible_rgb":False}
        self.assertEqual(audit.shared_image_valid(row),row)
        with self.assertRaisesRegex(ValueError,"shared_draw_image_schema"):
            audit.shared_image_valid(dict(row,other_rgb=3))
    def test_array_draw_control_payload_required(self):
        with self.assertRaisesRegex(ValueError,"array_draw_control_payload"):audit.array_direct_draw_summary({},{"array_control_payloads_verified":False})
    def test_array_draw_population_required(self):
        row={"sha":"1"*64,"visible":0,"nonfinite":0,"white_rgb":0,"magenta_rgb":0,"black_rgb":0,"other_rgb":0,"constant_visible_rgb":False}
        with self.assertRaisesRegex(ValueError,"array_draw_population"):
            audit.array_direct_draw_summary({},{"array_control_payloads_verified":True,"draw_clear":[row]*3,"draw_geometry_control":[row]*3,"phases":[{"name":"corrected","material_draws":[]}]})
    def test_route_sample_tap_reversible(self):
        body="Texture2DArray<float4> _Array; SamplerState sm; float4 gt_fs_main(float4 x:TEXCOORD0):SV_Target { float4 o=_Array.Sample(sm,x.xyz); return o; }"
        result,row=audit.route_sample_tap(body,"_Array",3)
        self.assertEqual(row,{"mask":3,"sites":1,"declaration":True})
        self.assertIn("GTSharedArrayCapture(_Array.Sample(sm,x.xyz))",result)
        self.assertIn("float4(4.0,1.0,gt_shared_array_hit,1.0)",result)
    def test_route_tap_absent(self):
        result,row=audit.route_sample_tap("float4 gt_fs_main(float4 x:TEXCOORD0):SV_Target { float4 o=x; return o; }","_Array",0)
        self.assertEqual(row["sites"],0)
        self.assertFalse(row["declaration"])
    def test_route_tap_rejects_undeclared_sample(self):
        body="float4 gt_fs_main(float4 x:TEXCOORD0):SV_Target { float4 o=_Array.Sample(sm,x.xyz); return o; }"
        with self.assertRaisesRegex(ValueError,"route_tap_declaration"):audit.route_sample_tap(body,"_Array",3)
    def test_route_tap_rejects_nonreversible_insert(self):
        with self.assertRaisesRegex(ValueError,"route_tap_edit_overlap"):audit.reversible_inserts("abc",[(1,"x"),(1,"y")])
    def alpha_fixture(self):
        image={"sha":"1"*64,"visible":12,"nonfinite":0,"white_rgb":0,"magenta_rgb":0,"black_rgb":0,"other_rgb":12,"constant_visible_rgb":False}
        view=dict(native_hit_pixels=12,zero_witness_pixels=12,one_witness_pixels=12,positive_pixels=12,
            natural_valid_pixels=12,natural_changed_pixels=0,natural_rgb_changed_pixels=0,natural_all_changed_pixels=0,
            opaque_valid_pixels=12,opaque_rgb_changed_pixels=0,encoded_alpha_valid_pixels=12,encoded_alpha_changed_pixels=0)
        c={"materials":[{"selected":True}]}
        a=dict(native_exact=True,restored_exact=True,keywords_stable=True,restored=[image]*3,views=[dict(view) for _ in range(3)])
        tap=dict(normal=[image]*3,views=[{"hit_pixels":12}]*3,alpha_causal=[a])
        e={"phases":[{"name":n,"material_draws":[{"baseline":[image]*3,"route_taps":[tap] if n=="corrected" else []}]} for n in ("before","corrected","restored")]}
        return c,e,a
    def test_alpha_intervention_shader_modes(self):
        body="Texture2DArray<float4> _Array; SamplerState sm; float4 gt_fs_main(float4 x:TEXCOORD0):SV_Target { float4 o=_Array.Sample(sm,x.xyz); return o; }"
        result,row=audit.route_sample_tap(body,"_Array",3)
        self.assertIn("v.a=(",result)
        self.assertIn("gt_shared_array_value.a,0.375,0.625,1.0",result)
        self.assertIn("float4(o.rgb,1.0)",result)
        self.assertIn("float4(o.a,0.375,0.625,1.0)",result)
        self.assertEqual(row["sites"],1)
    def test_alpha_causal_invariant(self):
        c,e,a=self.alpha_fixture()
        r=audit.alpha_causal_summary(c,e)
        self.assertEqual(r["selected_alpha_intervention_classification"],"NO_SAMPLE_ALPHA_EFFECT_IN_SELECTED_CALIBRATED_CONTEXT")
        self.assertEqual(r["selected_alpha_intervention_counts"]["positive_pixels"],36)
        self.assertFalse(r["original_shader_resource_contribution_verified"])
    def test_alpha_causal_natural_response(self):
        c,e,a=self.alpha_fixture()
        a["views"][0].update(natural_changed_pixels=3,natural_rgb_changed_pixels=2,natural_all_changed_pixels=3)
        self.assertEqual(audit.alpha_causal_summary(c,e)["selected_alpha_intervention_classification"],"SAMPLE_ALPHA_AFFECTS_ISOLATED_FRAMEBUFFER")
    def test_alpha_causal_instrumented_only(self):
        c,e,a=self.alpha_fixture()
        a["views"][1]["encoded_alpha_changed_pixels"]=4
        self.assertEqual(audit.alpha_causal_summary(c,e)["selected_alpha_intervention_classification"],"INSTRUMENTED_FRAGMENT_OUTPUT_SENSITIVE_NORMAL_FRAMEBUFFER_INVARIANT")
    def test_alpha_causal_missing_positive(self):
        c,e,a=self.alpha_fixture()
        a["views"][0].update(zero_witness_pixels=0,positive_pixels=0,natural_valid_pixels=0,opaque_valid_pixels=0,encoded_alpha_valid_pixels=0)
        self.assertEqual(audit.alpha_causal_summary(c,e)["selected_alpha_intervention_classification"],"INCONCLUSIVE_POSITIVE_OR_OUTPUT_COVERAGE")
    def test_alpha_causal_rejects_impossible_counts(self):
        c,e,a=self.alpha_fixture()
        a["views"][0]["natural_rgb_changed_pixels"]=1
        with self.assertRaisesRegex(ValueError,"alpha_causal_conservation"):
            audit.alpha_causal_summary(c,e)
    def test_alpha_causal_restore_required(self):
        c,e,a=self.alpha_fixture()
        a["restored_exact"]=False
        with self.assertRaisesRegex(ValueError,"alpha_causal_restore"):
            audit.alpha_causal_summary(c,e)
    def test_alpha_causal_unmatched_change(self):
        c,e,a=self.alpha_fixture()
        a["views"][0]["natural_all_changed_pixels"]=1
        self.assertEqual(audit.alpha_causal_summary(c,e)["selected_alpha_intervention_classification"],"INCONCLUSIVE_CHANGE_OUTSIDE_CALIBRATED_PIXELS")
if __name__=="__main__":unittest.main()
