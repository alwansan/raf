import unittest
from pathlib import Path
from tools.gt_terrain_layer_same_export import audit as a

L=(a.OWNER,1)
T=(a.PROVIDER,2)
G="a"*32
H="b"*32
def row(cls,key,g,f):
    return {"class_id":cls,"source":{"owner":key[0],"path_id":key[1]},
            "export":{"guid":g,"file_id":f,"type":2}}
def trace(*rows):
    return {"schema_version":1,"export_instance":"c"*32,"objects":list(rows)}
def fixture():
    model={L:{"pointers":{a.FIELDS[0]:T,a.FIELDS[1]:None,a.FIELDS[2]:None},"scalars":{}}}
    t=trace(row(a.ext.layer.LAYER[1],L,G,17))
    t["nonexportable_terrain_layer_objects_skipped"]=0
    return model,t,trace(row(21,("synthetic",3),"d"*32,21)),trace(row(28,T,H,28))

class Controls(unittest.TestCase):
    def test_plan(self):
        rows,_=a.plan()
        self.assertEqual(sum(x["bytes"] for x in rows.values()),150866500)
        self.assertEqual(set(rows),{a.OWNER,a.PROVIDER})
    def test_trace_composition(self):
        path=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs")
        raw=path.read_bytes()
        s=a.render(raw).decode()
        self.assertIn("asset.ClassID != 1953259897",s)
        self.assertEqual(s.count("FileMode.CreateNew"),3)
        with self.assertRaises(Exception): a.render(raw+b" ")
    def test_same_instance(self):
        m,t,w,b=fixture()
        layers,tex=a.maps(m,t,w,b)
        self.assertEqual(layers[L],(G,17,2))
        self.assertEqual(tex[T],(H,28,2))
        b["export_instance"]="e"*32
        with self.assertRaises(Exception): a.maps(m,t,w,b)
    def test_missing_and_alias(self):
        m,t,w,b=fixture()
        b["objects"].append(row(28,("other",9),H,28))
        with self.assertRaises(Exception): a.maps(m,t,w,b)
        m,t,w,b=fixture()
        b["objects"]=[]
        with self.assertRaises(Exception): a.maps(m,t,w,b)
    def test_wrong_class_and_extra_layer(self):
        m,t,w,b=fixture()
        b["objects"][0]["class_id"]=21
        with self.assertRaises(Exception): a.maps(m,t,w,b)
        m,t,w,b=fixture()
        t["objects"].append(row(a.ext.layer.LAYER[1],(a.OWNER,3),"f"*32,3))
        with self.assertRaises(Exception): a.maps(m,t,w,b)
    def test_pointer_states(self):
        source={"f":T,"n":None};tex={T:(H,28,2)}
        ok=lambda p: None
        self.assertEqual(a.pointer_state(source,{"f":{"guid":H,"fileID":28,"type":2}},"f",tex,ok),"same_instance_pointer_equal")
        self.assertEqual(a.pointer_state(source,{"f":{"guid":G,"fileID":28,"type":2}},"f",tex,ok),"pointer_drift")
        self.assertEqual(a.pointer_state(source,{"n":{"fileID":0}},"n",tex,ok),"null_equal")
        self.assertEqual(a.pointer_state(source,{},"n",tex,ok),"export_field_absent")
        self.assertEqual(a.pointer_state(source,{"n":{"fileID":0,"guid":G,"type":2}},"n",tex,ok),"export_pointer_unproven")
        def missing(_): raise ValueError()
        self.assertEqual(a.pointer_state(source,{"f":{"guid":H,"fileID":28,"type":2}},"f",tex,missing),"export_texture_file_unproven")
    def test_scalar_strict(self):
        self.assertEqual(a.scalar_state({"k":0.5},{"k":0.5},"k"),"float32_equal")
        self.assertEqual(a.scalar_state({"k":0.5},{"k":0.6},"k"),"float32_drift")
        self.assertEqual(a.scalar_state({"k":0.0},{"k":-0.0},"k"),"float32_drift")
        self.assertEqual(a.scalar_state({"k":True},{"k":1},"k"),"scalar_shape_unproven")
        self.assertEqual(a.scalar_state({},{"k":0},"k"),"source_field_absent")
