"""Compose pinned exact signature census with independent endpoint graph traversal."""
import hashlib
import sys
from pathlib import Path

def main():
    src,dst=map(Path,sys.argv[1:])
    raw=src.read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="a93a602c91b9eb0fdada38d419ca1c49cf5e1d97"
    s=raw.decode("utf8")
    edits=[
        ("            if(hit!=null){\n                strict_element_resolved++;","            if(hit!=null){\n                GraphObserve(hit);\n                strict_element_resolved++;"),
        ("        },Options));\n    }\n    static void SignatureSelftest","        },Options));\n        GraphReport();\n    }\n    static void SignatureSelftest"),
        ('        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_SIGNATURE_CONTROLS_PASS=9");','        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_SIGNATURE_CONTROLS_PASS=9");\n        GraphSelftest();')
    ]
    for a,b in edits:
        assert s.count(a)==1
        s=s.replace(a,b,1)
    with dst.open("x") as f:f.write(s)
if __name__=="__main__":main()
