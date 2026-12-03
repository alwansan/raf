import unittest
from scripts.gt_nonfft_resource_error_link import check_resource,summarize

def diag(exact=False,mask=0,state=3):
    return dict(apiState=state,errors=int(bool(mask)),warnings=0,other=0,errorMask=mask,workgroupExact=exact)

def resource(link=False,unlinked=False):
    return dict(declared=[0,1,0,1,1,0,0,0],linkedByClass=[0,0,0,int(link),0,0,0,0],
        ambiguousNames=0,registerLines=0,unclassifiedRegisterLines=0,linkedErrors=int(link),unlinkedErrors=int(unlinked),multiClassErrors=0)

def fixture():
    d=dict(runId="r",positive=diag(True),negative=diag(False,1),rows=[diag(False,1),diag(True),diag(False,2),diag(False,2),diag(False,128),diag(False,128)])
    b=dict(pairs=3,pair_counts=[0,0,1,2],pair_category_order=["both_exact","only_A_exact","only_B_exact","neither_exact"])
    r=dict(runId="r",lexicalSelfTest=True,positive=resource(),negative=resource(True),rows=[resource(True),resource(),resource(unlinked=True),resource(unlinked=True),resource(unlinked=True),resource(unlinked=True)])
    return r,d,b

class Controls(unittest.TestCase):
    def test_partition(self):
        r,d,b=fixture();v=summarize(r,d,b,"r")
        self.assertTrue(v["sampler_negative_name_link_observed"])
        self.assertEqual(v["groups"][1][1]["unlinked_errors"],2)
        self.assertEqual(v["groups"][0][1]["linked_by_class"][3],1)
    def test_negative_no_link(self):
        r,d,b=fixture();r["negative"]=resource(unlinked=True)
        self.assertFalse(summarize(r,d,b,"r")["sampler_negative_name_link_observed"])
    def test_bad_count(self):
        with self.assertRaises(ValueError):check_resource(resource(),diag(False,1))
    def test_undeclared_class(self):
        r=resource(True);r["declared"][3]=0
        with self.assertRaises(ValueError):check_resource(r,diag(False,1))
    def test_unknown_extra(self):
        r=resource();r["message"]="not permitted"
        with self.assertRaises(ValueError):check_resource(r,diag())
    def test_partial_api_excluded(self):
        r,d,b=fixture();d["rows"][3]["apiState"]=2
        v=summarize(r,d,b,"r")["groups"][1][1]
        self.assertEqual((v["rows"],v["complete_api"],v["errors"]),(2,1,1))
    def test_selftest_required(self):
        r,d,b=fixture();r["lexicalSelfTest"]=False
        with self.assertRaises(ValueError):summarize(r,d,b,"r")
