"""Authored real-compiler canary; no original acquisition or runtime inference.
Strict annotation preflight complements the previously validated layout parser.
The caller must independently authenticate program/stage scope in any actual audit.
"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
import priority_sh_structural_layout_controls as base

def strict_preflight(text):
    base.need(len(text)<=16*1024*1024,"annotation_input_bound")
    definitions={}; roots=set(); annotations=[]
    for raw in text.splitlines():
        a=raw.strip().split()
        if not a or a[0].startswith(";"):continue
        result=len(a)>=3 and a[1]=="="
        op=a[2] if result else a[0]
        # In particular, OpDecorationGroup is a result-producing instruction.
        if op in {"OpDecorationGroup","OpGroupDecorate","OpGroupMemberDecorate"} or (
            op.startswith(("OpDecorate","OpMemberDecorate")) and op not in {"OpDecorate","OpMemberDecorate"}):
            raise ValueError("unsupported_annotation_encoding")
        if result and (op.startswith("OpType") or op in {"OpConstant","OpSpecConstant","OpVariable"}):
            base.need(re.fullmatch(r"%[0-9]+",a[0]) is not None,"raw_id_required")
            base.need(a[0] not in definitions,"duplicate_definition")
            definitions[a[0]]=(op,a[3:])
            if op=="OpVariable" and len(a)>=5 and a[4] in {"Uniform","StorageBuffer"}:roots.add(a[0])
        elif op in {"OpDecorate","OpMemberDecorate"}:
            base.need(not result and len(a)>=(4 if op=="OpMemberDecorate" else 3),"annotation_arity")
            annotations.append(a)
    base.need(len(definitions)<=65536 and len(annotations)<=200000 and len(roots)<=256,"annotation_population")
    reachable=set();memo={}
    def walk(t,stack=()):
        base.need(len(stack)<32 and t not in stack and t in definitions,"annotation_type_graph")
        if t in memo:return memo[t]
        op,v=definitions[t];reachable.add(t)
        child=[]
        if op=="OpVariable":
            base.need(len(v)==2,"variable_layout");child=[v[0]]
        elif op=="OpTypePointer":
            base.need(len(v)==2,"pointer_layout");child=[v[1]]
        elif op in {"OpTypeVector","OpTypeMatrix"}:
            base.need(len(v)==2,"vector_matrix_layout");child=[v[0]]
        elif op=="OpTypeArray":
            base.need(len(v)==2,"array_layout");child=v
        elif op=="OpTypeStruct":child=v
        elif op in {"OpConstant","OpSpecConstant"}:
            base.need(len(v)>=2,"constant_layout");child=[v[0]]
        elif op not in {"OpTypeFloat","OpTypeInt"}:
            raise ValueError("unsupported_reachable_type")
        weight=1
        for c in child:
            weight+=walk(c,stack+(t,))
            base.need(weight<=65536,"expanded_layout_bound")
        memo[t]=weight;return weight
    total=0
    for root in roots:
        total+=walk(root);base.need(total<=65536,"expanded_resource_bound")
    for a in annotations:
        target=a[1]
        if target not in reachable:continue
        op,v=definitions[target]
        if a[0]=="OpDecorate":
            allowed={"RelaxedPrecision"}
            if op=="OpVariable":allowed|={"Binding","DescriptorSet"}
            if op=="OpTypeStruct":allowed|={"Block","BufferBlock"}
            if op=="OpTypeArray":allowed.add("ArrayStride")
            base.need(a[2] in allowed,"unsupported_resource_decoration")
        else:
            base.need(op=="OpTypeStruct" and re.fullmatch(r"[0-9]+",a[2]) is not None and int(a[2])<len(v),"invalid_member_target")
            base.need(a[3] in {"Offset","MatrixStride","RowMajor","ColMajor","RelaxedPrecision"},"unsupported_member_decoration")
    return len(roots)

def strict_candidates(named,anonymous,*,same_scope):
    base.need(same_scope is True,"scope_not_authenticated")
    strict_preflight(named);strict_preflight(anonymous)
    return base.candidates(named,anonymous,same_scope=same_scope)

def run(*args):
    p=subprocess.run(args,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    return p.stdout.decode("utf8")

def source(*,binding=2,offset=160,major="column_major",length=2,duplicate=False):
    def block(name,instance,b):
        return f"""layout(std140,{major},set=0,binding={b}) uniform {name} {{
    vec4 unity_SHAr; mat3 m; Nested n[{length}];
    layout(offset={offset}) vec4 tail;
}} {instance};
"""
    return """#version 450
struct Nested { vec4 v; vec2 q; };
layout(location=0) out vec4 result;
"""+block("Candidate","a",binding)+(block("Duplicate","b",3) if duplicate else "")+"""
void main(){
    result=a.unity_SHAr+vec4(a.m[1],0.0)+a.n[1].v+vec4(a.n[0].q,0.0,0.0)+a.tail;
"""+("result+=b.unity_SHAr+vec4(b.m[1],0.0)+b.n[1].v+vec4(b.n[0].q,0.0,0.0)+b.tail;\n" if duplicate else "")+"}\n"

def compile_pair(root,label,src):
    f=root/(label+".frag");f.write_text(src,encoding="utf8")
    spv=root/(label+".spv");anon=root/(label+".anon.spv")
    run("glslangValidator","-V","--target-env","vulkan1.0","-S","frag","-o",str(spv),str(f))
    run("spirv-val","--target-env","vulkan1.0",str(spv))
    run("spirv-opt","--strip-debug","--compact-ids",str(spv),"-o",str(anon))
    run("spirv-val","--target-env","vulkan1.0",str(anon))
    named,anonymous=(run("spirv-dis","--raw-id",str(p)) for p in (spv,anon))
    for text in (named,anonymous):
        base.need(len(re.findall(r"^\s*OpEntryPoint Fragment ",text,re.M))==1 and len(re.findall(r"^\s*OpEntryPoint ",text,re.M))==1,"stage_identity")
    base.need(re.search(r'OpMemberName %\d+ \d+ "unity_SHAr"',named) is not None,"compiler_named_member")
    base.need("OpMemberName " not in anonymous and "OpName " not in anonymous,"debug_strip_complete")
    return named,anonymous

class AnnotationControls(unittest.TestCase):
    def check(self,extra,reason):
        with self.assertRaisesRegex(ValueError,reason):
            strict_candidates(base.FIX+extra,base.stripped(base.FIX),same_scope=True)
    def test_result_decoration_group(self):self.check("%90 = OpDecorationGroup\n","unsupported_annotation_encoding")
    def test_group_member(self):self.check("OpGroupMemberDecorate %90 %10 0\n","unsupported_annotation_encoding")
    def test_extended_decoration(self):self.check('OpDecorateStringGOOGLE %10 UserSemantic "x"\n',"unsupported_annotation_encoding")
    def test_unknown_resource_decoration(self):self.check("OpDecorate %10 CPacked\n","unsupported_resource_decoration")
    def test_unknown_nested_member_decoration(self):
        a=base.FIX.replace("%10 = OpTypeStruct %2 %1","%7 = OpTypeStruct %2\nOpMemberDecorate %7 0 Offset 0\n%10 = OpTypeStruct %7 %1")
        with self.assertRaisesRegex(ValueError,"unsupported_member_decoration"):
            strict_candidates(a+"OpMemberDecorate %7 0 Alignment 16\n",base.stripped(a),same_scope=True)
    def test_bad_member_target(self):self.check("OpMemberDecorate %10 99 RelaxedPrecision\n","invalid_member_target")
    def test_known_unrelated_decorations(self):
        a=base.FIX+"OpDecorate %99 Location 1\nOpMemberDecorate %10 0 RelaxedPrecision\n"
        self.assertEqual(strict_candidates(a,base.stripped(a),same_scope=True)["unique_layout_candidates"],1)

class CompilerControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="authored-sh-layout-")
        cls.addClassCleanup(cls.tmp.cleanup)
        root=Path(cls.tmp.name)
        cls.named,cls.stripped=compile_pair(root,"reference",source())
        cls.shift=compile_pair(root,"offset",source(offset=176))[1]
        cls.major=compile_pair(root,"major",source(major="row_major"))[1]
        cls.binding=compile_pair(root,"binding",source(binding=7))[1]
        # 3 nested elements end at offset 160, so tail remains valid.
        cls.length=compile_pair(root,"length",source(length=3))[1]
        cls.duplicate=compile_pair(root,"duplicate",source(duplicate=True))[1]
    def pair(self,text):
        q=strict_candidates(self.named,text,same_scope=True)
        self.assertFalse(q["runtime_binding_verified"])
        self.assertFalse(q["semantic_identity_verified"])
        return q
    def test_real_stripped_layout(self):
        self.assertEqual(strict_preflight(self.named),1)
        a=base.parse(self.named);b=base.parse(self.stripped)
        self.assertEqual(set(a),{(0,2)});self.assertEqual(set(b),{(0,2)})
        fp,names=a[(0,2)]
        self.assertEqual(names,("unity_SHAr","m","n","tail"))
        self.assertEqual(b[(0,2)][1],("","","",""))
        self.assertEqual([x[0] for x in fp[1]],[0,16,64,160])
        self.assertEqual(fp[1][1][1][-1],("col",16))
        self.assertEqual(fp[1][2][1][:3],("array",2,32))
        q=self.pair(self.stripped)
        self.assertEqual((q["unique_layout_candidates"],q["same_descriptor_candidates"],q["unique_named_sh_member_candidates"]),(1,1,1))
    def test_real_offset_mismatch(self):self.assertEqual(self.pair(self.shift)["unique_layout_candidates"],0)
    def test_real_major_mismatch(self):self.assertEqual(self.pair(self.major)["unique_layout_candidates"],0)
    def test_real_array_length_mismatch(self):self.assertEqual(self.pair(self.length)["unique_layout_candidates"],0)
    def test_real_descriptor_drift(self):
        q=self.pair(self.binding)
        self.assertEqual((q["unique_layout_candidates"],q["same_descriptor_candidates"],q["differing_descriptor_candidates"]),(1,0,1))
    def test_real_ambiguous_layout(self):
        q=self.pair(self.duplicate)
        self.assertEqual((q["unique_layout_candidates"],q["ambiguous_layout_groups"],q["unique_named_sh_member_candidates"]),(0,1,0))

if __name__=="__main__":
    unittest.main(verbosity=2)
