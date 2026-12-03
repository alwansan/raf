#!/usr/bin/env python3
"""Derive actual wrong-program dispatches from the accepted same-name fixture."""
import hashlib
import subprocess
import sys
from pathlib import Path
p=Path(sys.argv[1])
subprocess.run([sys.executable,"qa/compute_same_name_generate.py",str(p)],check=True)
original=(p/"compute_same_name.c").read_bytes()
if hashlib.sha256(original).hexdigest()!="b9ce1878c2baab9ca5a6bbe5bda6b3dc116c6da8fe5d3aa259ced86a7dcadb5e":
    raise ValueError("same-name source identity")
edits=[
  [
    "enum {WORDS=20, ACTIVE=13, CASES=8};",
    "enum {WORDS=20, ACTIVE=13, CASES=6};"
  ],
  [
    "static const Trial trials[CASES]={{0,3,0,0},{1,2,0,0},{0,4,0,1},{1,1,0,1},{0,4,1,2},{1,2,1,2},{0,4,0,3},{1,2,0,3}};",
    "static const Trial trials[CASES]={{0,1,0,0},{1,1,0,0},{0,1,0,0},{1,1,1,1},{0,1,1,1},{1,1,1,1}};"
  ],
  [
    "        uint32_t snapshot[WORDS],before[2][WORDS];",
    "        // Each case starts from identical sentinels, so actual wrong-module effects cannot hide in prior output.\n        for(unsigned k=0;k<2;k++){\n            for(unsigned i=0;i<WORDS;i++)expected[k][i]=out[k][i]=(k?0xbbb00000u:0xaaa00000u)+i;\n            REQUIRE(sync_host(d,&buffers[k+1],0)==0);\n        }\n        uint32_t snapshot[WORDS],before[2][WORDS];"
  ],
  [
    "        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[t.kernel]);",
    "        const unsigned intended=c<3?0u:1u;\n        printf(\"MSA_ROUTE case=%u intended=%u actual=%u wrong=%u groups=%u swapped=%u\\n\",c,intended,t.kernel,(unsigned)(intended!=t.kernel),t.groups,t.swapped);\n        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[t.kernel]);"
  ],
  [
    "    REQUIRE(writes==7&&total_changed==98);\n    printf(\"MEC_PASS cases=8 dispatches=8 descriptor_writes=7 changed=98 measured_words=480 output_guard_words=112 input_unchanged=1\\n\");",
    "    REQUIRE(writes==5&&total_changed==36);\n    printf(\"MSA_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=36 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");"
  ]
]
data=original.decode()
for old,new in edits:
    if data.count(old)!=1:raise ValueError("ABA anchor")
    data=data.replace(old,new)
restored=data
for old,new in reversed(edits):
    if restored.count(new)!=1:raise ValueError("ABA reverse anchor")
    restored=restored.replace(new,old)
if restored.encode()!=original:raise ValueError("ABA non-reversible")
(p/"compute_same_name_aba.c").write_text(data)
print("MSA_DERIVATION_PASS edits=5 reversible=true")
