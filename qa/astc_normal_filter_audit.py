"""Authored, independent quantized Vulkan sampling oracle. No game assets."""
import re, sys, json
from fractions import Fraction as F
from pathlib import Path

def rgba(l,m,x,y,swap):
    b=(y//4)*(((7>>m)+3)//4)+x//4
    r,g,z,a=20+45*l+31*m+17*b,220-37*l-29*m-19*b,31+11*l+13*m+7*b,230-53*l-37*m-23*b
    return (a,g,255-z,r) if swap else (r,g,z,a)
def sample(l,q,i,mode,swap):
    x,y=i%4,i//4
    def spatial(m):
        w,h=7>>m,5>>m
        cl=lambda v,n:max(0,min(n-1,v))
        u,v=F(2*x+1,8)*w,F(2*y+1,8)*h
        if mode==1:return rgba(l,m,cl(u//1,w),cl(v//1,h),swap)
        u,v=u-F(1,2),v-F(1,2)
        a,b=u//1,v//1
        fx,fy=u-a,v-b
        out=[F(0)]*4
        for dy in range(2):
            for dx in range(2):
                p=rgba(l,m,cl(a+dx,w),cl(b+dy,h),swap)
                wt=(fx if dx else 1-fx)*(fy if dy else 1-fy)
                out=[o+v*wt for o,v in zip(out,p)]
        return out
    if mode==2:out=spatial((q+2)//4)
    else:
        m=q//4;t=F(q%4,4)
        out=[a*(1-t)+b*t for a,b in zip(spatial(m),spatial(m+1))]
    return tuple(int(v+F(1,2)) for v in out)
def delta(a,b):return max(abs(x-y) for x,y in zip(a,b))
def fixtures():
    for l in range(2):
        for q in (1,5):
            for name,sl,mode in (("normal",l,0),("nearest_spatial",l,1),("nearest_mip",l,2),("wrong_layer",1-l,0),("restored",l,0)):
                yield l,q,name,sl,mode
def reference_controls():
    for l,q,n,sl,m in fixtures():
        a=[sample(l,q,i,0,False) for i in range(16)]
        b=[sample(sl,q,i,m,False) for i in range(16)]
        c=[sample(sl,q,i,m,True) for i in range(16)]
        assert all((p[3],p[1],255-p[2],p[0])==z or delta((p[3],p[1],255-p[2],p[0]),z)<=1 for p,z in zip(b,c))
        sep=sum(delta(p,z)>4 for p,z in zip(a,b))
        if n in ("nearest_mip","wrong_layer") or n=="nearest_spatial" and q==1:assert sep>0
        else:assert sep==0
def audit(lines):
    def exact(s):assert lines.count(s)==1,s
    back=[x for x in lines if x.startswith("ANF_BACKEND device=")]
    assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search(r"SwiftShader",back[0],re.I)
    exact("ANF_CAP format=RGBA8 feature=1 query=0 admitted=1")
    cap=[re.fullmatch(r"ANF_CAP format=ASTC4 feature=([01]) query=(-?\d+) admitted=([01])",x) for x in lines if x.startswith("ANF_CAP format=ASTC4 ")]
    assert len(cap)==1 and cap[0] is not None
    feature,query,admitted=map(int,cap[0].groups())
    assert not admitted or feature==1 and query==0
    arms=["RGBA8_PACKED","RGBA8_SWAPPED"]+(["ASTC4_PACKED","ASTC4_SWAPPED"] if admitted else [])
    measured={}
    pattern=re.compile(r"ANF_PIXEL format=(\w+) name=(\w+) layer=(\d+) lod_q=(\d+) index=(\d+) got=(\d+),(\d+),(\d+),(\d+)")
    for line in lines:
        if not line.startswith("ANF_PIXEL "):continue
        m=pattern.fullmatch(line);assert m is not None
        fmt,n,l,q,i,*pix=m.groups()
        k=(fmt,n,int(l),int(q),int(i));assert k not in measured
        p=tuple(map(int,pix));assert all(0<=v<=255 for v in p)
        measured[k]=p
    expected_keys=set()
    max_error=0
    for arm in arms:
        end=total=0
        for l in range(2):
            for m in range(3):
                w,h=7>>m,5>>m
                size=((w+3)//4)*((h+3)//4)*16 if arm.startswith("ASTC4") else w*h*4
                offset=(end+15)//16*16;end=offset+size+16;total+=size
                exact(f"ANF_UPLOAD format={arm} layer={l} mip={m} size={w}x{h} bytes={size} offset={offset}")
        exact(f"ANF_RAW format={arm} bytes={total} guard_bytes={end-total} bad=0 guard_bad=0")
        for l,q,n,sl,mode in fixtures():
            es=[];bad=0
            for i in range(16):
                key=(arm,n,l,q,i);expected_keys.add(key);p=measured[key]
                want=sample(sl,q,i,mode,arm.endswith("SWAPPED"))
                es.append(delta(p,want))
                bad+=delta(p,sample(l,q,i,0,arm.endswith("SWAPPED")))>2
            assert max(es)<=2
            max_error=max(max_error,max(es))
            exact(f"ANF_CASE format={arm} name={n} layer={l} lod_q={q} sampled_layer={sl} sampler={mode} pixels=16 expected_bad=0 baseline_bad={bad} guard_bad=0 max_error={max(es)}")
        exact(f"ANF_FORMAT_PASS format={arm} cases=20 pixels=320")
    assert set(measured)==expected_keys
    assert sum(x.startswith("ANF_CASE ") for x in lines)==20*len(arms)
    assert sum(x.startswith("ANF_UPLOAD ") for x in lines)==6*len(arms)
    exact(f"ANF_PASS astc_admitted={admitted} arms={len(arms)} cases={20*len(arms)} pixels={320*len(arms)}")
    pairs={}
    for fmt in (["RGBA8","ASTC4"] if admitted else ["RGBA8"]):
        pe=ge=0;maxp=maxg=0;restored=0
        for l,q,n,sl,mode in fixtures():
            for i in range(16):
                p=measured[fmt+"_PACKED",n,l,q,i];z=measured[fmt+"_SWAPPED",n,l,q,i]
                err=abs(p[0]*p[3]-z[0]*z[3]);eg=abs(p[1]-z[1])
                pe+=err==0;ge+=eg==0;maxp=max(maxp,err);maxg=max(maxg,eg)
                assert abs(p[0]-z[3])<=4 and abs(p[3]-z[0])<=4 and eg<=4
                if n=="restored":
                    assert p==measured[fmt+"_PACKED","normal",l,q,i] and z==measured[fmt+"_SWAPPED","normal",l,q,i]
                    restored+=1
        pairs[fmt]=dict(pairs=320,product_exact=pe,green_exact=ge,max_product_error_numerator=maxp,max_green_error_byte=maxg,restored_pairs=restored)
    cross=None
    if admitted:
        errors=[delta(measured[k],measured[("ASTC4"+k[0][5:],*k[1:])]) for k in expected_keys if k[0].startswith("RGBA8")]
        assert len(errors)==640 and max(errors)<=4
        cross=dict(pairs=640,exact=sum(e==0 for e in errors),max_error=max(errors))
    return dict(astc_feature=feature,astc_format_query=query,astc_admitted=bool(admitted),arms=len(arms),samples=len(measured),max_quantized_oracle_error=max_error,pair_metrics=pairs,cross_format=cross,game=False,phone=False,compression_quality_verified=False)

if __name__=="__main__":
    reference_controls()
    if len(sys.argv)==2 and sys.argv[1]=="--self-test":
        print("ANF_REFERENCE_CONTROLS_PASS")
    else:
        assert len(sys.argv)==2
        print("ANF_AUDIT "+json.dumps(audit(Path(sys.argv[1]).read_text().splitlines()),sort_keys=True))
