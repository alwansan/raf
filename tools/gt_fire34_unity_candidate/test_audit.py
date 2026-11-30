import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from tools.gt_fire34_unity_candidate.audit import prepare,verify,STATUS,CHECKPOINTS
from tools.gt_fire34_keyword_candidate.audit import STATUS as SOURCE_STATUS
def fake_source(a,out,*,admit_candidate):
    props=[{"m_Name":n,"m_Type":k,"m_DefTexture":{"m_TexDim":2 if k==4 else 0,"m_DefaultName":"white" if k==4 else ""},**{f"m_DefValue[{i}]":0 for i in range(4)}} for n,k in (("_AuthTex",4),("_AuthX",2),("_AuthY",2))]
    admit_candidate("authored shader",{"m_PropInfo":{"m_Props":props}},"_AuthTex","AUTH_SWITCH")
    out.update(status=SOURCE_STATUS,independent_vs_routed_spirv_exact_stages=4,validated_compiles=8)
class TestUnityCandidate(unittest.TestCase):
    def setup_fixture(self,root):
        editor=root/"editor.cs";editor.write_text("// authored")
        project=root/"gt-fire34-unity-project";private=root/"gt-fire34-unity-private"
        result=prepare(root/"original",root/"manifest",project,private,root/"safe.json","test-run",editor,recover=fake_source)
        return result,project,private
    def test_staging_keeps_shader_outside_assets(self):
        with tempfile.TemporaryDirectory() as d:
            result,project,private=self.setup_fixture(Path(d))
            self.assertTrue(result["private_candidate_outside_assets"])
            self.assertEqual(list((project/"Assets").rglob("*.shader")),[])
            self.assertEqual((private/"candidate.shader").read_text(),"authored shader")
    def evidence(self,private):
        (private/"editor-output-private").write_text("test-run\n")
        raw=dict(runId="test-run",importedSha=sha256(b"authored shader").hexdigest(),phase="complete",
                 unityVersionMatched=True,vulkan=True,shaderImported=True,shaderSupported=True,onePass=True,
                 keywordValid=True,keywordOverridable=True,warmupObserved=False,warmupDeferred=True,shaderHasError=False,
                 privateAssetRemoved=True,propertiesMatched=3,numericDefaultsMatched=2,textureDefaultsMatched=1,
                 keywordVariantsRegistered=2,keywordReadbackCases=2,shaderErrorCount=0)
        (private/"editor-exit-code").write_text("0\n")
        for i,phase in enumerate(CHECKPOINTS):
            (private/f"checkpoint-{i:02}.json").write_text(json.dumps(dict(raw,phase=phase)))
        (private/"editor-result.json").write_text(json.dumps(raw))
        return raw
    def test_pass_aggregate_only(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,private=self.setup_fixture(Path(d));self.evidence(private)
            result=verify(private,"test-run",0)
            self.assertEqual(result["status"],STATUS)
            self.assertNotIn("importedSha",result);self.assertNotIn("runId",result)
            self.assertFalse(result["original_game_runtime_verified"])
    def test_wrong_digest_and_failure_never_pass(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,private=self.setup_fixture(Path(d));raw=self.evidence(private)
            self.assertEqual(verify(private,"test-run",1)["status"],"INCONCLUSIVE")
            raw["importedSha"]="0"*64;(private/"editor-result.json").write_text(json.dumps(raw))
            self.assertEqual(verify(private,"test-run",0)["status"],"INCONCLUSIVE")
    def test_guard_and_deferred_warmup_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,private=self.setup_fixture(Path(d));raw=self.evidence(private)
            self.assertEqual(verify(private,"different-run",0)["status"],"INCONCLUSIVE")
            raw["warmupObserved"]=True;(private/"editor-result.json").write_text(json.dumps(raw))
            self.assertEqual(verify(private,"test-run",0)["status"],"INCONCLUSIVE")
    def test_native_crash_checkpoint_is_partial_not_pass(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,private=self.setup_fixture(Path(d));self.evidence(private)
            (private/"editor-result.json").unlink()
            (private/"editor-exit-code").write_text("139\n")
            for i in range(5,len(CHECKPOINTS)):(private/f"checkpoint-{i:02}.json").unlink()
            result=verify(private,"test-run",1)
            self.assertEqual(result["status"],"INCONCLUSIVE")
            self.assertEqual(result["last_checkpoint"],"before_import")
            self.assertEqual(result["checkpoint_count"],5)
            self.assertEqual(result["editor_process_exit_code"],139)
            self.assertEqual(result["failure_reason"],"editor_final_receipt_missing")
            self.assertNotIn("importedSha",result)
    def test_missing_guard_distinct_from_missing_editor_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,private=self.setup_fixture(Path(d));self.evidence(private)
            (private/"editor-output-private").unlink()
            result=verify(private,"test-run",1)
            self.assertEqual(result["failure_reason"],"guard_marker_missing")
            self.assertFalse(result["guard_marker_present"])
            self.assertTrue(result["editor_final_receipt_present"])
    def test_gap_and_stale_checkpoint_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,private=self.setup_fixture(Path(d));self.evidence(private)
            p=private/"checkpoint-05.json";p.unlink()
            self.assertEqual(verify(private,"test-run",0)["failure_reason"],"checkpoint_gap")
            raw=self.evidence(private)
            raw.update(runId="stale",phase=CHECKPOINTS[5]);p.write_text(json.dumps(raw))
            self.assertEqual(verify(private,"test-run",0)["failure_reason"],"checkpoint_identity")
