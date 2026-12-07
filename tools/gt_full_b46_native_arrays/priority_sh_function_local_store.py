"""Strict SPIR-V Function-local store/load diagnostic, source-free controls.

Only nonescaping direct Function variables and exact same-block reaching stores.
Not a memory SSA implementation; Private/global/alias/cross-block paths remain
unresolved. No original shader, output causality, or runtime binding claim.
"""
import collections
import unittest

CATEGORIES=("admitted_same_block","not_direct_function","invalid_type",
            "pointer_escape_or_unsupported_use","invalid_scope",
            "no_load_before_overwrite","cross_block_only","unsupported_barrier")
TERMINATORS={"OpBranch","OpBranchConditional","OpSwitch","OpReturn",
             "OpReturnValue","OpKill","OpUnreachable","OpTerminateInvocation"}
BARRIERS={"OpFunctionCall","OpControlBarrier","OpMemoryBarrier","OpCopyMemory","OpCopyMemorySized"}

class Index:
    def __init__(self,records,value_types):
        if len(records)>500000:raise ValueError("record_bound")
        self.records=records
        self.value_types=value_types
        self.defs={}
        self.uses=collections.defaultdict(list)
        self.scope=[]
        function=block=None
        terminated=False
        for i,(d,op,v) in enumerate(records):
            if d is not None:
                if d in self.defs:raise ValueError("duplicate_result")
                self.defs[d]=i
            if op=="OpFunction":
                if function is not None:raise ValueError("nested_function")
                function=d;block=None;terminated=False
            elif op=="OpLabel":
                if function is None:raise ValueError("label_scope")
                block=d;terminated=False
            self.scope.append((function,block) if not terminated else (function,None))
            if op in TERMINATORS:terminated=True
            if op=="OpFunctionEnd":
                function=block=None;terminated=False
            for x in set(v):
                if isinstance(x,str) and x.startswith("%"):self.uses[x].append(i)

    def edges(self,store_index):
        if not 0<=store_index<len(self.records):raise ValueError("store_index")
        d,op,v=self.records[store_index]
        if d is not None or op!="OpStore" or len(v)!=2:return 1,()
        ptr,val=v
        if ptr==val or ptr not in self.defs:return 1,()
        vi=self.defs[ptr];vd,vo,vv=self.records[vi]
        if vo!="OpVariable" or len(vv)!=2 or vv[1]!="Function":return 1,()
        pt=vv[0]
        if pt not in self.defs:return 2,()
        _,po,pv=self.records[self.defs[pt]]
        if po!="OpTypePointer" or len(pv)!=2 or pv[0]!="Function":return 2,()
        pointee=pv[1]
        if self.value_types.get(val)!=pointee:return 2,()
        fn,block=self.scope[store_index]
        if fn is None or block is None or self.scope[vi][0]!=fn or self.scope[vi][1] is None or vi>=store_index:return 4,()
        direct=[]
        for j in self.uses[ptr]:
            rd,ro,rv=self.records[j]
            if ro=="OpStore" and rd is None and len(rv)==2 and rv[0]==ptr and rv[1]!=ptr:
                if self.value_types.get(rv[1])!=pointee:return 2,()
            elif ro=="OpLoad" and rd is not None and rv==[pointee,ptr] and self.value_types.get(rd)==pointee:
                pass
            else:return 3,()
            if self.scope[j][0]!=fn or self.scope[j][1] is None:return 4,()
            direct.append(j)
        if len(direct)>4096:return 3,()
        loads=[];cross=False;stop=None
        for j in direct:
            if j<=store_index:continue
            rd,ro,rv=self.records[j]
            if self.scope[j]!=(fn,block):
                cross|=ro=="OpLoad"
                continue
            if ro=="OpStore":stop=j;break
            loads.append((j,rd))
        if loads:
            # A call/barrier between the store and a candidate reload is kept
            # unresolved rather than silently treating it as a pure SSA edge.
            last=loads[-1][0]
            if any(self.records[j][1] in BARRIERS for j in range(store_index+1,last)):
                return 7,()
            return 0,tuple(rd for _,rd in loads)
        return (6 if cross and stop is None else 5),()

def fixture(body,storage="Function",value_type="%t"):
    lines=[("%t","OpTypeFloat",["32"]),("%p","OpTypePointer",[storage,"%t"]),
           ("%v","OpConstant",["%t","1"]),("%w","OpConstant",["%t","2"]),
           ("%f","OpFunction",["%t","None","%ft"]),("%b","OpLabel",[]),
           ("%ptr","OpVariable",["%p",storage])]
    lines+=body
    lines+=[(None,"OpReturn",[]),(None,"OpFunctionEnd",[])]
    types={"%v":value_type,"%w":"%t"}
    types.update({d:v[0] for d,op,v in lines if op=="OpLoad" and d})
    return Index(lines,types)

STORE=(None,"OpStore",["%ptr","%v"])
LOAD=("%a","OpLoad",["%t","%ptr"])
OVERWRITE=(None,"OpStore",["%ptr","%w"])

class Controls(unittest.TestCase):
    def test_direct(self):self.assertEqual(fixture([STORE,LOAD]).edges(7),(0,("%a",)))
    def test_multiple(self):self.assertEqual(fixture([STORE,LOAD,("%c","OpLoad",["%t","%ptr"])]).edges(7),(0,("%a","%c")))
    def test_overwrite(self):self.assertEqual(fixture([STORE,OVERWRITE,LOAD]).edges(7),(5,()))
    def test_before_overwrite(self):self.assertEqual(fixture([STORE,LOAD,OVERWRITE,("%c","OpLoad",["%t","%ptr"])]).edges(7),(0,("%a",)))
    def test_before_store(self):self.assertEqual(fixture([LOAD,STORE]).edges(8),(5,()))
    def test_private(self):self.assertEqual(fixture([STORE,LOAD],"Private").edges(7),(1,()))
    def test_bad_value(self):self.assertEqual(fixture([STORE,LOAD],value_type="%other").edges(7),(2,()))
    def test_wrong_load(self):self.assertEqual(fixture([STORE,("%a","OpLoad",["%other","%ptr"])]).edges(7),(3,()))
    def test_alias(self):self.assertEqual(fixture([STORE,LOAD,("%alias","OpCopyObject",["%p","%ptr"])]).edges(7),(3,()))
    def test_pointer_argument(self):self.assertEqual(fixture([STORE,("%x","OpFunctionCall",["%t","%g","%ptr"]),LOAD]).edges(7),(3,()))
    def test_volatile(self):self.assertEqual(fixture([STORE,("%a","OpLoad",["%t","%ptr","Volatile"])]).edges(7),(3,()))
    def test_cross_block(self):self.assertEqual(fixture([STORE,(None,"OpBranch",["%b2"]),("%b2","OpLabel",[]),LOAD]).edges(7),(6,()))
    def test_barrier(self):self.assertEqual(fixture([STORE,(None,"OpMemoryBarrier",["%scope","%sem"]),LOAD]).edges(7),(7,()))
    def test_call(self):self.assertEqual(fixture([STORE,("%x","OpFunctionCall",["%t","%g"]),LOAD]).edges(7),(7,()))
    def test_outside_scope(self):self.assertEqual(fixture([STORE,(None,"OpReturn",[]),LOAD]).edges(7),(4,()))
    def test_no_load(self):self.assertEqual(fixture([STORE]).edges(7),(5,()))
    def test_other_store(self):self.assertEqual(fixture([STORE,LOAD]).edges(8),(1,()))
    def test_duplicate(self):
        with self.assertRaises(ValueError):fixture([STORE,LOAD,LOAD])

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_SH_FUNCTION_LOCAL_STORE_FIXTURE_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)
