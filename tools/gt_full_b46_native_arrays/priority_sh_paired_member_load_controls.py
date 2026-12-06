"""Source-free strict subset for paired SH member load candidates.
Only private root IDs, exact layout fingerprints and literal access paths are
used internally. This never establishes runtime descriptor/semantic identity.
"""
import collections,re,sys,unittest
import priority_sh_layout_multiset as multi
import priority_sh_structural_layout_controls as layout
need=layout.need
ID=re.compile(r"%[0-9]+")
SH_FP=("vec",4,("float",32))
IGNORE={"OpName","OpMemberName","OpString","OpSource","OpSourceExtension",
        "OpModuleProcessed","OpLine","OpNoLine","OpDecorate","OpMemberDecorate","OpEntryPoint"}

def rooted_layouts(text):
    scratch,c=multi.temporary_keys(text)
    values=multi.fingerprints(text)
    roots=sorted((m[1] for x in text.splitlines() if (m:=multi.ROOT.fullmatch(x))),key=lambda x:int(x[1:]))
    rows=layout.parse(scratch)
    need(len(roots)==len(rows)==len(values)==c["uniform_roots"],"load_root_population")
    keyed={k[1]:v for k,v in rows.items()}
    need(set(keyed)==set(range(len(roots))),"load_scratch_key_population")
    return {r:keyed[i] for i,r in enumerate(roots)}

def paired_members(named,anonymous):
    left,right=rooted_layouts(named),rooted_layouts(anonymous)
    l=collections.defaultdict(list);r=collections.defaultdict(list)
    for k,(fp,n) in left.items():l[fp].append(k)
    for k,(fp,n) in right.items():r[fp].append(k)
    pairs=[]
    for fp,a in l.items():
        b=r.get(fp,[])
        if len(a)!=1 or len(b)!=1:continue
        x,y=a[0],b[0];names=left[x][1];other=right[y][1]
        counts=collections.Counter(names)
        for i,(n,d) in enumerate(zip(names,other)):
            if n in layout.SH and counts[n]==1 and (not d or n==d):
                pairs.append((x,y,i,fp[1][i]))
    return left,right,pairs

def census(text,roots,selected):
    types={};constants={};records=[];variables={}
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith(";"):continue
        a=line.split();dst=None
        if len(a)>=3 and a[1]=="=":dst=a[0];need(ID.fullmatch(dst) is not None,"load_result_id");a=a[2:]
        op,*v=a
        if op in IGNORE:continue
        records.append((dst,op,v))
        if op.startswith("OpType"):
            need(dst not in types,"load_duplicate_type");types[dst]=(op,v)
        elif op=="OpConstant" and len(v)==2:
            constants[dst]=v
        elif op=="OpVariable" and dst in roots:
            need(len(v)==2 and v[1]=="Uniform","load_root_variable");variables[dst]=v[0]
    def kind(t):
        return types.get(t,(None,[]))
    def uniform_ptr(t):
        op,v=kind(t)
        return v[1] if op=="OpTypePointer" and len(v)==2 and v[0]=="Uniform" else None
    def index(id):
        v=constants.get(id)
        if v is None:return None
        op,a=kind(v[0])
        if op!="OpTypeInt" or a not in (["32","0"],["32","1"],["64","0"],["64","1"]) or not re.fullmatch(r"[0-9]+",v[1]):return None
        n=int(v[1]);return n if n<=2**31-1 else None
    def vec4(t):
        op,v=kind(t)
        return op=="OpTypeVector" and len(v)==2 and v[1]=="4" and kind(v[0])==("OpTypeFloat",["32"])
    need(set(variables)==set(roots),"load_root_types")
    # (root, selected member or None, path, pointee)
    ptr={};tainted=set();counts=collections.Counter()
    for root,p in variables.items():
        t=uniform_ptr(p);op,members=kind(t)
        need(op=="OpTypeStruct" and len(members)==len(roots[root][0][1]),"load_struct")
        ptr[root]=(root,None,(),t)
        for j in selected.get(root,set()):
            need(0<=j<len(members),"load_member_index")
            if not vec4(members[j]):tainted.add(root)
    for dst,op,v in records:
        if op in ("OpAccessChain","OpInBoundsAccessChain") and len(v)>=3 and v[1] in ptr:
            root,member,path,t=ptr[v[1]]
            ids=v[2:];pt=uniform_ptr(v[0])
            if pt is None:tainted.add(root);continue
            if member is None:
                j=index(ids[0]);op0,members=kind(t)
                if j is None or op0!="OpTypeStruct" or not 0<=j<len(members):
                    tainted.add(root);continue
                member=j;t=members[j];ids=ids[1:]
                path=()
            if member not in selected.get(root,set()):
                # Other known members are outside the diagnostic; do not
                # count them as SH or treat their internal layout as SH.
                ptr[dst]=(root,member,(),pt);continue
            for i in ids:
                n=index(i)
                if not vec4(t) or n is None or not 0<=n<4 or path:
                    tainted.add(root);break
                t=kind(t)[1][0];path=(n,)
            else:
                if t==pt:ptr[dst]=(root,member,path,t);continue
                tainted.add(root)
        elif op=="OpLoad" and len(v)>=2 and v[1] in ptr:
            root,member,path,t=ptr[v[1]]
            if member is None:tainted.add(root)
            elif member in selected.get(root,set()):
                if v[0]!=t or len(v)!=2:tainted.add(root)
                else:counts[root,member,path]+=1
        elif op!="OpVariable":
            # Unknown pointer transforms or use of a root/SH pointer are
            # not silently interpreted as loads, even if an exact load exists.
            for x in v:
                if x in ptr:
                    root,member,_,_=ptr[x]
                    if member is None or member in selected.get(root,set()):tainted.add(root)
    return counts,tainted

def compare(named,anonymous):
    left,right,pairs=paired_members(named,anonymous)
    ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    l,lt=census(named,left,ls);r,rt=census(anonymous,right,rs)
    out=dict(candidate_members=len(pairs),unsupported_member_pairs=0,
             equal_nonzero_access_multisets=0,equal_zero_access_multisets=0,
             differing_access_multisets=0,cpu_exact_access_loads=0,unity_exact_access_loads=0,
             same_offset_member_pairs=0,descriptor_identity_compared=False,
             semantic_identity_verified=False,runtime_binding_verified=False,negative_absence_proven=False)
    for a,b,j,fp in pairs:
        out["same_offset_member_pairs"]+=1
        la=collections.Counter({p:n for (k,i,p),n in l.items() if k==a and i==j})
        rb=collections.Counter({p:n for (k,i,p),n in r.items() if k==b and i==j})
        if a in lt or b in rt or fp[1]!=SH_FP:out["unsupported_member_pairs"]+=1;continue
        out["cpu_exact_access_loads"]+=sum(la.values());out["unity_exact_access_loads"]+=sum(rb.values())
        if la!=rb:out["differing_access_multisets"]+=1
        elif la:out["equal_nonzero_access_multisets"]+=1
        else:out["equal_zero_access_multisets"]+=1
    need(sum(out[k] for k in ("unsupported_member_pairs","equal_nonzero_access_multisets","equal_zero_access_multisets","differing_access_multisets"))==len(pairs),"load_partition")
    return out

FIX=layout.FIX+"""%20 = OpTypeInt 32 0
%21 = OpConstant %20 0
%22 = OpConstant %20 1
%23 = OpConstant %20 2
%24 = OpTypePointer Uniform %2
%25 = OpTypePointer Uniform %1
"""
WHOLE="%30 = OpAccessChain %24 %12 %21\n%31 = OpLoad %2 %30\n"
COMP="%30 = OpAccessChain %25 %12 %21 %22\n%31 = OpLoad %1 %30\n"
class Controls(unittest.TestCase):
    def pair(self,a,b):return compare(FIX+a,layout.stripped(FIX)+b)
    def test_whole(self):
        q=self.pair(WHOLE,WHOLE);self.assertEqual((q["candidate_members"],q["equal_nonzero_access_multisets"],q["cpu_exact_access_loads"],q["unity_exact_access_loads"]),(1,1,1,1))
    def test_component(self):
        self.assertEqual(self.pair(COMP,COMP)["equal_nonzero_access_multisets"],1)
    def test_different_component(self):
        self.assertEqual(self.pair(COMP,COMP.replace("%21 %22","%21 %23"))["differing_access_multisets"],1)
    def test_whole_vs_component(self):
        self.assertEqual(self.pair(WHOLE,COMP)["differing_access_multisets"],1)
    def test_nested(self):
        other="%30 = OpAccessChain %24 %12 %21\n%32 = OpInBoundsAccessChain %25 %30 %22\n%31 = OpLoad %1 %32\n"
        self.assertEqual(self.pair(COMP,other)["equal_nonzero_access_multisets"],1)
    def test_zero_is_not_absence(self):
        q=self.pair("","");self.assertEqual(q["equal_zero_access_multisets"],1);self.assertFalse(q["negative_absence_proven"])
    def test_dynamic_index(self):
        self.assertEqual(self.pair(COMP,COMP.replace("%21 %22","%21 %99"))["unsupported_member_pairs"],1)
    def test_wrong_result_type(self):
        self.assertEqual(self.pair(WHOLE,WHOLE.replace("OpLoad %2","OpLoad %1"))["unsupported_member_pairs"],1)
    def test_alias(self):
        self.assertEqual(self.pair(WHOLE,WHOLE+"%32 = OpCopyObject %24 %30\n")["unsupported_member_pairs"],1)
    def test_whole_block_load(self):
        self.assertEqual(self.pair(WHOLE,WHOLE+"%32 = OpLoad %10 %12\n")["unsupported_member_pairs"],1)
    def test_other_member(self):
        self.assertEqual(self.pair(WHOLE,WHOLE+"%32 = OpAccessChain %25 %12 %22\n%33 = OpLoad %1 %32\n")["equal_nonzero_access_multisets"],1)
    def test_conflicting_name(self):
        q=compare(FIX+WHOLE,FIX.replace("unity_SHAr","conflicting")+WHOLE);self.assertEqual(q["candidate_members"],0)
    def test_offset(self):
        q=compare(FIX+WHOLE,layout.stripped(FIX).replace("Offset 16","Offset 32")+WHOLE);self.assertEqual(q["candidate_members"],0)
    def test_multiplicity(self):
        self.assertEqual(self.pair(WHOLE,WHOLE+"%32 = OpLoad %2 %30\n")["differing_access_multisets"],1)
    def test_no_identity(self):
        q=self.pair(WHOLE,WHOLE);self.assertFalse(q["descriptor_identity_compared"] or q["semantic_identity_verified"] or q["runtime_binding_verified"])
if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if result.wasSuccessful():print("GT_SH_PAIRED_MEMBER_LOAD_FIXTURE_PASS="+str(result.testsRun))
    raise SystemExit(0 if result.wasSuccessful() else 2)
