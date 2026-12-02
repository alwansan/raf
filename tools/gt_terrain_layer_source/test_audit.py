import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as S
from tools.gt_terrain_layer_source import audit as a

def ptr(f=0,p=0): return {"m_FileID":f,"m_PathID":p}
def obj(i,name,cid,data=None,fail=False):
    def read(*,check_read):
        if not check_read or fail: raise ValueError("PRIVATE_SENTINEL /private/987654321")
        return {} if data is None else data
    return S(path_id=i,type=S(name=name,value=cid),read_typetree=read)
def env(t,refs=(),version=a.dep.shapes.EXPECTED_VERSION):
    return S(file=S(objects=t,externals=[S(path=x) for x in refs],unity_version=version))

class Controls(unittest.TestCase):
    def test_plan(self):
        rows,_=a.plan()
        self.assertEqual(set(rows),set(a.EXPECTED))
        self.assertEqual(sum(v["bytes"] for v in rows.values()),70931880)
    def test_schema(self):
        q={"status":"EXACT_VERSION_PUBLIC_TERRAINLAYER_SCHEMA_OBSERVED",
           "version":a.dep.shapes.EXPECTED_VERSION,"native_class":a.LAYER[1],
           "public_synthetic_only":True,"manual_controls_passed":True,
           "known_pointer_and_absence_controls_passed":True,"original_source_read_by_schema_program":False,
           "release":{k:"texture2d_default_null_pointer" for k in a.FIELDS},
           "actual_export":False,"production_integration":False,"XAPK":False}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"schema.json";p.write_text(json.dumps(q))
            a.schema_check(p)
            q["release"]["m_NormalMapTexture"]="absent"
            p.write_text(json.dumps(q))
            with self.assertRaises(Exception): a.schema_check(p)
    def test_resolution_and_absence(self):
        cat={"one":{},"two":{},"three":{}}
        d={"m_DiffuseTexture":ptr(0,2),"m_NormalMapTexture":ptr(1,4),"m_MaskMapTexture":ptr()}
        x=a.inspect(env({1:obj(1,*a.LAYER,d),2:obj(2,*a.TEXTURE)},["two"]),"one",cat)
        y=a.inspect(env({4:obj(4,*a.TEXTURE)}),"two",cat)
        idx={"one":x["headers"],"two":y["headers"]}
        self.assertEqual([a.resolve(x["candidates"][k][0],idx)[0] for k in a.FIELDS],
                         ["local_typed_header","external_typed_header","exact_null"])
        self.assertEqual(a.resolve(("external_candidate",("three",4)),idx),("provider_not_observed","three"))
        self.assertEqual(a.resolve(("external_candidate",("two",7)),idx)[0],"target_class_or_identity_unproven")
        z=a.inspect(env({1:obj(1,*a.LAYER,{})}),"one",cat)
        self.assertEqual(z["candidates"]["m_DiffuseTexture"],[("absent",None)])
    def test_invalid_header_and_version(self):
        x=a.inspect(env({1:obj(2,*a.LAYER),3:obj(3,"Texture2D",21)}),"one",{"one":{}})
        self.assertEqual(x["counts"]["header_identity_unproven"],1)
        self.assertEqual(x["counts"]["texture_header_identity_unproven"],1)
        with self.assertRaises(Exception): a.inspect(env({},version="unknown"),"one",{})
    def test_no_exception_leak(self):
        x=a.inspect(env({1:obj(1,*a.LAYER,fail=True)}),"one",{"one":{}})
        r=a.summarize({"one":{"status":"OBSERVED","source_verified":True,"source_unchanged":True}},
                      {"one":x},{"one":1})
        self.assertEqual(r["counts"]["strict_decode_unresolved"],1)
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertNotIn("987654321",json.dumps(r))
        self.assertNotEqual(r["status"],a.PASS)
    def test_complete_observation_not_closure(self):
        results={};private={}
        for owner,n in a.EXPECTED.items():
            private[owner]=a.inspect(env({i:obj(i,*a.LAYER,{k:ptr(1,99) for k in a.FIELDS})
                                         for i in range(1,n+1)},["extra"] ),
                                      owner,{"extra":{}})
            results[owner]={"status":"OBSERVED","source_verified":True,"source_unchanged":True}
        r=a.summarize(results,private,a.EXPECTED)
        self.assertEqual(r["status"],a.PASS)
        self.assertEqual(r["unobserved_catalog_provider_candidate_counts"],{"extra":75})
        self.assertFalse(r["full_dependency_closure_proven"])
        self.assertNotIn("candidates",json.dumps(r))
