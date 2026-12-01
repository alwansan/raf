import unittest,tempfile,json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tools.gt_distinct_rank_android_bundle import audit as a
from scripts.gt_runtime_keyword_contract import strict_bundle_route_key

def rows():
    return [dict(passType=m,variants=[dict(keywords=[f"K{i}_{j}"]) for j in range(n)])
            for i,(m,n) in enumerate(zip(a.MODES,a.COUNTS))]
class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(a.history()["native_saved_clones_exact"],42)
    def test_route_population(self):self.assertEqual([len(k) for k in a.route_sets(rows())],list(a.COUNTS))
    def test_duplicate_route(self):
        r=rows();r[0]["variants"][1]=r[0]["variants"][0]
        with self.assertRaisesRegex(ValueError,"route_population"):a.route_sets(r)
    def test_synthetic_route(self):
        r=rows();r[0]["variants"][0]["keywords"]=["GT_ORIGINAL_921_X"]
        with self.assertRaisesRegex(ValueError,"^original_runtime_keyword_set_invalid$"):a.route_sets(r)
    def test_wrong_mode(self):
        r=rows();r[0]["passType"]="Normal"
        with self.assertRaisesRegex(ValueError,"route_population"):a.route_sets(r)
    def test_strict_route_no_projection(self):
        with self.assertRaisesRegex(ValueError,"unmapped_exact_keyword_set"):
            strict_bundle_route_key(["K","EXTRA"],{"m_KeywordIndices":[0,1]},{frozenset(["K"])})
    def test_receipt_commitment(self):
        inputs=(b"shader",b"engine",b"source",b"bundle")
        r=dict(receiptSchemaVersion=2,unityVersion="2021.3.45f2",checkpoint="verified",failureType="",
               runId="1-1",passCount=4,registeredRoutes=33,errors=0,androidVulkanOnly=True,privateBundleCompiled=True,
               bundleBytes=len(inputs[-1]))
        for k,v in zip(("candidateSha256","engineRouteManifestSha256","sourceManifestSha256","bundleSha256"),inputs):
            r[k]=a.digest(v)
        a.check_receipt(r,*inputs,"1-1")
        for i in range(4):
            changed=list(inputs);changed[i]+=b"x"
            with self.assertRaisesRegex(ValueError,"editor_byte_commitment"):a.check_receipt(r,*changed,"1-1")
        with self.assertRaisesRegex(ValueError,"editor_final_receipt"):a.check_receipt(r,*inputs,"2-1")
    def test_no_original_in_assets_before_guard(self):
        c=(a.HERE/"Rank2BundleShaderValidation.cs").read_text()
        self.assertLess(c.index("editor-output-private"),c.index("File.Copy("))
        self.assertIn("BuildTarget.Android",c)
        self.assertIn("collection.Contains(variantEntry)",c)
        self.assertIn("Rank2BundleInputChangedDuringBuild",c)
    def test_source_route_binding(self):
        r=rows()
        source={"routes":[{"routes":[{"enabled":v["keywords"]} for v in row["variants"]]} for row in r]}
        b=a.bind(source,b"authored",r)
        self.assertEqual(b["candidate_sha256"],a.digest(b"authored"))
        self.assertEqual(b["source_manifest_sha256"],a.digest(a.packed(source)))
        wrong=rows();wrong[0]["variants"][0]["keywords"]=["Other"]
        with self.assertRaisesRegex(ValueError,"source_engine_route_mismatch"):a.bind(source,b"authored",wrong)
    def test_stage_entry_reaches_source_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=SimpleNamespace(private=root/"private",project=root/"project",original=root/"original",manifest=root/"manifest")
            out={}
            with patch.object(a.original,"load_original",side_effect=ValueError("authored_source_boundary")) as load:
                with self.assertRaisesRegex(ValueError,"^authored_source_boundary$"):a.stage(args,out)
                load.assert_called_once_with(args.original,args.manifest,private_slot_counts={})
            self.assertEqual(out["phase"],"source_shader_identity")
            self.assertFalse(args.private.exists())
            self.assertFalse(args.project.exists())
    def test_verify_requires_decoder(self):
        out={}
        with self.assertRaisesRegex(ValueError,"decoded_entrypoints_required"):
            a.verify(SimpleNamespace(decoder=None),out)
        self.assertEqual(out["phase"],"decoder_admission")
    def test_diagnostic_history(self):
        self.assertEqual(a.diagnostic_history()["source_candidate_sha256"],a.DIAGNOSTIC_SHA)
    def test_compiler_group_safe_and_exact_guard_line(self):
        shader=b"HLSLPROGRAM\n#error Unmapped_original_keyword_set\nENDHLSL\n"*4
        r={"compilerErrorGroups":["unmapped_original_keyword_set firstLine=5 count=1","PRIVATE_SECRET firstLine=1 count=2"]}
        proof=a.diagnostics.groups(r,shader)
        self.assertFalse(proof["compiler_group_schema_valid"])
        self.assertEqual(proof["compiler_groups"][0]["candidate_file_line_pass"],1)
        self.assertTrue(proof["compiler_groups"][0]["candidate_file_line_is_unmapped_guard"])
        self.assertNotIn("PRIVATE_SECRET",json.dumps(proof))
    def test_compiler_context_private_keywords_never_emitted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"editor.log").write_text("Shader error in 'PRIVATE_NAME': #error Unmapped_original_keyword_set\n"
                "Compiling Subshader: 0, Pass: <Unnamed Pass 1>, Vertex program with PRIVATE_KEY\n")
            src={"routes":[{"routes":[{"enabled":["PRIVATE_KEY"]}]} for _ in range(4)]}
            engine=[{frozenset(["PRIVATE_KEY"])} for _ in range(4)]
            proof=a.diagnostics.log_observations(root,src,engine)
            self.assertEqual(proof["shader_error_log_records"],{"unmapped_guard":1})
            self.assertEqual(proof["compiler_context_records"][0]["reported_pass_index"],1)
            self.assertEqual(proof["compiler_context_records"][0]["logged_keyword_set_relation"],"both")
            self.assertFalse(proof["compiler_context_proves_effective_macro_set"])
            self.assertNotIn("PRIVATE",json.dumps(proof))
    def test_unknown_pass_context_not_guessed(self):
        src={"routes":[{"routes":[]} for _ in range(4)]}
        result=a.diagnostics.context("Compiling Subshader: 0, Pass: PRIVATE_PASS, Fragment program with <no keywords>",src,[set()]*4)
        self.assertEqual(result,(-1,"fragment","unresolved"))
    def test_diagnostic_preserves_candidate_guard(self):
        src=(a.HERE/"audit.py").read_text()
        self.assertIn('need(digest(raw)==DIAGNOSTIC_SHA,"diagnostic_candidate_SHA_changed")',src)
        self.assertLess(src.index("out.update(diagnostics.observe"),src.index('need(child=="0","editor_child_exit")'))
        self.assertIn('"unmapped_original_keyword_set"',(a.HERE/"Rank2BundleShaderValidation.cs").read_text())
    def test_filter_history(self):
        self.assertEqual(a.filter_history()["compiler_groups"][0]["categories"],["unmapped_original_keyword_set"])
    def test_filter_pairs_exact_and_collision_rejected(self):
        r=rows()
        source=[{"routes":[{"enabled":v["keywords"]} for v in row["variants"]]} for row in r]
        p=a.compiler_filter.pairs(source,r)
        self.assertEqual(p[0]["variants"][0]["sourceKeywords"],p[0]["variants"][0]["engineKeywords"])
        source[0]["routes"][1]["enabled"]=source[0]["routes"][0]["enabled"]+source[0]["routes"][1]["enabled"]
        with self.assertRaisesRegex(ValueError,"filter_alias_collision|filter_source_engine_mapping"):
            # A separate engine key is the full key of a different source route.
            r[0]["variants"][0]["keywords"]=source[0]["routes"][1]["enabled"]
            a.compiler_filter.pairs(source,r)
    def test_filter_summary_requires_full_vertex_population(self):
        r={"compilerFilterConfigured":True,"compilerFilterRows":[dict(passIndex=i,stage="Vertex",inputCount=n+1,keptCount=n,rejectedCount=1,distinctRoutes=n) for i,n in enumerate(a.COUNTS)]}
        self.assertTrue(a.compiler_filter.summary(r)["compiler_filter_route_coverage_exact"])
        r["compilerFilterRows"][0]["distinctRoutes"]-=1
        self.assertFalse(a.compiler_filter.summary(r)["compiler_filter_route_coverage_exact"])
    def test_filter_summary_rejects_untrusted_fields(self):
        r={"compilerFilterConfigured":True,"compilerFilterRows":[dict(passIndex=0,stage="PRIVATE",inputCount=1,keptCount=0,rejectedCount=1,distinctRoutes=0)]}
        out=a.compiler_filter.summary(r)
        self.assertFalse(out["compiler_filter_rows_valid"])
        self.assertNotIn("PRIVATE",json.dumps(out))
    def test_filter_wiring_isolated(self):
        c=(a.HERE/"Rank2BundleCompilerFilter.cs").read_text()
        self.assertIn("shader!=target",c)
        self.assertIn("allowed[p].TryGetValue(key,out index)",c)
        self.assertIn("data.RemoveAt(j)",c)
        self.assertNotIn("SetShaderKeywords",c)
        d=(a.HERE/"Rank2BundleShaderValidation.cs").read_text()
        self.assertIn("Rank2BundleCompilerFilter.Begin",d)
        self.assertIn("Rank2BundleCompilerFilter.End()",d)
    def test_serialized_history(self):
        self.assertEqual(a.serialized_history()["compiler_filter_rejected_count"],24)
    def test_serialized_full_engine_and_unknown_are_distinct(self):
        c=a.serialized_census;names=["A","DIRECTIONAL","B"]
        full={frozenset(("A","DIRECTIONAL")):0};engine={frozenset(("A",)):0}
        self.assertEqual(c.row_keys(names,{"m_KeywordIndices":[0,1]},full,engine,set())[:2],("source_full_only",0))
        self.assertEqual(c.row_keys(names,{"m_KeywordIndices":[0]},full,engine,set())[:2],("engine_only",0))
        self.assertEqual(c.row_keys(names,{"m_KeywordIndices":[0,2]},full,engine,set())[:2],("neither",None))
    def test_serialized_scope_and_indices_rejected(self):
        c=a.serialized_census
        self.assertEqual(c.row_keys(["A"],{"m_KeywordIndices":[0],"m_LocalKeywordIndices":[0]}, {},{},set())[0],"unproved_scope")
        self.assertEqual(c.row_keys(["A"],{"m_KeywordIndices":[0,0]}, {},{},set())[0],"invalid_indices")
    def test_serialized_census_observes_real_and_stripped_rows_without_admission(self):
        c=a.serialized_census;rs=rows()
        source={"routes":[{"routes":[{"enabled":v["keywords"]} for v in row["variants"]]} for row in rs]}
        pairs=a.compiler_filter.pairs(source["routes"],rs)
        names=[v["keywords"][0] for row in rs for v in row["variants"]]+["PRIVATE_EXTRA"]
        source.update(keyword_names=names[:-1],keyword_flags=[0]*33)
        items=[];off=0
        for i,n in enumerate(a.COUNTS):
            vs=[{"m_KeywordIndices":[off+j],"m_BlobIndex":0} for j in range(n)]
            if i==0:vs+=[{"m_KeywordIndices":[33],"m_BlobIndex":4294967295},{"m_KeywordIndices":[33],"m_BlobIndex":0}]
            items.append({"progVertex":{"m_SubPrograms":vs},"progFragment":{"m_SubPrograms":[]}})
            off+=n
        parsed={"m_KeywordNames":names,"m_KeywordFlags":[0]*34,"m_SubShaders":[{"m_Passes":items}]}
        proof=c.observe(parsed,[(0,b"fixture")],source,pairs,None,decode=lambda blob,decoder:{0:{b"v"},4:{b"f"}})
        first=proof["serialized_census_rows"][0]
        self.assertEqual(first["key_relation_program_status"]["neither:sentinel_no_blob"],1)
        self.assertEqual(first["key_relation_program_status"]["neither:decoded_stage_present"],1)
        self.assertEqual(first["exact_engine_routes_with_stage"],8)
        self.assertFalse(proof["serialized_census_is_admission"])
        self.assertNotIn("PRIVATE_EXTRA",json.dumps(proof))
    def test_serialized_census_before_unchanged_strict_gate(self):
        src=(a.HERE/"audit.py").read_text()
        self.assertLess(src.index("out.update(serialized_census.observe"),src.index("proof=bundlecheck.verify_routes"))
        self.assertIn("serialized_keys,a.decoder,COUNTS,strict_engine=True",src)
        self.assertLess(src.index("serialized_admission.check_census(out)"),src.index("proof=bundlecheck.verify_routes"))
    def test_fixed_census_history(self):
        self.assertEqual(a.census_history()["serialized_census_distinct_blobs"],33)
    def fixed_fixture(self):
        rs=rows();source={"routes":[{"routes":[{"enabled":v["keywords"]+sorted(a.serialized_admission.FIXED[i])} for v in row["variants"]]} for i,row in enumerate(rs)]}
        return source,a.route_sets(rs),a.compiler_filter.pairs(source["routes"],rs)
    def test_fixed_expected_sets_exact_not_projection(self):
        source,engine,pairs=self.fixed_fixture()
        expected=a.serialized_admission.exact_serialized_keys(source,engine,pairs)
        self.assertEqual(expected[0],{frozenset(set(x)|{"DIRECTIONAL"}) for x in engine[0]})
        self.assertEqual(expected[1:],engine[1:])
        with self.assertRaisesRegex(ValueError,"unmapped_exact_keyword_set"):
            strict_bundle_route_key(["K0_0","DIRECTIONAL","PRIVATE_EXTRA"],{"m_KeywordIndices":[0,1,2]},expected[0])
    def test_fixed_key_missing_or_extra_rejected(self):
        source,engine,pairs=self.fixed_fixture()
        source["routes"][0]["routes"][0]["enabled"].remove("DIRECTIONAL")
        with self.assertRaisesRegex(ValueError,"serialized_fixed_route_contract"):
            a.serialized_admission.exact_serialized_keys(source,engine,pairs)
        source,engine,pairs=self.fixed_fixture()
        source["routes"][1]["routes"][0]["enabled"].append("PRIVATE_EXTRA")
        with self.assertRaisesRegex(ValueError,"serialized_fixed_route_contract"):
            a.serialized_admission.exact_serialized_keys(source,engine,pairs)
    def test_fixed_cross_route_alias_rejected(self):
        source,engine,pairs=self.fixed_fixture()
        pairs[0]["variants"][0]["engineKeywords"]=pairs[0]["variants"][1]["engineKeywords"]
        with self.assertRaisesRegex(ValueError,"serialized_fixed_route_contract"):
            a.serialized_admission.exact_serialized_keys(source,engine,pairs)
    def test_census_rejects_missing_fragment_extra_and_ambiguous_blob(self):
        import copy
        baseline=a.census_history()
        for field,value in (("exact_source_or_engine_routes_with_stage",7),
                            ("key_relations",{"source_full_only":23,"neither":1}),
                            ("exact_routes_with_multiple_blob_indices",1),
                            ("active_source_flag_mismatches",1),
                            ("key_relation_program_status",{"source_full_only:decoded_stage_present":23,"source_full_only:required_stage_absent":1})):
            r=copy.deepcopy(baseline);r["serialized_census_rows"][1][field]=value
            with self.assertRaisesRegex(ValueError,"serialized_fixed_route_census"):
                a.serialized_admission.check_census(r)
if __name__=="__main__":unittest.main()
