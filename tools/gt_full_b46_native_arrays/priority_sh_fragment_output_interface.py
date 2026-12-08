"""Exact fragment entry-point interface and direct vec4 output slot diagnostic.

Replay the tested store-boundary classifier unchanged. Admit only a direct
32-bit float vector output in the single Fragment entry point's interface,
with exact direct Location / optional Component / Index decoration. BuiltIn,
group decorations, malformed or unsupported layouts remain unresolved. No
framebuffer binding, value dependency, execution or causal proof.
"""
import re
import unittest
import priority_sh_component_store_boundary as boundary
from priority_sh_function_local_store import Index

old=boundary.old
need=old.need
MAX_LOCATION=63
MAX_INTERFACE=4096
MAX_SCAN=500000
SAFE_DECORATIONS={"RelaxedPrecision","Invariant"}
KEYS={"Location","Component","Index","BuiltIn"}
FLAGS=("new_memory_edges_followed","value_dependency_verified","output_causality_verified",
       "runtime_binding_verified","framebuffer_binding_verified","control_feasibility_verified")

def decoration(idx,ptr):
    values={}
    for j in idx.uses[ptr]:
        d,op,a=idx.records[j]
        if op=="OpDecorate":
            need(d is None and idx.scope[j]==(None,None) and len(a)>=2 and a[0]==ptr,"interface_decoration_shape")
            k=a[1]
            need(k not in values,"interface_duplicate_decoration")
            if k in SAFE_DECORATIONS:
                need(len(a)==2,"interface_decoration_shape")
                values[k]=True
            elif k in KEYS:
                need(len(a)==3,"interface_decoration_shape")
                if k=="BuiltIn":
                    need(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",a[2]) is not None,"interface_builtin_token")
                    values[k]=True
                else:
                    values[k]=old.decimal(a[2],MAX_LOCATION if k=="Location" else 3 if k=="Component" else 1)
            else:raise old.Unresolved("interface_unknown_decoration")
        elif op in ("OpGroupDecorate","OpGroupMemberDecorate","OpDecorateId","OpDecorateString",
                    "OpDecorateStringGOOGLE","OpMemberDecorate","OpMemberDecorateStringGOOGLE"):
            raise old.Unresolved("interface_indirect_decoration")
    need(not ("BuiltIn" in values and any(k in values for k in ("Location","Component","Index"))),"interface_conflicting_decoration")
    need("BuiltIn" not in values,"interface_builtin_not_vec4_color")
    need("Location" in values,"interface_location_missing")
    need(values.get("Component",0)==0,"interface_component_vec4")
    return values["Location"],values.get("Index",0),"Component" in values,"Index" in values

def entry(idx,fn,ptr):
    entries=[(j,d,a) for j,(d,op,a) in enumerate(idx.records) if op=="OpEntryPoint"]
    need(len(entries)==1,"interface_entry_population")
    j,d,a=entries[0]
    need(d is None and idx.scope[j]==(None,None) and 3<=len(a)<=MAX_INTERFACE+3
         and a[0]=="Fragment" and a[1]==fn,"interface_fragment_entry")
    # The pinned parser preserves an ordinary single-token quoted name or
    # its unquoted token. Reject split/ambiguous strings, never expose names.
    name=a[2]
    need(re.fullmatch(r'"[A-Za-z_][A-Za-z0-9_]{0,127}"|[A-Za-z_][A-Za-z0-9_]{0,127}',name) is not None,
         "interface_entry_name")
    fi,fo,fa=old.definition(idx,fn)
    need(fo=="OpFunction" and j<fi and len(fa)==3,"interface_entry_function")
    ids=a[3:]
    need(len(set(ids))==len(ids) and all(x.startswith("%") for x in ids),"interface_entry_ids")
    need(ptr in ids,"interface_output_not_listed")
    for v in ids:
        vi,vo,va=old.definition(idx,v)
        need(vo=="OpVariable" and idx.scope[vi]==(None,None) and len(va) in (2,3) and vi<fi,
             "interface_variable")
    return len(ids)

def classify(idx,load_id,mask):
    p=boundary.classify(idx,load_id,mask)
    try:
        need(p["status"]=="classified" and p["category"]=="output_direct" and p["path_depth"]==0
             and p["stored_leaf_count"]==4 and p["output_owned_leaf_count"]==3,"interface_prior_boundary")
        i,op,a=old.definition(idx,load_id)
        scalar,width,vector=boundary.project.shape(idx,a[0],i)
        si,so,sa=old.definition(idx,scalar)
        need(vector and width==4 and mask==7 and so=="OpTypeFloat" and sa==["32"],"interface_float32_vec4")
        j=idx.uses[load_id][0];ptr=idx.records[j][2][0];fn,block=idx.scope[j]
        need(len(idx.records)<=MAX_SCAN and fn is not None and block is not None,"interface_scope_bound")
        population=entry(idx,fn,ptr)
        loc,index,explicit_component,explicit_index=decoration(idx,ptr)
        # This slot is a SPIR-V interface declaration, not an attachment ID.
        # Do not return pointer, entry-point or raw identifiers.
        r={"status":"classified","prior":p,"location":loc,"index":index,
           "explicit_component":explicit_component,"explicit_index":explicit_index,
           "entry_interface_population":population,"declared_lane_mask":15,"historical_lane_mask":7}
        r.update({k:False for k in FLAGS})
        return r
    except old.Unresolved as e:
        return {"status":str(e),"prior":p}

def fixture(decorations=None,entrypoint='OpEntryPoint Fragment %fn "main" %out',body=None,header=None):
    h=boundary.HEADER if header is None else header
    dec="OpDecorate %out Location 0\n" if decorations is None else decorations
    text=entrypoint+"\n"+dec+h+(boundary.LOAD+boundary.STORE if body is None else body)+"\nOpReturn\nOpFunctionEnd\n"
    records=[];types={}
    typed=old.CHAINS|{"OpVariable","OpConstant","OpLoad","OpCopyObject","OpUndef"}
    for line in text.splitlines():
        a=line.split()
        if not a:continue
        if len(a)>=3 and a[1]=="=":
            d,op,v=a[0],a[2],a[3:]
            if op in typed:types[d]=v[0]
        else:d,op,v=None,a[0],a[1:]
        records.append((d,op,v))
    return classify(Index(records,types),"%l",7)

class Controls(unittest.TestCase):
    def test_location_zero(self):
        q=fixture();self.assertEqual((q["status"],q["location"],q["index"],q["declared_lane_mask"],q["historical_lane_mask"]),("classified",0,0,15,7))
        self.assertFalse(any(q[k] for k in FLAGS))
    def test_location_and_index(self):
        q=fixture("OpDecorate %out Location 3\nOpDecorate %out Index 1\nOpDecorate %out Component 0\n")
        self.assertEqual((q["location"],q["index"],q["explicit_component"],q["explicit_index"]),(3,1,True,True))
    def test_precision(self):self.assertEqual(fixture("OpDecorate %out Location 1\nOpDecorate %out RelaxedPrecision\n")["status"],"classified")
    def test_missing_location(self):self.assertEqual(fixture("")["status"],"interface_location_missing")
    def test_duplicate_location(self):self.assertEqual(fixture("OpDecorate %out Location 0\nOpDecorate %out Location 0\n")["status"],"interface_duplicate_decoration")
    def test_builtin(self):self.assertEqual(fixture("OpDecorate %out BuiltIn FragDepth\n")["status"],"interface_builtin_not_vec4_color")
    def test_conflict(self):self.assertEqual(fixture("OpDecorate %out Location 0\nOpDecorate %out BuiltIn FragDepth\n")["status"],"interface_conflicting_decoration")
    def test_nonzero_component(self):self.assertEqual(fixture("OpDecorate %out Location 0\nOpDecorate %out Component 1\n")["status"],"interface_component_vec4")
    def test_invalid_index(self):self.assertEqual(fixture("OpDecorate %out Location 0\nOpDecorate %out Index 2\n")["status"],"index_range")
    def test_invalid_location(self):self.assertEqual(fixture("OpDecorate %out Location 64\n")["status"],"index_range")
    def test_malformed(self):self.assertEqual(fixture("OpDecorate %out Location 0 1\n")["status"],"interface_decoration_shape")
    def test_unknown(self):self.assertEqual(fixture("OpDecorate %out Location 0\nOpDecorate %out Flat\n")["status"],"interface_unknown_decoration")
    def test_group(self):self.assertEqual(fixture("OpDecorate %out Location 0\nOpGroupDecorate %g %out\n")["status"],"interface_indirect_decoration")
    def test_no_entry(self):self.assertEqual(fixture(entrypoint="")["status"],"interface_entry_population")
    def test_multi_entry(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Fragment %fn "main" %out\nOpEntryPoint Fragment %fn "alt" %out')["status"],"interface_entry_population")
    def test_vertex(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Vertex %fn "main" %out')["status"],"interface_fragment_entry")
    def test_other_function(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Fragment %other "main" %out')["status"],"interface_fragment_entry")
    def test_not_listed(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Fragment %fn "main" %input')["status"],"interface_output_not_listed")
    def test_duplicate_interface(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Fragment %fn "main" %out %out')["status"],"interface_entry_ids")
    def test_bad_interface(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Fragment %fn "main" %out %v')["status"],"interface_variable")
    def test_bad_name(self):self.assertEqual(fixture(entrypoint='OpEntryPoint Fragment %fn "two words" %out')["status"],"interface_entry_name")
    def test_private_boundary(self):self.assertEqual(fixture(body=boundary.LOAD+"OpStore %root %l\n")["status"],"interface_prior_boundary")
    def test_float64(self):self.assertEqual(fixture(header=boundary.HEADER.replace("OpTypeFloat 32","OpTypeFloat 64"))["status"],"interface_float32_vec4")
    def test_uint(self):self.assertEqual(fixture(header=boundary.HEADER.replace("OpTypeFloat 32","OpTypeInt 32 0"))["status"],"interface_float32_vec4")
    def test_unquoted_parser_name(self):self.assertEqual(fixture(entrypoint="OpEntryPoint Fragment %fn main %out")["status"],"classified")

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_SH_FRAGMENT_OUTPUT_INTERFACE_FIXTURE_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)
