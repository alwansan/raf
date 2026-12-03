import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from scripts.gt_install_original_compute_resources import full_trace,layout_index,snapshot,select_plan,install,failure_code
class Controls(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        (self.root/"Assets/Old").mkdir(parents=True)
        (self.root/"Assets/Old/a.asset").write_bytes(b"a")
        (self.root/"Assets/Old/a.asset.meta").write_bytes(b"m")
        (self.root/"Assets/protected").write_bytes(b"p")
        self.c={1:"Folder/A"};self.p={1:"Old/a.asset"}
    def test_install(self):
        b=snapshot(self.root);p,d,c=select_plan(self.c,self.p,b)
        self.assertEqual(c,[0,0,0,0,0,1])
        self.assertEqual(install(self.root,b,p,d,lambda _:None),1)
        self.assertEqual((self.root/"Assets/Resources/Folder/A.asset").read_bytes(),b"a")
        self.assertEqual((self.root/"Assets/Resources/Folder/A.asset.meta").read_bytes(),b"m")
        self.assertEqual((self.root/"Assets/protected").read_bytes(),b"p")
    def test_rollback(self):
        b=snapshot(self.root);p,d,_=select_plan(self.c,self.p,b)
        def fail(_):raise ValueError("fixture")
        with self.assertRaises(ValueError):install(self.root,b,p,d,fail)
        self.assertEqual(snapshot(self.root),b)
    def test_existing_exact(self):
        b=snapshot(self.root);p,d,_=select_plan(self.c,self.p,b);install(self.root,b,p,d,lambda _:None)
        p,d,c=select_plan(self.c,{1:"Resources/Folder/A.asset"},snapshot(self.root))
        self.assertEqual((p,d,c),({},set(),[0,0,0,1,0,0]))
    def test_other_type_collision(self):
        (self.root/"Assets/Resources/Folder").mkdir(parents=True)
        (self.root/"Assets/Resources/Folder/A.png").write_bytes(b"p")
        with self.assertRaises(ValueError):select_plan(self.c,self.p,snapshot(self.root))
    def test_noncanonical_collision(self):
        (self.root/"Assets/Else/resources/Folder").mkdir(parents=True)
        (self.root/"Assets/Else/resources/Folder/a").write_bytes(b"p")
        with self.assertRaises(ValueError):select_plan(self.c,self.p,snapshot(self.root))
    def test_unicode_casefold_collision(self):
        self.c={1:"Folder/S"}
        (self.root/"Assets/Resources/Folder").mkdir(parents=True)
        (self.root/"Assets/Resources/Folder/\u017f.png").write_bytes(b"p")
        with self.assertRaises(ValueError):select_plan(self.c,self.p,snapshot(self.root))
    def test_folder_meta_collision(self):
        (self.root/"Assets/Resources.meta").write_bytes(b"p")
        with self.assertRaises(ValueError):select_plan(self.c,self.p,snapshot(self.root))
    def test_nested_ambiguous(self):
        x=layout_index(["Assets/Resources/Resources/A.asset"])
        self.assertTrue(x["a"][0][2])
    def trace(self):
        return {"schema_version":1,"export_instance":"a"*32,"objects":[{"class_id":72,"source":{"owner":"file","path_id":1},"exportable":True,"export":{"file_id":7200000,"guid":"b"*32,"type":2}}]}
    def test_trace_exact(self):
        g,n,c,f=full_trace(self.trace(),{("file",1):"a"})
        self.assertEqual((g,n,c,f),({("file",1):"b"*32},1,1,0))
    def test_trace_cross_class_collision(self):
        t=self.trace();t["objects"].append({"class_id":1,"export":{"guid":"b"*32}})
        with self.assertRaises(ValueError):full_trace(t,{("file",1):"a"})
    def test_trace_foreign_not_admitted(self):
        t=self.trace();t["objects"].append({"class_id":72,"source":{"owner":"other","path_id":2},"exportable":False})
        self.assertEqual(full_trace(t,{("file",1):"a"})[1:],(2,2,1))
    def test_trace_duplicate(self):
        t=self.trace();t["objects"].append(t["objects"][0])
        with self.assertRaises(ValueError):full_trace(t,{("file",1):"a"})
    def test_layout_counts_before_reject(self):
        (self.root/"Assets/Resources/Folder").mkdir(parents=True)
        (self.root/"Assets/Resources/Folder/A.png").write_bytes(b"p")
        seen=[]
        b=snapshot(self.root)
        with self.assertRaisesRegex(ValueError,"^layout_conflict$"):
            select_plan(self.c,self.p,b,seen.append)
        self.assertEqual(seen,[[0,0,1,0,0,0]])
        self.assertEqual(snapshot(self.root),b)
    def test_plan_parent_conflict(self):
        (self.root/"Assets/Resources").mkdir()
        (self.root/"Assets/Resources/Folder").write_bytes(b"p")
        seen=[]
        b=snapshot(self.root)
        with self.assertRaisesRegex(ValueError,"^parent_collision$"):
            select_plan(self.c,self.p,b,seen.append)
        self.assertEqual(seen,[[0,0,0,0,0,1]])
        self.assertEqual(snapshot(self.root),b)
    def test_orphan_meta_fixed_category(self):
        (self.root/"Assets/Resources.meta").write_bytes(b"p")
        with self.assertRaisesRegex(ValueError,"^folder_meta_collision$"):
            select_plan(self.c,self.p,snapshot(self.root))
    def test_snapshot_root_fixed_category(self):
        with self.assertRaisesRegex(ValueError,"^snapshot_root$"):
            snapshot(self.root/"missing")
    def test_snapshot_link_fixed_category(self):
        (self.root/"Assets/link").symlink_to(self.root/"Assets/Old/a.asset")
        with self.assertRaises(ValueError) as e:snapshot(self.root)
        self.assertEqual(failure_code(e.exception),"symlinked_original_or_stage")
    def test_exception_redaction(self):
        self.assertEqual(failure_code(ValueError("private path SECRET")),"other_value_error")
        self.assertEqual(failure_code(OSError("private path SECRET")),"os_error")
        self.assertEqual(failure_code(ValueError("parent_collision")),"parent_collision")
