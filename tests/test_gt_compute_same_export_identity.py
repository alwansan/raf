import tempfile
import unittest
from pathlib import Path
from scripts.gt_compute_same_export_identity import audit,CATEGORIES,safe_failure
import json
K=("fixture.assets",1)
K2=("fixture.assets",2)
G="a"*32
H="b"*32
def row(k=K,g=G,kind=2,exportable=True):
    return {"class_id":72,"source":{"owner":k[0],"path_id":k[1]},"exportable":exportable,
            "export":{"file_id":7200000,"guid":g,"type":kind}}
class Controls(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.asset=self.root/"fixture.asset";self.make(self.asset,G)
        self.names={K:"Fixture"}
    def make(self,path,g,name="Fixture",classid=72):
        path.write_text(f"%YAML 1.1\n--- !u!{classid} &7200000\nComputeShader:\n  m_Name: {name}\n")
        Path(str(path)+".meta").write_text("fileFormatVersion: 2\nguid: "+g+"\n")
    def go(self,rows,diagnostic=False):
        return audit(self.root,{"schema_version":1,"export_instance":"a"*32,"objects":rows},self.names,diagnostic=diagnostic)
    def test_exact(self):
        self.assertEqual(self.go([row()])[K],CATEGORIES[10])
    def test_missing_duplicate_nonexportable_wrong(self):
        for rows,c in [([],0),([row(),row()],1),([row(exportable=False)],2),([row(kind=3)],3)]:
            self.assertEqual(self.go(rows)[K],CATEGORIES[c])
    def test_collision(self):
        self.names[K2]="Other"
        self.assertEqual(set(self.go([row(),row(K2)]).values()),{CATEGORIES[4]})
    def test_missing_meta(self):
        self.assertEqual(self.go([row(g=H)])[K],CATEGORIES[5])
    def test_duplicate_meta(self):
        self.make(self.root/"second.asset",G)
        self.assertEqual(self.go([row()])[K],CATEGORIES[6])
    def test_missing_asset(self):
        self.asset.unlink()
        self.assertEqual(self.go([row()])[K],CATEGORIES[7])
    def test_wrong_document(self):
        self.make(self.asset,G,classid=48)
        self.assertEqual(self.go([row()])[K],CATEGORIES[8])
    def test_wrong_name_and_quoted_name(self):
        self.make(self.asset,G,name="Other")
        self.assertEqual(self.go([row()])[K],CATEGORIES[9])
        self.make(self.asset,G,name='"Fixture"')
        self.assertEqual(self.go([row()])[K],CATEGORIES[10])
    def test_unknown_identity_rejected(self):
        with self.assertRaises(ValueError):self.go([row(K2)])
    def test_ambiguous_document(self):
        with self.asset.open("a") as f:f.write("--- !u!72 &1\nComputeShader:\n  m_Name: Fixture\n")
        self.assertEqual(self.go([row()])[K],CATEGORIES[8])
    def test_safe_failure_never_leaks_private_error_message(self):
        private="fixture-private/path"
        self.assertEqual(safe_failure(ValueError(private)),"other_private_value_error")
        self.assertEqual(safe_failure(FileNotFoundError(private)),"private_file_missing")
        self.assertEqual(safe_failure(KeyError(private)),"private_key_error")
        self.assertEqual(safe_failure(json.JSONDecodeError(private,"",0)),"private_json_decode_error")
        self.assertEqual(safe_failure(ValueError("source_name")),"source_name")
    def test_foreign_owner_and_unknown_path_remain_rejected(self):
        for k,code in [(("private.assets",2),"unexpected_class72_owner"),(K2,"unexpected_class72_path")]:
            with self.assertRaisesRegex(ValueError,"^"+code+"$"):
                self.go([row(k)])
    def test_foreign_partition_does_not_admit_alias(self):
        alias=("FIXTURE.ASSETS",1)
        results,extra=self.go([row(alias,g=H),row(("foreign.assets",1),g=H),row(K2,g=H),row(("another.assets",9),g=H)],True)
        self.assertEqual(results[K],CATEGORIES[0])
        self.assertEqual(extra["unadmitted_identity_classes"],[1,1,1,1])
        self.assertEqual(extra["trace_expected_identity_rows"],0)
        self.assertFalse(extra["strict_trace_population_pass"])
        self.assertFalse(extra["unadmitted_rows_accepted"])
        self.assertFalse(extra["migration_authorized"])
    def test_disjoint_foreign_guid_does_not_hide_known_identity(self):
        result,extra=self.go([row(),row(("foreign.assets",9),g=H)],True)
        self.assertEqual(result[K],CATEGORIES[10])
        self.assertEqual(extra["trace_class72_rows"],2)
        self.assertEqual(extra["candidate_guids_shared_with_unadmitted_rows"],0)
        self.assertFalse(extra["strict_trace_population_pass"])
    def test_foreign_wrong_type_guid_collision_still_blocks(self):
        result,extra=self.go([row(),row(("foreign.assets",9),kind=3,exportable=False)],True)
        self.assertEqual(result[K],CATEGORIES[4])
        self.assertEqual(extra["unadmitted_rows_sharing_candidate_guid"],1)
        self.assertEqual(extra["candidate_guids_shared_with_unadmitted_rows"],1)
    def test_clean_diagnostic_partition(self):
        result,extra=self.go([row()],True)
        self.assertEqual(result[K],CATEGORIES[10])
        self.assertEqual(extra["unadmitted_identity_classes"],[0]*4)
        self.assertTrue(extra["strict_trace_population_pass"])
        self.assertFalse(extra["migration_authorized"])
if __name__=="__main__":unittest.main()
