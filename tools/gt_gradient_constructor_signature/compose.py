"""Compose exact identity census with independent signature element evidence."""
import hashlib
import sys
from pathlib import Path

def main():
    src,dst=map(Path,sys.argv[1:])
    raw=src.read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="7ec5919c183613dab987dc41fd4bef1c3460840d"
    s=raw.decode("utf8")
    edits=[
        ("        (ctor?identityCtor!:identityOther!).Add(t,resolver,prior,reason);",
         """        (ctor?identityCtor!:identityOther!).Add(t,resolver,prior,reason);
        signatureCtor??=new();signatureOther??=new();
        SignatureObserve(t,resolver,StrictMethod(t,resolver),ctor);"""),
        ("        },Options));\n    }\n    static void IdentitySelftest",
         "        },Options));\n        SignatureReport(c);\n    }\n    static void IdentitySelftest"),
        ('        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_IDENTITY_CONTROLS_PASS=12");',
         '        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_IDENTITY_CONTROLS_PASS=12");\n        SignatureSelftest();')
    ]
    for a,b in edits:
        assert s.count(a)==1
        s=s.replace(a,b,1)
    with dst.open("x") as f:f.write(s)
if __name__=="__main__":main()
