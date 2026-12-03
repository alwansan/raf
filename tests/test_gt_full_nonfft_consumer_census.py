import io,re,tempfile,unittest
from pathlib import Path
from scripts.gt_full_nonfft_consumer_census import patterns,line_counts,project_plan,census,file_scope,read_bounded_line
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
    def test_target_free_long_line_and_next(self):
        probe=re.compile(G.encode(),re.I)
        f=io.BytesIO(b"x"*200+b"\n"+ptr()+b"\n")
        self.assertEqual(read_bounded_line(f,probe,64),(None,201))
        self.assertEqual(read_bounded_line(f,probe,128),(ptr()+b"\n",0))
        self.assertEqual(read_bounded_line(f,probe,64),(b"",0))
    def test_long_line_rejects_target_at_chunk_boundaries(self):
        probe=re.compile(G.encode(),re.I)
        for n in (0,54,64,130):
            with self.subTest(n=n),self.assertRaisesRegex(ValueError,"long_line_target_guid"):
                read_bounded_line(io.BytesIO(b"x"*n+G.upper().encode()+b"x"*150+b"\n"),probe,64)
    def test_long_line_eof_and_exact_bound(self):
        probe=re.compile(G.encode(),re.I)
        self.assertEqual(read_bounded_line(io.BytesIO(b"x"*200),probe,64),(None,200))
        self.assertEqual(read_bounded_line(io.BytesIO(b"x"*64+b"\n"),probe,64),(None,65))
        self.assertEqual(read_bounded_line(io.BytesIO(b"x"*63+b"\n"),probe,64),(b"x"*63+b"\n",0))
    def test_census_long_line_and_transaction_exclusions(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"Assets").mkdir()
            gids={i:"%032x"%i for i in range(1,10)}
            paths={i:str(i)+".asset" for i in gids}
            groups={i:1 if i==8 else 2 if i==9 else 0 for i in gids}
            for i,g in gids.items():
                data=b"%YAML\n"
                if i in (1,8):data+=ptr(gids[1])+b"\n"
                (p/"Assets"/paths[i]).write_bytes(data)
                (p/"Assets"/(paths[i]+".meta")).write_text("guid: "+g+"\n")
            n=8*1024*1024+2
            (p/"Assets"/"long.asset").write_bytes(b"%YAML\n"+b"x"*(n-1)+b"\n"+ptr(gids[1])+b"\n")
            before=snapshot(p);r=census(p,before,gids,paths,groups)
            self.assertEqual(r["yaml_reference_categories"][0],[3,0,0,0])
            self.assertEqual(r["long_lines_without_target_guid"],1)
            self.assertEqual(r["long_line_bytes"],n)
            self.assertEqual(r["max_long_line_bytes"],n)
            self.assertEqual(r["long_line_files"],1)
            self.assertEqual(r["transaction_protected_admitted_type2"],1)
            self.assertEqual(r["transaction_removed_admitted_type2"],1)
            self.assertEqual(r["transaction_removed_admitted_type3"],0)
            self.assertEqual(r["transaction_eligible_yaml_over_64mib"],0)
            self.assertEqual(snapshot(p),before)
    def test_scope(self):
        self.assertEqual([file_scope(x) for x in ("Assets/a.unity","Assets/a.prefab","Assets/a.asset","Assets/a.mat","Other/a.asset")],list(range(5)))
