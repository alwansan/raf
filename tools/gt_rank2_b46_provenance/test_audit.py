"""Authored controls: trace classes, alias rejection, and actual B46 parser join."""
import unittest,tempfile
from pathlib import Path
from collections import Counter
from tools.gt_rank2_b46_provenance import audit as a
from tools.gt_rank2_b46_missing_guid.test_census import material,pp,G,H,I,M,N
from tools.gt_rank2_b46_missing_guid import census
from tools.gt_rank2_b46_provenance import stage

def row(g=G,cls=28,ex=True,pid=1,fid=2800000,kind=2):
    return dict(class_id=cls,source=dict(owner="authored.assets",path_id=pid),
                export=dict(file_id=fid,guid=g,type=kind),exportable=ex,collection_type="Authored")

def traces(rows):
    common=dict(schema_version=1,export_instance="1"*32)
    w=dict(common,objects=[row(M,21,True,99,2100000,3),*rows])
    b=dict(common,objects=[{k:v for k,v in r.items() if k not in ("exportable","collection_type")} for r in rows if r["class_id"]==28 and r["exportable"]])
    return w,b

class Controls(unittest.TestCase):
    def test_categories(self):
        w,b=traces([row(),row(H,187,False,2,18700000,3)])
        ptr,guid,_=a.trace_indexes(w,b)
        self.assertEqual(a.category((2800000,G,2),ptr,guid)[0],"exportable_texture2d")
        self.assertEqual(a.category((18700000,H,3),ptr,guid)[0],"nonexportable_other_texture")
        self.assertEqual(a.category((2800000,H,2),ptr,guid)[0],"same_guid_different_pointer")
        self.assertEqual(a.category((2800000,I,2),ptr,guid)[0],"no_texture_trace")
    def test_nonexportable_texture2d(self):
        w,b=traces([row(),row(H,28,False,2)])
        ptr,guid,_=a.trace_indexes(w,b)
        self.assertEqual(a.category((2800000,H,2),ptr,guid)[0],"nonexportable_texture2d")
    def test_alias_never_unique(self):
        w,b=traces([row(),row(G,28,False,2)])
        ptr,guid,_=a.trace_indexes(w,b)
        self.assertEqual(a.category((2800000,G,2),ptr,guid),("ambiguous_exact_trace",None))
    def test_b02_drift_fails(self):
        w,b=traces([row()])
        b["objects"][0]=row(H)
        with self.assertRaisesRegex(ValueError,"b02_exportable_28_drift"):a.trace_indexes(w,b)
    def test_different_export_fails(self):
        w,b=traces([row()])
        b["export_instance"]="2"*32
        with self.assertRaises(ValueError):a.trace_indexes(w,b)
    def test_actual_b46_missing_slots_join(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/"Assets").mkdir()
            material(root/"Assets/a.mat",M,[pp(G),pp(G),pp(H)])
            missing=census.census(root,set())
            w,b=traces([row()])
            ptr,guid,mats=a.trace_indexes(w,b)
            class Source:
                def obj(self,key,cls):
                    raise ValueError("not authenticated")
            result,candidates=a.classify(missing,ptr,guid,mats,root,Source())
            self.assertEqual(result["target_classes"],{"exportable_texture2d":1,"no_texture_trace":1})
            self.assertEqual(result["slot_classes"],{"exportable_texture2d":2,"no_texture_trace":1})
            self.assertEqual(candidates,[])
            self.assertEqual(a.material_slots(root,"Assets/a.mat")[0][2][0][1][0],(2800000,G,2))
    def test_stage_exact_reviewed_helper(self):
        text=stage.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        self.assertIn(stage.NEW,text)
        self.assertIn(stage.NEW_CLASSES,text)
        self.assertIn('if (asset.ClassID != 28)',text)
        self.assertIn('json.WriteBoolean("exportable", collection.Exportable);',text)

if __name__=="__main__":unittest.main()
