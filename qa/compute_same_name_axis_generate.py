#!/usr/bin/env python3
"""Bounded equal-count wrong-axis diagnostic. Restrict non-atomic writes to y=0."""
import hashlib
import subprocess
import sys
from pathlib import Path
p=Path(sys.argv[1])
subprocess.run([sys.executable,"qa/compute_same_name_count_generate.py",str(p)],check=True)
pins={"compute_same_name_count.c":"a06d3d46e19c46ee0f596cab63941ea97f977538bd4ad12a9c6521c68fddd9e2","module_a_count.spvasm":"4ded37ebe22962a277f8300479914048c405e76ebae956c3dc89e96b20ce8d6c","module_b_count.spvasm":"98dc9792bcb6445c4c527b9f7db1ab206e75ad34d881394eccad5aabb2236cfd"}
for name,digest in pins.items():
    if hashlib.sha256((p/name).read_bytes()).hexdigest()!=digest:raise ValueError("prior identity "+name)
def derive(source,dest,edits):
    original=source.read_bytes()
    value=original.decode()
    for old,new in edits:
        if value.count(old)!=1:raise ValueError("axis anchor")
        value=value.replace(old,new)
    restored=value
    for old,new in reversed(edits):
        if restored.count(new)!=1:raise ValueError("axis reverse anchor")
        restored=restored.replace(new,old)
    if restored.encode()!=original:raise ValueError("axis derivation not reversible")
    dest.write_text(value)
derive(p/"module_a_count.spvasm",p/"module_a_axis.spvasm",[["%a_ok = OpULessThan %bool %a_i %limit","%axis_y = OpCompositeExtract %uint %a_gid 1\n%axis_xbit = OpShiftLeftLogical %uint %one %a_i\n%axis_ybit = OpShiftLeftLogical %uint %one %axis_y\n%axis_xptr = OpAccessChain %ptr_word %ob %zero %two\n%axis_yptr = OpAccessChain %ptr_word %ob %zero %three\n%axis_oldx = OpAtomicOr %uint %axis_xptr %one %zero %axis_xbit\n%axis_oldy = OpAtomicOr %uint %axis_yptr %one %zero %axis_ybit\n%axis_xok = OpULessThan %bool %a_i %limit\n%axis_yok = OpIEqual %bool %axis_y %zero\n%a_ok = OpLogicalAnd %bool %axis_xok %axis_yok"]])
derive(p/"module_b_count.spvasm",p/"module_b_axis.spvasm",[["%b_ok = OpULessThan %bool %b_i %limit","%axis_y = OpCompositeExtract %uint %b_gid 1\n%axis_xbit = OpShiftLeftLogical %uint %one %b_i\n%axis_ybit = OpShiftLeftLogical %uint %one %axis_y\n%axis_xptr = OpAccessChain %ptr_word %ob %zero %two\n%axis_yptr = OpAccessChain %ptr_word %ob %zero %three\n%axis_oldx = OpAtomicOr %uint %axis_xptr %one %zero %axis_xbit\n%axis_oldy = OpAtomicOr %uint %axis_yptr %one %zero %axis_ybit\n%axis_xok = OpULessThan %bool %b_i %limit\n%axis_yok = OpIEqual %bool %axis_y %zero\n%b_ok = OpLogicalAnd %bool %axis_xok %axis_yok"]])
derive(p/"compute_same_name_count.c",p/"compute_same_name_axis.c",[
  [
    "typedef struct {unsigned kernel,assumed_local,swapped,epoch;} Trial;",
    "typedef struct {unsigned kernel,gx,gy,swapped,epoch;} Trial;"
  ],
  [
    "static const Trial trials[CASES]={{0,4,0,0},{0,8,0,0},{0,4,0,0},{1,8,1,1},{1,4,1,1},{1,8,1,1}};",
    "static const Trial trials[CASES]={{0,4,1,0,0},{0,2,2,0,0},{0,4,1,0,0},{1,2,1,1,1},{1,1,2,1,1},{1,2,1,1,1}};"
  ],
  [
    "props.limits.maxComputeWorkGroupCount[0]>=4&&",
    "props.limits.maxComputeWorkGroupCount[0]>=4&&props.limits.maxComputeWorkGroupCount[1]>=2&&"
  ],
  [
    "        REQUIRE(t.assumed_local==4||t.assumed_local==8);\n        const unsigned actual_local=t.kernel?8u:4u;\n        const unsigned groups=(ACTIVE+t.assumed_local-1)/t.assumed_local;",
    "        const unsigned actual_local=t.kernel?8u:4u;\n        const unsigned groups=t.gx;\n        const unsigned width=groups*actual_local;\n        REQUIRE(width>0&&width<=16&&t.gy>0&&t.gy<=2);"
  ],
  [
    "if(k==(1u^t.swapped))for(unsigned i=0;i<2;i++)",
    "if(k==(1u^t.swapped))for(unsigned i=0;i<4;i++)"
  ],
  [
    "        expected[1u^target][0]=groups*actual_local;\n        expected[1u^target][1]=count;",
    "        expected[1u^target][0]=width*t.gy;\n        expected[1u^target][1]=count;\n        expected[1u^target][2]=(1u<<width)-1u;\n        expected[1u^target][3]=(1u<<t.gy)-1u;"
  ],
  [
    "        printf(\"MSC_SHAPE case=%u module=%u actual_local=%u assumed_local=%u groups=%u declared_invocations=%u swapped=%u\\n\",c,t.kernel,actual_local,t.assumed_local,groups,groups*actual_local,t.swapped);",
    "        printf(\"MSE_SHAPE case=%u module=%u local=%u gx=%u gy=%u declared=%u swapped=%u\\n\",c,t.kernel,actual_local,groups,t.gy,width*t.gy,t.swapped);"
  ],
  [
    "vkCmdDispatch(cb,groups,1,1);",
    "vkCmdDispatch(cb,groups,t.gy,1);"
  ],
  [
    "        REQUIRE(changed==count+2);total_changed+=changed;\n        printf(\"MSD_OBSERVED case=%u total=%u active=%u rejected=%u counter_target=%u\\n\",c,out[1u^target][0],out[1u^target][1],out[1u^target][0]-out[1u^target][1],1u^target);",
    "        REQUIRE(changed==count+4);total_changed+=changed;\n        printf(\"MSE_OBSERVED case=%u total=%u active=%u xmask=%08x ymask=%08x counter_target=%u\\n\",c,out[1u^target][0],out[1u^target][1],out[1u^target][2],out[1u^target][3],1u^target);"
  ],
  [
    "    REQUIRE(writes==5&&total_changed==85);\n    printf(\"MSD_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 data_changed=73 counter_words_changed=12 changed=85 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");",
    "    REQUIRE(writes==5&&total_changed==92);\n    printf(\"MSE_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 data_changed=68 counter_words_changed=24 changed=92 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");"
  ]
])
print("MSE_DERIVATION_PASS shader_edits_per_module=1 native_edits=10 reversible=true")
