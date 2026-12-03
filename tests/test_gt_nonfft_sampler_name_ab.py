import unittest
from scripts.gt_nonfft_sampler_name_ab import paired_names,token_substitution,check_metrics,partition_result
class Controls(unittest.TestCase):
    def test_original_association(self):
        t=[{"bindPoint":7,"samplerBindPoint":2,"name":"Tex"}]
        d=[(2,0,7,1),(4,0,2,1)]
        j={"separate_images":[{"set":0,"binding":0,"name":"Tex"}],"separate_samplers":[{"set":0,"binding":1,"name":"old"}]}
        self.assertEqual(paired_names(t,d,j),({1:"samplerTex"},{"old":"samplerTex"}))
        j["separate_images"][0]["name"]="other"
        self.assertIsNone(paired_names(t,d,j))
    def test_only_sampler_tokens(self):
        self.assertTrue(token_substitution("old old2 old","new old2 new",{"old":"new"}))
        self.assertFalse(token_substitution("old old2","new new2",{"old":"new"}))
        self.assertFalse(token_substitution("old","new",{"old":"new","absent":"x"}))
    def test_metrics(self):
        m=dict(sampler_declarations=[3,4],sampler_programs=[2,2],admission_counts=[[0,0,2],[1,0,1]],changed_samplers=[3,1])
        self.assertEqual(check_metrics(m),3)
        m["changed_samplers"]=[1,1]
        with self.assertRaises(ValueError):check_metrics(m)
    def test_pair_partition(self):
        r=dict(runId="r",unityVersion="2021.3.45f2",phase="complete",guardVerified=True,vulkan=True,controlPass=True,targetsRemoved=True,dispatchExecuted=False,gamePlayerBuilt=False,deviceTested=False,admitted=6,imported=6,sourceUnchanged=6,pairs=3,bothExact=1,onlyA=0,onlyB=2,neitherExact=0)
        self.assertEqual(partition_result(r,3,"r"),[1,0,2,0])
        r["onlyA"]=1
        with self.assertRaises(ValueError):partition_result(r,3,"r")
