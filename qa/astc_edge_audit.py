"""Independent audit of the exact weighted ASTC candidate at UV boundaries.
Only authored data from the pinned previous successful encoder run.
"""
import json
from pathlib import Path
import re
import sys
import astc_encoder_quality as q
import astc_encoder_weighted as weighted
import normal_edge_filter_contract as edge
ARMS=("RGBA8_PACKED","RGBA8_SWAPPED","ASTC4_PACKED","ASTC4_SWAPPED")
MODES={"clamp":(1,1),"repeat":(0,0),"mirror":(2,2),"repeat_u":(0,1),"repeat_v":(1,0),"restored":(1,1)}
COORD=(-1,0,1,12,20,31,32,33)
PIXEL=re.compile(r"^AEB_PIXEL format=(\w+) name=(\w+) layer=(\d+) lod_q=(\d+) index=(\d+) got=(\d+),(\d+),(\d+),(\d+)$")
CASE=re.compile(r"^AEB_CASE format=(\w+) name=(\w+) layer=(\d+) lod_q=(\d+) sampled_layer=(\d+) sampler=(\d+) pixels=(\d+) expected_bad=(\d+) baseline_bad=(\d+) guard_bad=(\d+) max_error=(\d+)$")
def check(ok,label):
    if not ok:raise ValueError(label)
def load_tables(path):
    manifest=json.loads((path/"manifest.json").read_text())
    check(len(manifest["rows"])==12,"fixture_count")
    check({f'{r["swap"]}-{r["layer"]}-{r["mip"]}':[r["source_sha256"],r["astc_payload_sha256"],r["decoded_sha256"]] for r in manifest["rows"]}==weighted.EXPECTED_HASHES,"fixture_manifest")
    tables={}
    for s in (0,1):
        for l in (0,1):
            authored=[];decoded=[]
            for m in (0,1,2):
                key=f"{s}-{l}-{m}";w,h=q.size(m)
                a=q.source(l,m,s);p=q.payload((path/(key+".astc")).read_bytes(),w,h);d=q.decode(p,w,h)
                check([q.sha(a),q.sha(p),q.sha(d)]==weighted.EXPECTED_HASHES[key],"fixture_bytes")
                authored.append(a);decoded.append(d)
            tables[s,l,False]=authored;tables[s,l,True]=decoded
    return tables
def oracle(tables,arm,name,l,lod,i,compressed):
    u,v=MODES[name];s=int(arm.endswith("SWAPPED"));sampler=edge.fixture(2,u,v)
    p=edge.sample(tables[s,l,compressed],15,11,lod//4,lod%4,COORD[i%8]*2048,COORD[i//8]*2048,sampler)
    return tuple((x+edge.DEN//2)//edge.DEN for x in p)
def errors(p,w):
    return (max(abs(x-y) for x,y in zip(p,w)),abs(p[0]*p[3]-w[0]*w[3]),abs(p[1]-w[1]),abs(p[3]-w[3]))
def aggregate(rows):
    out={"samples":len(rows)}
    for i,k in enumerate(("rgba_byte","product_numerator","green_byte","alpha_byte")):
        v=sorted(r[i] for r in rows)
        out[k]=dict(max=v[-1],p95=v[(95*len(v)+99)//100-1],sum=sum(v),nonzero=sum(x!=0 for x in v))
    return out
def audit(path,log):
    tables=load_tables(path);lines=log.read_text().splitlines()
    pixels={};cases={}
    for line in lines:
        if line.startswith("AEB_PIXEL "):
            m=PIXEL.fullmatch(line);check(m is not None,"pixel_parse")
            a,n,l,t,i=m.group(1,2,3,4,5);key=(a,n,int(l),int(t),int(i));p=tuple(map(int,m.groups()[5:]))
            check(key not in pixels and all(0<=v<=255 for v in p),"pixel_key");pixels[key]=p
        if line.startswith("AEB_CASE "):
            m=CASE.fullmatch(line);check(m is not None,"case_parse")
            a,n,l,t=m.group(1,2,3,4);key=(a,n,int(l),int(t))
            check(key not in cases,"case_key");cases[key]=tuple(map(int,m.groups()[4:]))
    check(len(pixels)==6144 and len(cases)==96,"counts")
    check(lines.count("AEB_PASS astc_admitted=1 arms=4 cases=96 pixels=6144")==1,"terminal")
    raw=[x for x in lines if x.startswith("AEB_RAW ")]
    check(len(raw)==4 and all(f"AEB_RAW format={a} bytes={544 if a.startswith('ASTC') else 1648} guard_bytes={96 if a.startswith('ASTC') else 136} bad=0 guard_bad=0" in raw for a in ARMS),"raw")
    for fmt in ("RGBA8","ASTC4"):
        check(lines.count(f"AEB_CAP format={fmt} feature=1 query=0 admitted=1")==1,"format")
    check(sum(x.startswith("AEB_BACKEND device=llvmpipe ") for x in lines)==1,"backend")
    expected_stats={a:[] for a in ARMS};source_stats={a:[] for a in ARMS}
    per_mode={a:{n:[] for n in MODES} for a in ARMS}
    contrasts={a:{n:0 for n in MODES if n not in ("clamp","restored")} for a in ARMS}
    rollback=0
    for a in ARMS:
        compressed=a.startswith("ASTC")
        for n,uv in MODES.items():
            for l in (0,1):
                for lod in (1,5):
                    record=cases[a,n,l,lod];sl,mode,count,bad,baseline,guard,reported_max=record
                    check(sl==l and mode==(0 if n=="restored" else list(MODES).index(n)) and count==64 and bad==guard==0,"case")
                    maxerr=0;baseline_bad=0
                    for i in range(64):
                        got=pixels[a,n,l,lod,i]
                        want=oracle(tables,a,n,l,lod,i,compressed)
                        original=oracle(tables,a,n,l,lod,i,False)
                        e=errors(got,want);d=errors(got,original)
                        check(e[0]<=2,"decoded_oracle_tolerance")
                        maxerr=max(maxerr,e[0])
                        expected_stats[a].append(e);source_stats[a].append(d);per_mode[a][n].append(d)
                        base=pixels[a,"clamp",l,lod,i]
                        base_ref=oracle(tables,a,"clamp",l,lod,i,compressed)
                        baseline_bad+=errors(got,base_ref)[0]>2
                        if n=="restored":check(got==base,"rollback");rollback+=1
                        if n in contrasts[a]:contrasts[a][n]+=got!=base
                    check(maxerr==reported_max and baseline_bad==baseline,"independent_case_counters")
        check(all(v>0 for v in contrasts[a].values()),"sampler_contrast")
    check(rollback==1024,"rollback_count")
    print("AEB_AUDIT "+json.dumps(dict(status="OBSERVED_AUTHORED_ASTC_BOUNDARY_GPU_SAMPLING",
        fixture_rows=12,prior_weighted_run=47606878795,case_count=96,samples=6144,rollback_exact=rollback,
        gpu_vs_decoded={a:aggregate(v) for a,v in expected_stats.items()},
        gpu_vs_source={a:aggregate(v) for a,v in source_stats.items()},
        per_mode_source_error={a:{n:aggregate(v) for n,v in r.items()} for a,r in per_mode.items()},
        contrasts=contrasts,original_compression_verified=False,original_sampler_verified=False,
        production=False,phone=False,game=False),sort_keys=True))
if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="audit":audit(Path(sys.argv[2]),Path(sys.argv[3]))
    else:raise SystemExit("expected audit fixture_dir guest_log")
