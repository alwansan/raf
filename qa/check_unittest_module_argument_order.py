"""Authored-only unittest argument-order regression for GT source-free workflow."""
import subprocess,sys,tempfile,pathlib,json
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d)/'test_fixture.py';p.write_text('import unittest\nclass A(unittest.TestCase):\n def test_a(self): self.assertTrue(True)\nclass B(unittest.TestCase):\n def test_b(self): self.assertTrue(True)\nclass C(unittest.TestCase):\n def test_c(self): self.assertTrue(True)\n')
    tests=[('mid_option',['test_fixture.A','test_fixture.B','-v','test_fixture.C'],2,0),('leading_option',['-v','test_fixture.A','test_fixture.B','test_fixture.C'],0,3),('trailing_option',['test_fixture.A','test_fixture.B','test_fixture.C','-v'],0,3)]
    rows=[]
    for name,args,rc,count in tests:
        r=subprocess.run([sys.executable,'-B','-m','unittest',*args],cwd=d,capture_output=True,text=True);out=r.stdout+r.stderr
        assert r.returncode==rc and (f'Ran {count} tests' in out if count else 'unrecognized arguments' in out),(name,r.returncode,out)
        rows.append(dict(case=name,exit=r.returncode,tests=count))
    print(json.dumps(rows))
