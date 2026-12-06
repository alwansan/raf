"""Same-run source BC3 and independently admitted Android ETC normal mip census.
Only decoded byte-product R*A and G metrics, never sampling or game parity.
Preserve historical decoded comparisons before comparing the new metric.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_mip_cross_codec as cross
from tools.white_mesh_batch import wm01_native_normal_chain as native
from tools.white_mesh_batch import wm01_normal_product_metrics as product
need=cross.need;load=cross.load;sha=cross.sha
ROOT=cross.ROOT
SHAPES=((1024,1024,11),(256,256,9),(1024,1024,11),(512,512,10))
NAMES=("A","B","A_rollback")

def history():
    native.history()
    q=load(Path("clients/WHITE_MESH/actual-47590732446.json"));o=q["observation"]
    need(q["run_id"]==47590732446 and q["job_id"]==145896264291 and q["conclusion"]=="success" and q["head_sha"]=="11553ef021515427c1eaa4290bbeb29294bcae41" and q["authored_controls"]==17)
    need(o["status"]=="OBSERVED_REBUILT_NORMAL_COMPONENT_CENSUS" and o["lane_ordinal"]==0 and o["key_ordinal"]==20 and o["metadata_rows_exact"]==3 and o["catalog_pairs"]==524 and o["distinct_module_pairs"]==436)
    need(o["direct_R_times_A_in_both"] is o["exact_direct_fmul_lane_count_equality"] is True)
    for k in ("source_composed","compiled"):
        x=o[k];need(x["direct_same_sample_fmul_lane_counts"]=={"RA":1} and x["target_direct_vec4_sites"]==1 and x["unresolved_sample_sites"]==0)
    h=load(Path("clients/WHITE_MESH/actual-47560999049.json"))["observation"]
    need(h["status"]=="OBSERVED_FIRST_COHORT_BC_TO_ETC_ALL_MIP_COLOR_CENSUS")
    return h

def decoded(q):
    raw=bytes.fromhex(q["private_payload_hex"]);need(len(raw)==q["payload_bytes"] and sha(raw)==q["payload_sha256"])
    levels=cross.layout(q["width"],q["height"],q["mips"],q["format"])
    need(len(raw)==sum(r[3] for r in levels) and len(q["levels"])==len(levels))
    data=bytearray()
    for i,(w,h,off,size) in enumerate(levels):
        block=raw[off:off+size];im=cross.decode(block,w,h,q["format"]);b=im.tobytes()
        need(q["levels"][i]==dict(level=i,width=w,height=h,bytes=size,raw_sha256=sha(block),rgba_sha256=sha(b)))
        data.extend(b)
    return raw,bytes(data)

def compare(a,b,expected,shape):
    need((a["format"],a["color_space"],a["usage"])==(12,0,3) and a["chain_status"]=="OBSERVED_BC_CHAIN")
    need(b["format"]==34 and b["color_space"]==0 and b["chain_status"]=="OBSERVED_ETC_CHAIN")
    need((a["width"],a["height"],a["mips"])==(b["width"],b["height"],b["mips"])==shape)
    need(a["sampler"] is not None and a["sampler"]==b["sampler"] and len(a["sampler"])==6)
    old=dict(arm="B",**cross.compare(a,b));need(old==expected)
    raw,packed=decoded(a);_,etc=decoded(b)
    pp,levels=native.payloads(raw,*shape)
    need(pp["packed"]==packed and sum(levels)==len(packed)==len(etc))
    swap=product.compare_mips(packed,pp["unpacked"],*shape)
    loss=product.compare_mips(packed,etc,*shape)
    for r in swap["rows"]:
        x=r["metrics"];need(x["texels"]==x["product_green_exact"] and x["product_green_max_abs_error"]==0)
    need(loss["total"]["candidate_alpha_255"]==loss["total"]["texels"])
    return dict(historical_rgb_counters_exact=True,shape=list(shape),source_packed_vs_unpacked=swap,source_packed_vs_android_etc=loss)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",cases=[],game_runtime=False,physical_phone=False,
        white_mesh_repair_verified=False,full_shader_decode_verified=False,filtered_sample_equivalence_verified=False,
        original_payload_exported=False,XAPK=False)
    try:
        old=history();v=load(a.bundle_verify)
        for i in range(4):cross.runtime.case_gate(v,i)
        p=load(ROOT/"source-mip-private.json");q=load(ROOT/"input.json");b=load(ROOT/"scene-bundle-build.json")
        need(p["run_id"]==q["run_id"]==b["run_id"]==a.run_id and p["input_sha256"]==b["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
        source={(r["guid"],r["file_id"]):r["source"] for r in p["targets"]}
        need(len(source)==len(p["targets"])==13 and sum(x["mips"] for x in source.values())==135)
        need(len(q["cases"])==4 and len(b["arms"])==12)
        seen=set()
        for i,case in enumerate(q["cases"]):
            o["phase"]="case_"+str(i)
            rows=b["arms"][3*i:3*i+3];need([x["name"] for x in rows]==list(NAMES) and all(x["case_index"]==i for x in rows))
            arms=[cross.read_compiled(ROOT/"scene-bundles"/f"case{i}"/n/"wm01-traced-scene",case,rows[j],j) for j,n in enumerate(NAMES)]
            need(arms[0]==arms[1]==arms[2] and not seen.intersection(arms[1]))
            seen.update(arms[1])
            normals=[k for k in arms[1] if (source[k]["format"],source[k]["color_space"],source[k]["usage"])==(12,0,3)]
            need(len(normals)==1);k=normals[0]
            prev=[x["arms"][1] for x in old["cases"][i]["textures"] if x["arms"][1]["semantic_cross_codec_reference"]=="SOURCE_DECLARED_DXT5NM_UNPACK"]
            need(len(prev)==1)
            result=compare(source[k],arms[1][k],prev[0],SHAPES[i])
            o["cases"].append(dict(case_index=i,all_three_compiled_texture_snapshots_exact=True,**result))
        need(seen==set(source))
        for label in ("source_packed_vs_unpacked","source_packed_vs_android_etc"):
            o[label+"_total"]=product.merge([r[label]["total"] for r in o["cases"]])
        o.update(status="OBSERVED_FIRST_COHORT_NORMAL_PRODUCT_MIP_CENSUS",phase="complete",
            source_normal_textures=4,source_normal_mips=41,source_textures=13,source_mips=135,
            denominator=65025,texel_domain_only=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NORMAL_PRODUCT_MIP_CENSUS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_authenticated_decoded_snapshot(self):
        import struct
        # Valid BC1 4x4 red block; no source file or GPU needed.
        raw=struct.pack("<HHI",0xf800,0,0)
        s=cross.snapshot(dict(m_Width=4,m_Height=4,m_MipCount=1,m_TextureFormat=10,m_ColorSpace=0,m_LightmapFormat=0),raw)
        self.assertEqual(decoded(s),(raw,bytes((255,0,0,255))*16))
        s["levels"][0]["rgba_sha256"]="bad"
        with self.assertRaises(ValueError):decoded(s)

def main():
    p=argparse.ArgumentParser()
    for k in ("out","bundle-verify"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);return verify(p.parse_args())
if __name__=="__main__":raise SystemExit(main())
