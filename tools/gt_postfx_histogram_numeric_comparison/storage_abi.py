"""Bounded raw SPIR-V storage-word ABI witness; no resource contents or names."""
import argparse
import struct
import unittest

class AbiError(ValueError):
    pass

def require(ok,reason):
    if not ok:raise AbiError(reason)

def word_layout(data,set_no,binding_no):
    require(20<=len(data)<=8*1024*1024 and len(data)%4==0,"module_size")
    w=struct.unpack("<"+"I"*(len(data)//4),data)
    require(w[0]==0x07230203 and w[4]==0 and 1<w[3]<=1<<24,"module_header")
    types={};constants={};variables={};decos={};offsets={}
    def put(d,k,v):
        require(k not in d,"duplicate_metadata")
        d[k]=v
    def ident(x):
        require(0<x<w[3],"id_bound")
        return x
    i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535
        require(n>=1 and i+n<=len(w),"instruction_bounds")
        a=w[i+1:i+n]
        if 19<=op<=33:
            require(len(a)>=1,"type_operands")
            put(types,ident(a[0]),(op,a[1:]))
        elif op==43:
            require(len(a)>=3,"constant_operands")
            put(constants,ident(a[1]),(ident(a[0]),a[2:]))
        elif op==59:
            require(len(a) in (3,4),"variable_operands")
            put(variables,ident(a[1]),(ident(a[0]),a[2]))
        elif op==71 and len(a)>=2 and a[1] in (2,3,6,33,34):
            require(len(a)==(2 if a[1] in (2,3) else 3),"decoration_operands")
            put(decos,(ident(a[0]),a[1]),a[2] if len(a)==3 else True)
        elif op==72 and len(a)>=3 and a[2]==35:
            require(len(a)==4,"member_offset_operands")
            put(offsets,(ident(a[0]),a[1]),a[3])
        i+=n
    hits=[v for v in variables if decos.get((v,34))==set_no and decos.get((v,33))==binding_no]
    require(len(hits)==1,"descriptor_identity")
    ptr,storage=variables[hits[0]]
    require(storage in (2,12),"storage_class")
    def ty(k):
        require(k in types,"unknown_type")
        return types[k]
    op,a=ty(ptr)
    require(op==32 and len(a)==2 and a[0]==storage,"storage_pointer")
    root=a[1]
    require(decos.get((root,3 if storage==2 else 2)) is True,"storage_block")
    op,a=ty(root)
    require(op==30 and len(a)==1 and offsets.get((root,0))==0,"root_member")
    array=a[0];op,a=ty(array)
    require(op==29 and len(a)==1 and decos.get((array,6))==4,"runtime_array_stride")
    current=a[0];wrappers=[];seen={root,array}
    for _ in range(9):
        require(current not in seen,"type_cycle")
        seen.add(current)
        op,a=ty(current)
        if op==21:
            require(len(a)==2 and a[0]==32 and a[1] in (0,1),"word_integer_width")
            require(wrappers and wrappers[0]=="struct","nested_element_struct")
            return dict(storage_class="StorageBuffer" if storage==12 else "UniformBufferBlock",
                        word_bits=32,signed=bool(a[1]),runtime_stride=4,wrappers=wrappers,
                        root_member_offset=0,all_nested_offsets_zero=True)
        if op==30:
            require(len(a)==1 and offsets.get((current,0))==0,"nested_struct_member")
            wrappers.append("struct");current=a[0];continue
        if op==28:
            require(len(a)==2 and decos.get((current,6))==4,"singleton_array_stride")
            require(a[1] in constants,"singleton_array_literal")
            ct,cv=constants[a[1]];cop,ca=ty(ct)
            require(cop==21 and len(ca)==2 and ca[0]==32 and ca[1] in (0,1) and cv==(1,),"singleton_array_length")
            wrappers.append("array1");current=a[0];continue
        raise AbiError("unsupported_word_type")
    raise AbiError("nested_type_depth")

# Synthetic metadata fragments are parser controls, not executable SPIR-V.
def fixture(signed=0,singleton=False,width=32,stride=4,offset=0,length=1,duplicate=False,float_word=False):
    w=[0x07230203,0x00010300,0,32,0]
    def add(op,*a):w.extend(((len(a)+1)<<16|op,*a))
    add(22,1,width) if float_word else add(21,1,width,signed)
    if singleton:
        add(21,9,32,0);add(43,9,2,length);add(28,3,1,2);add(71,3,6,4)
    add(30,4,3 if singleton else 1);add(72,4,0,35,offset)
    add(29,5,4);add(71,5,6,stride)
    add(30,6,5);add(72,6,0,35,0);add(71,6,2)
    add(32,7,12,6);add(59,7,8,12);add(71,8,34,1);add(71,8,33,5)
    if duplicate:
        add(59,7,10,12);add(71,10,34,1);add(71,10,33,5)
    return struct.pack("<"+"I"*len(w),*w)
class Controls(unittest.TestCase):
    def test_unsigned(self):
        q=word_layout(fixture(),1,5)
        self.assertEqual((q["signed"],q["wrappers"],q["runtime_stride"]),(False,["struct"],4))
    def test_signed_singleton(self):
        q=word_layout(fixture(signed=1,singleton=True),1,5)
        self.assertEqual((q["signed"],q["wrappers"]),(True,["struct","array1"]))
    def test_bad_width(self):
        with self.assertRaisesRegex(AbiError,"word_integer_width"):word_layout(fixture(width=64),1,5)
    def test_wrong_stride(self):
        with self.assertRaisesRegex(AbiError,"runtime_array_stride"):word_layout(fixture(stride=8),1,5)
    def test_wrong_offset(self):
        with self.assertRaisesRegex(AbiError,"nested_struct_member"):word_layout(fixture(offset=4),1,5)
    def test_array_length(self):
        with self.assertRaisesRegex(AbiError,"singleton_array_length"):word_layout(fixture(singleton=True,length=2),1,5)
    def test_duplicate_binding(self):
        with self.assertRaisesRegex(AbiError,"descriptor_identity"):word_layout(fixture(duplicate=True),1,5)
    def test_float_rejected(self):
        with self.assertRaisesRegex(AbiError,"unsupported_word_type"):word_layout(fixture(float_word=True),1,5)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true",required=True);p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_HISTOGRAM_WORD_ABI_CONTROLS_PASS="+str(r.testsRun))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
