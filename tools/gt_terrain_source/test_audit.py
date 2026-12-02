import copy
import unittest
from types import SimpleNamespace as S
from tools.gt_terrain_source import audit as a

def ptr(f=0,p=0):
    return {"m_FileID":f,"m_PathID":p}

def obj(name,cid,ident,data):
    return S(type=S(name=name,value=cid),path_id=ident,read_typetree=lambda **kw:data)

def fixture():
    d={"m_GameObject":ptr(0,2),"m_TerrainData":ptr(1,-3),"m_MaterialTemplate":ptr(0,4)}
    env=S(file=S(objects={1:obj("Terrain",218,1,d),2:obj("GameObject",1,2,{"m_Component":[{"component":ptr(0,1)}]}),4:obj("Material",21,4,{})},externals=[S(path="sharedassets0.assets")]))
    target=S(file=S(objects={-3:obj("TerrainData",156,-3,{})},externals=[]))
    return env,target,d

class Controls(unittest.TestCase):
    def setUp(self):
        self.owners={"level0":{},"sharedassets0.assets":{}}
    def inspect(self,env,owner):
        return a.inspect(env,owner,self.owners)
    def test_exact_prior(self):
        a.require_prior()
    def test_same_owner_and_external(self):
        e,t,_=fixture()
        x=self.inspect(e,"level0")
        y=self.inspect(t,"sharedassets0.assets")
        i={"level0":x["headers"],"sharedassets0.assets":y["headers"]}
        self.assertEqual(x["counts"]["owner_reciprocal_local_gameobject"],1)
        self.assertEqual(a.resolve("m_TerrainData",x["entries"][0]["m_TerrainData"],i),("external_typed_header","sharedassets0.assets"))
        self.assertEqual(a.resolve("m_MaterialTemplate",x["entries"][0]["m_MaterialTemplate"],i),("local_typed_header","level0"))
    def test_provider_not_observed(self):
        e,_,_=fixture()
        x=self.inspect(e,"level0")
        self.assertEqual(a.resolve("m_TerrainData",x["entries"][0]["m_TerrainData"],{"level0":x["headers"]})[0],"provider_unobserved")
    def test_wrong_class_not_admitted(self):
        e,t,_=fixture()
        t.file.objects[-3]=obj("Texture2D",28,-3,{})
        x=self.inspect(e,"level0")
        y=self.inspect(t,"sharedassets0.assets")
        self.assertEqual(a.resolve("m_TerrainData",x["entries"][0]["m_TerrainData"],{"sharedassets0.assets":y["headers"]})[0],"target_class_or_identity_unproven")
    def test_null_absence_distinguished(self):
        e,_,d=fixture()
        del d["m_TerrainData"]
        d["m_MaterialTemplate"]=ptr()
        x=self.inspect(e,"level0")["entries"][0]
        self.assertEqual(x,{"m_TerrainData":("absent",None),"m_MaterialTemplate":("exact_null",None)})
    def test_external_path_not_leaked(self):
        e,_,_=fixture()
        e.file.externals[0].path="private\nsharedassets0.assets"
        self.assertEqual(self.inspect(e,"level0")["entries"][0]["m_TerrainData"],("external_path_schema_unknown",None))
    def test_target_header_disagreement(self):
        _,t,_=fixture()
        t.file.objects[-3]=obj("TerrainData",21,-3,{})
        x=self.inspect(t,"sharedassets0.assets")
        self.assertGreater(x["counts"]["target_header_identity_unproven"],0)
        self.assertEqual(x["headers"][("TerrainData",156)],set())
    def test_duplicate_owner_backlink(self):
        e,_,_=fixture()
        e.file.objects[2]=obj("GameObject",1,2,{"m_Component":[{"component":ptr(0,1)}]*2})
        self.assertEqual(self.inspect(e,"level0")["counts"]["owner_reciprocal_missing_or_duplicate"],1)
    def test_partial_not_complete(self):
        e,t,_=fixture()
        rows={k:{"status":"OBSERVED","source_verified":True,"source_unchanged":True} for k in self.owners}
        p={k:self.inspect(v,k) for k,v in zip(self.owners,(e,t))}
        report=a.summarize(rows,p,self.owners)
        self.assertNotEqual(report["status"],a.PASS)
        self.assertFalse(report["terrain_data_payload_verified"])
        self.assertEqual(report["field_states"]["m_TerrainData"],{"external_typed_header":1})
