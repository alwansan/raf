"""Private-input-ready, source-free fractional filtering oracle.

No assets acquired by this lab. The caller must independently authenticate
the source, candidate encoder/decoder provenance and the source sampler.
Manifest hashes prove input integrity, NOT source authenticity or semantics.
The only output is a bounded aggregate. No private paths, values or hashes.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ARMS=("packed","native","candidate")
GRID=8
DEN=4*(2*GRID)**2
PRODUCT_DEN=(DEN*255)**2
GREEN_DEN=DEN*255
THRESHOLDS=(1,3,12,32)

def require(ok,code):
    if not ok: raise ValueError(code)

def dimensions(w,h,m):
    return max(1,w>>m),max(1,h>>m)

def local_bytes(root,record,w,h):
    require(set(record)=={"file","sha256"},"input_record")
    name=record["file"]
    require(isinstance(name,str) and name and not Path(name).is_absolute(),"relative_input")
    p=(root/name).resolve()
    require(p.is_relative_to(root) and p.is_file(),"input_path")
    digest=record["sha256"]
    require(isinstance(digest,str) and len(digest)==64 and all(c in "0123456789abcdef" for c in digest),"digest_shape")
    require(p.stat().st_size==4*w*h,"input_extent")
    data=p.read_bytes()
    require(hashlib.sha256(data).hexdigest()==digest,"input_integrity")
    return data

def load_manifest(path):
    # Explicitly local files only; no archive extraction, URLs or discovery.
    root=path.resolve().parent
    obj=json.loads(path.read_text())
    require(set(obj)=={"schema","width","height","mips"} and obj["schema"]=="RAFT_NORMAL_FILTER_INPUT_V1","manifest_schema")
    w,h=obj["width"],obj["height"]
    require(type(w) is int and type(h) is int and 1<=w<=8192 and 1<=h<=8192 and w*h<=4194304,"base_extent")
    rows=obj["mips"]
    count=max(w,h).bit_length()
    require(isinstance(rows,list) and len(rows)==count,"full_mip_chain")
    table={a:[] for a in ARMS}
    for m,r in enumerate(rows):
        require(set(r)=={"mip","width","height",*ARMS},"mip_record")
        mw,mh=dimensions(w,h,m)
        require((r["mip"],r["width"],r["height"])==(m,mw,mh),"mip_order_extent")
        for a in ARMS: table[a].append(local_bytes(root,r[a],mw,mh))
    return w,h,table

def spatial(data,w,h,x,y):
    # Odd sixteenths of UV; clamp-to-edge bilinear, integer weights.
    d=2*GRID
    ux=(2*x+1)*w-GRID;uy=(2*y+1)*h-GRID
    bx,fx=divmod(ux,d);by,fy=divmod(uy,d)
    result=[0]*4
    for dy in (0,1):
        for dx in (0,1):
            ix=max(0,min(w-1,bx+dx));iy=max(0,min(h-1,by+dy))
            p=4*(iy*w+ix)
            weight=(fx if dx else d-fx)*(fy if dy else d-fy)
            for k in range(4):result[k]+=data[p+k]*weight
    return result

def filtered(chain,w,h,m,t,x,y):
    a=spatial(chain[m],*dimensions(w,h,m),x,y)
    if t==0:return tuple(v*4 for v in a)
    b=spatial(chain[m+1],*dimensions(w,h,m+1),x,y)
    return tuple((4-t)*v+t*z for v,z in zip(a,b))

def product_green(p):
    return p[0]*p[3],p[1]

def model_vector(p):
    # Hypothetical product/G normal reconstruction; actual shader not proven.
    x=2*p[0]*p[3]/PRODUCT_DEN-1
    y=2*p[1]/GREEN_DEN-1
    rr=x*x+y*y
    z=math.sqrt(max(0.,1.-rr))
    mag=math.sqrt(rr+z*z)
    return (x/mag,y/mag,z/mag),rr>1.

def metric(pairs):
    prod=[];green=[];angles=[];outside=[0,0];exceed={str(t):0 for t in THRESHOLDS}
    for a,b in pairs:
        ap,ag=product_green(a);bp,bg=product_green(b)
        p=abs(ap-bp);g=abs(ag-bg);prod.append(p);green.append(g)
        for t in THRESHOLDS:
            exceed[str(t)]+=int(p*255>t*PRODUCT_DEN or g*255>t*GREEN_DEN)
        va,oa=model_vector(a);vb,ob=model_vector(b)
        outside[0]+=int(oa);outside[1]+=int(ob)
        # atan2 cross magnitude/dot is stable even for equal vectors.
        cross=(va[1]*vb[2]-va[2]*vb[1],va[2]*vb[0]-va[0]*vb[2],va[0]*vb[1]-va[1]*vb[0])
        dot=sum(x*y for x,y in zip(va,vb))
        angles.append(math.degrees(math.atan2(math.sqrt(sum(x*x for x in cross)),dot)))
    require(bool(prod),"empty_metric")
    def stats(v):
        n=len(v);return dict(max=max(v),p95=sorted(v)[(95*n+99)//100-1],sum=sum(v),nonzero=sum(x!=0 for x in v))
    ang=stats(angles)
    return dict(samples=len(prod),product_numerator=stats(prod),green_numerator=stats(green),either_normalized_error_gt_byte=exceed,
                hypothetical_angle_degrees={k:round(v,8) if k!="nonzero" else v for k,v in ang.items()},outside_unit_disk=outside)

def compare(w,h,table):
    count=max(w,h).bit_length()
    require(set(table)==set(ARMS),"arm_set")
    for a in ARMS:
        require(len(table[a])==count,"arm_mip_count")
        for m,data in enumerate(table[a]):
            mw,mh=dimensions(w,h,m);require(len(data)==4*mw*mh,"arm_mip_extent")
    per_mip=[];whole={"native":[],"candidate":[]};integer={"native":[],"candidate":[]};fractional={"native":[],"candidate":[]}
    for m in range(count):
        row={a:[] for a in ("native","candidate")}
        for t in ((0,1,2,3) if m+1<count else (0,)):
            for y in range(GRID):
                for x in range(GRID):
                    p=filtered(table["packed"],w,h,m,t,x,y)
                    for a in row:
                        q=filtered(table[a],w,h,m,t,x,y)
                        pair=(p,q)
                        row[a].append(pair);whole[a].append(pair)
                        (fractional if t else integer)[a].append(pair)
        per_mip.append(dict(mip=m,comparisons={a:metric(p) for a,p in row.items()}))
    return dict(schema="RAFT_NORMAL_FILTER_AGGREGATE_V1",mips=count,grid=GRID,product_denominator=PRODUCT_DEN,green_denominator=GREEN_DEN,
                expected_samples=(count+3*(count-1))*GRID*GRID,all={a:metric(p) for a,p in whole.items()},
                integer={a:metric(p) for a,p in integer.items()},
                fractional={a:metric(p) if p else None for a,p in fractional.items()},per_mip=per_mip,
                exact_rational_filter=True,filter_model="clamp_to_edge_linear_explicit_lod",
                hypothetical_normal_model="x=2*filtered_R*filtered_A-1;y=2*filtered_G-1;z=sqrt(max(0,1-x*x-y*y));normalize",
                original_source_authentication_verified=False,actual_source_sampler_verified=False,actual_shader_semantics_verified=False,
                actual_gpu_verified=False,full_raster_verified=False,production=False,phone=False,game=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.p=bytes((255,140,77,64,64,160,99,255))
        self.m=bytes((140,150,91,190))
    def test_swap_global_exact(self):
        def swap(b):
            return bytes(v for i in range(0,len(b),4) for v in (b[i+3],b[i+1],255-b[i+2],b[i]))
        a=[self.p,self.m];b=[swap(x) for x in a]
        r=compare(2,1,dict(packed=a,native=b,candidate=b))
        self.assertEqual(r["expected_samples"],320)
        self.assertEqual(r["all"]["native"]["product_numerator"]["max"],0)
        self.assertEqual(r["all"]["native"]["green_numerator"]["max"],0)
        self.assertEqual(r["all"]["native"]["hypothetical_angle_degrees"]["max"],0)
    def test_equal_texel_product_not_filtered(self):
        a=[bytes((255,128,0,64,64,128,0,255)),bytes((255,128,0,64))]
        b=[bytes((255,128,0,64))*2,a[1]]
        self.assertEqual([a[0][i]*a[0][i+3] for i in (0,4)],[b[0][i]*b[0][i+3] for i in (0,4)])
        r=compare(2,1,dict(packed=a,native=a,candidate=b))
        self.assertGreater(r["all"]["candidate"]["product_numerator"]["max"],0)
        self.assertEqual(r["all"]["candidate"]["green_numerator"]["max"],0)
        self.assertGreater(r["all"]["candidate"]["hypothetical_angle_degrees"]["max"],0)
    def test_opaque_alpha_loss(self):
        a=[self.p,self.m]
        b=[bytes(255 if i%4==3 else v for i,v in enumerate(x)) for x in a]
        r=compare(2,1,dict(packed=a,native=a,candidate=b))
        self.assertGreater(r["all"]["candidate"]["either_normalized_error_gt_byte"]["32"],0)
    def test_integrity_and_extent(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p=root/"sample.rgba";p.write_bytes(self.p)
            record=dict(file=p.name,sha256=hashlib.sha256(self.p).hexdigest())
            self.assertEqual(local_bytes(root,record,2,1),self.p)
            with self.assertRaisesRegex(ValueError,"input_extent"):local_bytes(root,record,1,1)
            with self.assertRaisesRegex(ValueError,"input_integrity"):local_bytes(root,dict(record,sha256="0"*64),2,1)
            with self.assertRaisesRegex(ValueError,"relative_input"):local_bytes(root,dict(record,file=str(p)),2,1)
    def test_full_chain_gate(self):
        with self.assertRaisesRegex(ValueError,"arm_mip_count"):
            compare(2,1,dict(packed=[self.p],native=[self.p,self.m],candidate=[self.p,self.m]))
    def test_one_texel_no_fractional(self):
        a=[self.m];r=compare(1,1,dict(packed=a,native=a,candidate=a))
        self.assertEqual(r["expected_samples"],64)
        self.assertIsNone(r["fractional"]["candidate"])
        self.assertEqual(r["integer"]["candidate"]["product_numerator"]["max"],0)

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==2:
        try:
            w,h,table=load_manifest(Path(sys.argv[1]))
            print("NORMAL_FILTER_SOURCE_AGGREGATE "+json.dumps(compare(w,h,table),sort_keys=True))
        except (ValueError,KeyError,TypeError,AttributeError,OSError):
            # Fail closed without disclosing caller's private paths or values.
            print("NORMAL_FILTER_SOURCE_REJECTED")
            sys.exit(1)
    else:raise SystemExit("expected --self-test or local manifest")
