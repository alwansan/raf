"""Authored structure and classification controls; never original program data."""
import struct
import tempfile
import unittest
from pathlib import Path
from scripts.gt_nonfft_compute_translation import exact_program,reflection_schema,is_compute,chain,PHASES

def dxbc(token=0x50050):
    payload=struct.pack("<I",token)
    return b"DXBC"+b"\0"*16+struct.pack("<IIII",1,48,1,36)+b"SHEX"+struct.pack("<I",4)+payload

def kernel(raw,group=(8,8,1)):
    return {"name":"fixture","variantMap":[([],{"bytes":raw,"group":list(group)})]}

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name)
        self.group=[8,8,1]
        self.good={"entrypoint_execution_models":{5:1},"declared_local_workgroup_sizes":[self.group]}
        self.r=reflection_schema({"ssbos":[{"set":0,"binding":2}]})
    def fake(self,fail=None):
        def runner(args):
            if fail is not None and fail(args):return False
            if args[0]=="spirv-cross" and "--output" in args:Path(args[-1]).write_text("authored")
            return True
        return runner
    def go(self,run=None,mod=None,ref=None,raw=None):
        return chain(raw or dxbc(),self.group,self.root,run or self.fake(),
                     mod or (lambda p:self.good),ref or (lambda p:self.r))
    def test_exact_source_pair(self):
        self.assertEqual(exact_program(kernel(dxbc())),(dxbc(),self.group))
        with self.assertRaises(ValueError):exact_program(kernel(dxbc(),(1024,1024,1)))
    def test_invalid_compute_stage(self):
        self.assertEqual(self.go(raw=dxbc(0x10050)),PHASES[0])
    def test_translation_failure(self):
        self.assertEqual(self.go(run=self.fake(lambda a:a[0]=="vkd3d-compiler")),PHASES[1])
    def test_direct_validation_failure(self):
        self.assertEqual(self.go(run=self.fake(lambda a:a[0]=="spirv-val" and a[-1].endswith("direct.spv"))),PHASES[2])
    def test_direct_workgroup_failure(self):
        self.assertEqual(self.go(mod=lambda p:{"entrypoint_execution_models":{5:1},"declared_local_workgroup_sizes":[[1,1,1]]}),PHASES[3])
    def test_cross_failure(self):
        self.assertEqual(self.go(run=self.fake(lambda a:a[0]=="spirv-cross")),PHASES[5])
    def test_roundtrip_compile_failure(self):
        self.assertEqual(self.go(run=self.fake(lambda a:a[0]=="glslangValidator")),PHASES[6])
    def test_roundtrip_workgroup_failure(self):
        self.assertEqual(self.go(mod=lambda p:self.good if p.name=="direct.spv" else {"entrypoint_execution_models":{4:1},"declared_local_workgroup_sizes":[self.group]}),PHASES[8])
    def test_descriptor_drift_and_pass(self):
        different=reflection_schema({"images":[{"set":0,"binding":2}]})
        self.assertEqual(self.go(ref=lambda p:self.r if p.name=="direct.spv" else different),PHASES[10])
        self.assertEqual(self.go(),PHASES[11])
    def test_reflection_privacy_and_ambiguity(self):
        self.assertEqual(reflection_schema({"ssbos":[{"set":0,"binding":2,"name":"redacted"}]}),self.r)
        for item in ({"binding":2},{"set":0,"binding":True},{"set":0,"binding":2,"array":[3],"array_size_is_literal":[False]}):
            with self.assertRaises(ValueError):reflection_schema({"ssbos":[item]})
    def test_roundtrip_validator_failure(self):
        self.assertEqual(self.go(run=self.fake(lambda a:a[0]=="spirv-val" and a[-1].endswith("roundtrip.spv"))),PHASES[7])
if __name__=="__main__":unittest.main()
