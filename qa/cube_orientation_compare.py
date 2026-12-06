"""Private aggregate-only cube alignment diagnostic.
Compares authenticated caller-provided decoded cube chains; no source access,
BC6H decode, engine rendering, resampling, exposure fitting or repair claims.
All finite half/float inputs converted to exact signed integers at 2^-149.
"""
from itertools import permutations,product
from pathlib import Path
import hashlib
import json
import math
import struct
import sys
import tempfile
import unittest

SCHEMA="RAFT_CUBE_ORIENTATION_INPUT_V1"
LABELS=("bc6h_unsigned_face_major","bc6h_unsigned_mip_major",
        "bc6h_signed_face_major","bc6h_signed_mip_major","generated_rollback")
IDENTITY=(1,2,3)
SCALE=149
ONE=1<<SCALE
FORMATS={"rgba16f":("<4e",8),"rgba32f":("<4f",16)}

def need(ok,code):
    if not ok:raise ValueError(code)
def extent(w,m):
    need(type(w) is int and 1<=w<=128 and w&(w-1)==0,"width")
    need(type(m) is int and m==w.bit_length(),"full_mips")
    return [w>>i for i in range(m)]
def qint(v):
    need(math.isfinite(v),"nonfinite")
    a,b=v.as_integer_ratio()
    return a<<(SCALE-(b.bit_length()-1))
def layout(m,order):
    need(order in ("face_major","mip_major"),"order")
    return [(f,k) for f in range(6) for k in range(m)] if order=="face_major" else [(f,k) for k in range(m) for f in range(6)]
def decode(raw,w,m,fmt,order):
    sizes=extent(w,m);need(fmt in FORMATS,"format")
    unpack,bpp=FORMATS[fmt];need(len(raw)==6*sum(n*n for n in sizes)*bpp,"payload_extent")
    rows={};off=alpha_one=negative=0
    for f,k in layout(m,order):
        count=sizes[k]**2;end=off+count*bpp;row=[]
        for r,g,b,a in struct.iter_unpack(unpack,raw[off:end]):
            rgb=(qint(r),qint(g),qint(b));alpha_one+=qint(a)==ONE
            negative+=sum(x<0 for x in rgb);row.append(rgb)
        rows[f,k]=row;off=end
    need(off==len(raw),"payload_extent")
    return rows,dict(texels=6*sum(n*n for n in sizes),alpha_one=alpha_one,negative_rgb_components=negative)
def record(root,r,w,m):
    need(type(r) is dict and set(r)=={"file","sha256","format","order"},"record")
    need(type(r["file"]) is str and r["file"] and not Path(r["file"]).is_absolute(),"path")
    p=(root/r["file"]).resolve();need(p.is_relative_to(root) and p.is_file(),"path")
    need(r["format"] in FORMATS and r["order"] in ("face_major","mip_major"),"format_order")
    need(p.stat().st_size==6*sum(n*n for n in extent(w,m))*FORMATS[r["format"]][1],"payload_extent")
    data=p.read_bytes()
    need(type(r["sha256"]) is str and hashlib.sha256(data).hexdigest()==r["sha256"],"digest")
    return decode(data,w,m,r["format"],r["order"])
def direction(f,s,t,n):
    return ((n,-t,-s),(-n,-t,s),(s,n,t),(s,-n,-t),(s,-t,n),(-s,-t,-n))[f]
def project(v,n):
    a=list(map(abs,v));need(a.count(n)==1 and max(a)==n,"projection")
    axis=a.index(n);f=2*axis+int(v[axis]<0);x,y,z=v
    s,t=((-z,-y),(z,-y),(x,z),(x,-z),(x,-y),(-x,-y))[f]
    need((s+n-1)%2==0 and (t+n-1)%2==0,"texel_center")
    u=(s+n-1)//2;v=(t+n-1)//2
    need(0<=u<n and 0<=v<n,"texel_extent")
    return f,u,v
def orientations():
    return sorted(tuple((p[i]+1)*sgn[i] for i in range(3))
                  for p in permutations(range(3)) for sgn in product((-1,1),repeat=3))
def determinant(t):
    p=[abs(x) for x in t]
    parity=sum(p[i]>p[j] for i in range(3) for j in range(i+1,3))
    return (-1)**(parity+sum(x<0 for x in t))
def transform(f,x,y,n,t):
    d=direction(f,2*x+1-n,2*y+1-n,n)
    v=tuple(d[abs(k)-1]*(1 if k>0 else -1) for k in t)
    return project(v,n)
def grid(n):
    if n<=16:return list(range(n))
    a={(2*i+1)*n//16 for i in range(8)}
    return sorted(a|{n-1-x for x in a})
def metric():
    return dict(samples=0,exact_rgb=0,absolute_sum=0,absolute_max=0)
def compare_one(ref,cand,sizes,t,full=False):
    by_mip=[]
    for m,n in enumerate(sizes):
        xy=range(n) if full else grid(n);r=metric()
        for f in range(6):
            a=ref[f,m]
            for y in xy:
                for x in xy:
                    g,u,v=transform(f,x,y,n,t);p=a[y*n+x];q=cand[g,m][v*n+u]
                    d0=abs(p[0]-q[0]);d1=abs(p[1]-q[1]);d2=abs(p[2]-q[2])
                    r["samples"]+=1;r["exact_rgb"]+=d0==d1==d2==0
                    r["absolute_sum"]+=d0+d1+d2;r["absolute_max"]=max(r["absolute_max"],d0,d1,d2)
        by_mip.append(r)
    total={k:(max(z[k] for z in by_mip) if k=="absolute_max" else sum(z[k] for z in by_mip)) for k in metric()}
    return dict(total=total,per_mip=by_mip)
def encode_metric(x):
    # Keep arbitrary-precision numeric errors portable across JSON consumers.
    return {k:str(v) if k.startswith("absolute_") else v for k,v in x.items()}
def public(x):
    return dict(total=encode_metric(x["total"]),per_mip=[encode_metric(r) for r in x["per_mip"]])
def candidate(ref,cand,sizes):
    scores=[]
    for t in orientations():
        q=compare_one(ref,cand,sizes,t)
        scores.append((t,q))
    def summary(rows,key):
        best=min(key(q) for _,q in rows)
        winners=[list(t) for t,q in rows if key(q)==best]
        second=min((key(q) for _,q in rows if key(q)>best),default=None)
        return dict(best_absolute_sum=str(best),ties=len(winners),transforms=winners,
                    next_distinct_absolute_sum=None if second is None else str(second))
    overall=summary(scores,lambda q:q["total"]["absolute_sum"])
    proper=summary([(t,q) for t,q in scores if determinant(t)==1],lambda q:q["total"]["absolute_sum"])
    mirrored=summary([(t,q) for t,q in scores if determinant(t)==-1],lambda q:q["total"]["absolute_sum"])
    per_mip=[summary(scores,lambda q,k=k:q["per_mip"][k]["absolute_sum"]) for k in range(len(sizes))]
    ident=next(q for t,q in scores if t==IDENTITY)
    # Recheck all real texels only for a uniquely best sampled transform.
    # A sampled tie must remain unresolved, never break ties by iteration order.
    full=None
    if overall["ties"]==1:
        t=tuple(overall["transforms"][0]);full=public(compare_one(ref,cand,sizes,t,full=True))
    return dict(sampled_identity=public(ident),sampled_best=overall,proper_rotation_best=proper,improper_reflection_best=mirrored,
                per_mip_best=per_mip,unique_sampled_best_full_grid=full,
                unique_sampled_best_is_identity=overall["ties"]==1 and overall["transforms"]==[list(IDENTITY)])
def read_json(p):
    need(p.is_file() and p.stat().st_size<=65536,"manifest_size")
    def obj(pairs):
        r={}
        for k,v in pairs:need(k not in r,"duplicate_key");r[k]=v
        return r
    return json.loads(p.read_text(),object_pairs_hook=obj,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("constant")))
def run(p):
    d=read_json(p);need(set(d)=={"schema","width","mips","reference","candidates"} and d["schema"]==SCHEMA,"manifest")
    w,m=d["width"],d["mips"];sizes=extent(w,m);root=p.resolve().parent
    rows=d["candidates"];need(type(rows) is list and 1<=len(rows)<=len(LABELS),"candidate_count")
    need(all(type(r) is dict and set(r)=={"label","payload"} and r["label"] in LABELS for r in rows),"candidate_label")
    need(len({r["label"] for r in rows})==len(rows),"duplicate_label")
    ref,meta=record(root,d["reference"],w,m);results=[]
    for row in rows:
        c,cm=record(root,row["payload"],w,m);r=candidate(ref,c,sizes);results.append(dict(label=row["label"],coverage=cm,comparison=r));del c
    return dict(schema="RAFT_CUBE_ORIENTATION_AGGREGATE_V1",width=w,mips=m,full_texels=meta["texels"],sampled_texels=6*sum(len(grid(n))**2 for n in sizes),
                sampled_grid_per_axis=[len(grid(n)) for n in sizes],orientation_count=48,proper_rotations=24,improper_reflections=24,
                transform_direction="reference_direction_to_candidate_direction",integer_error_unit="2^-149",reference_coverage=meta,candidates=results,
                identity_or_best_orientation_proves_original=False,source_authentication_verified=False,decoded_candidate_provenance_verified=False,
                original_face_order_verified=False,original_signedness_verified=False,generated_reflection_equivalence_verified=False,
                full_raster_verified=False,production=False,phone=False,game=False)
def fixture(w,m,t=IDENTITY,constant=False):
    out={}
    for f in range(6):
        for k,n in enumerate(extent(w,m)):
            out[f,k]=[None]*(n*n)
    for (f,k),a in out.items():
        n=w>>k
        for y in range(n):
            for x in range(n):
                g,u,v=transform(f,x,y,n,t)
                # Distinguish face, axes, mip. All finite half values.
                value=1. if constant else (1+f*64+k*16+y*4+x)/16
                out[g,k][v*n+u]=(qint(value),qint(value/2),qint(1.0))
    return out
class Controls(unittest.TestCase):
    def test_group(self):
        ts=orientations();self.assertEqual(len(set(ts)),48)
        self.assertEqual(sum(determinant(t)==1 for t in ts),24)
        for t in ts:
            points={transform(f,x,y,4,t) for f in range(6) for x in range(4) for y in range(4)}
            self.assertEqual(len(points),96)
        self.assertEqual(transform(0,0,0,4,IDENTITY),(0,0,0))
        self.assertEqual(transform(0,0,0,4,(-1,2,3)),(1,3,0))
    def test_rotation_and_reflection(self):
        a=fixture(4,3)
        for t in ((-2,1,3),(-1,2,3)):
            r=candidate(a,fixture(4,3,t),[4,2,1])
            self.assertEqual(r["sampled_best"]["transforms"],[list(t)])
            self.assertEqual(r["unique_sampled_best_full_grid"]["total"]["exact_rgb"],126)
            self.assertEqual(r["unique_sampled_best_full_grid"]["total"]["absolute_sum"],"0")
    def test_tie(self):
        a=fixture(2,2,constant=True);r=candidate(a,a,[2,1])
        self.assertEqual(r["sampled_best"]["ties"],48)
        self.assertIsNone(r["unique_sampled_best_full_grid"])
    def test_grid(self):
        for n in (1,2,4,8,16,32,64,128):
            s=grid(n);self.assertEqual(s,sorted({n-1-x for x in s}));self.assertEqual(len(s),min(n,16))
    def test_decode_and_precision(self):
        self.assertEqual(qint(2**-149),1)
        a=fixture(4,3)
        for fmt,(unpack,_) in FORMATS.items():
            for order in ("face_major","mip_major"):
                raw=b"".join(struct.pack(unpack,*(v/ONE for v in p),1.) for f,k in layout(3,order) for p in a[f,k])
                self.assertEqual(decode(raw,4,3,fmt,order)[0],a)
                wrong="mip_major" if order=="face_major" else "face_major"
                self.assertNotEqual(decode(raw,4,3,fmt,wrong)[0],a)
    def test_reject(self):
        with self.assertRaises(ValueError):decode(struct.pack("<4e",float("nan"),0.,0.,1.)*6,1,1,"rgba16f","face_major")
        with self.assertRaises(ValueError):decode(b"",4,3,"rgba16f","face_major")
        with self.assertRaises(ValueError):extent(4,2)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);raw=struct.pack("<4e",1.,2.,3.,1.)*6;(root/"cube.raw").write_bytes(raw)
            r=dict(file="cube.raw",sha256=hashlib.sha256(raw).hexdigest(),format="rgba16f",order="face_major")
            self.assertEqual(record(root,r,1,1)[1]["alpha_one"],6)
            for bad in (dict(r,file="../cube.raw"),dict(r,sha256="0"*64)):
                with self.assertRaises(ValueError):record(root,bad,1,1)
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==2:
        try:print("CUBE_ORIENTATION_AGGREGATE "+json.dumps(run(Path(sys.argv[1])),sort_keys=True))
        except (ValueError,KeyError,TypeError,OSError,OverflowError,AttributeError):
            print("CUBE_ORIENTATION_REJECTED");sys.exit(1)
    else:raise SystemExit("expected --self-test or private manifest path")
