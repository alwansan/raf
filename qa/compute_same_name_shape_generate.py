#!/usr/bin/env python3
"""Change host dispatch geometry only; leave both accepted shader modules unchanged."""
import hashlib
import subprocess
import sys
from pathlib import Path
p=Path(sys.argv[1])
subprocess.run([sys.executable,"qa/compute_same_name_shared_generate.py",str(p)],check=True)
original=(p/"compute_same_name_shared.c").read_bytes()
if hashlib.sha256(original).hexdigest()!="e9998480fc0d043215bb8b84a9922eb4702bcd571743fe0b877ce9767053cf7d":
    raise ValueError("accepted shared fixture identity")
edits=[
  [
    "typedef struct {unsigned kernel,groups,swapped,epoch;} Trial;",
    "typedef struct {unsigned kernel,assumed_local,swapped,epoch;} Trial;"
  ],
  [
    "static const Trial trials[CASES]={{0,1,0,0},{1,1,0,0},{0,1,0,0},{1,1,1,1},{0,1,1,1},{1,1,1,1}};",
    "static const Trial trials[CASES]={{0,4,0,0},{0,8,0,0},{0,4,0,0},{1,8,1,1},{1,4,1,1},{1,8,1,1}};"
  ],
  [
    "        Trial t=trials[c];",
    "        Trial t=trials[c];\n        REQUIRE(t.assumed_local==4||t.assumed_local==8);\n        const unsigned actual_local=t.kernel?8u:4u;\n        const unsigned groups=(ACTIVE+t.assumed_local-1)/t.assumed_local;"
  ],
  [
    "unsigned target=t.swapped,count=t.groups*(t.kernel?8u:4u);",
    "unsigned target=t.swapped,count=groups*actual_local;"
  ],
  [
    "        const unsigned intended=c<3?0u:1u;\n        printf(\"MSB_ROUTE case=%u intended=%u actual=%u wrong=%u groups=%u swapped=%u\\n\",c,intended,t.kernel,(unsigned)(intended!=t.kernel),t.groups,t.swapped);",
    "        printf(\"MSC_SHAPE case=%u module=%u actual_local=%u assumed_local=%u groups=%u declared_invocations=%u swapped=%u\\n\",c,t.kernel,actual_local,t.assumed_local,groups,groups*actual_local,t.swapped);"
  ],
  [
    "vkCmdDispatch(cb,t.groups,1,1);",
    "vkCmdDispatch(cb,groups,1,1);"
  ],
  [
    "c,entry[t.kernel],t.groups,t.swapped,t.epoch,target,changed,writes);",
    "c,entry[t.kernel],groups,t.swapped,t.epoch,target,changed,writes);"
  ],
  [
    "    REQUIRE(writes==5&&total_changed==36);\n    printf(\"MSB_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=36 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");",
    "    REQUIRE(writes==5&&total_changed==73);\n    printf(\"MSC_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=73 measured_words=360 output_guard_words=84 input_unchanged=1\\n\");"
  ]
]
data=original.decode()
for old,new in edits:
    if data.count(old)!=1:raise ValueError("shape edit anchor")
    data=data.replace(old,new)
back=data
for old,new in reversed(edits):
    if back.count(new)!=1:raise ValueError("shape reverse anchor")
    back=back.replace(new,old)
if back.encode()!=original:raise ValueError("shape derivation non-reversible")
(p/"compute_same_name_shape.c").write_text(data)
print("MSC_DERIVATION_PASS edits=8 reversible=true shaders_unchanged=true")
