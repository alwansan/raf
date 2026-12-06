"""Local-only adapter for authenticated concatenated RGBA mip chains.

Caller owns source provenance and private scratch lifetime. This adapter
does not obtain game assets. It emits aggregates only, never texture data,
private hashes, names, source values, or subprocess output.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
import astc_encoder_quality as codec
import normal_filter_source_contract as filt
import normal_edge_filter_contract as edge

SCHEMA="RAFT_PRIVATE_NORMAL_CHAIN_V1"
SETTINGS={"thorough":("-thorough",),"weighted_exhaustive":("-exhaustive","-cw","4","4","1","4")}
ENCODER_SHA="3c2f666e18cf8f9b6a7e65d3cdc6db77bc77fa9dce7769e7655c22a1fabe2692"
def require(ok,code):filt.require(ok,code)
def environment(encoder):
    require(Path(encoder).is_file() and codec.sha(Path(encoder).read_bytes())==ENCODER_SHA,"encoder_pin")
    # Also pin the Debian shared codec library, not merely the executable.
    for package in ("astcenc","libastcenc5d"):
        p=subprocess.run(["dpkg-query","-W","-f=${Version}",package],check=True,capture_output=True,timeout=15)
        require(p.stdout.decode()=="4.7.0+ds-2build3","encoder_package")
    require(version("texture2ddecoder")=="1.0.6","decoder_version")
    codec.calibrate()
def sizes(w,h):
    require(type(w) is int and type(h) is int and 1<=w<=4096 and 1<=h<=4096 and w*h<=4194304,"extent")
    return [filt.dimensions(w,h,m) for m in range(max(w,h).bit_length())]
def split(b,shape):
    off=0;out=[]
    for w,h in shape:
        n=w*h*4;out.append(b[off:off+n]);off+=n
        require(len(out[-1])==n,"chain_extent")
    require(off==len(b),"chain_extent")
    return out
def chain(root,record,shape):
    require(type(record) is dict and set(record)=={"file","sha256"},"chain_record")
    name=record["file"];digest=record["sha256"]
    require(type(name) is str and bool(name) and not Path(name).is_absolute(),"chain_path")
    require(type(digest) is str and len(digest)==64 and all(c in "0123456789abcdef" for c in digest),"chain_digest")
    path=(root/name).resolve()
    require(path.is_relative_to(root) and path.is_file(),"chain_path")
    expected=sum(w*h*4 for w,h in shape)
    require(path.stat().st_size==expected,"chain_extent")
    b=path.read_bytes()
    require(codec.sha(b)==digest,"chain_integrity")
    return split(b,shape)
def manifest(path):
    obj=json.loads(path.read_text())
    require(type(obj) is dict and set(obj)=={"schema","width","height","mips","packed","native"} and obj["schema"]==SCHEMA,"manifest_schema")
    w,h=obj["width"],obj["height"];shape=sizes(w,h)
    require(type(obj["mips"]) is int and obj["mips"]==len(shape),"full_chain")
    root=path.resolve().parent
    return w,h,shape,{a:chain(root,obj[a],shape) for a in ("packed","native")}
def raw_errors(a,b):
    require(len(a)==len(b) and len(a)%4==0 and len(a)>0,"raw_extent")
    r=dict(texels=len(a)//4,product_max=0,product_sum=0,green_max=0,green_sum=0,both_exact=0,gt_3=0,gt_12=0,gt_32=0)
    for i in range(0,len(a),4):
        p=abs(a[i]*a[i+3]-b[i]*b[i+3]);g=abs(a[i+1]-b[i+1])*255
        r["product_max"]=max(r["product_max"],p);r["product_sum"]+=p
        r["green_max"]=max(r["green_max"],g);r["green_sum"]+=g
        r["both_exact"]+=p==g==0
        for t in (3,12,32):r[f"gt_{t}"]+=max(p,g)>255*t
    return r
def aggregate(rows):
    return {k:(max(r[k] for r in rows) if k.endswith("_max") else sum(r[k] for r in rows)) for k in rows[0]}
def objectives(row):
    # Compare only identical domains, denominators, and sample counts.
    # No subjective weighting, no float ranking or cross-domain sums.
    raw=row["raw"]
    out=[raw[k] for k in ("product_max","product_sum","green_max","green_sum","gt_3","gt_12","gt_32")]
    for key in ("product_numerator","green_numerator"):
        out.extend(row["filter_all"][key][stat] for stat in ("max","p95","sum"))
    if "edge_filter" in row:
        for domain in ("all","u_edge","v_edge","corner"):
            for key in ("product","green"):
                out.extend(row["edge_filter"][domain][key][stat] for stat in ("max","p95","sum"))
    return tuple(out)

def pareto(rows):
    vectors=[objectives(r) for r in rows]
    require(len({len(v) for v in vectors})==1,"objective_shape")
    def dominates(a,b):
        return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))
    return dict(objectives=len(vectors[0]),
                nondominated=[r["layout"]+"/"+r["setting"] for i,r in enumerate(rows)
                              if not any(dominates(v,vectors[i]) for v in vectors)],
                selection_is_not_production_approval=True)

def execute(w,h,shape,inputs,encoder,scratch,sampler=None):
    if sampler is not None: edge.validate_sampler(sampler)
    require(set(inputs)=={"packed","native"},"input_arms")
    require(all(len(c)==len(shape) for c in inputs.values()),"mip_count")
    native_raw=[raw_errors(a,b) for a,b in zip(inputs["packed"],inputs["native"])]
    require(all(r["both_exact"]==r["texels"] for r in native_raw),"native_texel_product_gate")
    compressed_bytes=sum(16*((w+3)//4)*((h+3)//4) for w,h in shape)
    expected_texels=sum(w*h for w,h in shape)
    result=[]
    native_edge=None
    for layout in ("packed","native"):
        for setting,args in SETTINGS.items():
            decoded=[];rows=[];payload_bytes=0
            for m,(mw,mh) in enumerate(shape):
                a=inputs[layout][m]
                require(len(a)==mw*mh*4,"source_extent")
                # No automatic mip generation or transforms. Fixed names in
                # an ephemeral private directory; stdout and stderr suppressed.
                tga=scratch/"input.tga";astc=scratch/"candidate.astc"
                tga.write_bytes(codec.tga(mw,mh,a))
                if astc.exists():astc.unlink()
                subprocess.run([encoder,"-cl",str(tga),str(astc),"4x4",*args,"-j","1"],check=True,timeout=1800,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                p=codec.payload(astc.read_bytes(),mw,mh)
                b=codec.decode(p,mw,mh)
                decoded.append(b);payload_bytes+=len(p)
                rows.append(raw_errors(inputs["packed"][m],b))
            require(payload_bytes==compressed_bytes,"encoded_extent")
            f=filt.compare(w,h,{**inputs,"candidate":decoded})
            require(f["mips"]==len(shape),"filtered_chain")
            row=dict(layout=layout,setting=setting,payload_bytes=payload_bytes,raw=aggregate(rows),raw_per_mip=rows,
                     filter_all=f["all"]["candidate"],filter_integer=f["integer"]["candidate"],
                     filter_fractional=f["fractional"]["candidate"],filter_per_mip=[r["comparisons"]["candidate"] for r in f["per_mip"]])
            if sampler is not None:
                e=edge.compare(w,h,{**inputs,"candidate":decoded},sampler)
                row["edge_filter"]=e["comparisons"]["candidate"]
                row["edge_per_mip"]=[z["comparisons"]["candidate"] for z in e["per_mip"]]
                if native_edge is None: native_edge=e["comparisons"]["native"]
                else: require(native_edge==e["comparisons"]["native"],"native_edge_invariant")
            result.append(row)
    require(len(result)==4 and all(x["raw"]["texels"]==expected_texels for x in result),"candidate_coverage")
    report=dict(schema="RAFT_PRIVATE_NORMAL_CHAIN_COMPARISON_V2" if sampler is not None else "RAFT_PRIVATE_NORMAL_CHAIN_COMPARISON_V1",mips=len(shape),texels=expected_texels,
                raw_rgba_bytes=expected_texels*4,astc4_bytes=compressed_bytes,
                native_raw=aggregate(native_raw),native_filter=f["all"]["native"],
                product_denominator_raw=65025,product_denominator_filtered=filt.PRODUCT_DEN,green_denominator_filtered=filt.GREEN_DEN,
                source_sampler_assumed_clamp_linear_explicit_lod=True,candidates=result,
                original_source_authentication_verified=False,actual_source_sampler_verified=False,actual_shader_semantics_verified=False,
                actual_gpu_verified=False,full_raster_verified=False,production=False,phone=False,game=False)
    if sampler is not None:
        report["edge_model"]=dict(model_filter=e["model_filter"],model_wrap_u=e["model_wrap_u"],model_wrap_v=e["model_wrap_v"],
                                  samples_per_arm=e["samples_per_arm"],product_denominator=e["product_denominator"],green_denominator=e["green_denominator"],
                                  implicit_lod_modeled=False,mip_bias_modeled=False,anisotropy_modeled=False)
        report["native_edge"]=native_edge
        report["pareto"]=pareto(result)
    return report
def selftest(encoder):
    environment(encoder)
    w,h=9,7;shape=sizes(w,h)
    packed=[bytes(v for y in range(mh) for x in range(mw) for v in (255,(23+31*x+17*y+7*m)%256,19,(41+21*x+13*y+29*m)%256))
            for m,(mw,mh) in enumerate(shape)]
    native=[bytes(v for i in range(0,len(b),4) for v in (b[i+3],b[i+1],255-b[i+2],b[i])) for b in packed]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);obj=dict(schema=SCHEMA,width=w,height=h,mips=len(shape))
        for name,rows in (("packed",packed),("native",native)):
            data=b"".join(rows);p=root/(name+".rgba");p.write_bytes(data)
            obj[name]=dict(file=p.name,sha256=codec.sha(data))
        p=root/"manifest.json";p.write_text(json.dumps(obj))
        mw,mh,s,c=manifest(p)
        assert (mw,mh,s)==(w,h,shape) and c==dict(packed=packed,native=native)
        out=execute(mw,mh,s,c,encoder,root,edge.fixture(2,0,2))
        assert out["mips"]==4 and len(out["candidates"])==4 and out["native_raw"]["both_exact"]==out["texels"]==78
        assert out["native_filter"]["product_numerator"]["max"]==0 and out["native_filter"]["green_numerator"]["max"]==0
        assert all(r["payload_bytes"]==out["astc4_bytes"]==144 and r["filter_all"]["samples"]==832 for r in out["candidates"])
        assert any(r["raw"]["product_max"]>0 for r in out["candidates"])
        assert out["schema"]=="RAFT_PRIVATE_NORMAL_CHAIN_COMPARISON_V2"
        assert out["edge_model"]["samples_per_arm"]==1716
        assert out["native_edge"]["all"]["product"]["max"]==out["native_edge"]["all"]["green"]["max"]==0
        assert all(r["edge_filter"]["all"]["samples"]==1716 and len(r["edge_per_mip"])==4 for r in out["candidates"])
        assert out["pareto"]["objectives"]==37 and 1<=len(out["pareto"]["nondominated"])<=4
        # Strict Pareto tie and incomparable controls using actual row shape.
        import copy
        a=copy.deepcopy(out["candidates"][0]);b=copy.deepcopy(a);b["setting"]="tie"
        assert len(pareto([a,b])["nondominated"])==2
        b["raw"]["product_sum"]+=1
        assert pareto([a,b])["nondominated"]==[a["layout"]+"/"+a["setting"]]
        b["raw"]["green_sum"]-=1
        assert len(pareto([a,b])["nondominated"])==2
        try:execute(w,h,shape,c,encoder,root,dict(edge.fixture(),wrap_u=3))
        except ValueError:pass
        else:raise AssertionError("sampler negative accepted")
        # Guard actual CLI manifest input shape, identity, path and raw-native relation.
        for changed in (dict(obj,mips=3),dict(obj,packed=dict(obj["packed"],sha256="0"*64)),dict(obj,packed=dict(obj["packed"],file="../outside.rgba"))):
            p.write_text(json.dumps(changed))
            try:manifest(p)
            except ValueError:pass
            else:raise AssertionError("manifest negative accepted")
        bad=[bytes(len(b)) for b in native]
        try:execute(w,h,shape,dict(packed=packed,native=bad),encoder,root)
        except ValueError:pass
        else:raise AssertionError("native negative accepted")
    print("NORMAL_ASTC_BRIDGE_CONTROLS_PASS")
if __name__=="__main__":
    try:
        if len(sys.argv)==3 and sys.argv[1]=="--self-test":selftest(sys.argv[2])
        elif len(sys.argv) in (3,4):
            environment(sys.argv[2]);w,h,shape,inputs=manifest(Path(sys.argv[1]))
            sampler=json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv)==4 else None
            if sampler is not None: edge.validate_sampler(sampler)
            with tempfile.TemporaryDirectory(prefix="raft-normal-private-") as d:
                report=execute(w,h,shape,inputs,sys.argv[2],Path(d),sampler)
            print("NORMAL_ASTC_BRIDGE_AGGREGATE "+json.dumps(report,sort_keys=True))
        else:raise ValueError("usage")
    except (ValueError,KeyError,TypeError,AttributeError,OSError,AssertionError,subprocess.SubprocessError):
        print("NORMAL_ASTC_BRIDGE_REJECTED")
        sys.exit(1)
