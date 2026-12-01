import hashlib,io,unittest
from tools.gt_distinct_rank_provider_twentyfour import audit as a

class Controls(unittest.TestCase):
    def groups(self):
        return {"a.resS":list(range(3)),"b.resS":list(range(12)),"c.resS":list(range(24))}
    def records(self):
        return {"Raft_Data/"+k:("split",n,"a"*64) for k,n in zip(self.groups(),(95361248,538497440,a.SIZE))}
    def test_prior_receipt(self):
        self.assertEqual(a.history()["cumulative_new_source_payload_observations"],15)
    def test_only_twentyfour_selected(self):
        self.assertEqual(a.select(self.groups(),self.records(),467520)[0],"c.resS")
    def test_partition_drift(self):
        g=self.groups();g["c.resS"].pop()
        with self.assertRaisesRegex(ValueError,"provider_partition_drift"):a.select(g,self.records(),467520)
    def test_missing_provider(self):
        r=self.records();del r["Raft_Data/b.resS"]
        with self.assertRaisesRegex(ValueError,"provider_manifest"):a.select(self.groups(),r,467520)
    def test_budget(self):
        with self.assertRaisesRegex(ValueError,"isolated_provider_budget"):a.select(self.groups(),self.records(),a.CAP-a.SIZE+1)
    def test_capture_one_read_and_hash(self):
        raw=b"abcdefghijk";pin=(len(raw),hashlib.sha256(raw).hexdigest());calls=[]
        def opener(path):
            calls.append(path);return io.BytesIO(raw),len(raw)
        self.assertEqual(a.mip.capture("fixture",pin,[(0,1,4),(1,6,3)],opener=opener,chunk=2),{0:b"bcde",1:b"ghi"})
        self.assertEqual(calls,["fixture"])
        with self.assertRaisesRegex(ValueError,"provider_digest_mismatch"):
            a.mip.capture("fixture",(len(raw),"0"*64),[(0,1,4)],opener=opener,chunk=2)
    def test_outside_range(self):
        with self.assertRaisesRegex(ValueError,"range_outside_provider"):
            a.mip.capture("fixture",(8,"0"*64),[(0,7,2)])
    def test_bc3_chain(self):
        rows=a.mip.layout(8,8,4,12)
        raw=bytes(sum(x[3] for x in rows))
        obs=a.mip.observe(raw,rows,12)
        self.assertEqual((obs["mips"],obs["decoded_lower_mips"]),(4,3))
        with self.assertRaisesRegex(ValueError,"source_full_chain_extent_mismatch"):
            a.mip.observe(raw[:-1],rows,12)

if __name__=="__main__":unittest.main()
