#!/usr/bin/env python3
"""Add a private terminal capture without modifying the historical graph resolver."""
import sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
def replace(a,b):
    global s
    if s.count(a)!=1: raise ValueError("historical graph anchor changed")
    s=s.replace(a,b)
replace("readonly HashSet<string> methods=new(StringComparer.Ordinal),types=new(StringComparer.Ordinal);",
        "readonly HashSet<string> methods=new(StringComparer.Ordinal),types=new(StringComparer.Ordinal);\n        internal readonly List<(MethodDefinition Target,MethodDefinition Caller)> JoinSites=new();")
replace("public void Observe(MethodDefinition m) {","public void Observe(MethodDefinition m,MethodDefinition? caller=null) {\n            if(caller!=null)JoinSites.Add((m,caller));")
replace('boundary?.Native.Observe(target);','boundary?.Native.Observe(target,m);')
replace('NativeSurfaceReport(b,endpointResolver!);','NativeSurfaceReport(b,endpointResolver!);\n        NativeJoinReport(b,endpointResolver!);')
replace('Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_NATIVE_SURFACE_CONTROLS_PASS=2");',
        'Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_NATIVE_SURFACE_CONTROLS_PASS=2");\n        NativeJoinSelftest();')
Path(sys.argv[2]).write_text(s)
