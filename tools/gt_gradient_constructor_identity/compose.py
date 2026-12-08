"""Compose pinned prior endpoint census with strict identity/forwarder observer."""
import hashlib
import sys
from pathlib import Path

def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def main():
    src,dst=map(Path,sys.argv[1:])
    raw=src.read_bytes()
    assert blob(raw)=="8f95b4fb8103fe931c80205ca8b247180565d331"
    s=raw.decode("utf8")
    edits=[
        ("        public bool Owns(ModuleDefinition m)=>owned.Any(a=>a.MainModule==m);",
         """        public bool Owns(ModuleDefinition m)=>owned.Any(a=>a.MainModule==m);
        public AssemblyDefinition? Exact(AssemblyNameReference n)=>byIdentity.TryGetValue(n.FullName,out var a)?a:null;
        public AssemblyDefinition[] SameName(AssemblyNameReference n)=>owned.Where(a=>a.Name.Name==n.Name).ToArray();
        public bool TypeElsewhere(string name)=>owned.Any(a=>a.MainModule.GetType(name)!=null);"""),
        ("public void Add(MethodReference t,PinnedResolver resolver){","public void Add(MethodReference t,PinnedResolver resolver,bool ctor){"),
        ("""            MethodDefinition? d=null;
            try{
                var candidate=t.Resolve();
                if(candidate!=null&&resolver.Owns(candidate.Module)&&SameSignature(t,candidate))d=candidate;
            }catch(AssemblyResolutionException){}catch(ResolutionException){}
            if(d==null)""",
         """            MethodDefinition? d=null;
            string reason="null_candidate";
            try{
                var candidate=t.Resolve();
                if(candidate!=null){
                    if(!resolver.Owns(candidate.Module))reason="foreign_candidate";
                    else if(!SameSignature(t,candidate))reason="signature_mismatch";
                    else {d=candidate;reason="resolved";}
                }
            }catch(AssemblyResolutionException){reason="assembly_resolution_exception";}catch(ResolutionException){reason="method_resolution_exception";}
            IdentityObserve(t,resolver,d,reason,ctor);
            if(d==null)"""),
        ("(ctor?endpointCtor!:endpointOther!).Add(t,endpointResolver);",
         "(ctor?endpointCtor!:endpointOther!).Add(t,endpointResolver,ctor);"),
        ("        },Options));\n    }\n    static void EndpointActual",
         "        },Options));\n        IdentityReport(c);\n    }\n    static void EndpointActual"),
        ("        endpointResolver=resolver;endpointCtor=new();endpointOther=new();",
         "        endpointResolver=resolver;endpointCtor=new();endpointOther=new();identityCtor=new();identityOther=new();"),
        ('        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_ENDPOINT_CONTROLS_PASS=12");',
         '        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_ENDPOINT_CONTROLS_PASS=12");\n        IdentitySelftest();')
    ]
    for a,b in edits:
        assert s.count(a)==1
        s=s.replace(a,b,1)
    with dst.open("x") as f:f.write(s)
if __name__=="__main__":main()
