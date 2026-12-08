"""Strict typed destination census at the already observed SSA store boundary.

Identify only syntactic writes, never follow a memory edge, infer execution,
or claim the historical value depends on SH. No original input is required.
"""
import unittest
import priority_sh_private_component_projection as project
from priority_sh_function_local_store import Index

old=project.old
need=old.need
STORAGE=("Output","Private","Function")
CATEGORIES=tuple(s.lower()+"_"+k for s in STORAGE for k in ("direct","access_chain"))
MAX_DEPTH=old.DEPTH

def pointer(idx,t,before):
    i,op,a=old.definition(idx,t)
    need(i<before and idx.scope[i]==(None,None) and op=="OpTypePointer" and len(a)==2,
         "boundary_pointer_type")
    need(a[0] in STORAGE,"boundary_storage")
    return tuple(a)

def resolve(idx,value,before,scope,depth=0):
    need(depth<=MAX_DEPTH,"boundary_depth")
    i,op,a=old.definition(idx,value)
    need(i<before and a and idx.value_types.get(value)==a[0],"boundary_pointer_identity")
    storage,t=pointer(idx,a[0],i)
    if op=="OpVariable":
        need(len(a) in (2,3) and a[1]==storage,"boundary_variable")
        if storage=="Function":
            need(idx.scope[i]==scope,"boundary_function_scope")
        else:need(idx.scope[i]==(None,None),"boundary_global_scope")
        if len(a)==3:
            need(storage!="Output","boundary_output_initializer")
            vi,vo,va=old.definition(idx,a[2])
            need(vi<i and idx.scope[vi]==(None,None) and
                 vo in ("OpConstant","OpConstantComposite","OpConstantNull","OpUndef") and
                 idx.value_types.get(a[2])==t,"boundary_initializer")
        return storage,t,()
    need(op in old.CHAINS and len(a)>=3 and idx.scope[i]==scope,"boundary_pointer_operation")
    s,base,path=resolve(idx,a[1],i,scope,depth+1)
    need(s==storage and len(path)+len(a[2:])<=MAX_DEPTH,"boundary_chain_storage_or_depth")
    for token in a[2:]:
        n=old.constant_index(idx,token,i)
        base=old.element_type(idx,base,n,i);path+=(n,)
    need(base==t,"boundary_chain_type")
    return storage,t,path

def classify(idx,load_id,mask):
    # Re-run the unchanged prior structural census. This adapter is restricted
    # to its exact observed one-direct-store-only pattern, not other graphs.
    r=project.trace(idx,load_id,mask)
    try:
        need(r["uses"]==1 and r["accepted_operations"]==[0,0,0] and
             r["terminal_uses"]==[0,0,0,0,1],"boundary_prior_pattern")
        i,op,a=old.definition(idx,load_id)
        need(op=="OpLoad" and len(a)==2 and idx.value_types.get(load_id)==a[0],"boundary_load")
        _,width,vec=project.shape(idx,a[0],i)
        need(vec and width==4 and mask==7,"boundary_seed")
        uses=idx.uses[load_id];need(len(uses)==1,"boundary_use_identity")
        j=uses[0];d,op,v=idx.records[j];scope=idx.scope[i]
        need(j>i and idx.scope[j]==scope and d is None and op=="OpStore" and len(v)==2
             and v[1]==load_id and v[0]!=load_id,"boundary_store_operand")
        storage,t,path=resolve(idx,v[0],j,scope)
        need(t==a[0],"boundary_pointee_mismatch")
        c=storage.lower()+("_access_chain" if path else "_direct")
        need(c in CATEGORIES,"boundary_category")
        return {"status":"classified","prior":r,"category":c,"path_depth":len(path),
                "stored_leaf_count":width,"historical_owned_leaf_count":mask.bit_count(),
                "output_owned_leaf_count":mask.bit_count() if storage=="Output" else 0,
                "new_memory_edges_followed":False,"value_dependency_verified":False,
                "output_causality_verified":False,"runtime_binding_verified":False}
    except old.Unresolved as e:
        return {"status":str(e),"prior":r}

HEADER="""%f = OpTypeFloat 32
%i = OpTypeInt 32 1
%zero = OpConstant %i 0
%one = OpConstant %i 1
%two = OpConstant %i 2
%v = OpTypeVector %f 4
%s = OpTypeStruct %v %v
%a = OpTypeArray %v %two
%pp = OpTypePointer Private %v
%op = OpTypePointer Output %v
%os = OpTypePointer Output %s
%oa = OpTypePointer Output %a
%fp = OpTypePointer Function %v
%ip = OpTypePointer Input %v
%scalar = OpTypePointer Output %f
%root = OpVariable %pp Private
%out = OpVariable %op Output
%struct = OpVariable %os Output
%array = OpVariable %oa Output
%input = OpVariable %ip Input
%fn = OpFunction %f None %ft
%b = OpLabel
"""
def fixture(body,mask=7):
    records=[];types={}
    typed=old.CHAINS|{"OpVariable","OpConstant","OpLoad","OpCopyObject","OpUndef","OpPhi"}
    for line in (HEADER+body+"\nOpReturn\nOpFunctionEnd\n").splitlines():
        a=line.split()
        if not a:continue
        if len(a)>=3 and a[1]=="=":
            d,op,v=a[0],a[2],a[3:]
            if op in typed:types[d]=v[0]
        else:d,op,v=None,a[0],a[1:]
        records.append((d,op,v))
    return classify(Index(records,types),"%l",mask)

LOAD="%l = OpLoad %v %root\n"
STORE="OpStore %out %l\n"
CHAIN="%p = OpAccessChain %op %struct %one\n"
class Controls(unittest.TestCase):
    def check(self,body,cat,depth):
        q=fixture(body);self.assertEqual((q["status"],q["category"],q["path_depth"]),("classified",cat,depth))
        self.assertEqual((q["stored_leaf_count"],q["historical_owned_leaf_count"]),(4,3))
        self.assertEqual(q["output_owned_leaf_count"],3 if cat.startswith("output_") else 0)
        self.assertFalse(any(q[k] for k in ("new_memory_edges_followed","value_dependency_verified","output_causality_verified","runtime_binding_verified")))
    def test_output_direct(self):self.check(LOAD+STORE,"output_direct",0)
    def test_output_member(self):self.check(LOAD+CHAIN+"OpStore %p %l\n","output_access_chain",1)
    def test_output_array(self):self.check(LOAD+"%p = OpInBoundsAccessChain %op %array %one\nOpStore %p %l\n","output_access_chain",1)
    def test_private(self):self.check(LOAD+"OpStore %root %l\n","private_direct",0)
    def test_function(self):self.check("%local = OpVariable %fp Function\n"+LOAD+"OpStore %local %l\n","function_direct",0)
    def test_input_rejected(self):self.assertEqual(fixture(LOAD+"OpStore %input %l\n")["status"],"boundary_storage")
    def test_pointer_copy(self):self.assertEqual(fixture(LOAD+"%p = OpCopyObject %op %out\nOpStore %p %l\n")["status"],"boundary_pointer_operation")
    def test_dynamic_index(self):self.assertEqual(fixture(LOAD+"%d = OpUndef %i\n%p = OpAccessChain %op %struct %d\nOpStore %p %l\n")["status"],"nonconstant_index")
    def test_range(self):self.assertEqual(fixture(LOAD+"%p = OpAccessChain %op %struct %two\nOpStore %p %l\n")["status"],"struct_index")
    def test_bad_chain_type(self):self.assertEqual(fixture(LOAD+"%p = OpAccessChain %scalar %struct %one\nOpStore %p %l\n")["status"],"boundary_chain_type")
    def test_bad_pointee(self):self.assertEqual(fixture(LOAD+"OpStore %struct %l\n")["status"],"boundary_pointee_mismatch")
    def test_multiple_uses(self):self.assertEqual(fixture(LOAD+STORE+STORE)["status"],"boundary_prior_pattern")
    def test_no_use(self):self.assertEqual(fixture(LOAD)["status"],"boundary_prior_pattern")
    def test_volatile(self):self.assertEqual(fixture(LOAD+"OpStore %out %l Volatile\n")["status"],"boundary_store_operand")
    def test_wrong_operand(self):self.assertEqual(fixture(LOAD+"OpStore %l %out\n")["status"],"boundary_store_operand")
    def test_cross_scope(self):self.assertEqual(fixture(LOAD+"OpBranch %b2\n%b2 = OpLabel\n"+STORE)["status"],"boundary_prior_pattern")
    def test_barrier(self):self.assertEqual(fixture(LOAD+"OpMemoryBarrier %zero %one\n"+STORE)["status"],"boundary_prior_pattern")
    def test_wrong_mask(self):self.assertEqual(fixture(LOAD+STORE,3)["status"],"boundary_seed")
    def test_cross_scope_chain(self):self.assertEqual(fixture(CHAIN+"OpBranch %b2\n%b2 = OpLabel\n"+LOAD+"OpStore %p %l\n")["status"],"boundary_pointer_operation")
    def test_chain_storage(self):self.assertEqual(fixture(LOAD+"%p = OpAccessChain %pp %struct %one\nOpStore %p %l\n")["status"],"boundary_chain_storage_or_depth")

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_SH_COMPONENT_STORE_BOUNDARY_FIXTURE_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)
