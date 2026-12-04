import tempfile,unittest
from pathlib import Path
from scripts.gt_original_script_editor_projection import assembly_name,assembly_root,dependency_plan,classify,copy_exact,missing_symbols,symbol_categories
from scripts.gt_zip2_payloads import fingerprint
class Controls(unittest.TestCase):
    def test_assembly(self):
        self.assertEqual(assembly_name("Assembly-CSharp.dll"),"Assembly-CSharp")
        self.assertEqual(assembly_root("Assembly-CSharp-firstpass.dll"),"Assets/Plugins/Assembly-CSharp-firstpass")
        with self.assertRaises(ValueError):assembly_name("../bad")
    def test_closure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);records={}
            for k in ("Target","Dependency"):
                q=p/(k+".dll");q.write_bytes(k.encode());records["Raft_Data/Managed/"+q.name]=("plain",*fingerprint(q))
            graph={"Target":["Dependency","UnityEngine.CoreModule"],"Dependency":["Target","System"]}
            pins,ext=dependency_plan("Target",p,records,lambda p,n:graph[n])
            self.assertEqual(set(pins),{"Target","Dependency"});self.assertEqual(ext,{"System","UnityEngine.CoreModule"})
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"dependency_absent"):dependency_plan("Target",Path(d),{},lambda p,n:[])
    def test_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);q=p/"Target.dll";q.write_bytes(b"good");records={"Raft_Data/Managed/Target.dll":("plain",*fingerprint(q))}
            q.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"dependency_digest"):dependency_plan("Target",p,records,lambda p,n:[])
    def test_predefined_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);q=p/"Target.dll";q.write_bytes(b"good");records={"Raft_Data/Managed/Target.dll":("plain",*fingerprint(q))}
            with self.assertRaisesRegex(ValueError,"predefined_dependency"):dependency_plan("Target",p,records,lambda p,n:["Assembly-CSharp"])
    def test_copy_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);s=p/"s";t=p/"out"/"t";s.write_bytes(b"test");copy_exact(s,t,fingerprint(s));self.assertEqual(t.read_bytes(),s.read_bytes())
            with self.assertRaises(ValueError):copy_exact(s,t,fingerprint(s))
    def test_error_categories(self):
        r=classify("private/file.cs(1,2): error CS0246: private type\nerror CS9999\nFailed to resolve packages")
        self.assertEqual(r["compiler_error_categories"][0],1);self.assertEqual(r["other_compiler_code_count"],1);self.assertTrue(r["package_error_observed"]);self.assertNotIn("private",str(r))
    def test_empty_log(self):self.assertFalse(classify("")["compiler_error_observed"])

    def test_cs0246_private_unique_and_unparsed(self):
        log="private.cs(1,2): error CS0246: The type or namespace name 'SecretType' could not be found (are you missing a using directive or an assembly reference?)\n"
        names,total,unparsed=missing_symbols(log+log+"error CS0246: unknown\nerror CS0234: ignored")
        self.assertEqual((names,total,unparsed),({"SecretType"},3,1))
    def test_cs0246_ambiguous_partition(self):
        names=set("A B C D E F G H I".split())
        exact={"B":[("Target","Ns","B")],"C":[("Target","Ns","C")],
               "D":[("Plugin","Ns","D")],"E":[("UnityEngine.CoreModule","UnityEngine","E")],
               "F":[("Outside","Ns","F")],"G":[("Plugin","Ns","G"),("Other","Ns","G")],
               "I":[("Plugin","Ns","I")]}
        self.assertEqual(symbol_categories(names,exact,{"H":True,"I":True},"Target",{"Assets/Scripts/Target/Ns/B.cs":True},{"Plugin"}),[1]*9)
    def test_cs0246_case_sensitive_candidates(self):
        self.assertEqual(symbol_categories({"Foo"},{"foo":[("Plugin","","foo")]},{},"Target",{},{"Plugin"}),[1,0,0,0,0,0,0,0,0])
