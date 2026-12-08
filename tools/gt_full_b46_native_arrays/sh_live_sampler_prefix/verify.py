"""Independent exact sampler aggregate check. No raw identities or payload."""
from pathlib import Path
import json,sys
NAMES="CREATE CREATE_ENABLED CREATE_DISABLED CREATE_UNSUPPORTED DESTROY DESTROY_UNKNOWN DIRECT_SLOTS IMMUTABLE_SLOTS COPY_SLOTS TEMPLATE_SLOTS BIND_CALLS BIND_SETS BIND_UNKNOWN BIND_UNSUPPORTED BIND_SLOTS KNOWN_ENABLED KNOWN_DISABLED UNKNOWN_ANISO SKIPPED_DIRECT PUSH_UNSUPPORTED UNSUPPORTED_MUTATION POOL_RESET ERROR ROUTE_UNWRITTEN ROUTE_IMMUTABLE ROUTE_DIRECT ROUTE_COPY ROUTE_TEMPLATE_UNKNOWN ROUTE_DIRECT_UNKNOWN ROUTE_STALE ROUTE_UNSUPPORTED LIVE_SAMPLERS".split()
def parse(p):
    p=Path(p)
    assert p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=8192
    lines=p.read_text(encoding="ascii").splitlines()
    assert lines[0]=="GT_SH_SAMPLER_AGGREGATE_V1" and lines[-1]=="END 1" and len(lines)==len(NAMES)+2
    out={}
    for name,line in zip(NAMES,lines[1:-1],strict=True):
        k,v=line.split(" ");assert k==name and v.isascii() and v.isdecimal()
        out[k]=int(v);assert out[k]<=2147483647
    assert out["CREATE"]==sum(out[k] for k in ("CREATE_ENABLED","CREATE_DISABLED","CREATE_UNSUPPORTED"))
    assert out["BIND_SLOTS"]==sum(out[k] for k in NAMES if k.startswith("ROUTE_"))
    assert out["BIND_SLOTS"]==sum(out[k] for k in ("KNOWN_ENABLED","KNOWN_DISABLED","UNKNOWN_ANISO"))
    assert out["DESTROY_UNKNOWN"]<=out["DESTROY"] and out["SKIPPED_DIRECT"]<=out["DIRECT_SLOTS"]
    assert not out["ERROR"]
    return out
def expect(q,mode):
    e=dict.fromkeys(NAMES,0)
    e.update(CREATE=3,CREATE_ENABLED=1,CREATE_DISABLED=2,DESTROY=3,DIRECT_SLOTS=5,IMMUTABLE_SLOTS=8,COPY_SLOTS=2,TEMPLATE_SLOTS=2,BIND_CALLS=8,BIND_SETS=8,BIND_SLOTS=40,ROUTE_UNWRITTEN=12,ROUTE_IMMUTABLE=16,ROUTE_TEMPLATE_UNKNOWN=3,POOL_RESET=1)
    if mode=="authored":e.update(ROUTE_DIRECT=7,ROUTE_COPY=2,KNOWN_ENABLED=12,KNOWN_DISABLED=13,UNKNOWN_ANISO=15)
    else:e.update(ROUTE_DIRECT_UNKNOWN=9,KNOWN_ENABLED=8,KNOWN_DISABLED=8,UNKNOWN_ANISO=24,SKIPPED_DIRECT=5)
    assert q==e,(mode,{k:(e[k],q[k]) for k in e if e[k]!=q[k]})
if __name__=="__main__":
    assert len(sys.argv)==3
    a,p=map(parse,sys.argv[1:])
    expect(a,"authored");expect(p,"privacy")
    print("GT_SH_LIVE_SAMPLER_PREFLIGHT "+json.dumps(dict(authored=a,privacy=p,metric_count=len(NAMES),original_source_acquired=False,original_binding_verified=False,recording_only=True,original_direct_payload_read=False,template_payload_read=False,production=False,device=False,XAPK=False),sort_keys=True))
