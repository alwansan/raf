"""Generate the private, compile-time run/index binding without exporting identities."""
import argparse
import json
import re
from pathlib import Path
import unittest

def render(run,index):
    if not isinstance(run,str) or not re.fullmatch(r"[1-9][0-9]{0,19}-[1-9][0-9]{0,5}",run):
        raise ValueError("scene_watch_run")
    if type(index) is not int or not 0<=index<40:
        raise ValueError("scene_watch_index")
    return ("namespace RaftIndependentProof {\n"
            "    public static class RaftProofSceneWatchConfig {\n"
            f'        public const string RunId = "{run}";\n'
            f"        public const int ExpectedBuildIndex = {index};\n"
            "    }\n}\n")

def from_plan(plan,run):
    if not isinstance(plan,dict) or plan.get("run_id")!=run:
        raise ValueError("scene_watch_plan_run")
    return render(run,plan.get("scene_build_index"))

class Controls(unittest.TestCase):
    def test_exact(self):
        self.assertIn('RunId = "48243562956-1"',from_plan(
            dict(run_id="48243562956-1",scene_build_index=39),"48243562956-1"))
        self.assertIn("ExpectedBuildIndex = 39",render("1-1",39))
    def test_invalid_indices(self):
        for x in [-1,40,True,1.0,"1",None]:
            with self.subTest(x=x),self.assertRaisesRegex(ValueError,"scene_watch_index"):
                render("1-1",x)
    def test_injection(self):
        for x in ['1-1";}',"0-1","1-0","1-1\n","1-"+"1"*7,None]:
            with self.subTest(x=x),self.assertRaisesRegex(ValueError,"scene_watch_run"):
                render(x,0)
    def test_wrong_run(self):
        with self.assertRaisesRegex(ValueError,"scene_watch_plan_run"):
            from_plan(dict(run_id="1-2",scene_build_index=0),"1-1")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--plan",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--run-id")
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__])
        return
    if not (a.plan and a.out and a.run_id):
        p.error("--plan --out --run-id required")
    if a.plan.is_symlink() or a.plan.stat().st_size>8*1024*1024:
        raise ValueError("scene_watch_plan_path")
    text=from_plan(json.loads(a.plan.read_text()),a.run_id)
    with a.out.open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(text)
    print("RAFT_INDEPENDENT_SCENE_WATCH_CONFIG PASS private_target_binding=true")

if __name__=="__main__":main()
