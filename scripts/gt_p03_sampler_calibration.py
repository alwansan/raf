#!/usr/bin/env python3
"""Independent authored sampler oracle. No original assets, no source acquisition."""
import argparse
import json
import math
import struct
from pathlib import Path

W,H=73,22
EPS,CODE=1e-5,1/255
ARMS={"clamp":(1,1),"repeat":(0,0),"mixed":(0,1),"bias_plus":(1,1),
      "bias_minus":(1,1),"aniso":(1,1),"inline_clamp":(1,1),
      "inline_repeat":(0,0),"inline_stress":(1,1),"clamp_reset":(1,1)}
def need(ok,code):
    if not ok:raise ValueError(code)
def pixel(l,m,x,y):
    return tuple((n&255)/255 for n in (19+37*m+83*l+17*x+3*y,
        7+19*m+59*l+5*x+31*y,41+61*m+11*l+13*x+9*y,97+43*m+71*l+7*x+23*y))
def case(m,k):
    w=2**(10-m)
    uv=((.5/w,.5/w),(1.25/w,1.75/w),(-.25/w,.75/w),
        (1+.25/w,1-.25/w),(.75/w,-.25/w),(1-.25/w,1+.25/w),
        (.375,.625),(.625,.375))[k]
    return uv,min(10,m+(.25 if k==6 else .75 if k==7 else 0))
def addr(i,w,clamp):
    return min(w-1,max(0,i)) if clamp else i%w
def spatial(l,m,uv,u,v):
    w=2**(10-m)
    a,b=uv[0]*w-.5,uv[1]*w-.5
    x,y=math.floor(a),math.floor(b)
    f,g=a-x,b-y
    taps=[pixel(l,m,addr(x+i,w,u),addr(y+j,w,v)) for j in range(2) for i in range(2)]
    ws=((1-f)*(1-g),f*(1-g),(1-f)*g,f*g)
    return taps,taps[(f>=.5)+2*(g>=.5)],tuple(sum(t[c]*s for t,s in zip(taps,ws)) for c in range(4))
def expected(l,uv,lod,u,v,mode,shift):
    z=max(0,min(10,lod+shift));m=math.floor(z)
    n=min(10,m+1);nearest=min(10,math.floor(z+.5))
    if mode!="trilinear":return spatial(l,nearest,uv,u,v)[1 if mode=="point" else 2]
    a=spatial(l,m,uv,u,v)[2];b=spatial(l,n,uv,u,v)[2]
    return tuple(x*(1-(z-m))+y*(z-m) for x,y in zip(a,b))
def error(a,b):return max(abs(x-y) for x,y in zip(a,b))
def unpack(raw):
    need(len(raw)==W*H*16,"readback_extent")
    rows={};order=[]
    for i in range(H):
        p=i*W*16;mark=struct.unpack_from("<4f",raw,p)
        need(all(math.isfinite(x) for x in mark) and mark[3]==-1 and int(mark[2])==mark[2] and 0<=mark[2]<H,"marker")
        r=int(mark[2]);need(mark[:2]==(r//11,r%11) and r not in rows,"marker_identity")
        order.append(r);rows[r]=[struct.unpack_from("<4f",raw,p+x*16) for x in range(1,W)]
    need(order in (list(range(H)),list(reversed(range(H)))),"marker_order")
    return rows
def counts():return dict(samples=0,within_strict=0,within_one_code=0,max_error_nanounits=0,center_within_strict=0)
def add(c,e,k):
    c["samples"]+=1;c["within_strict"]+=e<=EPS;c["within_one_code"]+=e<=CODE
    c["center_within_strict"]+=k==0 and e<=EPS
    c["max_error_nanounits"]=max(c["max_error_nanounits"],math.ceil(e*1e9))
def inspect(raw,u,v):
    rows=unpack(raw);out={f"{mode}:{s:+d}":counts() for mode in ("point","bilinear","trilinear") for s in range(-2,3)}
    tap_total=0;tapmax=0;wrong_layer=0;wrong_mip=0
    for r,row in rows.items():
        l,m=divmod(r,11)
        for k in range(8):
            uv,lod=case(m,k);got=row[k*9];taps=row[k*9+1:k*9+9]
            need(all(math.isfinite(x) and 0<=x<=1 for v4 in [got,*taps] for x in v4),"float_domain")
            levels=(m,min(10,m+1))
            want=[t for lev in levels for t in spatial(l,lev,uv,u,v)[0]]
            bad_l=[t for lev in levels for t in spatial(1-l,lev,uv,u,v)[0]]
            bad_m=[t for lev in levels for t in spatial((l),max(0,lev-1) if lev==10 else lev+1,uv,u,v)[0]]
            for a,b,c,d in zip(taps,want,bad_l,bad_m):
                e=error(a,b);need(e<=2e-6,"authored_load_mismatch")
                tapmax=max(tapmax,e);tap_total+=1
                wrong_layer+=error(a,c)>CODE;wrong_mip+=error(a,d)>CODE
            for mode in ("point","bilinear","trilinear"):
                for s in range(-2,3):add(out[f"{mode}:{s:+d}"],error(got,expected(l,uv,lod,u,v,mode,s)),k)
    need(tap_total==1408 and wrong_layer>0 and wrong_mip>0,"negative_witness")
    need(all(c["samples"]==176 for c in out.values()),"case_population")
    return dict(taps=tap_total,max_tap_error_nanounits=math.ceil(tapmax*1e9),
                wrong_layer_distinguished=wrong_layer,wrong_mip_distinguished=wrong_mip,hypotheses=out)
def selftest():
    need(pixel(0,0,0,0)==(19/255,7/255,41/255,97/255),"pixel")
    need(pixel(1,1,1,1)==(159/255,121/255,135/255,241/255),"asymmetric")
    need([addr(x,4,0) for x in (-1,0,4)]==[3,0,0] and [addr(x,4,1) for x in (-1,0,4)]==[0,0,3],"wrap")
    uv,z=case(0,0);need(expected(0,uv,z,1,1,"bilinear",0)==pixel(0,0,0,0),"center")
    need(error(expected(0,uv,z,1,1,"bilinear",0),expected(0,uv,z,1,1,"bilinear",1))>CODE,"shift")
    uv,z=case(0,6);need(error(expected(0,uv,z,1,1,"trilinear",0),expected(0,uv,z,1,1,"bilinear",0))>CODE,"fractional")
    def grid(order):
        return b"".join(struct.pack("<4f",r//11,r%11,r,-1)+struct.pack("<4f",0,0,0,1)*(W-1) for r in order)
    a=grid(range(H));need(unpack(a)==unpack(grid(reversed(range(H)))),"orientation")
    for b in (a[:-1],grid([0]*H)):
        try:unpack(b)
        except ValueError:pass
        else:raise AssertionError("invalid readback accepted")
    # Construct complete synthetic CPU truth and admit via the actual independent oracle.
    def row(r):
        l,m=divmod(r,11);data=[(l,m,r,-1)]
        for k in range(8):
            uv,z=case(m,k);data.append(expected(l,uv,z,1,1,"bilinear",0))
            data+=spatial(l,m,uv,1,1)[0]+spatial(l,min(10,m+1),uv,1,1)[0]
        return b"".join(struct.pack("<4f",*x) for x in data)
    fixture=b"".join(row(r) for r in range(H));q=inspect(fixture,1,1)
    need(q["hypotheses"]["bilinear:+0"]["within_strict"]==176,"full_fixture")
    bad=bytearray(fixture);struct.pack_into("<4f",bad,32,0,0,0,0)
    try:inspect(bad,1,1)
    except ValueError:pass
    else:raise AssertionError("wrong tap accepted")
    print("GT_P03_AUTHORED_SAMPLER_CONTROLS_PASS=11")
def verify(root,out):
    q=json.loads((root/"editor.json").read_text())
    need(q["status"]=="OBSERVED_P03_AUTHORED_SAMPLER_CALIBRATION" and q["phase"]=="complete" and q["unityVersion"]=="2021.3.45f2" and q["graphicsBackend"]=="Vulkan","editor")
    need(all(q[k] is True for k in ("linear","softwareVulkan","qualityRestored","authoredOnly")),"editor_scope")
    need((q["draws"],q["readbacks"],q["arms"],q["settingsChecks"],q["layers"],q["mips"],q["width"],q["bytes"])==(20,20,10,10,2,11,1024,513920),"population")
    reports={};raws={};files={"editor.json"}
    for name,(u,v) in ARMS.items():
        names=[name+".a",name+".a2"];files.update(names)
        paths=[root/x for x in names]
        need(all(p.is_file() and not p.is_symlink() and p.stat().st_size==W*H*16 for p in paths),"file_extent")
        a,b=[p.read_bytes() for p in paths];need(a==b,"repeat")
        reports[name]=inspect(a,u,v);raws[name]=a
    need({p.name for p in root.iterdir()}==files,"file_population")
    reset=raws["clamp"]==raws["clamp_reset"];need(reset==q["baselineRepeated"],"baseline_reset_identity")
    comparisons={k:{"bit_exact_full_readback":raws[a]==raws[b]} for k,a,b in (
        ("reset","clamp","clamp_reset"),("inline_clamp","clamp","inline_clamp"),
        ("inline_repeat","repeat","inline_repeat"),("inline_stress","inline_clamp","inline_stress"))}
    report=dict(status="OBSERVED_P03_AUTHORED_SAMPLER_CALIBRATION",editor=q,arms=reports,
        pair_comparisons=comparisons,all_repeated_bit_exact=True,source_free=True,source_payload_used=False,
        samples=1760,tap_occurrences=14080,strict_float_tolerance=EPS,one_code_denominator=255,
        original_sampler_cause_confirmed=False,original_shader_execution_verified=False,
        game=False,device=False,production=False,XAPK=False)
    with out.open("x") as f:json.dump(report,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_AUTHORED_SAMPLER_SAFE "+json.dumps(report,sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--root",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:selftest()
    else:verify(a.root,a.out)
if __name__=="__main__":main()
