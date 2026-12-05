"""Bounded compiled SPIR-V named SH uniform member load census.
Count exact loads, not semantic liveness, runtime buffer contents or original
Unity compiler identity. Unsupported pointer uses are explicitly nonadmitted.
"""
import argparse
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

SH=("unity_SHAr","unity_SHAg","unity_SHAb","unity_SHBr","unity_SHBg","unity_SHBb","unity_SHC")
ID=re.compile(r"%[0-9]+\Z")
def need(ok,code):
    if not ok:raise ValueError(code)

def census(text):
    need(len(text)<=16*1024*1024,"disassembly_bound")
    records=[];names={};offsets={};blocks=set();pointers={};ints=set();constants={};variables={};structs={}
    for line in text.splitlines():
        s=line.strip()
        if not s or s.startswith(";"):continue
        m=re.fullmatch(r'OpMemberName (%[0-9]+) ([0-9]+) "([^"]*)"',s)
        if m:
            k=(m[1],int(m[2]));need(k not in names,"member_name_duplicate");names[k]=m[3];continue
        # Names and string operands never enter the pointer-use census.
        if s.startswith(("OpName ","OpString ","OpSource ","OpSourceExtension ","OpModuleProcessed ","OpLine ","OpNoLine")):continue
        a=s.split();dst=None
        if len(a)>=3 and a[1]=="=":dst=a[0];need(ID.fullmatch(dst),"result_id");a=a[2:]
        op,*v=a;records.append((dst,op,v))
        if op=="OpDecorate" and len(v)>=2 and v[1]=="Block":blocks.add(v[0])
        if op=="OpMemberDecorate" and len(v)==4 and v[2]=="Offset":
            k=(v[0],int(v[1]));need(k not in offsets,"member_offset_duplicate");offsets[k]=int(v[3])
        if op=="OpTypeStruct":structs[dst]=len(v)
        if op=="OpTypePointer" and len(v)==2:pointers[dst]=tuple(v)
        if op=="OpTypeInt" and len(v)==2 and v[0] in ("32","64"):ints.add(dst)
        if op=="OpConstant" and len(v)==2 and v[0] in ints and re.fullmatch(r"[0-9]+",v[1]):constants[dst]=int(v[1])
        if op=="OpVariable" and len(v)>=2 and v[1]=="Uniform":variables[dst]=v[0]
    roots={i:pointers[p][1] for i,p in variables.items() if p in pointers and pointers[p][0]=="Uniform" and pointers[p][1] in blocks}
    need(all(s in structs for s in roots.values()),"block_structure")
    declared={names.get((s,j)) for s in roots.values() for j in range(structs[s])}
    named={n for n in declared if n in SH}
    members={};unknown=set();direct={n:0 for n in SH};other=0;unknown_loads=0;unsupported=0
    # Each derived access must be rooted in a Uniform Block and select a
    # literal member. Nested component/array indices do not change that member.
    for dst,op,v in records:
        if op in ("OpAccessChain","OpInBoundsAccessChain") and len(v)>=3:
            base=v[1]
            if base in roots:
                i=constants.get(v[2]);s=roots[base]
                if i is None or not 0<=i<structs[s] or (s,i) not in offsets or (s,i) not in names:
                    unknown.add(dst)
                else:members[dst]=names[(s,i)]
            elif base in members:members[dst]=members[base]
            elif base in unknown:unknown.add(dst)
        elif op=="OpLoad" and len(v)>=2:
            ptr=v[1]
            if ptr in members:
                n=members[ptr]
                if n in direct:direct[n]+=1
                else:other+=1
            elif ptr in roots or ptr in unknown:unknown_loads+=1
        elif op not in ("OpDecorate","OpMemberDecorate","OpEntryPoint","OpVariable"):
            if any(x in roots or x in members or x in unknown for x in v):
                unsupported+=1
                if dst is not None:unknown.add(dst)
    return dict(uniform_blocks=len(roots),named_sh_members=len(named),named_sh_loads=sum(direct.values()),
        named_sh_members_loaded=sum(n>0 for n in direct.values()),other_named_member_loads=other,
        unresolved_uniform_loads=unknown_loads,unsupported_uniform_pointer_uses=unsupported,
        all_uniform_block_members_named=all((s,j) in names and (s,j) in offsets for s in roots.values() for j in range(structs[s])))

def run(args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
    need(p.returncode==0 and len(p.stdout)<=16*1024*1024,"compiler_or_disassembler")
    return p.stdout

def compile_hlsl(source,stage,entry,root):
    h=root/"input.hlsl";b=root/"shader.spv";h.write_text(source,encoding="utf8")
    run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",stage,"-e",entry,
         "-DSHADER_STAGE_"+("VERTEX" if stage=="vert" else "FRAGMENT")+"=1","-o",str(b),str(h)])
    run(["spirv-val","--target-env","vulkan1.1",str(b)])
    return census(run(["spirv-dis","--raw-id",str(b)]).decode("utf8"))

class Controls(unittest.TestCase):
    def fixture(self,body):
        return """OpMemberName %1 0 "unity_SHAr"
OpMemberName %1 1 "other"
OpMemberDecorate %1 0 Offset 0
OpMemberDecorate %1 1 Offset 16
OpDecorate %1 Block
%1 = OpTypeStruct %2 %2
%3 = OpTypeInt 32 0
%4 = OpConstant %3 0
%5 = OpConstant %3 1
%6 = OpTypePointer Uniform %1
%7 = OpVariable %6 Uniform
"""+body
    def test_direct(self):
        q=census(self.fixture("%8 = OpAccessChain %9 %7 %4\n%10 = OpLoad %2 %8"))
        self.assertEqual((q["named_sh_members"],q["named_sh_loads"],q["unresolved_uniform_loads"]),(1,1,0))
    def test_declaration_not_load(self):
        q=census(self.fixture("%8 = OpAccessChain %9 %7 %5\n%10 = OpLoad %2 %8"))
        self.assertEqual((q["named_sh_members"],q["named_sh_loads"],q["other_named_member_loads"]),(1,0,1))
    def test_dynamic_member(self):
        q=census(self.fixture("%8 = OpAccessChain %9 %7 %99\n%10 = OpLoad %2 %8"))
        self.assertEqual(q["unresolved_uniform_loads"],1)
    def test_pointer_alias(self):
        q=census(self.fixture("%8 = OpAccessChain %9 %7 %4\n%11 = OpCopyObject %9 %8\n%10 = OpLoad %2 %11"))
        self.assertEqual((q["named_sh_loads"],q["unsupported_uniform_pointer_uses"],q["unresolved_uniform_loads"]),(0,1,1))
    def test_nested_component(self):
        q=census(self.fixture("%8 = OpAccessChain %9 %7 %4\n%11 = OpInBoundsAccessChain %9 %8 %5\n%10 = OpLoad %2 %11"))
        self.assertEqual(q["named_sh_loads"],1)
    def test_whole_block(self):
        self.assertEqual(census(self.fixture("%10 = OpLoad %1 %7"))["unresolved_uniform_loads"],1)
    def test_missing_name(self):
        q=census(self.fixture("%8 = OpAccessChain %9 %7 %4\n%10 = OpLoad %2 %8").replace('OpMemberName %1 0 "unity_SHAr"\n',""))
        self.assertFalse(q["all_uniform_block_members_named"]);self.assertEqual(q["unresolved_uniform_loads"],1)
    def test_real_compiler(self):
        h="cbuffer Inputs : register(b0) { float4 unity_SHAr; float4 other; }; float4 main() : SV_Target { return VALUE; }"
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            a=compile_hlsl(h.replace("VALUE","unity_SHAr"),"frag","main",p)
            b=compile_hlsl(h.replace("VALUE","other"),"frag","main",p)
        self.assertGreater(a["named_sh_loads"],0);self.assertEqual(b["named_sh_loads"],0)
        self.assertGreater(b["other_named_member_loads"],0)
        self.assertTrue(a["all_uniform_block_members_named"] and b["all_uniform_block_members_named"])
        self.assertEqual(a["unresolved_uniform_loads"]+b["unresolved_uniform_loads"]+a["unsupported_uniform_pointer_uses"]+b["unsupported_uniform_pointer_uses"],0)

if __name__=="__main__":
    unittest.main()
