"""Authored seven-chain cohort, not original scene objects."""
import unittest
from tools.gt_light_level6_same_export import audit as a, stage_trace
from tools.gt_light_same_export import audit as same
from tools.gt_original_light_hierarchy.test_audit import obj,p,comps,transform
from pathlib import Path

def cohort():
    rows=[]
    for k,n in enumerate((5,7,7,7,7,7,7)):
        base=100*(k+1)
        lid=base+50
        for j in range(n):
            go=base+2*j+1; tr=go+1
            gd={"m_IsActive":not (k<2 and j==0),"m_Component":comps(tr,*([lid] if j==0 else []))}
            td=transform(go,0 if j==n-1 else tr+2,[] if j==0 else [tr-2])
            if k==0 and j==0:
                td["m_LocalScale"]["x"]=2
            rows.extend([obj("GameObject",1,go,gd),obj("Transform",4,tr,td)])
        rows.append(obj("Light",108,lid,{"m_GameObject":p(base+1),"m_Enabled":1,"m_Type":1,"m_Color":dict(r=1,g=.5,b=.25,a=1),"m_Intensity":2,"m_Range":3}))
    return rows

class TestCohort(unittest.TestCase):
    def test_authored_population(self):
        model=a.source_model(cohort())
        self.assertEqual(len(model),101)
        self.assertEqual(sum(x["class"]==108 for x in model.values()),7)
        self.assertEqual(sum("trs" in x for x in model.values()),47)
        self.assertEqual(sum(x.get("active") is False for x in model.values()),2)
    def test_wrong_population(self):
        with self.assertRaises(same.Rejected):
            a.source_model(cohort()[:-1])
    def test_wrong_effective_activation(self):
        rows=cohort()
        rows[0].read_typetree()["m_IsActive"]=True
        with self.assertRaisesRegex(same.Rejected,"source_activation_population"):
            a.source_model(rows)
    def test_nonfinite_light_value(self):
        rows=cohort()
        next(x for x in rows if x.type.name=="Light").read_typetree()["m_Intensity"]=float("nan")
        with self.assertRaisesRegex(same.Rejected,"invalid_numeric"):
            a.source_model(rows)
    def test_scope_restores_on_error(self):
        old=(same.SCENE,same.PINS,same.source_model)
        with self.assertRaises(RuntimeError):
            with a.scope():
                self.assertEqual(same.SCENE,"level6")
                raise RuntimeError()
        self.assertEqual((same.SCENE,same.PINS,same.source_model),old)
    def test_history_and_exact_capture_filter(self):
        a.history()
        src=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        out=stage_trace.render(src).decode()
        self.assertEqual(out.count('asset.Collection.Name != "level6"'),1)
        self.assertEqual(out.count('json.WriteString("export_instance", exportInstance);'),3)

if __name__=="__main__":
    unittest.main()
