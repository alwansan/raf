#!/usr/bin/env python3
"""Keep the same-name ABA fixture, changing only the second module's output access route."""
import hashlib
import subprocess
import sys
from pathlib import Path
p=Path(sys.argv[1])
subprocess.run([sys.executable,"qa/compute_same_name_aba_generate.py",str(p)],check=True)
pins={"compute_same_name.c":"b9ce1878c2baab9ca5a6bbe5bda6b3dc116c6da8fe5d3aa259ced86a7dcadb5e","compute_same_name_aba.c":"9d962473605d89706b36b0619b40e6268408e3a0b9ecdba6ada34cf63631ce0a","module_a.spvasm":"0d3e782580909f16bad10400f66804848d5b2a8b016664c9da774a14cca9eacb","module_b.spvasm":"6c333694e60df85a766857857ff551194538ae81a2d217ecb81cda2de977cc40"}
for name,digest in pins.items():
    if hashlib.sha256((p/name).read_bytes()).hexdigest()!=digest:raise ValueError("prior generated identity "+name)
def derive(source,dest,edits):
    original=source.read_bytes()
    value=original.decode()
    for old,new in edits:
        if value.count(old)!=1:raise ValueError("shared-binding edit anchor")
        value=value.replace(old,new)
    restored=value
    for old,new in reversed(edits):
        if restored.count(new)!=1:raise ValueError("shared-binding reverse anchor")
        restored=restored.replace(new,old)
    if restored.encode()!=original:raise ValueError("non-reversible")
    dest.write_text(value)
derive(p/"module_b.spvasm",p/"module_b_shared.spvasm",[["%b_out = OpAccessChain %ptr_word %ob %zero %b_i","%b_out = OpAccessChain %ptr_word %oa %zero %b_i"]])
derive(p/"compute_same_name_aba.c",p/"compute_same_name_shared.c",[
  [
    "unsigned target=t.kernel^t.swapped,count=t.groups*(t.kernel?8u:4u);",
    "unsigned target=t.swapped,count=t.groups*(t.kernel?8u:4u);"
  ],
  [
    "MSN_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3",
    "MSB_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3 shared_output_binding=1"
  ],
  [
    "MSA_ROUTE case=",
    "MSB_ROUTE case="
  ],
  [
    "MSA_GUEST_PASS cases=",
    "MSB_GUEST_PASS cases="
  ]
])
print("MSB_DERIVATION_PASS previous_generated_pins=4 shader_edits=1 native_edits=4 reversible=true")
