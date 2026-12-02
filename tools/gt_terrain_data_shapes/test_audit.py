import json
import unittest
from types import SimpleNamespace as S
from tools.gt_terrain_data_shapes import audit as a

def ptr(f=0,p=0):
    return {"m_FileID":f,"m_PathID":p}

def obj(ident=1,name="TerrainData",cid=156,data=None,embedded=True,fail=False):
    def read(*,check_read):
        if not check_read:
            raise AssertionError("loose reader")
        if fail:
            raise ValueError("PRIVATE_SENTINEL /private/path/987654321")
        return {} if data is None else data
    return S(path_id=ident,type=S(name=name,value=cid),serialized_type=S(node=object() if embedded else None),read_typetree=read)

def env(table,version=a.EXPECTED_VERSION,refs=()):
    return S(file=S(objects=table,unity_version=version,externals=list(refs)))

class Controls(unittest.TestCase):
    def test_pinned_scope_and_budget(self):
        n,rows,_=a.selected_plan()
        self.assertEqual((len(rows),sum(n.values()),sum(p["bytes"] for p in rows.values())),(32,33,233248736))
        self.assertTrue(all(p["kind"]=="plain" for p in rows.values()))
    def test_strict_decode_and_shapes(self):
        d={"m_Heightmap":{"m_Heights":[1,2],"m_Resolution":33,"m_Scale":{"x":1.0}},
           "m_SplatDatabase":{"m_AlphamapTextures":[],"m_TerrainLayers":ptr()},
           "m_DetailDatabase":{}}
        x=a.inspect(env({1:obj(data=d)}),{})
        self.assertEqual(x["counts"]["strict_decoded"],1)
        self.assertEqual(x["field_shapes"]["m_Heightmap.m_Heights"],{"array_nonempty":1})
        self.assertEqual(x["field_shapes"]["m_SplatDatabase.m_AlphamapTextures"],{"array_empty":1})
        self.assertEqual(x["field_shapes"]["m_SplatDatabase.m_TerrainLayers"],{"exact_null":1})
        self.assertEqual(x["schema_origin"],{"embedded_node_present":1})
    def test_absent_and_parent_states(self):
        for d,state in [({},"parent_absent"),({"m_Heightmap":{}},"absent"),({"m_Heightmap":0},"parent_shape_unknown")]:
            x=a.inspect(env({1:obj(data=d)}),{})
            self.assertEqual(x["field_shapes"]["m_Heightmap.m_Heights"],{state:1})
    def test_unknown_version_stops_before_read(self):
        x=a.inspect(env({1:obj(fail=True)},version="unknown-private-version"),{})
        self.assertEqual(x["counts"]["version_unadmitted"],1)
        self.assertNotIn("strict_decoded",x["counts"])
        self.assertNotIn("unknown-private-version",json.dumps(x))
    def test_inconsistent_header(self):
        x=a.inspect(env({1:obj(cid=21),2:obj(ident=3)}),{})
        self.assertEqual(x["counts"]["header_identity_unproven"],2)
        self.assertNotIn("strict_decoded",x["counts"])
    def test_no_exception_or_data_leak(self):
        x=a.inspect(env({1:obj(fail=True),2:obj(ident=2,data={"m_TreeDatabase":"PRIVATE_SENTINEL","PRIVATE_FIELD":123})}),{})
        self.assertEqual(x["counts"]["strict_decode_unresolved"],1)
        self.assertNotIn("PRIVATE",json.dumps(x))
        self.assertNotIn("987654321",json.dumps(x))
        self.assertEqual(x["field_shapes"]["m_TreeDatabase"],{"string":1})
    def test_fallback_schema_not_claimed_exact(self):
        x=a.inspect(env({1:obj(embedded=False)}),{})
        self.assertEqual(x["schema_origin"],{"reader_schema_provenance_unconfirmed":1})
    def test_pointer_classification_no_target_guess(self):
        table={7:obj(ident=7)}
        e=env(table,refs=[S(path="sharedassets1.assets"),S(path="private\nsecret"),S(path="outside.assets")])
        cat={"sharedassets1.assets":{}}
        for p,s in [(ptr(),"exact_null"),(ptr(1,0),"pointer_schema_unknown"),
                    (ptr(True,7),"pointer_schema_unknown"),(ptr(0,7),"local_header_identity_observed"),
                    (ptr(0,8),"local_header_identity_unproven"),(ptr(1,7),"external_catalog_candidate"),
                    (ptr(2,7),"external_path_schema_unknown"),(ptr(3,7),"external_provider_outside_catalog"),
                    (ptr(4,7),"external_slot_unknown")]:
            self.assertEqual(a.shape(p,table,e,cat),s)
    def test_nonfinite_and_boolean_not_integer(self):
        e=env({})
        self.assertEqual(a.shape(float("nan"),{},e,{}),"nonfinite_float")
        self.assertEqual(a.shape(True,{},e,{}),"boolean")
    def test_distribution_not_bijection(self):
        results={}
        expected={}
        for i in range(32):
            name=f"synthetic{i}"
            n=2 if i==0 else 1
            expected[name]=n
            row=a.inspect(env({k:obj(ident=k) for k in range(1,n+1)}),{})
            results[name]=dict(row,status="OBSERVED",source_verified=True,source_unchanged=True)
        x=a.summarize(results,expected)
        self.assertEqual(x["status"],a.PASS)
        self.assertFalse(x["individual_scene_to_target_bijection_proven"])
        self.assertFalse(x["terrain_data_payload_verified"])
        expected["synthetic0"],expected["synthetic1"]=1,2
        self.assertNotEqual(a.summarize(results,expected)["status"],a.PASS)
    def test_incomplete_provider_cannot_pass(self):
        x=a.summarize({"synthetic":{"status":"INCONCLUSIVE","source_verified":False}},{"synthetic":1})
        self.assertNotEqual(x["status"],a.PASS)
        self.assertFalse(x["production_integration"])
