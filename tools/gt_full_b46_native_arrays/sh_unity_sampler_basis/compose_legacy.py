"""Only rename the exact legacy entrypoint and receipt; retain its draw code."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("legacy_sampler_anchor")
    s=s.replace(a,b,1)
once("public static class MipImportValidation {","public static class LegacySamplerGrid {")
once('try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}\n            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}','File.WriteAllText(Path.Combine(Priv,"legacy-result.json"),JsonUtility.ToJson(r,true));')
Path(sys.argv[2]).write_text(s)
