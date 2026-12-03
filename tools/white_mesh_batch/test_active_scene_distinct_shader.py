"""Exact serialized route controls for a distinct source shader."""
import unittest
from tools.white_mesh_batch import active_scene_distinct_shader as r
class Controls(unittest.TestCase):
    def fixture(self):
        rows=[]
        for i,n in enumerate(r.COUNTS):
            rel=r.serialized_admission.RELATIONS[i]
            for stage in ("Vertex","Fragment"):
                rows.append(dict(pass_index=i,stage=stage,serialized_rows=n,key_relations={rel:n},
                    key_relation_program_status={rel+":decoded_stage_present":n},exact_source_or_engine_routes_with_stage=n,
                    exact_routes_with_multiple_module_digests=0,exact_routes_with_multiple_blob_indices=0,
                    active_source_flag_mismatches=0,active_non_source_keyword_names=0))
        return dict(serialized_census_complete=True,serialized_census_blob_decode_failures=0,serialized_census_rows=rows)
    def test_complete(self):r.checked_census(self.fixture())
    def test_missing_route(self):
        a=self.fixture();a["serialized_census_rows"][0]["exact_source_or_engine_routes_with_stage"]=7
        with self.assertRaisesRegex(ValueError,"serialized_exact_route_census"):r.checked_census(a)
    def test_ambiguous_module(self):
        a=self.fixture();a["serialized_census_rows"][0]["exact_routes_with_multiple_module_digests"]=1
        with self.assertRaisesRegex(ValueError,"serialized_exact_route_census"):r.checked_census(a)
    def test_extra_keyword(self):
        a=self.fixture();a["serialized_census_rows"][0]["active_non_source_keyword_names"]=1
        with self.assertRaisesRegex(ValueError,"serialized_exact_route_census"):r.checked_census(a)
    def test_failed_identity_history(self):r.history()
if __name__=="__main__":unittest.main()
