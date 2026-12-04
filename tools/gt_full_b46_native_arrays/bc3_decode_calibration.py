"""Source-free BC3 decode calibration across exhaustive alpha endpoint pairs.
Use predeclared independent endpoint/interpolation models and Pillow DDS.
Never fit to original pixel mismatches or loosen their existing threshold.
"""
import argparse,array,functools,hashlib,io,json,math,os,struct,sys,unittest
from collections import defaultdict
from pathlib import Path
from PIL import Image
SIDE=1024
BLOCKS=65536
SAMPLES=BLOCKS*8
TOL=.0005
PRIOR_TOL=.006
def need(ok):
    if not ok:raise ValueError("authored_bc3_calibration_contract")
def srgb(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def endpoints(a,b):
    # All independent channel endpoint pairs are represented. Red and green
    # use low bits, blue uses the upper bits of the full alpha pair.
    return ((a&31,a&63,a>>3),(b&31,b&63,b>>3))
def block(a,b):
    x,y=endpoints(a,b)
    word=lambda q:(q[0]<<11)|(q[1]<<5)|q[2]
    ai=sum((j%8)<<(3*j) for j in range(16))
    ci=sum((j%4)<<(2*j) for j in range(16))
    return bytes((a,b))+ai.to_bytes(6,"little")+struct.pack("<HHI",word(x),word(y),ci)
def fixture():
    return b"".join(block(a,b) for a in range(256) for b in range(256))
def decode_dds(raw):
    need(len(raw)==BLOCKS*16)
    h=b"DDS "+struct.pack("<7I",124,0x0002100F,SIDE,SIDE,len(raw),0,1)+bytes(44)
    h+=struct.pack("<8I",32,4,int.from_bytes(b"DXT5","little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0)
    need(len(h)==128)
    with Image.open(io.BytesIO(h+raw)) as im:return im.convert("RGBA").tobytes()
def weights(i,div):
    if i==0:return 1,0,1
    if i==1:return 0,1,1
    return div-(i-1),i-1,div
def quant(v,d,mode):
    if mode=="floor":return v//d
    if mode=="nearest":return (2*v+d)//(2*d)
    if mode=="fraction":return v/d
    raise ValueError("quant")
def expand(q,bits,mode):
    if mode=="replicate":return (q<<(8-bits))|(q>>(2*bits-8))
    return quant(q*255,(1<<bits)-1,mode)
ALPHA_MODELS=("floor","nearest","fraction")
COLOR_MODELS=tuple((e,i) for e in ("replicate","floor","nearest") for i in ("floor","nearest","fraction"))+(("normalized","fraction"),)
@functools.lru_cache(maxsize=32768)
def colors(a,b,bits,i,fmt):
    wa,wb,d=weights(i,3)
    r={}
    for ep,ip in COLOR_MODELS:
        if ep=="normalized":v=(wa*a+wb*b)/(d*((1<<bits)-1))
        else:v=quant(wa*expand(a,bits,ep)+wb*expand(b,bits,ep),d,ip)/255
        r[ep+"_"+ip]=srgb(v) if fmt==100 else v
    return r
def alphas(a,b,i):
    if i==0:return dict.fromkeys(ALPHA_MODELS,a/255)
    if i==1:return dict.fromkeys(ALPHA_MODELS,b/255)
    if a<=b and i>=6:return dict.fromkeys(ALPHA_MODELS,float(i==7))
    x,y,d=weights(i,7 if a>b else 5)
    return {m:quant(x*a+y*b,d,m)/255 for m in ALPHA_MODELS}
class Stats:
    def __init__(self):self.n=self.exact=self.strict=self.prior=0;self.max_error=0.;self.squared=0.
    def add(self,v,w):
        e=abs(v-w);self.n+=1;self.exact+=e<=1e-5;self.strict+=e<=TOL;self.prior+=e<=PRIOR_TOL;self.max_error=max(self.max_error,e);self.squared+=e*e
    def result(self):
        return dict(channels=self.n,within_1e_5=self.exact,within_0_0005=self.strict,within_prior_0_006=self.prior,max_error=self.max_error,rms=math.sqrt(self.squared/max(1,self.n)))
def coord(n,j):
    return 4*(n%256)+j%4,4*(n//256)+j//4
def prepare(p):
    data=fixture();need(len(data)==1048576)
    (p/"authored-bc3.raw").write_bytes(data)
    (p/"authored-bc3.sha").write_text(hashlib.sha256(data).hexdigest()+"\n")
def classify(p,r,run):
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True)
    need(all(r[k] is True for k in ("vulkan","computeSupported","cleanup","inputUnchanged")) and r["phase"]=="complete" and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles")))
    need(len(r["rows"])==2 and [q["format"] for q in r["rows"]]==[101,100])
    raw=(p/"authored-bc3.raw").read_bytes();need(raw==fixture() and hashlib.sha256(raw).hexdigest()==(p/"authored-bc3.sha").read_text().strip())
    rgba=decode_dds(raw);need(len(rgba)==SIDE*SIDE*4)
    out=[]
    for q in r["rows"]:
        fmt=q["format"];need(q["complete"] is True and q["formatExact"] is True and q["rawExact"] is True and q["samples"]==SAMPLES)
        path=p/("samples-%d.bin"%fmt);need(path.stat().st_size==SAMPLES*16)
        values=array.array("f");need(values.itemsize==4)
        with path.open("rb") as f:values.fromfile(f,SAMPLES*4)
        if sys.byteorder!="little":values.byteswap()
        groups=defaultdict(Stats);lane=defaultdict(Stats);endpoint=defaultdict(Stats)
        for n in range(BLOCKS):
            a,b=divmod(n,256);x,y=endpoints(a,b)
            split="validation" if ((a*73+b*151)&3)==0 else "calibration"
            for j in range(8):
                px,py=coord(n,j);pos=(py*SIDE+px)*4;off=(n*8+j)*4
                vals=values[off:off+4];need(all(math.isfinite(v) and -.00001<=v<=1.00001 for v in vals))
                for c,v in enumerate(vals):
                    group="alpha" if c==3 else "rgb"
                    cpu=rgba[pos+c]/255
                    if c<3 and fmt==100:cpu=srgb(cpu)
                    groups[group,split,"pillow"].add(v,cpu);lane[group,"pillow"].add(v,cpu)
                    model=alphas(a,b,j) if c==3 else colors(x[c],y[c],6 if c==1 else 5,j%4,fmt)
                    for name,expected in model.items():groups[group,split,name].add(v,expected)
                    if (j<2 if c==3 else j%4<2):endpoint[group,"pillow"].add(v,cpu)
        models={}
        for group in ("rgb","alpha"):
            names=sorted({k[2] for k in groups if k[0]==group})
            models[group]={name:{part:groups[group,part,name].result() for part in ("calibration","validation")} for name in names}
        out.append(dict(format=fmt,samples=SAMPLES,channels=SAMPLES*4,pillow={g:lane[g,"pillow"].result() for g in ("rgb","alpha")},pillow_endpoint={g:endpoint[g,"pillow"].result() for g in ("rgb","alpha")},models=models))
    return dict(status="OBSERVED_AUTHORED_BC3_DECODE_CALIBRATION",source_free=True,environment_verified=True,all_alpha_endpoint_pairs=BLOCKS,color_endpoint_pair_coverage={"red":1024,"green":4096,"blue":1024},all_selectors=True,formats=out,prior_source_run=47407807521,prior_original_tolerance_unchanged=True,original_pixels_reclassified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_block(self):
        q=block(0,255);self.assertEqual(len(q),16);self.assertEqual(q[:2],bytes((0,255)))
        self.assertEqual([int.from_bytes(q[2:8],"little")>>(3*i)&7 for i in range(16)],list(range(8))*2)
        self.assertEqual([int.from_bytes(q[12:16],"little")>>(2*i)&3 for i in range(16)],list(range(4))*4)
    def test_alpha(self):
        self.assertEqual(alphas(0,255,6)["floor"],0);self.assertEqual(alphas(0,255,7)["floor"],1)
        self.assertAlmostEqual(alphas(255,0,2)["fraction"],6/7)
    def test_color(self):
        self.assertEqual(colors(0,31,5,0,101)["replicate_floor"],0)
        self.assertEqual(colors(0,31,5,1,100)["replicate_floor"],1)
        self.assertAlmostEqual(colors(0,31,5,2,101)["normalized_fraction"],1/3)
    def test_coordinates(self):
        self.assertEqual(coord(0,0),(0,0));self.assertEqual(coord(65535,7),(1023,1021))
    def test_stats(self):
        s=Stats();s.add(.2,.2);s.add(.2,.204);s.add(.2,.208)
        self.assertEqual(s.result()["within_0_0005"],1);self.assertEqual(s.result()["within_prior_0_006"],2)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","audit"));p.add_argument("--private",type=Path,required=True);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.mode=="prepare":prepare(a.private);return 0
    o=classify(a.private,json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
    a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n")
    print("GT_AUTHORED_BC3_DECODE_CALIBRATION "+json.dumps(o,sort_keys=True))
    return 0
if __name__=="__main__":raise SystemExit(main())
