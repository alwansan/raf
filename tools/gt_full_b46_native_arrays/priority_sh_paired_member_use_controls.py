"""Strict bounded syntactic SSA use diagnostics after exact SH load admission.
No pointer alias, memory forwarding, dynamic dispatch, reachability or output
causality inference. Preserve the original paired member load gate unchanged.
"""
import collections,re,unittest
import priority_sh_paired_member_load_controls as load
need=load.need
ID=load.ID
IGNORE=load.IGNORE
def census_with_ids(text,roots,selected):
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
    ptr={};tainted=set();counts=collections.Counter();sites=collections.defaultdict(list)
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
                else:
                    counts[root,member,path]+=1;sites[root,member,path].append(dst)
        elif op!="OpVariable":
            # Unknown pointer transforms or use of a root/SH pointer are
            # not silently interpreted as loads, even if an exact load exists.
            for x in v:
                if x in ptr:
                    root,member,_,_=ptr[x]
                    if member is None or member in selected.get(root,set()):tainted.add(root)
    return counts,tainted,sites

# Follow only operands explicitly described by the instruction shape.
UNARY={"OpCopyObject","OpFNegate","OpConvertFToS","OpConvertFToU","OpFConvert","OpBitcast"}
BINARY={"OpFAdd","OpFSub","OpFMul","OpFDiv","OpFRem","OpFMod","OpDot","OpVectorTimesScalar","OpFOrdEqual","OpFOrdNotEqual","OpFOrdLessThan","OpFOrdGreaterThan","OpFOrdLessThanEqual","OpFOrdGreaterThanEqual"}
TERMINALS=("dead_end","direct_output_store","direct_local_store","other_store","control_use","return_use","unsupported_use","budget_or_cycle")
def use_records(text):
    records=[];defined=set();variables={};uses=collections.defaultdict(list)
    for line in text.splitlines():
        s=line.strip()
        if not s or s.startswith(";"):continue
        a=s.split();dst=None
        if len(a)>=3 and a[1]=="=":
            dst=a[0];need(ID.fullmatch(dst) is not None and dst not in defined,"use_unique_result");defined.add(dst);a=a[2:]
        op,*v=a
        if op in IGNORE:continue
        if op=="OpVariable" and dst is not None and len(v)>=2:variables[dst]=v[1]
        j=len(records);records.append((dst,op,v))
        for x in set(v):
            if ID.fullmatch(x):uses[x].append(j)
    need(len(records)<=500000,"use_module_bound")
    return records,variables,uses
def classify_use(value,record,variables):
    dst,op,v=record
    if op=="OpStore" and dst is None and len(v)==2 and v[1]==value and v[0]!=value:
        storage=variables.get(v[0])
        return ("direct_output_store" if storage=="Output" else "direct_local_store" if storage in ("Function","Private") else "other_store",None)
    if op=="OpBranchConditional" and dst is None and len(v) in (3,5) and v[0]==value and value not in v[1:]:return "control_use",None
    if op=="OpSwitch" and dst is None and len(v)>=2 and v[0]==value and value not in v[1:]:return "control_use",None
    if op=="OpReturnValue" and dst is None and v==[value]:return "return_use",None
    if dst is not None and v and v[0]!=value:
        if op in UNARY and len(v)==2 and v[1]==value:return None,dst
        if op in BINARY and len(v)==3 and value in v[1:]:return None,dst
        if op=="OpCompositeExtract" and len(v)>=3 and v[1]==value and all(re.fullmatch(r"[0-9]+",x) for x in v[2:]):return None,dst
        if op=="OpVectorShuffle" and len(v)>=4 and value in v[1:3] and all(re.fullmatch(r"[0-9]+",x) for x in v[3:]):return None,dst
        if op=="OpCompositeConstruct" and len(v)>=2 and value in v[1:]:return None,dst
        if op=="OpSelect" and len(v)==4 and value in v[1:]:return None,dst
    return "unsupported_use",None
def trace(value,records,variables,uses,limit=128):
    # Unique SSA edges; a convergence is not a cycle. Stop at memory stores,
    # calls, phi, pointer transforms or any unrecognized operand position.
    pending=[(value,())];seen=set();term=set()
    while pending:
        v,anc=pending.pop()
        if v in anc:term.add("budget_or_cycle");continue
        if v in seen:continue
        if len(seen)>=limit:term.add("budget_or_cycle");break
        seen.add(v)
        js=uses.get(v,[])
        if not js:term.add("dead_end")
        for j in js:
            t,d=classify_use(v,records[j],variables)
            if t:term.add(t)
            elif d is not None:
                if len(pending)>=4096:term.add("budget_or_cycle");break
                pending.append((d,anc+(v,)))
    return tuple(int(t in term) for t in TERMINALS)
def compare(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous)
    ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=census_with_ids(named,left,ls);rc,rt,rids=census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"exact_old_load_replay")
    lp=use_records(named);rp=use_records(anonymous)
    out=dict(candidate_members=len(pairs),unsupported_load_member_pairs=0,zero_load_member_pairs=0,differing_load_multisets=0,equal_use_signature_multisets=0,differing_use_signature_multisets=0,cpu_traced_loads=0,unity_traced_loads=0,cpu_terminal_presence=[0]*len(TERMINALS),unity_terminal_presence=[0]*len(TERMINALS),terminal_categories=list(TERMINALS),runtime_binding_verified=False,output_causality_verified=False,negative_absence_proven=False)
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:out["unsupported_load_member_pairs"]+=1;continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j}
        rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:out["differing_load_multisets"]+=1;continue
        if not la:out["zero_load_member_pairs"]+=1;continue
        def signatures(groups,parsed,prefix):
            out[prefix+"_traced_loads"]+=sum(map(len,groups.values()))
            sig=collections.Counter()
            for path,ids in groups.items():
                for i in ids:
                    s=trace(i,*parsed);sig[path,s]+=1
                    for k,n in enumerate(s):out[prefix+"_terminal_presence"][k]+=n
            return sig
        l=signatures(la,lp,"cpu");r=signatures(rb,rp,"unity")
        out["equal_use_signature_multisets" if l==r else "differing_use_signature_multisets"]+=1
    need(sum(out[k] for k in ("unsupported_load_member_pairs","zero_load_member_pairs","differing_load_multisets","equal_use_signature_multisets","differing_use_signature_multisets"))==len(pairs),"use_partition")
    return out
BASE=load.FIX+load.WHOLE
def sig(extra,limit=128):return trace("%31",*use_records(BASE+extra),limit=limit)
class Controls(unittest.TestCase):
    def test_dead(self):self.assertEqual(sig(""),(1,0,0,0,0,0,0,0))
    def test_output(self):self.assertEqual(sig("%40 = OpVariable %99 Output\nOpStore %40 %31\n"),(0,1,0,0,0,0,0,0))
    def test_local_no_forward(self):self.assertEqual(sig("%40 = OpVariable %99 Function\nOpStore %40 %31\n%41 = OpLoad %2 %40\n"),(0,0,1,0,0,0,0,0))
    def test_indirect_store(self):self.assertEqual(sig("OpStore %40 %31\n"),(0,0,0,1,0,0,0,0))
    def test_copy_arithmetic(self):self.assertEqual(sig("%40 = OpCopyObject %2 %31\n%41 = OpFAdd %2 %40 %40\nOpReturnValue %41\n"),(0,0,0,0,0,1,0,0))
    def test_phi_unsupported(self):self.assertEqual(sig("%40 = OpPhi %2 %31 %90\n"),(0,0,0,0,0,0,1,0))
    def test_call_unsupported(self):self.assertEqual(sig("%40 = OpFunctionCall %2 %90 %31\n"),(0,0,0,0,0,0,1,0))
    def test_control(self):self.assertEqual(sig("OpBranchConditional %31 %90 %91\n"),(0,0,0,0,1,0,0,0))
    def test_multi_terminal(self):self.assertEqual(sig("OpReturnValue %31\nOpStore %40 %31\n"),(0,0,0,1,0,1,0,0))
    def test_budget(self):self.assertEqual(sig("%40 = OpCopyObject %2 %31\n",1),(0,0,0,0,0,0,0,1))
    def test_converge(self):self.assertEqual(sig("%40 = OpCopyObject %2 %31\n%41 = OpCopyObject %2 %31\n%42 = OpFAdd %2 %40 %41\nOpReturnValue %42\n"),(0,0,0,0,0,1,0,0))
    def test_wrong_operand(self):self.assertEqual(sig("%40 = OpCopyObject %31 %22\n"),(0,0,0,0,0,0,1,0))
    def test_pair_equal(self):
        q=compare(BASE,load.layout.stripped(BASE));self.assertEqual(q["equal_use_signature_multisets"],1);self.assertEqual(q["cpu_traced_loads"],1)
    def test_pair_different(self):
        q=compare(BASE+"OpReturnValue %31\n",load.layout.stripped(BASE));self.assertEqual(q["differing_use_signature_multisets"],1)
    def test_zero(self):
        q=compare(load.FIX,load.layout.stripped(load.FIX));self.assertEqual(q["zero_load_member_pairs"],1);self.assertFalse(q["negative_absence_proven"])
    def test_old_taint(self):
        q=compare(BASE,load.layout.stripped(BASE)+"%40 = OpCopyObject %24 %30\n");self.assertEqual(q["unsupported_load_member_pairs"],1)
if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if result.wasSuccessful():print("GT_SH_PAIRED_MEMBER_USE_FIXTURE_PASS="+str(result.testsRun))
    raise SystemExit(0 if result.wasSuccessful() else 2)
