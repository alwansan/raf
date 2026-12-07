"""Private CPU-only ASTC linear normal mip candidates, compared to retained ETC.

Exact authenticated first-cohort RGBA source chains from the existing stage.
Every source mip is encoded independently; no mip generation, swizzle,
gamma transform, or synthetic substitution. Independent decoder calibration
and cross-check, no Android/GPU or production format admission.
"""
import argparse,contextlib,json,os,subprocess,tempfile,unittest
from importlib.metadata import version
from pathlib import Path
from PIL import Image,ImageChops
from tools.white_mesh_batch import wm01_native_normal_chain as native
from tools.white_mesh_batch import wm01_normal_product_metrics as product
from tools.white_mesh_batch import wm01_normal_product_mip_census as earlier

need=product.need
SHAPES=earlier.SHAPES
BLOCKS=(4,6)
VERSION="4.7.0+ds-2build3"
def history():
    native.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47592442469.json").read_text())
    q=r["observation"];need(r["run_id"]==47592442469 and r["head_sha"]=="8a7863333a6ea5b1d47fe79699b41b18d09fd0a9" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_FIRST_COHORT_NORMAL_PRODUCT_MIP_CENSUS" and q["source_normal_mips"]==41 and q["source_normal_textures"]==4 and q["denominator"]==65025)
    need([tuple(x["shape"]) for x in q["cases"]]==list(SHAPES))
    t=q["source_packed_vs_android_etc_total"]
    need(t["texels"]==3233108 and t["product_green_exact"]==420536 and t["product_green_max_gt_32_over_255"]==41976)
    return q

def parse_astc(raw,w,h,b):
    need(type(raw) is bytes and b in BLOCKS and type(w) is int and type(h) is int and 0<w<=4096 and 0<h<=4096)
    need(len(raw)>=16 and raw[:4]==b"\x13\xab\xa1\x5c" and raw[4:7]==bytes((b,b,1)))
    need(tuple(int.from_bytes(raw[i:i+3],"little") for i in (7,10,13))==(w,h,1))
    extent=((w+b-1)//b)*((h+b-1)//b)*16
    need(len(raw)==16+extent)
    return raw[16:]

def cmd(args,root):
    # Do not print original image paths, names, bytes, or subprocess logs.
    p=subprocess.run(args,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=300,check=False)
    need(p.returncode==0)

def decode_independent(raw,w,h,b):
    import texture2ddecoder as d
    need(version("texture2ddecoder")=="1.0.6")
    data=d.decode_astc(raw,w,h,b,b)
    need(type(data) is bytes and len(data)==w*h*4)
    return Image.frombytes("RGBA",(w,h),data,"raw","BGRA")

def codec_roundtrip(rgba,w,h,b,exe,root):
    need(type(rgba) is bytes and len(rgba)==w*h*4)
    src=root/"in.png";encoded=root/"out.astc";decoded=root/"out.png"
    for p in (src,encoded,decoded):need(not p.exists())
    Image.frombytes("RGBA",(w,h),rgba).save(src,format="PNG")
    cmd([exe,"-cl","in.png","out.astc",f"{b}x{b}","-medium","-j","2"],root)
    raw=parse_astc(encoded.read_bytes(),w,h,b)
    cmd([exe,"-dl","out.astc","out.png"],root)
    with Image.open(decoded) as f:
        need(f.size==(w,h) and f.mode=="RGBA")
        reference=f.copy()
    independent=decode_independent(raw,w,h,b)
    extrema=ImageChops.difference(reference,independent).getextrema()
    error=max(x[1] for x in extrema)
    # One 8-bit LSB is the declared independent LDR decoder rounding allowance.
    # Never fit orientation, channel order, or adjust tolerance after observation.
    need(error<=1)
    for p in (src,encoded,decoded):p.unlink()
    return independent.tobytes(),len(raw),error

def calibration(exe,root):
    rows=[]
    for b in BLOCKS:
        w=h=2*b
        colors=((220,30,60,70),(25,200,45,140),(40,55,210,200),(95,100,30,245))
        raw=bytes(v for y in range(h) for x in range(w) for v in colors[(y//b)*2+x//b])
        decoded,n,e=codec_roundtrip(raw,w,h,b,exe,root)
        # Distinct RGBA quadrants prove orientation and alpha handling rather
        # than permitting a convenient flip, channel swap, or opaque decode.
        need(max(abs(a-c) for a,c in zip(raw,decoded,strict=True))<=3)
        rows.append(dict(block=b,bytes=n,independent_decoder_max_error=e,asymmetric_rgba_control=True))
    return rows

def private_chain(packet,i,mode,root,run_id):
    need(packet["run_id"]==run_id)
    rows=[x for x in packet["items"] if x["case_index"]==i and x["mode"]==mode]
    need(len(rows)==1)
    r=rows[0];w,h,n=SHAPES[i]
    name=f"wm01_normal_{i}_{mode}.rgba"
    need(r["file"]==name and (r["width"],r["height"],r["mips"])==(w,h,n))
    need(r["level_bytes"]==[max(1,w>>j)*max(1,h>>j)*4 for j in range(n)])
    p=root/name;need(p.is_file() and not p.is_symlink())
    data=p.read_bytes()
    need(len(data)==r["bytes"]==sum(r["level_bytes"]) and native.sha(data)==r["sha256"])
    return r,data

def compare_chain(reference,source,w,h,n,b,exe,root):
    need(len(reference)==len(source))
    offset=0;rows=[]
    for level in range(n):
        mw,mh=max(1,w>>level),max(1,h>>level);size=mw*mh*4
        need(offset+size<=len(reference))
        ref=reference[offset:offset+size];src=source[offset:offset+size]
        out,byte_count,error=codec_roundtrip(src,mw,mh,b,exe,root)
        rows.append(dict(level=level,width=mw,height=mh,bytes=byte_count,
            independent_decoder_max_error=error,metrics=product.measure(ref,out)))
        offset+=size
    need(offset==len(reference)==len(source))
    return dict(bytes=sum(r["bytes"] for r in rows),levels=len(rows),
        independent_decoder_max_error=max(r["independent_decoder_max_error"] for r in rows),
        total=product.merge([r["metrics"] for r in rows]),rows=[dict(level=r["level"],width=r["width"],height=r["height"],bytes=r["bytes"],independent_decoder_max_error=r["independent_decoder_max_error"],texels=r["metrics"]["texels"],exact=r["metrics"]["product_green_exact"],max_error=r["metrics"]["product_green_max_abs_error"],severe_count=r["metrics"]["product_green_max_gt_32_over_255"]) for r in rows])

def verify(a,o):
    prior=history()
    need(a.exe.is_absolute() and a.exe.is_file())
    need(subprocess.check_output(["dpkg-query","-W","-f=${Version}","astcenc"],text=True).strip()==VERSION)
    stage=json.loads(a.stage.read_text())
    need(stage["status"]=="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN" and stage["source_owners_rehashed"] is True and stage["new_sample_input_rehashed"] is True and stage["historical_first_cohort_selection_reproduced"] is True)
    root=native.ROOT
    packet=json.loads((root/"input.json").read_text())
    need(packet["run_id"]==a.run_id and len(packet["items"])==8)
    with tempfile.TemporaryDirectory(prefix="wm01-astc-",dir=a.out.parent) as d:
        work=Path(d);o["phase"]="decoder_calibration";o["calibration"]=calibration(str(a.exe),work)
        for i,(w,h,n) in enumerate(SHAPES):
            o["phase"]="case_"+str(i)
            x,packed=private_chain(packet,i,"packed",root,a.run_id)
            y,unpacked=private_chain(packet,i,"unpacked",root,a.run_id)
            need(x["sampler"]==y["sampler"] and len(x["sampler"])==6)
            q=product.compare_mips(packed,unpacked,w,h,n)
            need(q==prior["cases"][i]["source_packed_vs_unpacked"])
            rows=[]
            for mode,source in (("packed",packed),("unpacked",unpacked)):
                for b in BLOCKS:
                    row=compare_chain(packed,source,w,h,n,b,str(a.exe),work)
                    rows.append(dict(mode=mode,block=b,**row))
            # Verify reference bytes are still identical after all encodes.
            need(private_chain(packet,i,"packed",root,a.run_id)[1]==packed and private_chain(packet,i,"unpacked",root,a.run_id)[1]==unpacked)
            o["cases"].append(dict(case_index=i,shape=[w,h,n],native_bytes=len(packed),
                historical_native_metric_exact=True,encoded=rows))
    totals=[];etc=prior["source_packed_vs_android_etc_total"]
    native_bytes=sum(x["native_bytes"] for x in o["cases"])
    need(native_bytes==12932432)
    for mode in ("packed","unpacked"):
        for b in BLOCKS:
            group=[r for c in o["cases"] for r in c["encoded"] if r["mode"]==mode and r["block"]==b]
            need(len(group)==4 and sum(x["levels"] for x in group)==41)
            v=product.merge([x["total"] for x in group]);size=sum(x["bytes"] for x in group)
            need(v["texels"]==etc["texels"])
            totals.append(dict(mode=mode,block=b,bytes=size,levels=41,metrics=v,
                improves_historical_etc_max_error=v["product_green_max_abs_error"]<etc["product_green_max_abs_error"],
                improves_historical_etc_severe_count=v["product_green_max_gt_32_over_255"]<etc["product_green_max_gt_32_over_255"],
                improves_historical_etc_error_sum=v["product_green_max_abs_error_sum"]<etc["product_green_max_abs_error_sum"]))
    o.update(status="OBSERVED_CPU_ASTC_NORMAL_MIP_CANDIDATES",phase="complete",measurement_complete=True,
        source_textures=4,source_mips=41,native_bytes=native_bytes,historical_etc_bytes=1616608,
        historical_etc_metrics=etc,candidates=totals,codec="astcenc",codec_version=VERSION,
        codec_preset="medium",linear_ldr=True,denominator=65025,source_stage_replayed=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=("calibrate","verify"),required=True)
    for k in ("out","stage","exe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args();need(a.out is not None and a.exe is not None)
    o=dict(status="INCONCLUSIVE",phase="history",cases=[],measurement_complete=False,
        game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,
        filtered_sample_equivalence_verified=False,full_shader_decode_verified=False,
        android_format_support_verified=False,production_format_admitted=False,
        original_payload_exported=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            if a.mode=="calibrate":
                with tempfile.TemporaryDirectory(prefix="wm01-astc-cal-",dir=a.out.parent) as d:
                    o.update(calibration=calibration(str(a.exe),Path(d)),status="AUTHORED_ASTC_DECODER_CONTROL",phase="complete")
            else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_NORMAL_MIP "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" and o["status"]!="INCONCLUSIVE" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_header_and_extent(self):
        for b in BLOCKS:
            header=b"\x13\xab\xa1\x5c"+bytes((b,b,1))+b"".join(v.to_bytes(3,"little") for v in (7,5,1))
            n=((7+b-1)//b)*((5+b-1)//b)*16
            raw=header+bytes(n);self.assertEqual(len(parse_astc(raw,7,5,b)),n)
            for wrong in (raw[:-1],raw+b"x",bytes(4)+raw[4:]):
                with self.assertRaises(ValueError):parse_astc(wrong,7,5,b)
            with self.assertRaises(ValueError):parse_astc(raw,5,7,b)
    def test_mip_size_uses_ceil_blocks(self):
        self.assertEqual(sum(((max(1,7>>j)+5)//6)*((max(1,5>>j)+5)//6)*16 for j in range(3)),64)
    def test_candidate_metric_rejects_wrong_extent(self):
        with self.assertRaises(ValueError):product.measure(bytes(4),bytes(8))
if __name__=="__main__":raise SystemExit(main())
