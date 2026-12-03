import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import terrain_cohort_binary as b
import validate as v
RUN="1-1-"+"a"*40
G=["1234567890abcdef1234567890abcdef","abcd1234567890efabcd1234567890ef","9172836455abcdef9172836455abcdef"]
def setup(root,variant):
    phases=[]
    for j,(label,order) in enumerate(zip(v.LABELS,v.ORDERS,strict=True)):
        raw=bytes([j+1]);(root/(label+".terrain.bytes")).write_bytes(raw)
        p=dict(label=label,blob=label+".terrain.bytes",bytes=1,sha256=b.sha(raw),
            source_sha256=b.sha(b"empty" if j in (0,4) else raw),source_yaml_unchanged=True,meta_exact=True,
            public_before=2,public_after=2,public_reloaded=2)
        for k in v.DEPS:
            p["prototypes_dependency_"+k]=True
            p["sentinel_dependency_"+k]=j in (2,3) and (variant=="persisted" or (variant=="lost" and k=="import"))
        phases.append(p)
    r=dict(run_id=RUN,status="OBSERVED_AUTHORED_PRELOAD_SENTINEL_DIFFERENTIAL",phase="complete",failure_category="",
        private_guard=True,synthetic_only=True,rollback_attempted=True,rollback_bytes_exact=True,backend="Vulkan",
        unity_version="2021.3.45f2",terrain_id=15600000,terrain_guid="a"*32,texture_guids=G,phases=phases)
    r.update({k:False for k in v.FALSE})
    def read(raw,row):
        idx=raw[0]-1;ext=[SimpleNamespace(guid=b.encoded(g,"swap_nibbles"),type=3) for g in G]
        def p(i):return {"m_FileID":i+1,"m_PathID":2800000}
        db={"m_DetailPrototypes":[{"prototypeTexture":p(i)} for i in (0,1)]}
        if variant!="absent":
            db["m_PreloadTextureAtlasData"]=[p(i) for i in v.ORDERS[idx]] if variant=="persisted" else []
        return {"m_DetailDatabase":db},ext
    return r,read
class Test(unittest.TestCase):
    def check(self,variant,route):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);r,read=setup(p,variant);q=v.validate(r,RUN,p,read)
            self.assertEqual(q["route"],route);self.assertTrue(q["diagnostic_complete"])
            self.assertFalse(q["runtime_preload_semantics_proven"]);self.assertNotIn(G[0],str(q))
            return q
    def test_persisted(self):self.assertTrue(self.check("persisted","ordered_preload_persisted")["saved_preload_order_all"])
    def test_empty_at_import(self):self.assertFalse(self.check("empty","sentinel_not_observed_on_yaml_import_and_saved_empty")["saved_preload_order_all"])
    def test_dependency_loss(self):self.check("lost","sentinel_dependency_lost_by_save_or_reload")
    def test_absent_distinct_from_empty(self):
        q=self.check("absent","other_saved_preload_differential");self.assertEqual(q["phases"]["empty"]["saved_preload"]["state"],"field_absent")
    def test_bad_hash(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);r,read=setup(p,"empty");(p/"matched.terrain.bytes").write_bytes(b"bad")
            with self.assertRaises(ValueError):v.validate(r,RUN,p,read)
    def test_baseline_sentinel(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);r,read=setup(p,"empty");r["phases"][0]["sentinel_dependency_import"]=True
            with self.assertRaises(ValueError):v.validate(r,RUN,p,read)
    def test_no_changed_order(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);r,read=setup(p,"empty");r["phases"][3]["source_sha256"]=r["phases"][2]["source_sha256"]
            with self.assertRaises(ValueError):v.validate(r,RUN,p,read)
    def test_no_original_attestation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);r,read=setup(p,"empty");r["original_source_read"]=True
            with self.assertRaises(ValueError):v.validate(r,RUN,p,read)
if __name__=="__main__":unittest.main()
