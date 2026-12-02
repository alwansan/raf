import copy
import json
import unittest
from types import SimpleNamespace as S
from tools.gt_terrain_data_dependencies import audit as a

def ptr(f=0,p=0):
    return {"m_FileID":f,"m_PathID":p}

def obj(ident,name,cid,data=None,fail=False):
    def read(*,check_read):
        if not check_read or fail:
            raise ValueError("PRIVATE_SENTINEL /private/path/987654321")
        return {} if data is None else data
    return S(path_id=ident,type=S(name=name,value=cid),read_typetree=read)

def env(table,version=a.shapes.EXPECTED_VERSION,refs=()):
    return S(file=S(objects=table,unity_version=version,externals=[S(path=p) for p in refs]))

def data():
    return {"m_Heightmap":{"m_Resolution":2,"m_Heights":[0,1,2,3],"m_HolesLOD":[]},
            "m_SplatDatabase":{"m_TerrainLayers":[ptr(0,2),ptr(1,3),ptr(),ptr(0,8)],"m_AlphaTextures":[ptr(1,4)]},
            "m_DetailDatabase":{"m_TreeInstances":[],"m_TreePrototypes":[{}],"m_DetailPrototypes":[]}}

class Controls(unittest.TestCase):
    def test_pinned_prior_and_budget(self):
        n,rows,_=a.selected_plan()
        self.assertEqual((len(rows),sum(n.values()),sum(v["bytes"] for v in rows.values())),(32,33,233248736))
    def test_cardinality_and_integer_types(self):
        d=data()
        self.assertEqual(a.height_cardinality(d),"resolution_square_matches")
        d["m_Heightmap"]["m_Heights"].pop()
        self.assertEqual(a.height_cardinality(d),"resolution_square_mismatch")
        d["m_Heightmap"]["m_Heights"]=[True,1,2,3]
        self.assertEqual(a.height_cardinality(d),"sample_element_shape_unknown")
    def test_dimension_budget_and_no_alias_guess(self):
        d=data()
        d["m_Heightmap"]["m_Resolution"]=50000
        self.assertEqual(a.height_cardinality(d),"sample_budget_exceeded")
        d["m_Heightmap"]["m_Width"]=2
        self.assertEqual(a.height_cardinality(d),"explicit_dimensions_need_separate_contract")
        del d["m_Heightmap"]["m_Heights"]
        self.assertEqual(a.height_cardinality(d),"required_field_absent")
    def test_exact_fields_not_old_aliases(self):
        d=data()
        d["m_SplatDatabase"]={"m_AlphamapTextures":[ptr(0,1)]}
        x=a.inspect(env({1:obj(1,"TerrainData",156,d)}),"one",{"one":{}})
        self.assertEqual(x["dependency_list_states"]["m_AlphaTextures"],{"absent":1})
        self.assertEqual(x["detail_list_states"]["m_TreeInstances"],{"array_empty":1})
        self.assertEqual(x["detail_list_states"]["m_TreePrototypes"],{"array_nonempty":1})
        self.assertEqual(x["holes_lod_states"],{"reader_array_empty":1})
    def test_cross_owner_typed_resolution(self):
        cat={"one":{},"two":{},"three":{}}
        one=a.inspect(env({1:obj(1,"TerrainData",156,data()),2:obj(2,"TerrainLayer",1953259897),
                           8:obj(8,"Texture2D",28)},refs=["two"]),"one",cat)
        two=a.inspect(env({3:obj(3,"TerrainLayer",1953259897),4:obj(4,"Texture2D",28)}),"two",cat)
        idx={"one":one["headers"],"two":two["headers"]}
        self.assertEqual([a.resolve("m_TerrainLayers",v,idx) for v in one["candidates"]["m_TerrainLayers"]],
                         ["local_typed_header","external_typed_header","exact_null","target_class_or_identity_unproven"])
        self.assertEqual(a.resolve("m_AlphaTextures",one["candidates"]["m_AlphaTextures"][0],idx),"external_typed_header")
        self.assertEqual(a.resolve("m_AlphaTextures",("external_candidate",("three",4)),idx),"provider_not_observed")
    def test_pointer_unknown_and_outside_catalog(self):
        d=data()
        d["m_SplatDatabase"]["m_TerrainLayers"]=[ptr(True,2),ptr(1,4),ptr(2,4)]
        x=a.inspect(env({1:obj(1,"TerrainData",156,d)},refs=["outside.assets","private\nsecret"]),"one",{"one":{}})
        self.assertEqual([v[0] for v in x["candidates"]["m_TerrainLayers"]],
                         ["unknown_pointer_schema","external_provider_outside_scope","external_path_schema_unknown"])
    def test_dependency_header_disagreement(self):
        x=a.inspect(env({1:obj(1,"TerrainLayer",28)}),"one",{"one":{}})
        self.assertEqual(x["counts"]["dependency_header_identity_unproven"],2)
        self.assertTrue(all(not ids for ids in x["headers"].values()))
    def test_incomplete_report_no_identity_leak(self):
        x=a.inspect(env({1:obj(1,"TerrainData",156,fail=True)}),"one",{"one":{}})
        r=a.summarize({"one":{"status":"OBSERVED","source_verified":True,"source_unchanged":True}},{"one":x},{"one":1})
        self.assertEqual(r["counts"]["strict_decode_unresolved"],1)
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertNotIn("987654321",json.dumps(r))
        self.assertNotEqual(r["status"],a.PASS)
    def test_complete_observation_not_complete_geometry(self):
        private,results,expected={},{},{}
        for i in range(32):
            name="synthetic"+str(i)
            n=2 if i==0 else 1
            expected[name]=n
            d=data()
            d["m_Heightmap"]["m_Heights"]=[0]
            private[name]=a.inspect(env({j:obj(j,"TerrainData",156,d) for j in range(1,n+1)}),name,{name:{}})
            results[name]={"status":"OBSERVED","source_verified":True,"source_unchanged":True}
        r=a.summarize(results,private,expected)
        self.assertEqual(r["status"],a.PASS)
        self.assertEqual(r["height_cardinality"],{"resolution_square_mismatch":33})
        self.assertFalse(r["all_height_cardinalities_match"])
        self.assertFalse(r["full_dependency_closure_proven"])
        self.assertFalse(r["terrain_data_payload_verified"])
        self.assertNotIn("candidates",json.dumps(r))
    def test_version_gate(self):
        with self.assertRaises(Exception):
            a.inspect(env({},version="unknown"),"one",{"one":{}})
