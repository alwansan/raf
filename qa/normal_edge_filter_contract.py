"""Source-ready edge/corner sampling model; no asset acquisition or GPU claim.
The worker supplies independently authenticated RGBA8 chains and sampler fields.
Coordinates are exact Q16 UV values, with no floating-point interpolation.
Explicit LOD only: anisotropy, implicit derivatives and mip bias are not modeled.
"""
import json
import struct
import sys
import math
import unittest
from pathlib import Path
import normal_filter_source_contract as base

Q=65536
DEN=4*Q*Q
PRODUCT_DEN=(DEN*255)**2
GREEN_DEN=DEN*255
WRAP={0:"repeat",1:"clamp",2:"mirror"}
FILTER={0:"point",1:"bilinear_nearest_mip",2:"trilinear"}
KEYS={"filter_mode","aniso","mip_bias_bits","wrap_u","wrap_v","wrap_w"}
ARMS=("packed","native","candidate")
def need(ok,why):base.require(ok,why)
def validate_sampler(s):
    need(type(s) is dict and set(s)==KEYS and all(type(v) is int for v in s.values()),"sampler_fields")
    need(s["filter_mode"] in FILTER and all(s[k] in WRAP for k in ("wrap_u","wrap_v","wrap_w")),"unsupported_sampler_mode")
    need(0<=s["aniso"]<=16 and -(1<<31)<=s["mip_bias_bits"]<(1<<32),"sampler_range")
    bias=struct.unpack("<f",struct.pack("<I",s["mip_bias_bits"]&0xffffffff))[0]
    need(math.isfinite(bias),"sampler_bias")
    return s
def address(i,n,mode):
    need(n>0,"axis_extent")
    if mode==0:return i%n
    if mode==1:return max(0,min(n-1,i))
    if mode==2:
        j=i%(2*n)
        return j if j<n else 2*n-1-j
    raise ValueError("unsupported_wrap")
def spatial(data,w,h,u,v,s):
    # floor(u*N) for authored nearest model; nearest ties are not a hardware claim.
    if s["filter_mode"]==0:
        x=address(u*w//Q,w,s["wrap_u"]);y=address(v*h//Q,h,s["wrap_v"])
        off=4*(y*w+x)
        return tuple(c*Q*Q for c in data[off:off+4])
    x,fx=divmod(u*w-Q//2,Q);y,fy=divmod(v*h-Q//2,Q)
    out=[0]*4
    for dy in (0,1):
        for dx in (0,1):
            i=address(x+dx,w,s["wrap_u"]);j=address(y+dy,h,s["wrap_v"])
            off=4*(j*w+i);weight=(fx if dx else Q-fx)*(fy if dy else Q-fy)
            for k in range(4):out[k]+=data[off+k]*weight
    return tuple(out)
def sample(chain,w,h,m,t,u,v,s):
    if s["filter_mode"]!=2:
        # No half-integer nearest-mip tie samples.
        need(t in (0,1,3),"nearest_mip_tie")
        chosen=m+(t==3)
        return tuple(4*x for x in spatial(chain[chosen],*base.dimensions(w,h,chosen),u,v,s))
    a=spatial(chain[m],*base.dimensions(w,h,m),u,v,s)
    if t==0:return tuple(4*x for x in a)
    b=spatial(chain[m+1],*base.dimensions(w,h,m+1),u,v,s)
    return tuple((4-t)*x+t*y for x,y in zip(a,b))
def coordinates(w,h):
    # Quarter-texel-offset edge probes (quantized to Q16, never fitted).
    dx=max(1,Q//(4*w));dy=max(1,Q//(4*h))
    ex=(-dx,0,dx,Q-dx,Q,Q+dx);ey=(-dy,0,dy,Q-dy,Q,Q+dy)
    mid=tuple((2*i+1)*Q//16 for i in range(8))
    out=[("u_edge",u,v) for u in ex for v in mid]+[("v_edge",u,v) for u in mid for v in ey]+[("corner",u,v) for u in ex for v in ey]
    need(len(out)==132 and len(set(out))==132,"coordinate_count")
    return out
def metrics(pairs):
    p=[];g=[];thresholds={str(t):0 for t in (1,3,12,32)}
    for a,b in pairs:
        pe=abs(a[0]*a[3]-b[0]*b[3]);ge=abs(a[1]-b[1]);p.append(pe);g.append(ge)
        for k in thresholds:
            t=int(k);thresholds[k]+=int(pe*255>t*PRODUCT_DEN or ge*255>t*GREEN_DEN)
    need(bool(p),"empty_metric")
    def stats(v):
        n=len(v);return dict(max=max(v),sum=sum(v),p95=sorted(v)[(95*n+99)//100-1],nonzero=sum(x!=0 for x in v))
    return dict(samples=len(p),product=stats(p),green=stats(g),either_gt_byte=thresholds)
def compare(w,h,table,s):
    s=validate_sampler(s);count=max(w,h).bit_length()
    need(type(w) is int and type(h) is int and 1<=w<=8192 and 1<=h<=8192 and w*h<=4194304,"base_extent")
    need(set(table)==set(ARMS) and all(len(table[a])==count for a in ARMS),"arm_set")
    for a in ARMS:
        for m,b in enumerate(table[a]):
            mw,mh=base.dimensions(w,h,m);need(len(b)==4*mw*mh,"mip_extent")
    out={a:{k:[] for k in ("all","integer","fractional","u_edge","v_edge","corner")} for a in ("native","candidate")}
    rows=[]
    for m in range(count):
        mw,mh=base.dimensions(w,h,m)
        coords=coordinates(mw,mh)
        ticks=(0,) if m+1==count else ((0,1,2,3) if s["filter_mode"]==2 else (0,1,3))
        current={a:[] for a in out}
        for t in ticks:
            for kind,u,v in coords:
                p=sample(table["packed"],w,h,m,t,u,v,s)
                for a in out:
                    q=sample(table[a],w,h,m,t,u,v,s);pair=(p,q)
                    for k in ("all","integer" if t==0 else "fractional",kind):out[a][k].append(pair)
                    current[a].append(pair)
        rows.append(dict(mip=m,samples=len(coords)*len(ticks),comparisons={a:metrics(p) for a,p in current.items()}))
    summary={a:{k:metrics(p) if p else None for k,p in v.items()} for a,v in out.items()}
    expected=132*(count+(3 if s["filter_mode"]==2 else 2)*(count-1))
    for a in summary:
        need(summary[a]["all"]["samples"]==expected,"sample_count")
        need(sum(summary[a][k]["samples"] for k in ("u_edge","v_edge","corner"))==expected,"partition")
    return dict(schema="RAFT_NORMAL_EDGE_FILTER_V1",mips=count,samples_per_arm=expected,product_denominator=PRODUCT_DEN,green_denominator=GREEN_DEN,
        model_filter=FILTER[s["filter_mode"]],model_wrap_u=WRAP[s["wrap_u"]],model_wrap_v=WRAP[s["wrap_v"]],
        anisotropy_modeled=False,mip_bias_modeled=False,implicit_lod_modeled=False,
        exact_q16_spatial_mip_arithmetic=True,actual_sampler_authenticated=False,actual_gpu_verified=False,original_source_authenticated=False,
        actual_shader_semantics_verified=False,production=False,phone=False,game=False,
        comparisons=summary,per_mip=rows)
def fixture(mode=2,u=0,v=0):
    return dict(filter_mode=mode,aniso=1,mip_bias_bits=0,wrap_u=u,wrap_v=v,wrap_w=1)
class Controls(unittest.TestCase):
    def test_wrap_indices(self):
        self.assertEqual([address(i,3,0) for i in (-4,-1,0,2,3,4,6)],[2,2,0,2,0,1,0])
        self.assertEqual([address(i,3,1) for i in (-4,-1,0,2,3,4,6)],[0,0,0,2,2,2,2])
        self.assertEqual([address(i,3,2) for i in (-4,-1,0,2,3,4,6)],[2,0,0,2,2,1,0])
        self.assertTrue(all(address(i,1,k)==0 for i in range(-4,5) for k in WRAP))
    def test_linear_boundary(self):
        data=bytes((255,10,0,64,255,210,0,128))
        def green(u,wrap):return spatial(data,2,1,u,Q//2,fixture(2,wrap,1))[1]
        self.assertEqual(green(0,0),110*Q*Q)
        self.assertEqual(green(0,1),10*Q*Q)
        self.assertEqual(green(0,2),10*Q*Q)
        self.assertEqual(green(-Q//8,0),160*Q*Q)
        self.assertEqual(green(-Q//8,2),10*Q*Q)
    def test_mixed_uv_and_mips(self):
        data=bytes((255,10,0,64,255,210,0,128,255,30,0,80,255,230,0,144))
        low=bytes((255,200,0,100));chain=[data,low]
        s=fixture(2,0,1)
        self.assertEqual(sample(chain,2,2,0,1,0,0,s)[1],(3*110+200)*Q*Q)
        self.assertEqual(sample(chain,2,2,0,3,0,0,fixture(1,0,1))[1],4*200*Q*Q)
        self.assertEqual(sample(chain,2,2,0,1,0,0,fixture(0,0,1))[1],4*10*Q*Q)
        with self.assertRaises(ValueError):sample(chain,2,2,0,2,0,0,fixture(1))
    def test_coordinate_partition(self):
        a=[bytes((255,10,0,64,255,210,0,128)),bytes((255,200,0,100))]
        b=[bytes(v for i in range(0,len(x),4) for v in (x[i+3],x[i+1],255-x[i+2],x[i])) for x in a]
        for mode in FILTER:
            for u in WRAP:
                r=compare(2,1,dict(packed=a,native=b,candidate=b),fixture(mode,u,2))
                self.assertEqual(r["samples_per_arm"],660 if mode==2 else 528)
                self.assertEqual(r["comparisons"]["native"]["all"]["product"]["max"],0)
                self.assertEqual(r["comparisons"]["candidate"]["all"]["green"]["max"],0)
    def test_sampler_rejections(self):
        for s in (dict(fixture(),wrap_u=3),dict(fixture(),filter_mode=9),dict(fixture(),mip_bias_bits=0x7f800000),dict(fixture(),aniso=-1),dict(fixture(),wrap_u=True)):
            with self.assertRaises(ValueError):validate_sampler(s)
    def test_nonzero_boundary_candidate(self):
        a=[bytes((255,10,0,64,255,210,0,128)),bytes((255,200,0,100))]
        b=[bytes((255,10,0,64,255,210,0,64)),a[1]]
        r=compare(2,1,dict(packed=a,native=a,candidate=b),fixture(2))
        self.assertEqual(r["comparisons"]["native"]["all"]["product"]["max"],0)
        self.assertGreater(r["comparisons"]["candidate"]["u_edge"]["product"]["max"],0)
        self.assertEqual(r["comparisons"]["candidate"]["all"]["green"]["max"],0)
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==3:
        try:
            w,h,table=base.load_manifest(Path(sys.argv[1]))
            s=json.loads(Path(sys.argv[2]).read_text())
            print("NORMAL_EDGE_FILTER_AGGREGATE "+json.dumps(compare(w,h,table,s),sort_keys=True))
        except (ValueError,KeyError,TypeError,AttributeError,OSError):
            print("NORMAL_EDGE_FILTER_REJECTED");sys.exit(1)
    else:raise SystemExit("expected --self-test or local mip manifest and sampler JSON")
