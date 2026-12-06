"""Source-free lossy ASTC4x4 test: exact payloads and separate decode/GPU errors."""
import hashlib, json, re, struct, subprocess, sys
from fractions import Fraction as F
from pathlib import Path

W,H=15,11
ARMS=("RGBA8_PACKED","RGBA8_SWAPPED","ASTC4_PACKED","ASTC4_SWAPPED")
NAMES=("normal","nearest_spatial","nearest_mip","wrong_layer","restored")
def sha(b): return hashlib.sha256(b).hexdigest()
def size(m): return W>>m,H>>m
def texel(l,m,x,y,s):
    r=(29+17*x+13*y+31*l+19*m)%211+20
    g=(41+9*x+21*y+37*l+11*m)%201+25
    b=(13+23*x+7*y+17*l+29*m)%223+16
    a=(53+11*x+15*y+41*l+23*m)%199+26
    return (a,g,255-b,r) if s else (r,g,b,a)
def source(l,m,s):
    w,h=size(m)
    return bytes(v for y in range(h) for x in range(w) for v in texel(l,m,x,y,s))
def bgra(data):
    assert len(data)%4==0
    return bytes(v for i in range(0,len(data),4) for v in (data[i+2],data[i+1],data[i],data[i+3]))
def tga(w,h,data):
    assert len(data)==w*h*4
    return struct.pack("<BBBHHBHHHHBB",0,0,2,0,0,0,0,0,w,h,32,0x28)+bgra(data)
def payload(data,w,h):
    assert data[:7]==bytes.fromhex("13aba15c040401")
    assert tuple(int.from_bytes(data[i:i+3],"little") for i in (7,10,13))==(w,h,1)
    p=data[16:]
    assert len(p)==16*((w+3)//4)*((h+3)//4)
    return p
def decode(p,w,h):
    import texture2ddecoder
    result=bgra(texture2ddecoder.decode_astc(p,w,h,4,4))
    assert len(result)==w*h*4
    return result
def calibrate():
    p=bytes.fromhex("fcfdffffffffffff")+bytes(v for n in (19,87,161,233) for v in (n,n))
    assert decode(p,4,4)==bytes((19,87,161,233))*16
    assert decode(p,3,2)==bytes((19,87,161,233))*6
def delta(a,b): return max(abs(x-y) for x,y in zip(a,b))
def metrics(pairs):
    ch=[]; prod=[]; green=[]; alpha=[]
    for a,b in pairs:
        ch.append(delta(a,b)); prod.append(abs(a[0]*a[3]-b[0]*b[3])); green.append(abs(a[1]-b[1])); alpha.append(abs(a[3]-b[3]))
    assert ch
    def stats(x):
        return dict(max=max(x),sum=sum(x),nonzero=sum(v!=0 for v in x),p95=sorted(x)[(95*len(x)+99)//100-1])
    return dict(count=len(ch),rgba_byte=stats(ch),product_numerator=stats(prod),green_byte=stats(green),alpha_byte=stats(alpha))
def pixels(data): return [tuple(data[i:i+4]) for i in range(0,len(data),4)]
def arrays(name,values,cap):
    def fmt(b): return "{"+",".join(str(v) for v in b)+"}"
    return "static const uint8_t "+name+"[2][2][3]["+str(cap)+"]={"+",".join("{"+",".join("{"+",".join(fmt(values[s,l,m]) for m in range(3))+"}" for l in range(2))+"}" for s in range(2))+"};\n"
def prepare(out,encoder):
    calibrate()
    out.mkdir(parents=True,exist_ok=True)
    raw,compressed,decoded={},{},{}
    manifest=[]; varying_blocks=0
    for s in range(2):
        for l in range(2):
            for m in range(3):
                k=s,l,m;w,h=size(m);base=out/f"{s}-{l}-{m}"
                a=source(l,m,s)
                inp=base.with_suffix(".tga");enc=base.with_suffix(".astc")
                inp.write_bytes(tga(w,h,a))
                subprocess.run([encoder,"-cl",str(inp),str(enc),"4x4","-thorough","-j","1"],check=True,timeout=90,stdout=subprocess.DEVNULL)
                b=payload(enc.read_bytes(),w,h)
                c=decode(b,w,h)
                raw[k],compressed[k],decoded[k]=a,b,c
                (base.with_suffix(".rgba")).write_bytes(c)
                count=sum(not (b[i]==0xfc and b[i+1]&1) for i in range(0,len(b),16))
                varying_blocks+=count
                manifest.append(dict(swap=s,layer=l,mip=m,w=w,h=h,source_sha256=sha(a),astc_payload_sha256=sha(b),decoded_sha256=sha(c),bytes=len(b),non_void_blocks=count,quality=metrics(zip(pixels(a),pixels(c)))))
    assert len(manifest)==12 and varying_blocks>0
    assert sum(r["bytes"] for r in manifest)==1088
    assert any(r["quality"]["rgba_byte"]["nonzero"] for r in manifest)
    header="#include <stdint.h>\n"+arrays("authored_pixels",raw,660)+arrays("decoded_pixels",decoded,660)+arrays("astc_blocks",compressed,192)
    (out/"astc_quality_data.h").write_text(header)
    report=dict(rows=manifest,non_void_blocks=varying_blocks,decoder_calibrated=True,source_free=True,original_compression_verified=False,game=False,phone=False)
    (out/"manifest.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("AEQ_ENCODE "+json.dumps(report,sort_keys=True))
def fixtures():
    for l in range(2):
        for q in (1,5):
            for n in NAMES:
                yield l,q,n,1-l if n=="wrong_layer" else l,1 if n=="nearest_spatial" else 2 if n=="nearest_mip" else 0
def sampled(table,l,q,i,mode,s):
    x,y=i%4,i//4
    def spatial(m):
        w,h=size(m)
        def get(a,b):
            a=max(0,min(w-1,a));b=max(0,min(h-1,b))
            return table[s,l,m][4*(b*w+a):4*(b*w+a)+4]
        u,v=F((2*x+1)*w,8),F((2*y+1)*h,8)
        if mode==1:return get(u//1,v//1)
        u,v=u-F(1,2),v-F(1,2);a,b=u//1,v//1;fx,fy=u-a,v-b
        return tuple(sum(get(a+dx,b+dy)[c]*(fx if dx else 1-fx)*(fy if dy else 1-fy) for dx in range(2) for dy in range(2)) for c in range(4))
    if mode==2: values=spatial((q+2)//4)
    else:
        m=q//4;t=F(q%4,4)
        values=tuple(a*(1-t)+b*t for a,b in zip(spatial(m),spatial(m+1)))
    return tuple(int(v+F(1,2)) for v in values)
def audit(out,log):
    calibrate()
    manifest=json.loads((out/"manifest.json").read_text())
    raw,dec={},{}
    assert len(manifest["rows"])==12
    for r in manifest["rows"]:
        s,l,m=(r[k] for k in ("swap","layer","mip"));k=s,l,m;w,h=size(m)
        assert k not in raw and s in (0,1) and l in (0,1) and m in (0,1,2)
        base=out/f"{s}-{l}-{m}";a=source(l,m,s);b=payload(base.with_suffix(".astc").read_bytes(),w,h);c=decode(b,w,h)
        assert c==base.with_suffix(".rgba").read_bytes()
        assert (sha(a),sha(b),sha(c))==tuple(r[k] for k in ("source_sha256","astc_payload_sha256","decoded_sha256"))
        raw[k],dec[k]=a,c
    lines=log.read_text().splitlines()
    def exact(s): assert lines.count(s)==1,s
    backend=[x for x in lines if x.startswith("ANF_BACKEND device=")]
    assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and "SwiftShader" not in backend[0]
    for fmt in ("RGBA8","ASTC4"):exact(f"ANF_CAP format={fmt} feature=1 query=0 admitted=1")
    exact("ANF_PASS astc_admitted=1 arms=4 cases=80 pixels=1280")
    measured={}
    for line in lines:
        if not line.startswith("ANF_PIXEL "):continue
        match=re.fullmatch(r"ANF_PIXEL format=(\w+) name=(\w+) layer=(\d+) lod_q=(\d+) index=(\d+) got=(\d+),(\d+),(\d+),(\d+)",line)
        assert match
        arm,n,l,q,i,*p=match.groups();key=arm,n,int(l),int(q),int(i);p=tuple(map(int,p))
        assert key not in measured and all(0<=v<=255 for v in p)
        measured[key]=p
    expected=set();gpu_decoded=[];lossy=[];gpu_source=[];rollback=0
    for arm in ARMS:
        s=int(arm.endswith("SWAPPED"));astc=arm.startswith("ASTC4");table=dec if astc else raw
        end=total=0
        for l in range(2):
            for m in range(3):
                w,h=size(m);length=16*((w+3)//4)*((h+3)//4) if astc else w*h*4
                off=(end+15)//16*16;end=off+length+16;total+=length
                exact(f"ANF_UPLOAD format={arm} layer={l} mip={m} size={w}x{h} bytes={length} offset={off}")
        exact(f"ANF_RAW format={arm} bytes={total} guard_bytes={end-total} bad=0 guard_bad=0")
        exact(f"ANF_FORMAT_PASS format={arm} cases=20 pixels=320")
        for l,q,n,sl,mode in fixtures():
            errors=[];base_bad=0
            for i in range(16):
                key=arm,n,l,q,i;expected.add(key);p=measured[key]
                a=sampled(raw,sl,q,i,mode,s);b=sampled(table,sl,q,i,mode,s)
                errors.append(delta(p,b));base_bad+=delta(p,sampled(table,l,q,i,0,s))>2
                if n=="restored":
                    assert p==measured[arm,"normal",l,q,i];rollback+=1
                if astc:gpu_decoded.append((p,b));lossy.append((b,a));gpu_source.append((p,a))
                else: assert delta(p,a)<=2
            assert max(errors)<=2
            exact(f"ANF_CASE format={arm} name={n} layer={l} lod_q={q} sampled_layer={sl} sampler={mode} pixels=16 expected_bad=0 baseline_bad={base_bad} guard_bad=0 max_error={max(errors)}")
    assert set(measured)==expected and len(expected)==1280 and rollback==256
    pair_errors={}
    for fmt in ("RGBA8","ASTC4"):
        pairs=[]
        for l,q,n,sl,mode in fixtures():
            for i in range(16):
                a=measured[fmt+"_PACKED",n,l,q,i];b=measured[fmt+"_SWAPPED",n,l,q,i]
                pairs.append((a,(b[3],b[1],255-b[2],b[0])))
        pair_errors[fmt]=metrics(pairs)
    result=dict(samples=1280,rollback=rollback,gpu_vs_decoded=metrics(gpu_decoded),decoded_vs_source=metrics(lossy),gpu_vs_source=metrics(gpu_source),swap_pairs=pair_errors,original_compression_verified=False,game=False,phone=False)
    print("AEQ_AUDIT "+json.dumps(result,sort_keys=True))
def selftest():
    calibrate()
    a=source(0,0,0);b=source(0,0,1)
    assert len(a)==660 and len(set(pixels(a)))>16
    assert all((x[3],x[1],255-x[2],x[0])==y for x,y in zip(pixels(a),pixels(b)))
    assert len(tga(15,11,a))==678
    assert metrics([(tuple(a[:4]),tuple(a[:4]))])["product_numerator"]["max"]==0
    # One independently checkable malformed ASTC header.
    try:payload(bytes(32),1,1)
    except AssertionError:pass
    else:raise AssertionError("bad header accepted")
    print("AEQ_CONTROLS_PASS")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:selftest()
    elif len(sys.argv)==4 and sys.argv[1]=="prepare":prepare(Path(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)==4 and sys.argv[1]=="audit":audit(Path(sys.argv[2]),Path(sys.argv[3]))
    else:raise SystemExit("expected --self-test, prepare OUT ENCODER, or audit OUT LOG")
