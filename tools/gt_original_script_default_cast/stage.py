"""Generate a separate private diagnostic from the pinned prior owner tool."""
import argparse
from pathlib import Path

EDITS=(
    ("internal static class Program","internal static partial class Program"),
    ("private sealed class Result\n    {","private sealed class Result\n    {\n        public CastResult Cast=new CastResult();"),
    ("if(methods.Length==1){ScanMethod(methods[0],role,g,slot,token,r);if(methods[0].HasBody)ScanDefault(methods[0],shape,token,r);}",
     "if(methods.Length==1){ScanMethod(methods[0],role,g,slot,token,r);if(methods[0].HasBody){ScanDefault(methods[0],shape,token,r);r.Cast.Rows.Add(ScanCast(methods[0],CastShape(t),token));}}"),
    ("        return r;\n    }\n    private static (int,int) Pos",
     "        r.Cast.Sites=r.Sites;r.Cast.Missing=r.Missing;r.Cast.ParseErrors=r.ParseErrors;r.Cast.UniqueMethodsWithBody=r.UniqueMethodsWithBody;\n        return r;\n    }\n    private static (int,int) Pos"),
    ('if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}',
     'if(args.Length==1&&args[0]=="--selftest"){Selftest();CastSelftest();return 0;}'),
    ("Console.WriteLine(JsonSerializer.Serialize(r.Report()));return 0;",
     "Console.WriteLine(JsonSerializer.Serialize(r.Cast.Report(),new JsonSerializerOptions{IncludeFields=true}));return 0;"),
)
def stage(source,dest):
    s=source.read_text(encoding="utf8")
    for a,b in EDITS:
        if s.count(a)!=1:raise ValueError("cast_stage_anchor")
        s=s.replace(a,b,1)
    if dest.exists():raise ValueError("cast_stage_destination")
    dest.write_text(s,encoding="utf8")

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--destination",type=Path,required=True)
    a=p.parse_args();stage(a.source,a.destination)
if __name__=="__main__":main()
