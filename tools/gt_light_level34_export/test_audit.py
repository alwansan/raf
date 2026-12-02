"""Authored multi-scene graph and trace partition controls."""
import unittest
from pathlib import Path
from tools.gt_light_level34_export import audit as a, stage_trace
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
    def test_complete_authored_model(self):
        spec=a.SPECS["level34"]
        model=a.source_model(cohort(spec),spec)
        self.assertEqual(sum(x["class"]==108 for x in model.values()),11)
        self.assertEqual(sum("trs" in x for x in model.values()),57)
    def test_wrong_source_population(self):
        spec=a.SPECS["level34"]
        with self.assertRaises(same.Rejected):
            a.source_model(cohort(spec)[:-1],spec)
    def test_activation_and_scale_drift(self):
        spec=a.SPECS["level34"]
        data=cohort(spec);data[0].read_typetree()["m_IsActive"]=False
        with self.assertRaisesRegex(same.Rejected,"source_activation_population"):
            a.source_model(data,spec)
        data=cohort(spec);data[1].read_typetree()["m_LocalScale"]["x"]=1
        with self.assertRaisesRegex(same.Rejected,"source_activation_population"):
            a.source_model(data,spec)
    def test_trace_partition(self):
        groups=a.partition(trace([row("level34","ab"*16)]))
        self.assertEqual(set(groups),{"level34"})
        self.assertEqual(groups["level34"]["export_instance"],"cd"*16)
    def test_reject_missing_foreign_and_duplicate_trace(self):
        r=row("level34","ab"*16)
        for data in ([],[r,row("level35","ef"*16)],[r,r]):
            with self.subTest(size=len(data)),self.assertRaises(same.Rejected):
                a.partition(trace(data))
    def test_scope_restores_after_failure(self):
        old=same.SCENE
        with self.assertRaises(RuntimeError):
            with a.scope("level34"):
                self.assertEqual(same.SCENE,"level34")
                raise RuntimeError()
        self.assertEqual(same.SCENE,old)
    def test_exact_history_and_capture_scope(self):
        a.history()
        src=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        out=stage_trace.render(src).decode()
        self.assertEqual(out.count('asset.Collection.Name != "level34"'),1)
        self.assertNotIn('asset.Collection.Name != "level35"',out)
        self.assertEqual(out.count('json.WriteString("export_instance", exportInstance);'),3)
    def test_staging_pin_extent_and_type(self):
        self.assertEqual(len(a.PINS),6)
        self.assertEqual(sum(v[0] for v in a.PINS.values()),102089584)
        self.assertEqual(set(a.PARTS),{"part-00000","part-00001"})
        self.assertEqual(sum(v[0] for v in a.PARTS.values()),a.PINS[a.SPLIT][0])
        self.assertTrue(all(type(v[:2]) is tuple for v in a.PINS.values()))

if __name__=="__main__":
    unittest.main()
