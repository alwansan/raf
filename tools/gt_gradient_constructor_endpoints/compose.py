"""Compose exact earlier census with the independent endpoint observer."""
import hashlib
import sys
from pathlib import Path
def blob(b):
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    src,dst=map(Path,sys.argv[1:])
    b=src.read_bytes()
    assert blob(b)=="eb8c040ac3b5a6745b6189f22727200361ad9bda"
    s=b.decode("utf8")
    edits=[
        ("internal static class Program","internal static partial class Program"),
        ('''            }else if((Unity(target.DeclaringType)||Core(target.DeclaringType))&&target.Name==".ctor")
                q.constructor_engine_core_ctor_calls++;
            else q.constructor_other_external_calls++;''',
         '''            }else if((Unity(target.DeclaringType)||Core(target.DeclaringType))&&target.Name==".ctor"){
                q.constructor_engine_core_ctor_calls++;EndpointObserve(target,true);
            }else {q.constructor_other_external_calls++;EndpointObserve(target,false);}'''),
        ('''        using var a=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{ReadSymbols=false});
        var c=Scan(a,''',
         '''        using var standalone=endpointResolver==null?AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{ReadSymbols=false}):null;
        var a=standalone??endpointResolver!.Root(args[0],sha);
        var c=Scan(a,'''),
        ('''        },Options));
    }
    static Census Fixture''',
         '''        },Options));
        EndpointReport(c);
    }
    static Census Fixture'''),
        ('''try{if(args.Length==1&&args[0]=="--selftest")Selftest();else Actual(args);return 0;}''',
         '''try{if(args.Length==1&&args[0]=="--selftest"){Selftest();EndpointSelftest();}else EndpointActual(args);return 0;}''')
    ]
    for a,b in edits:
        assert s.count(a)==1
        s=s.replace(a,b,1)
    with dst.open("x") as f:f.write(s)
if __name__=="__main__":main()
