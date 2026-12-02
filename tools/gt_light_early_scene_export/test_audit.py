"""Authored multi-scene graph and trace partition controls."""
import unittest
from pathlib import Path
from tools.gt_light_early_scene_export import audit as a, stage_trace
from tools.gt_original_light_hierarchy.test_audit import obj,p,comps,transform
from tools.gt_light_same_export import audit as same

def cohort(spec):
    rows=[]
    n=0
    for depth,count in spec["depths"].items():
        for _ in range(count):
            base=100*(n+1);lid=base+90;length=int(depth)+1
            self_off=n<spec["activation"].get("enabled_inactive_self",0)
            ancestor_off=not self_off and n<(spec["activation"].get("enabled_inactive_self",0)+spec["activation"].get("enabled_inactive_ancestor",0))
            for j in range(length):
                go=base+2*j+1;tr=go+1
                gd={"m_IsActive":not ((self_off and j==0) or (ancestor_off and j==length-1)),
                    "m_Component":comps(tr,*([lid] if j==0 else []))}
                td=transform(go,0 if j==length-1 else tr+2,[] if j==0 else [tr-2])
                if n<spec["nonuniform"] and j==0:
                    td["m_LocalScale"]["x"]=2
                rows.extend([obj("GameObject",1,go,gd),obj("Transform",4,tr,td)])
            rows.append(obj("Light",108,lid,{"m_GameObject":p(base+1),"m_Enabled":1,"m_Type":1,
                        "m_Color":dict(r=1,g=.5,b=.25,a=1),"m_Intensity":2,"m_Range":3}))
            n+=1
    return rows

def row(owner,guid,fid=1):
    return {"source":{"owner":owner,"path_id":1},"export":{"guid":guid,"file_id":fid,"type":2},"class_id":108}

def trace(rows):
    return {"objects":rows,"schema_version":1,"export_instance":"cd"*16}

class Controls(unittest.TestCase):
    def test_both_complete_authored_models(self):
        for scene,spec in a.SPECS.items():
            with self.subTest(scene=scene):
                model=a.source_model(cohort(spec),spec)
                self.assertEqual(sum(x["class"]==108 for x in model.values()),spec["lights"])
                self.assertEqual(sum("trs" in x for x in model.values()),spec["visits"])
    def test_wrong_source_population(self):
        spec=a.SPECS["level0"]
        with self.assertRaises(same.Rejected):
            a.source_model(cohort(spec)[:-1],spec)
    def test_activation_drift(self):
        spec=a.SPECS["level0"];rows=cohort(spec)
        rows[0].read_typetree()["m_IsActive"]=False
        with self.assertRaisesRegex(same.Rejected,"source_activation_population"):
            a.source_model(rows,spec)
    def test_two_scene_source_ids_can_repeat(self):
        groups=a.partition(trace([row("level0","ab"*16),row("level1","ef"*16)]))
        self.assertEqual([len(x["objects"]) for x in groups.values()],[1,1])
        self.assertEqual(groups["level0"]["export_instance"],groups["level1"]["export_instance"])
    def test_cross_scene_collapsed_pointer(self):
        with self.assertRaisesRegex(same.Rejected,"cross_scene_collapsed"):
            a.partition(trace([row("level0","ab"*16),row("level1","ab"*16)]))
    def test_unknown_owner_or_missing_scene(self):
        for rows in ([row("level0","ab"*16)],[row("level0","ab"*16),row("level34","ef"*16)]):
            with self.assertRaises(same.Rejected):
                a.partition(trace(rows))
    def test_scene_scope_restored_on_failure(self):
        old=same.SCENE
        with self.assertRaises(RuntimeError):
            with a.scope("level1"):
                self.assertEqual(same.SCENE,"level1")
                raise RuntimeError()
        self.assertEqual(same.SCENE,old)
    def test_sparse_counter_history_contract(self):
        for key in ("serialized_light_and_hierarchy_inactive","owner_self_active_no",
                    "self_active_but_ancestor_inactive","nonuniform_scale_on_chain"):
            for data,expected,accepted in (
                ({},0,True),({key:0},0,True),({key:1},1,True),
                ({},1,False),({key:1},0,False),({key:False},0,False),
                ({key:True},1,False),({key:0.0},0,False),({key:"0"},0,False),
            ):
                with self.subTest(key=key,data=data,expected=expected):
                    self.assertIs(a.sparse_counter_matches(data,key,expected),accepted)
    def test_staging_pin_extent_and_type(self):
        self.assertEqual(len(a.PINS),8)
        self.assertEqual(sum(v[0] for v in a.PINS.values()),166335968)
        self.assertEqual(set(a.PARTS),{"part-00000","part-00001","part-00002"})
        self.assertEqual(sum(v[0] for v in a.PARTS.values()),a.PINS[a.SPLIT][0])
        self.assertTrue(all(type(v[:2]) is tuple for v in a.PINS.values()))
    def test_history_and_capture_scope(self):
        a.history()
        src=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        out=stage_trace.render(src).decode()
        self.assertEqual(out.count('asset.Collection.Name != "level0" && asset.Collection.Name != "level1"'),1)
        self.assertEqual(out.count('json.WriteString("export_instance", exportInstance);'),3)

if __name__=="__main__":
    unittest.main()
