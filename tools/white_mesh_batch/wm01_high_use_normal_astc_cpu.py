"""Exact high-use source normal: CPU-only ASTC alternatives to observed ETC.

Historical ETC metrics are an authenticated aggregate reference, not retained
compiled bytes. Reauthenticate the same original material/three textures,
encode only its source-declared DXT5nm normal. No Unity, guest or game render.
"""
import argparse,json,tempfile,unittest
from pathlib import Path
from PIL import Image
from tools.white_mesh_batch import wm01_high_use_compiled_mip_census as mip
from tools.white_mesh_batch import wm01_astc_normal_mip as astc
from tools.white_mesh_batch import wm01_normal_product_metrics as product
from scripts import t3_normalmap_dxt5_semantic as normal

need=mip.need;load=mip.load;codec=mip.codec
STATUS="OBSERVED_WM01_HIGH_USE_NORMAL_ASTC_CPU_CONTRAST"
MODES=("packed","unpacked")
SHAPE=(1024,1024,11)
FIELDS=("pixels","rgb_abs_error_sum","rgb_max_gt_32","alpha_abs_error_sum","alpha_max_gt_32")

def historical():
    mip.history();astc.history()
    r=load(Path("clients/WHITE_MESH/actual-48259963721.json"));s=r["stage"];q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48259963721,148151050024,"55f7fcfe805108ed266679abc773b45638aba362","success",134,28))
    need(r["cleanup_success"] and s["source_rehash_gate_passed"] and s["contrast_augmented_input_rehashed"]
         and s["contrast_both_export_inventories_unchanged"] and s["high_use_source_mips_snapshot_complete"])
    need((s["contrast_provider_bytes"],s["high_use_source_mips"],s["high_use_source_texture_bytes"])==(1779131136,33,3495320))
    need(q["status"]=="OBSERVED_WM01_HIGH_USE_COMPILED_MIP_CENSUS" and q["independent_bundle_gate_passed"]
         and q["compiled_texture_mips_invariant_across_arms"] and q["sampler_exact_textures"]==3)
    rows=[x for x in q["per_texture_metrics"] if x["semantic_cross_codec_reference"]=="SOURCE_DECLARED_DXT5NM_UNPACK"]
    need(len(rows)==1);x=rows[0]
    need((x["source_format"],x["compiled_format"],x["source_mips"],x["compiled_mips"])==(12,34,11,11))
    need(x["metadata_exact"]["usage"] is False and x["metadata_exact"]["color_space"] is True)
    top=x["semantic_cross_codec_top"];lower=x["semantic_cross_codec_lower"]
    need((top["pixels"],lower["pixels"],top["rgb_abs_error_sum"],lower["rgb_abs_error_sum"],
          top["rgb_max_gt_32"],lower["rgb_max_gt_32"])==(1048576,349525,5387400,2759312,15980,12305))
    need(top["alpha_abs_error_sum"]==lower["alpha_abs_error_sum"]==0)
    return {k:{f:v[f] for f in FIELDS} for k,v in (("top",top),("lower",lower))}

def reference(raw):
    return normal.unpack_original_dxt5nm_rgba(raw)

def semantic_metrics(packed,decoded,mode):
    need(mode in MODES and packed.mode==decoded.mode=="RGBA" and packed.size==decoded.size)
    expected=reference(packed)
    # For packed ASTC, compare after the same CPU semantic projection used
    # for the source. For unpacked ASTC, compare decoded storage directly.
    # Neither proves the actual selected fragment's filtered decode.
    observed=reference(decoded) if mode=="packed" else decoded
    return codec.difference(expected,observed),product.measure(packed.tobytes(),decoded.tobytes())

def reduce_rows(rows):
    need(bool(rows))
    return {f:sum(r[f] for r in rows) for f in FIELDS}

def compare_baseline(top,lower,old):
    need(top["pixels"]==old["top"]["pixels"] and lower["pixels"]==old["lower"]["pixels"])
    return all(new[k]<old[tag][k] for tag,new in (("top",top),("lower",lower))
               for k in ("rgb_abs_error_sum","rgb_max_gt_32"))

def candidate(q,mode,block,exe,work,old):
    raw=bytes.fromhex(q["private_payload_hex"]);mip.check_snapshot(q)
    need(mode in MODES and block in astc.BLOCKS)
    rows=[];prods=[];total_bytes=0;max_rounding=0
    for level,(w,h,off,n) in enumerate(codec.layout(*SHAPE,12)):
        packed=codec.decode(raw[off:off+n],w,h,12)
        src=packed if mode=="packed" else reference(packed)
        data,size,rounding=astc.codec_roundtrip(src.tobytes(),w,h,block,str(exe),work)
        decoded=Image.frombytes("RGBA",(w,h),data)
        metrics,pr=semantic_metrics(packed,decoded,mode)
        total_bytes+=size;max_rounding=max(max_rounding,rounding);prods.append(pr)
        rows.append(dict(level=level,width=w,height=h,encoded_bytes=size,**metrics))
    need(len(rows)==11 and total_bytes==sum(((max(1,1024>>i)+block-1)//block)**2*16 for i in range(11)))
    top=reduce_rows(rows[:1]);lower=reduce_rows(rows[1:]);p=product.merge(prods)
    need(p["texels"]==top["pixels"]+lower["pixels"]==1398101)
    return dict(storage_mode=mode,astc_block=block,encoded_bytes=total_bytes,levels=11,
                independent_decoder_max_error=max_rounding,top=top,lower=lower,
                rgb_improved_against_historical_etc_both_regions=compare_baseline(top,lower,old),
                semantic_projection="CPU_DXT5NM_UNPACK_AFTER_DECODE" if mode=="packed" else "DIRECT_DECODED_UNPACKED_STORAGE",
                native_packed_product_green_metrics=p,product_denominator=65025,
                product_improvement_against_etc_verified=False,rows=rows)

def verify(a,o):
    old=historical();s=load(a.stage);cal=load(a.calibration)
    need(s["run_id"]==a.run_id and s["status"]=="PREPARED_WM01_HIGH_USE_RESTORED_SCENE"
         and s["source_rehash_gate_passed"] and s["contrast_augmented_input_rehashed"]
         and s["contrast_both_export_inventories_unchanged"] and s["high_use_source_mips_snapshot_complete"])
    need((s["contrast_selected_provider_count"],s["contrast_provider_bytes"],s["high_use_source_mips"],
          s["high_use_source_texture_bytes"],s["high_use_textures"])==(1,1779131136,33,3495320,3))
    need(cal["status"]=="AUTHORED_ASTC_DECODER_CONTROL" and cal["phase"]=="complete"
         and [x["block"] for x in cal["calibration"]]==list(astc.BLOCKS)
         and all(x["asymmetric_rgba_control"] and x["independent_decoder_max_error"]<=1 for x in cal["calibration"]))
    p=load(mip.high.ROOT/"input.json");z=load(mip.high.ROOT/mip.PRIVATE)
    need(z["binding"]==mip.identity(p) and p["run_id"]==a.run_id and len(z["targets"])==3)
    for q in z["targets"].values():mip.check_snapshot(q)
    normals=[q for q in z["targets"].values() if (q["format"],q["color_space"],q["usage"])==(12,0,3)]
    need(len(normals)==1);q=normals[0]
    need((q["width"],q["height"],q["mips"])==SHAPE)
    o.update(phase="cpu_candidate_encoding",historical_etc_reference=old,candidates=[])
    with tempfile.TemporaryDirectory(prefix="wm01-high-use-astc-",dir=mip.high.ROOT) as tmp:
        work=Path(tmp)
        for mode in MODES:
            for b in astc.BLOCKS:o["candidates"].append(candidate(q,mode,b,a.exe,work,old))
    need(len(o["candidates"])==4)
    o.update(status=STATUS,phase="complete",source_normal_textures=1,source_mips=11,
             candidate_mips=44,source_normal_raw_bytes=q["payload_bytes"],
             source_normal_rgba_bytes=1398101*4,source_rehash_gate_passed=True,
             historical_etc_payload_reacquired=False,source_identity_reauthenticated=True,
             source_hash_cross_run_comparison_available=False,
             new_guest_launched=False,unity_import=False,texture_payload_published=False,
             product_improvement_against_etc_verified=False,all_game_mips_verified=False,
             candidate_rgb_improvements=sum(x["rgb_improved_against_historical_etc_both_regions"] for x in o["candidates"]))

def main():
    p=argparse.ArgumentParser()
    for k in ("stage","calibration","exe","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,
           production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False,
           gpu_sampler_verified=False,filtered_sample_equivalence_verified=False,production_format_admitted=False)
    try:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_HIGH_USE_NORMAL_ASTC_CPU "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_historical(self):self.assertEqual(historical()["lower"]["rgb_max_gt_32"],12305)
    def test_semantics_no_storage_confusion(self):
        p=Image.frombytes("RGBA",(1,1),bytes((255,120,30,60)));u=reference(p)
        for mode,im in (("packed",p),("unpacked",u)):
            rgb,prod=semantic_metrics(p,im,mode)
            self.assertEqual(rgb["rgb_abs_error_sum"],0)
            self.assertEqual(prod["product_green_max_abs_error_sum"],0)
        self.assertNotEqual(semantic_metrics(p,p,"unpacked")[0]["rgb_abs_error_sum"],0)
    def test_improvement_requires_both_regions(self):
        base={k:dict(pixels=1,rgb_abs_error_sum=10,rgb_max_gt_32=2) for k in ("top","lower")}
        good=dict(pixels=1,rgb_abs_error_sum=9,rgb_max_gt_32=1)
        self.assertTrue(compare_baseline(good,good,base))
        self.assertFalse(compare_baseline(good,base["lower"],base))
        self.assertFalse(compare_baseline(dict(good,rgb_max_gt_32=2),good,base))
        with self.assertRaises(ValueError):compare_baseline(dict(good,pixels=2),good,base)

if __name__=="__main__":raise SystemExit(main())
