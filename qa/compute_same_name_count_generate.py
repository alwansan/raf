#!/usr/bin/env python3
"""Instrument accepted authored modules with two bounded GPU atomic counters."""
import hashlib
import subprocess
import sys
from pathlib import Path
p=Path(sys.argv[1])
subprocess.run([sys.executable,"qa/compute_same_name_shape_generate.py",str(p)],check=True)
pins={"compute_same_name_shape.c":"783b095797ab91f64b2e5f76a67b991f78a9880858a1a94d9bb15560dc734419","module_a.spvasm":"0d3e782580909f16bad10400f66804848d5b2a8b016664c9da774a14cca9eacb","module_b_shared.spvasm":"b56c917cf04d94b728220f71a9149761b6537dafa4ff8a7b3ef1697f137fca3c"}
for name,digest in pins.items():
    if hashlib.sha256((p/name).read_bytes()).hexdigest()!=digest:raise ValueError("prior identity "+name)
def derive(source,dest,edits):
    original=source.read_bytes()
    value=original.decode()
    for old,new in edits:
        if value.count(old)!=1:raise ValueError("counter anchor")
        value=value.replace(old,new)
    restored=value
    for old,new in reversed(edits):
        if restored.count(new)!=1:raise ValueError("counter reverse anchor")
        restored=restored.replace(new,old)
    if restored.encode()!=original:raise ValueError("counter derivation non-reversible")
    dest.write_text(value)
derive(p/"module_a.spvasm",p/"module_a_count.spvasm",[
  [
    "%two = OpConstant %uint 2",
    "%one = OpConstant %uint 1\n%two = OpConstant %uint 2"
  ],
  [
    "%a_ok = OpULessThan %bool %a_i %limit",
    "%total_ptr = OpAccessChain %ptr_word %ob %zero %zero\n%total_previous = OpAtomicIAdd %uint %total_ptr %one %zero %one\n%a_ok = OpULessThan %bool %a_i %limit"
  ],
  [
    "%a_body = OpLabel",
    "%a_body = OpLabel\n%active_ptr = OpAccessChain %ptr_word %ob %zero %one\n%active_previous = OpAtomicIAdd %uint %active_ptr %one %zero %one"
  ]
])
derive(p/"module_b_shared.spvasm",p/"module_b_count.spvasm",[
  [
    "%two = OpConstant %uint 2",
    "%one = OpConstant %uint 1\n%two = OpConstant %uint 2"
  ],
  [
    "%b_ok = OpULessThan %bool %b_i %limit",
    "%total_ptr = OpAccessChain %ptr_word %ob %zero %zero\n%total_previous = OpAtomicIAdd %uint %total_ptr %one %zero %one\n%b_ok = OpULessThan %bool %b_i %limit"
  ],
  [
    "%b_body = OpLabel",
    "%b_body = OpLabel\n%active_ptr = OpAccessChain %ptr_word %ob %zero %one\n%active_previous = OpAtomicIAdd %uint %active_ptr %one %zero %one"
  ]
])
derive(p/"compute_same_name_shape.c",p/"compute_same_name_count.c",[
  [
    "            for(unsigned i=0;i<WORDS;i++)expected[k][i]=out[k][i]=(k?0xbbb00000u:0xaaa00000u)+i;\n            REQUIRE(sync_host(d,&buffers[k+1],0)==0);",
    "            for(unsigned i=0;i<WORDS;i++)expected[k][i]=out[k][i]=(k?0xbbb00000u:0xaaa00000u)+i;\n            if(k==(1u^t.swapped))for(unsigned i=0;i<2;i++)expected[k][i]=out[k][i]=0;\n            REQUIRE(sync_host(d,&buffers[k+1],0)==0);"
  ],
  [
    "        if(count>ACTIVE)count=ACTIVE;\n        for(unsigned i=0;i<count;i++)",
    "        if(count>ACTIVE)count=ACTIVE;\n        expected[1u^target][0]=groups*actual_local;\n        expected[1u^target][1]=count;\n        for(unsigned i=0;i<count;i++)"
  ],
  [
    "VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT",
    "VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT"
  ],
  [
    "        REQUIRE(changed==count);total_changed+=changed;",
    "        REQUIRE(changed==count+2);total_changed+=changed;\n        printf(\"MSD_OBSERVED case=%u total=%u active=%u rejected=%u counter_target=%u\\n\",c,out[1u^target][0],out[1u^target][1],out[1u^target][0]-out[1u^target][1],1u^target);"
  ],
  [
    "    REQUIRE(writes==5&&total_changed==73);\n    printf(\"MSC_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=73 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");",
    "    REQUIRE(writes==5&&total_changed==85);\n    printf(\"MSD_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 data_changed=73 counter_words_changed=12 changed=85 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");"
  ]
])
print("MSD_DERIVATION_PASS shader_edits_per_module=3 native_edits=5 reversible=true")
