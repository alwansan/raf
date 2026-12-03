import tempfile,unittest
from pathlib import Path
from scripts.gt_full_nonfft_consumer_census import patterns,line_counts,project_plan,census,file_scope
from scripts.gt_install_original_compute_resources import snapshot
G="abcdef0123456789abcdef0123456789";H="1234567890abcdef1234567890abcdef";I="fedcba9876543210fedcba9876543210"
def ptr(g=G,t=2,i=7200000):return ("{fileID: "+str(i)+", guid: "+g+", type: "+str(t)+"}").encode()
class Controls(unittest.TestCase):
    def test_exact_and_other(self):
        p=patterns({G,H,I});r=line_counts(ptr()+b" "+ptr(H,3)+b" "+ptr(I,2,7200001),p)
        self.assertEqual(dict(r),{(G,0):1,(H,1):1,(I,3):1})
    def test_meta_identity_only_own(self):
        p=patterns({G});line=("guid: "+G+"\n").encode()
        self.assertEqual(dict(line_counts(line,p,G)),{(G,2):1});self.assertEqual(dict(line_counts(line,p)),{(G,3):1})
    def test_case_fold(self):
        self.assertEqual(dict(line_counts(ptr(G.upper()),patterns({G}))),{(G,0):1})
    def test_wrong_type(self):
        self.assertEqual(dict(line_counts(ptr(G,1),patterns({G}))),{(G,3):1})
    def test_guid_boundary(self):
        self.assertFalse(line_counts(b"a"+G.encode()+b"b",patterns({G})))
    def test_project_plan(self):
        path="Resources/Name.asset";files={"Assets/"+path:(1,"x"),"Assets/"+path+".meta":(1,"x")}
        self.assertEqual(project_plan({1:path},{1:0},(files,set())),(0,1,1))
        files["Assets/Resources/NAME.COMPUTE"]=(1,"x")
        self.assertEqual(project_plan({1:path},{1:0},(files,set())),(1,1,1))
    def test_full_census_fixture(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"Assets").mkdir();gids={1:G,2:H,3:I};paths={k:str(k)+".asset" for k in gids}
            for k,g in gids.items():
                (p/"Assets"/paths[k]).write_bytes(b"%YAML\n")
                (p/"Assets"/(paths[k]+".meta")).write_text("guid: "+g+"\n")
            (p/"Assets"/"Scene.unity").write_bytes(b"%YAML\n"+ptr()+b"\n"+ptr(H,3)+b"\n"+ptr(I,2,1)+b"\n")
            (p/"binary").write_bytes(G.encode())
            before=snapshot(p)
            # Fixture has one admitted target rather than seven; add six root identities.
            for k in range(4,10):
                g=("%032x"%k);gids[k]=g;paths[k]=str(k)+".asset"
                (p/"Assets"/paths[k]).write_bytes(b"%YAML\n");(p/"Assets"/(paths[k]+".meta")).write_text("guid: "+g+"\n")
            groups={k:1 if k==2 else 2 if k==3 else 0 for k in gids};before=snapshot(p)
            r=census(p,before,gids,paths,groups)
            self.assertEqual(r["yaml_reference_categories"],[[1,0,0,0],[0,1,0,0],[0,0,0,1]])
            self.assertEqual(r["meta_reference_categories"],[[0,0,7,0],[0,0,1,0],[0,0,1,0]])
            self.assertEqual(r["non_yaml_non_meta_files_not_scanned"],1);self.assertEqual(snapshot(p),before)
    def test_scope(self):
        self.assertEqual([file_scope(x) for x in ("Assets/a.unity","Assets/a.prefab","Assets/a.asset","Assets/a.mat","Other/a.asset")],list(range(5)))
