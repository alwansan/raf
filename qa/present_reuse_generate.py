#!/usr/bin/env python3
"""Bounded, reversible derivation from accepted WSI implementation."""
import sys
from pathlib import Path
def derive(path,out,edits):
    original=Path(path).read_text()
    value=original
    for old,new in edits:
        if value.count(old)!=1:raise ValueError("derivation anchor: "+old)
        value=value.replace(old,new)
    restored=value
    for old,new in reversed(edits):
        if restored.count(new)!=1:raise ValueError("reverse anchor: "+new)
        restored=restored.replace(new,old)
    if restored!=original:raise ValueError("non-reversible derivation")
    out.write_text(value)
p=Path(sys.argv[1])
derive("qa/present_probe.c",p/"present_reuse.c",[
    ("enum {MAX_IMAGES=16, FRAMES=3};","enum {MAX_IMAGES=16, FRAMES=12};"),
    ("{s.extent.width,frame&1u}","{s.extent.width,frame}"),
    (",frame,index,frame&1u);",",frame,index,frame);"),
])
derive("qa/present/PresentProbe.java",p/"PresentProbe.java",[
    ("&&next<=2)","&&next<=11)"),
])
print("VWR_DERIVATION_PASS native_edits=3 java_edits=1 reversible=true")
