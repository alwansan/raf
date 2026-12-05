"""Source-free calibration: exact structural Uniform-block candidates.
A unique fingerprint is only a candidate, not proof of semantic or runtime identity.
Unsupported layouts are rejected. No source acquisition or original identifiers.
"""
import collections
import re
import unittest

SH = {"unity_SHAr","unity_SHAg","unity_SHAb","unity_SHBr","unity_SHBg","unity_SHBb","unity_SHC"}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def parse(text):
    need(len(text) <= 16*1024*1024, "input_bound")
    types, consts, roots, dec, mem, names = {}, {}, {}, {}, {}, {}
    def put(d,k,v):
        need(k not in d,"duplicate")
        d[k]=v
    def num(s):
        need(re.fullmatch(r"[0-9]+",s) is not None,"unsigned_literal")
        n=int(s);need(n<=2**32-1,"literal_bound");return n
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith(";"):continue
        m=re.fullmatch(r'OpMemberName (%[0-9]+) ([0-9]+) "([^"]*)"',line)
        if m:
            put(names,(m[1],num(m[2])),m[3]);continue
        a=line.split()
        if a[0]=="OpDecorate" and len(a)>=3:
            if a[2] in {"Binding","DescriptorSet","ArrayStride","Block","BufferBlock"}:
                count=0 if a[2] in {"Block","BufferBlock"} else 1
                need(len(a)==3+count,"decoration_arity")
                put(dec,(a[1],a[2]),num(a[3]) if count else True)
            continue
        if a[0]=="OpMemberDecorate" and len(a)>=4:
            if a[3] in {"Offset","MatrixStride","RowMajor","ColMajor"}:
                count=0 if a[3] in {"RowMajor","ColMajor"} else 1
                need(len(a)==4+count,"member_decoration_arity")
                put(mem,(a[1],num(a[2]),a[3]),num(a[4]) if count else True)
            continue
        if a[0] in {"OpDecorationGroup","OpGroupDecorate","OpGroupMemberDecorate","OpDecorateId","OpMemberDecorateIdEXT"}:
            raise ValueError("unsupported_decoration_encoding")
        if len(a)<3 or a[1]!="=":continue
        dst,op,v=a[0],a[2],tuple(a[3:])
        if op.startswith("OpType"):put(types,dst,(op,v))
        elif op=="OpConstant":put(consts,dst,v)
        elif op=="OpVariable" and len(v)>=2 and v[1] in {"Uniform","StorageBuffer"}:
            put(roots,dst,v)
    need(len(types)<=8192 and len(roots)<=256 and len(mem)<=200000,"population_bound")
    def arity(v,n):need(len(v)==n,"type_arity")
    def get(t):
        need(t in types,"unknown_type")
        return types[t]
    def count(c):
        need(c in consts,"nonliteral_array_length")
        v=consts[c];arity(v,2)
        op,args=get(v[0]);need(op=="OpTypeInt" and args in {("32","0"),("32","1")},"array_length_type")
        n=num(v[1]);need(0<n<=1048576,"array_length_bound");return n
    def sig(t, matrix=None, stack=()):
        need(len(stack)<32 and t not in stack,"type_graph")
        op,v=get(t);st=stack+(t,)
        if op=="OpTypeFloat":
            arity(v,1);need(matrix is None and v[0] in {"16","32","64"},"float_layout")
            return ("float",num(v[0]))
        if op=="OpTypeInt":
            arity(v,2);need(matrix is None and v[0] in {"8","16","32","64"} and v[1] in {"0","1"},"int_layout")
            return ("int",num(v[0]),num(v[1]))
        if op=="OpTypeVector":
            arity(v,2);need(matrix is None and v[1] in {"2","3","4"},"vector_layout")
            child=sig(v[0],None,st);need(child[0] in {"float","int"},"vector_component")
            return ("vec",num(v[1]),child)
        if op=="OpTypeMatrix":
            arity(v,2);need(matrix is not None and v[1] in {"2","3","4"},"matrix_layout")
            child=sig(v[0],None,st);need(child[0]=="vec" and child[2][0]=="float","matrix_component")
            return ("mat",num(v[1]),child,matrix)
        if op=="OpTypeArray":
            arity(v,2);stride=dec.get((t,"ArrayStride"))
            need(type(stride) is int and stride>0,"array_stride")
            return ("array",count(v[1]),stride,sig(v[0],matrix,st))
        if op=="OpTypeStruct":
            need(matrix is None and 0<len(v)<=4096,"struct_layout")
            members=[]
            for i,child in enumerate(v):
                offset=mem.get((t,i,"Offset"));need(type(offset) is int,"member_offset")
                stride=mem.get((t,i,"MatrixStride"))
                row=(t,i,"RowMajor") in mem;col=(t,i,"ColMajor") in mem
                layout=None
                if stride is not None or row or col:
                    need(type(stride) is int and stride>0 and row!=col,"member_matrix_layout")
                    layout=("row" if row else "col",stride)
                members.append((offset,sig(child,layout,st)))
            offsets=[x[0] for x in members]
            need(all(a<b for a,b in zip(offsets,offsets[1:])),"offset_order_or_alias")
            need(all(i<len(v) for s,i,k in mem if s==t),"member_index")
            return ("struct",tuple(members))
        raise ValueError("unsupported_resource_type")
    result={};seen=set()
    for root,v in roots.items():
        need(len(v)==2 and v[1]=="Uniform","unsupported_resource_root")
        op,p=get(v[0]);need(op=="OpTypePointer" and len(p)==2 and p[0]=="Uniform","uniform_pointer")
        t=p[1];need((t,"Block") in dec and (t,"BufferBlock") not in dec and get(t)[0]=="OpTypeStruct","direct_uniform_block")
        ds=dec.get((root,"DescriptorSet"));binding=dec.get((root,"Binding"))
        need(type(ds) is int and type(binding) is int,"descriptor_missing")
        key=(ds,binding);need(key not in seen,"descriptor_duplicate");seen.add(key)
        fp=sig(t)
        member_names=tuple(names.get((t,i),"") for i in range(len(fp[1])))
        result[key]=(fp,member_names)
    return result

def candidates(named,anonymous,*,same_scope):
    """Only exact unique full-layout candidates, even if descriptor slots differ.
    same_scope must be authenticated by caller, not inferred by this helper.
    """
    need(same_scope is True,"scope_not_authenticated")
    a,b=parse(named),parse(anonymous)
    left=collections.defaultdict(list);right=collections.defaultdict(list)
    for key,(fp,_) in a.items():left[fp].append(key)
    for key,(fp,_) in b.items():right[fp].append(key)
    out=dict(unique_layout_candidates=0,ambiguous_layout_groups=0,unmatched_named_blocks=0,
             unmatched_anonymous_blocks=0,same_descriptor_candidates=0,
             differing_descriptor_candidates=0,unique_named_sh_member_candidates=0,
             runtime_binding_verified=False,semantic_identity_verified=False)
    for fp in left.keys()|right.keys():
        l,r=left[fp],right[fp]
        if not l or not r:
            out["unmatched_named_blocks"]+=len(l);out["unmatched_anonymous_blocks"]+=len(r);continue
        if len(l)!=1 or len(r)!=1:
            out["ambiguous_layout_groups"]+=1;continue
        x,y=l[0],r[0]
        out["unique_layout_candidates"]+=1
        out["same_descriptor_candidates" if x==y else "differing_descriptor_candidates"]+=1
        src=a[x][1];dst=b[y][1]
        # Never overwrite a retained conflicting name, or admit duplicate names.
        counts=collections.Counter(src)
        out["unique_named_sh_member_candidates"]+=sum(
            n in SH and counts[n]==1 and (not d or d==n) for n,d in zip(src,dst))
    return out

FIX="""OpMemberName %10 0 "unity_SHAr"
OpMemberName %10 1 "other"
OpDecorate %10 Block
OpMemberDecorate %10 0 Offset 0
OpMemberDecorate %10 1 Offset 16
OpDecorate %12 DescriptorSet 0
OpDecorate %12 Binding 2
%1 = OpTypeFloat 32
%2 = OpTypeVector %1 4
%10 = OpTypeStruct %2 %1
%11 = OpTypePointer Uniform %10
%12 = OpVariable %11 Uniform
"""
def stripped(s):
    return "\n".join(x for x in s.splitlines() if not x.startswith("OpMemberName"))+"\n"

class Controls(unittest.TestCase):
    def pair(self,b,a=FIX,scope=True):
        return candidates(a,b,same_scope=scope)
    def test_stripped_renumbered(self):
        b=re.sub(r"%([0-9]+)",lambda m:"%"+str(int(m[1])+100),stripped(FIX))
        q=self.pair(b);self.assertEqual((q["unique_layout_candidates"],q["unique_named_sh_member_candidates"],q["same_descriptor_candidates"]),(1,1,1))
        self.assertFalse(q["semantic_identity_verified"]);self.assertFalse(q["runtime_binding_verified"])
    def test_offset_mismatch(self):
        self.assertEqual(self.pair(stripped(FIX).replace("Offset 16","Offset 32"))["unique_layout_candidates"],0)
    def test_scalar_mismatch(self):
        self.assertEqual(self.pair(stripped(FIX).replace("OpTypeFloat 32","OpTypeInt 32 0"))["unique_layout_candidates"],0)
    def test_descriptor_drift(self):
        q=self.pair(stripped(FIX).replace("Binding 2","Binding 7"))
        self.assertEqual((q["unique_layout_candidates"],q["differing_descriptor_candidates"]),(1,1));self.assertFalse(q["runtime_binding_verified"])
    def test_duplicate_candidate_both_directions(self):
        extra="""OpDecorate %13 DescriptorSet 0
OpDecorate %13 Binding 3
%13 = OpVariable %11 Uniform
"""
        for a,b in [(FIX+extra,stripped(FIX)),(FIX,stripped(FIX)+extra)]:
            q=self.pair(b,a);self.assertEqual((q["unique_layout_candidates"],q["ambiguous_layout_groups"],q["unique_named_sh_member_candidates"]),(0,1,0))
    def test_missing_offset(self):
        with self.assertRaisesRegex(ValueError,"member_offset"):self.pair(stripped(FIX).replace("OpMemberDecorate %10 1 Offset 16\n",""))
    def test_duplicate_descriptor(self):
        with self.assertRaisesRegex(ValueError,"descriptor_duplicate"):
            self.pair(stripped(FIX)+"OpDecorate %13 DescriptorSet 0\nOpDecorate %13 Binding 2\n%13 = OpVariable %11 Uniform\n")
    def test_scope(self):
        with self.assertRaisesRegex(ValueError,"scope_not_authenticated"):self.pair(stripped(FIX),scope=False)
    def test_array_stride_length(self):
        a=FIX.replace("%10 = OpTypeStruct %2 %1","OpDecorate %5 ArrayStride 16\n%3 = OpTypeInt 32 0\n%4 = OpConstant %3 2\n%5 = OpTypeArray %2 %4\n%10 = OpTypeStruct %5 %1").replace("Offset 16","Offset 64")
        self.assertEqual(self.pair(stripped(a),a)["unique_layout_candidates"],1)
        for old,new in [("ArrayStride 16","ArrayStride 32"),("OpConstant %3 2","OpConstant %3 3")]:
            self.assertEqual(self.pair(stripped(a).replace(old,new),a)["unique_layout_candidates"],0)
        with self.assertRaisesRegex(ValueError,"array_stride"):self.pair(stripped(a).replace("OpDecorate %5 ArrayStride 16\n",""),a)
    def test_matrix_major_stride(self):
        a=FIX.replace("%10 = OpTypeStruct %2 %1","%6 = OpTypeMatrix %2 4\n%10 = OpTypeStruct %6 %1").replace("Offset 16","Offset 128")+"OpMemberDecorate %10 0 MatrixStride 16\nOpMemberDecorate %10 0 ColMajor\n"
        self.assertEqual(self.pair(stripped(a),a)["unique_layout_candidates"],1)
        for old,new in [("ColMajor","RowMajor"),("MatrixStride 16","MatrixStride 32")]:
            self.assertEqual(self.pair(stripped(a).replace(old,new),a)["unique_layout_candidates"],0)
        with self.assertRaisesRegex(ValueError,"member_matrix_layout"):self.pair(stripped(a).replace("OpMemberDecorate %10 0 ColMajor\n",""),a)
    def test_conflicting_name(self):
        self.assertEqual(self.pair(FIX.replace('"unity_SHAr"','"conflicting"'))["unique_named_sh_member_candidates"],0)
    def test_unsupported(self):
        with self.assertRaisesRegex(ValueError,"unsupported_resource_root"):self.pair(stripped(FIX).replace("Uniform","StorageBuffer"))
    def test_nested_struct_layout(self):
        a=FIX.replace("%10 = OpTypeStruct %2 %1","%7 = OpTypeStruct %2\nOpMemberDecorate %7 0 Offset 0\n%10 = OpTypeStruct %7 %1")
        self.assertEqual(self.pair(stripped(a),a)["unique_layout_candidates"],1)
        self.assertEqual(self.pair(stripped(a).replace("%7 0 Offset 0","%7 0 Offset 4"),a)["unique_layout_candidates"],0)

if __name__=="__main__":
    unittest.main(verbosity=2)
