"""Independent rational model for authored non-corner cube seam sampling.
Face constants remove adjacent-face texel reprojection ambiguity. No original
cube, physical GPU, face-order, signedness or shader equivalence claim.
"""
from fractions import Fraction as F
import math
import ctypes
from pathlib import Path
import re
import struct
import sys
import unittest

FORMATS=("RGBA16F","BC6H_UFLOAT")
CASES=("seam","nearest","center","integer_mip","restored")
PIXEL=re.compile(r"VBC_PIXEL format=(\w+) name=(\w+) index=(\d+) bits=([0-9a-f]{8}(?:,[0-9a-f]{8}){7})")
CASE=re.compile(r"VBC_CASE format=(\w+) name=(\w+) pixels=48 raw_bad=(\d+) composed_bad=(\d+) separated=(\d+) detected=(\d+) hdr=(\d+) raw_changed=(\d+) guard_bad=(\d+) restoration_bad=(\d+) max_micro=(\d+)")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def direction(f,s,t):return [(1,-t,-s),(-1,-t,s),(s,1,t),(s,-1,-t),(s,-t,1),(-s,-t,-1)][f]
def dominant(d):
    a=list(map(abs,d));need(a.count(max(a))==1,"face_tie")
    i=a.index(max(a));return i*2+int(d[i]<0)
def neighbor(f,side):
    s,t=((-F(5,4),0),(F(5,4),0),(0,-F(5,4)),(0,F(5,4)))[side]
    return dominant(direction(f,s,t))
def endpoints(f,m):return (450+12*f+14*m,470+7*f+17*m,520+9*f+18*m)
def block(f,m):
    q=endpoints(f,m);word=3
    for i,v in enumerate(q+q):word|=v<<(5+10*i)
    return word.to_bytes(16,"little")
def halfbits(q):return ((64*q+32)*31)//64
def color(f,m):
    return tuple(F(struct.unpack("<e",struct.pack("<H",halfbits(q)))[0]) for q in endpoints(f,m))+(F(1),)
def check_decoder(lib):
    fn=ctypes.CDLL(str(lib.resolve())).bcdec_bc6h_half
    fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int];fn.restype=None
    seen=set()
    for f in range(6):
        for m in range(3):
            b=block(f,m);need(b not in seen,"block_duplicate");seen.add(b)
            src=(ctypes.c_uint64*2).from_buffer_copy(b);out=(ctypes.c_uint16*48)()
            fn(src,out,12,0)
            want=tuple(halfbits(q) for q in endpoints(f,m))
            need(tuple(out)==want*16,"bcdec_constant_block")
    need(len(seen)==18,"block_count")
    print("VBC_DECODER_CONTROLS_PASS blocks=18 texels=288 components=864")
def reference(i,name):
    f=i%6;side=(i//6)%4;m=int(i>=24);g=neighbor(f,side)
    def one(level):
        weight=F(0) if name in ("nearest","center") else F(1,2)-F(4>>level,16)
        return [(1-weight)*a+weight*b for a,b in zip(color(f,level),color(g,level))]
    x,y=one(m),one(m+1)
    p=x if name=="integer_mip" else [(3*a+b)/4 for a,b in zip(x,y)]
    return p+[F(3,2)*v/(1+F(3,2)*v) for v in p[:3]]+[p[3]]
def decode(words):
    return tuple(struct.unpack("!f",bytes.fromhex(x))[0] for x in words)
def audit(lines):
    pixels={};cases={};blocks={}
    for l in lines:
        if l.startswith("VBC_BLOCK "):
            m=re.fullmatch(r"VBC_BLOCK face=(\d+) mip=(\d+) hex=([0-9a-f]{32})",l);need(m is not None,"block_parse")
            f,k,b=m.groups();key=(int(f),int(k));need(key not in blocks,"block_duplicate");blocks[key]=bytes.fromhex(b)
    need(blocks=={(f,m):block(f,m) for f in range(6) for m in range(3)},"actual_blocks")
    need(lines.count("VBC_FEATURE textureCompressionBC=1")==1,"feature")
    for l in lines:
        if l.startswith("VBC_PIXEL "):
            m=PIXEL.fullmatch(l);need(m is not None,"pixel_parse")
            f,n,i,words=m.groups();key=(f,n,int(i));need(key not in pixels,"duplicate_pixel");pixels[key]=tuple(words.split(","))
        if l.startswith("VBC_CASE "):
            m=CASE.fullmatch(l);need(m is not None,"case_parse")
            f,n,*v=m.groups();need((f,n) not in cases,"duplicate_case");cases[f,n]=tuple(map(int,v))
    need(len(pixels)==480 and len(cases)==10,"counts")
    need(lines.count("VBC_PASS formats=2 faces=6 mips=3 uploads=36 raw_bytes=1296 cases=10 pixels=480 hdr=480 restored=96")==1,"terminal")
    need(sum(l.startswith("VBC_BACKEND device=llvmpipe ") for l in lines)==1,"backend")
    need(sum(l.startswith("VBC_UPLOAD ") for l in lines)==36,"uploads")
    result={};restored=0
    for f,bpp in zip(FORMATS,(8,16)):
        end=total=0
        for face in range(6):
            for m in range(3):
                w=4>>m;size=w*w*bpp if f==FORMATS[0] else 16;off=(end+15)//16*16;end=off+size+16;total+=size
                need(lines.count(f"VBC_UPLOAD format={f} layer={face} mip={m} size={w}x{w} bytes={size} offset={off}")==1,"upload_identity")
        need(lines.count(f"VBC_CAP format={f} cube=1 query=0 admitted=1")==1,"admission")
        need(lines.count(f"VBC_RAW format={f} bytes={total} guard_bytes={end-total} bad=0 guard_bad=0")==1,"raw")
        result[f]={}
        for n in CASES:
            maxerr=0.;stable=hit=changed=0
            for i in range(48):
                words=pixels[f,n,i];got=decode(words);want=reference(i,n);base=reference(i,"seam")
                need(all(math.isfinite(x) for x in got),"finite")
                e=max(abs(x-float(y)) for x,y in zip(got,want));maxerr=max(maxerr,e)
                need(e<=0.002 and got[3]==got[7]==1. and max(got[:3])>1.,"oracle")
                sep=any(abs(want[k]-base[k])>F(1,50) for k in range(4,8))
                detected=any(abs(got[k]-float(base[k]))>0.01 for k in range(4,8))
                stable+=sep;hit+=sep and detected
                changed+=any(abs(got[k]-float(base[k]))>0.002 for k in range(4))
                if n=="restored":
                    need(words==pixels[f,"seam",i],"rollback");restored+=1
            raw,composed,sep,det,hdr,rawchg,guard,rb,micro=cases[f,n]
            need((raw,composed,sep,det,hdr,rawchg,guard,rb)==(0,0,stable,hit,48,changed,0,0),"case_counters")
            need(abs(micro-math.ceil(maxerr*1e6))<=1,"case_error")
            need(stable>0 if n in ("nearest","center","integer_mip") else stable==0,"separation")
            result[f][n]=dict(samples=48,separated=stable,detected=hit,raw_changed=changed,max_abs_error=maxerr)
    need(restored==96,"rollback_total")
    # Both formats contain identical binary fractions; report actual parity,
    # without promoting a numerical difference to a failure if oracle passed.
    exact=sum(pixels[FORMATS[0],n,i]==pixels[FORMATS[1],n,i] for n in CASES for i in range(48))
    return dict(status="OBSERVED_AUTHORED_BC6H_CUBE_SEAM_SAMPLING",authored_mode11_blocks=18,exact_block_fixture=True,samples=480,rollback_exact=restored,
        cross_format_exact=exact,cross_format_comparisons=240,results=result,
        original_bc6h_verified=False,original_face_order_verified=False,original_skybox_verified=False,game=False,phone=False)
class Controls(unittest.TestCase):
    def test_adjacency(self):
        edges=[(f,neighbor(f,s)) for f in range(6) for s in range(4)]
        self.assertEqual(len(set(edges)),24)
        self.assertEqual(len({tuple(sorted(x)) for x in edges}),12)
        self.assertTrue(all((b,a) in edges for a,b in edges))
    def test_edge_weight(self):
        # +X left -> +Z; m0 weight=1/4, m1=3/8; fractional mip.
        a,b=reference(0,"seam"),reference(0,"nearest")
        p,q=color(0,0)[0],color(4,0)[0];r,t=color(0,1)[0],color(4,1)[0]
        self.assertEqual(a[0],F(3,4)*(F(3,4)*p+q/4)+F(1,4)*(F(5,8)*r+F(3,8)*t))
        self.assertEqual(b[0],F(3,4)*p+r/4)
        self.assertEqual(reference(0,"center"),b)
        self.assertNotEqual(a,reference(0,"integer_mip"))
        self.assertEqual(a,reference(0,"restored"))
    def test_hdr_alpha(self):
        for n in CASES:
            for i in range(48):
                a=reference(i,n);self.assertGreater(a[2],1);self.assertEqual(a[3],1);self.assertEqual(a[7],1)
if __name__=="__main__":
    import json
    if sys.argv[1:]==["--self-test"]:unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==3 and sys.argv[1]=="check-decoder":check_decoder(Path(sys.argv[2]))
    elif len(sys.argv)==3 and sys.argv[1]=="audit":
        print("VBC_AUDIT "+json.dumps(audit(Path(sys.argv[2]).read_text().splitlines()),sort_keys=True))
    else:raise SystemExit("expected --self-test or audit guest_log")
