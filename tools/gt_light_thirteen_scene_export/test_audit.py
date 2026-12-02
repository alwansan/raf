"""Authored scene-cohort and cross-scene identity controls."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.gt_light_thirteen_scene_export import audit as a, stage_trace
from tools.gt_original_light_hierarchy.test_audit import obj,p,comps,transform
from tools.gt_light_same_export import audit as same

def cohort(spec):
    depth=int(next(iter(spec["depths"])))
    n=depth+1
    rows=[]
    for j in range(n):
        go=2*j+1; tr=go+1
        gd={"m_IsActive":True,"m_Component":comps(tr,*([99] if j==0 else []))}
        td=transform(go,0 if j==n-1 else tr+2,[] if j==0 else [tr-2])
        if spec["nonuniform"] and j==0:
            td["m_LocalScale"]["x"]=2
        rows.extend([obj("GameObject",1,go,gd),obj("Transform",4,tr,td)])
    rows.append(obj("Light",108,99,{"m_GameObject":p(1),"m_Enabled":1,"m_Type":1,
              "m_Color":dict(r=1,g=.5,b=.25,a=1),"m_Intensity":2,"m_Range":3}))
    return rows

def row(owner,guid,fid=1):
    return {"source":{"owner":owner,"path_id":1},"export":{"guid":guid,"file_id":fid,"type":2},"class_id":108}

def trace(rows):
    return {"objects":rows,"schema_version":1,"export_instance":"cd"*16}

def rows():
    return [row(s,format(i+1,"032x")) for i,s in enumerate(a.SPECS)]

class Controls(unittest.TestCase):
    def test_all_models(self):
        for scene,spec in a.SPECS.items():
            with self.subTest(scene=scene):
                m=a.source_model(cohort(spec),spec)
                self.assertEqual(sum(r["class"]==108 for r in m.values()),1)
                self.assertEqual(sum("trs" in r for r in m.values()),spec["visits"])
    def test_population_activation_and_scale(self):
        spec=a.SPECS["level25"]
        with self.assertRaises(same.Rejected):
            a.source_model(cohort(spec)[:-1],spec)
        data=cohort(spec);data[0].read_typetree()["m_IsActive"]=False
        with self.assertRaisesRegex(same.Rejected,"source_activation_population"):
            a.source_model(data,spec)
        data=cohort(spec);data[1].read_typetree()["m_LocalScale"]["x"]=1
        with self.assertRaisesRegex(same.Rejected,"source_activation_population"):
            a.source_model(data,spec)
    def test_all_trace_partitions(self):
        g=a.partition(trace(rows()))
        self.assertEqual(set(g),set(a.SPECS))
        self.assertTrue(all(len(x["objects"])==1 and x["export_instance"]=="cd"*16 for x in g.values()))
    def test_reject_missing_unexpected_and_collapsed(self):
        data=rows()
        with self.assertRaisesRegex(same.Rejected,"missing_trace_scene"):
            a.partition(trace(data[:-1]))
        with self.assertRaisesRegex(same.Rejected,"unexpected_trace_owner"):
            a.partition(trace(data+[row("level34","ab"*16)]))
        data[-1]["export"]=data[0]["export"]
        with self.assertRaisesRegex(same.Rejected,"cross_scene_collapsed"):
            a.partition(trace(data))
    def test_history_sparse_counts(self):
        for key in ('serialized_light_and_hierarchy_inactive', 'nonuniform_scale_on_chain'):
            for counts, expected, accepted in (
                ({}, 0, True), ({key: 0}, 0, True), ({key: 1}, 1, True),
                ({}, 1, False), ({key: 0}, 1, False), ({key: 1}, 0, False),
                ({key: -1}, 0, False), ({key: False}, 0, False),
                ({key: True}, 1, False), ({key: '0'}, 0, False),
                ({key: None}, 0, False), ({key: 0.0}, 0, False),
            ):
                with self.subTest(key=key, counts=counts, expected=expected):
                    self.assertIs(a.sparse_counter_matches(counts, key, expected), accepted)
    def test_stage_tuple_contract(self):
        # Use the actual shared stage implementation with synthetic bytes only.
        data=b"authored fixture only"
        digest=hashlib.sha256(data).hexdigest()
        pins={"fixture":[len(data),digest,"unused-synthetic-blob"]}
        expected=(len(data),digest)
        self.assertTrue(all(type(v) is tuple and v==tuple(a.PINS[k.removeprefix("Raft_Data/")][:2])
                            for k,v in a.stage_pins(a.PINS).items()))
        self.assertEqual(len(a.stage_pins(a.PINS)),34)
        self.assertEqual(sum(v[0] for v in a.stage_pins(a.PINS).values()),159292836)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"source"
            src=root/"Raft"/"Raft_Data"/"fixture"
            src.parent.mkdir(parents=True)
            src.write_bytes(data)
            (root/"RAFT_FILE_MANIFEST.tsv").write_text(
                "kind\tbytes\tsha256\tmode\trelative_path_under_Raft\n"
                f"plain\t{len(data)}\t{digest}\t100644\tRaft_Data/fixture\n",
                encoding="utf8")
            dest=Path(d)/"output"
            mapped=a.stage_pins(pins)
            self.assertEqual(mapped,{"Raft_Data/fixture":expected})
            self.assertEqual(a.stage(root,dest,mapped)["verified_bytes"],len(data))
            self.assertEqual((dest/"Raft_Data/fixture").read_bytes(),data)
            self.assertTrue(a.stage(root,dest,mapped)["owners"][0]["cache_hit"])
            src.write_bytes(b"authored fixture onlY")
            bad=Path(d)/"bad"
            with self.assertRaisesRegex(ValueError,"Reconstructed original SHA256 mismatch"):
                a.stage(root,bad,mapped)
            self.assertFalse((bad/"Raft_Data/fixture").exists())
    def test_history_and_capture_scope(self):
        a.history()
        self.assertEqual(len(a.SPECS),13)
        out=stage_trace.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        for s in a.SPECS:
            self.assertEqual(out.count('asset.Collection.Name != "'+s+'"'),1)
        self.assertNotIn('asset.Collection.Name != "level34"',out)
        self.assertEqual(out.count('json.WriteString("export_instance", exportInstance);'),3)

if __name__=="__main__":
    unittest.main()
