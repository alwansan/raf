"""Compare authenticated original texture mip chains against actual scene bundle bytes.
Private hashes are never published. Report unsupported formats separately from
observed mismatches; decoded DDS equality is not GPU sampler parity.
"""
import argparse,json,unittest,struct
from importlib.metadata import version
from PIL import Image,ImageChops
from scripts import t3_normalmap_dxt5_semantic as normal
from tools.white_mesh_batch import wm01_sample_mip_contract as earlier
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_scene_bundle as bundles
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_sample_scene_runtime as runtime
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_engine_cohort_payload import mip_census as mip
from scripts import gt_particle108_source_pixel_parity as pixels
need=bundles.need;sha=bundles.sha;load=bundles.load
ROOT=stage.ROOT;NAMES=("A","B","A_rollback")
FIELDS=("width","height","mips","format","color_space","usage")

def history():
    earlier.history()
    a=load(Path("clients/WHITE_MESH/actual-47556937063.json"));v=a["observation"]
    need(a["run_id"]==47556937063 and a["job_id"]==145789253382 and a["head_sha"]=="1ca008f964601d9ec5a1d54a4f024e1edfc379e2" and a["conclusion"]=="success" and v["combined_frames"]==192 and v["dual_background_union_equal_views"]==8 and v["baseline_only_union_pixels"]==v["candidate_only_union_pixels"]==0)
    b=load(Path("clients/WHITE_MESH/actual-47559080343.json"));q=b["observation"]
    need(b["run_id"]==47559080343 and b["job_id"]==145795904047 and b["head_sha"]=="6f3877610fbcacba406b884ad6b058823209b536" and b["conclusion"]=="success")
    need(q["source_mips"]==q["compiled_candidate_mips"]==135 and q["candidate_sampler_exact_textures"]==13 and q["candidate_mip_count_exact_textures"]==13 and q["candidate_format_exact_textures"]==0 and q["candidate_decoded_level_comparisons"]==0)
    rows=[x["arms"][1] for c in q["cases"] for x in c["textures"]]
    need(len(rows)==13 and sum(x["compiled_format"]==34 for x in rows)==9 and sum(x["compiled_format"]==47 for x in rows)==4)
    need(all(x["compiled_chain_status"]=="UNSUPPORTED_FORMAT" for x in rows))

BLOCK_BYTES={10:8,12:16,34:8,47:16}
def layout(w,h,n,fmt):
    need(fmt in BLOCK_BYTES and type(w) is int and type(h) is int and 0<w<=4096 and 0<h<=4096 and type(n) is int and 1<=n<=max(w,h).bit_length())
    rows=[];off=0
    for i in range(n):
        mw,mh=max(1,w>>i),max(1,h>>i);size=((mw+3)//4)*((mh+3)//4)*BLOCK_BYTES[fmt]
        rows.append((mw,mh,off,size));off+=size
    need(0<off<=128*1024**2);return rows

def decode(raw,w,h,fmt):
    import texture2ddecoder as decoder
    need(version("texture2ddecoder")=="1.0.6")
    need(len(raw)==layout(w,h,1,fmt)[0][3])
    f={10:decoder.decode_bc1,12:decoder.decode_bc3,34:decoder.decode_etc1,47:decoder.decode_etc2a8}[fmt]
    rgba=f(raw,w,h);need(type(rgba) is bytes and len(rgba)==w*h*4)
    # All codecs use identical serialized block-row order and BGRA output.
    # No guessed coordinate transform, per-texture orientation fitting, or resampling.
    return Image.frombytes("RGBA",(w,h),rgba,"raw","BGRA")

def difference(a,b):
    need(a.mode==b.mode=="RGBA" and a.size==b.size)
    dif=ImageChops.difference(a,b);r,g,blue,alpha=dif.split()
    rgb=ImageChops.lighter(ImageChops.lighter(r,g),blue).histogram();ah=alpha.histogram()
    n=a.width*a.height;need(sum(rgb)==sum(ah)==n)
    return dict(pixels=n,rgb_exact=rgb[0],rgb_max_le_3=sum(rgb[:4]),rgb_max_le_12=sum(rgb[:13]),rgb_max_gt_32=sum(rgb[33:]),rgb_abs_error_sum=sum(i*v for i,v in enumerate(rgb)),alpha_exact=ah[0],alpha_max_le_3=sum(ah[:4]),alpha_max_gt_32=sum(ah[33:]),alpha_abs_error_sum=sum(i*v for i,v in enumerate(ah)))

def semantic(a,im):
    if (a["format"],a["color_space"],a["usage"])==(normal.DXT5,0,normal.NORMALMAP_DXT5NM):
        return normal.semantic_rgba_input(im,format_code=a["format"],color_space=a["color_space"],lightmap_format=a["usage"]),"SOURCE_DECLARED_DXT5NM_UNPACK"
    return im,"RAW_DECODED_CHANNELS"

def snapshot(t,raw):
    need(type(t) is dict and type(raw) is bytes and 0<len(raw)<=128*1024**2)
    q={k:t.get(n) for k,n in zip(FIELDS,("m_Width","m_Height","m_MipCount","m_TextureFormat","m_ColorSpace","m_LightmapFormat"),strict=True)}
    need(all(type(q[k]) is int and 0<q[k]<=16384 for k in ("width","height","mips","format")) and q["mips"]<=max(q["width"],q["height"]).bit_length())
    for k in ("color_space","usage"):
        if type(q[k]) is not int or not 0<=q[k]<=255:q[k]=None
    q.update(payload_bytes=len(raw),payload_sha256=sha(raw),sampler=None,chain_status="UNSUPPORTED_FORMAT",levels=[])
    try:q["sampler"]=base.source_sampler(t)
    except Exception:pass
    if q["format"] not in BLOCK_BYTES:return q
    rows=layout(q["width"],q["height"],q["mips"],q["format"])
    if len(raw)!=sum(x[3] for x in rows):
        q["chain_status"]="UNPROVED_EXTENT";return q
    for i,(w,h,off,n) in enumerate(rows):
        block=raw[off:off+n];im=decode(block,w,h,q["format"])
        q["levels"].append(dict(level=i,width=w,height=h,bytes=n,raw_sha256=sha(block),rgba_sha256=sha(im.tobytes())))
    q["chain_status"]="OBSERVED_BC_CHAIN" if q["format"] in (10,12) else "OBSERVED_ETC_CHAIN"
    q["private_payload_hex"]=raw.hex()
    return q

def compare(a,b):
    metadata={k:(a[k]==b[k] if a[k] is not None and b[k] is not None else None) for k in FIELDS}
    sampler={k:a["sampler"][k]==b["sampler"][k] for k in a["sampler"]} if a["sampler"] is not None and b["sampler"] is not None and set(a["sampler"])==set(b["sampler"]) else None
    out=dict(source_format=a["format"],compiled_format=b["format"],source_mips=a["mips"],compiled_mips=b["mips"],source_chain_status=a["chain_status"],compiled_chain_status=b["chain_status"],metadata_exact=metadata,sampler_fields_exact=None if sampler is None else sum(sampler.values()),sampler_fields_expected=None if sampler is None else len(sampler),sampler_matches=sampler,full_raw_payload_exact=a["payload_bytes"]==b["payload_bytes"] and a["payload_sha256"]==b["payload_sha256"],shape_aligned_levels=0,raw_level_comparisons=0,raw_levels_exact=0,decoded_level_comparisons=0,decoded_levels_exact=0,decoded_pixel_coordinates_compared=0)
    for x,y in zip(a["levels"],b["levels"]):
        if (x["level"],x["width"],x["height"])!=(y["level"],y["width"],y["height"]):continue
        out["shape_aligned_levels"]+=1;out["decoded_level_comparisons"]+=1
        out["decoded_levels_exact"]+=x["rgba_sha256"]==y["rgba_sha256"]
        out["decoded_pixel_coordinates_compared"]+=x["width"]*x["height"]
        if a["format"]==b["format"]:
            out["raw_level_comparisons"]+=1
            out["raw_levels_exact"]+=x["bytes"]==y["bytes"] and x["raw_sha256"]==y["raw_sha256"]
    out["full_decoded_chain_exact"]=(out["decoded_levels_exact"]==out["decoded_level_comparisons"]==a["mips"]==b["mips"])
    out["full_raw_chain_exact"]=(metadata["format"] is True and out["raw_levels_exact"]==out["raw_level_comparisons"]==a["mips"]==b["mips"] and out["full_raw_payload_exact"])
    out["semantic_cross_codec_levels"]=0;out["semantic_cross_codec_reference"]=None;out["semantic_cross_codec_top"]=None;out["semantic_cross_codec_lower"]=None
    if a["chain_status"]=="OBSERVED_BC_CHAIN" and b["chain_status"]=="OBSERVED_ETC_CHAIN":
        ar=bytes.fromhex(a["private_payload_hex"]);br=bytes.fromhex(b["private_payload_hex"])
        need(sha(ar)==a["payload_sha256"] and sha(br)==b["payload_sha256"])
        aa=layout(a["width"],a["height"],a["mips"],a["format"]);bb=layout(b["width"],b["height"],b["mips"],b["format"])
        top=None;lower=None
        for i,(x,y) in enumerate(zip(aa,bb)):
            if x[:2]!=y[:2]:continue
            w,h,ao,an=x;_,_,bo,bn=y
            original=decode(ar[ao:ao+an],w,h,a["format"]);compiled=decode(br[bo:bo+bn],w,h,b["format"])
            expected,mode=semantic(a,original);out["semantic_cross_codec_reference"]=mode
            d=difference(expected,compiled);out["semantic_cross_codec_levels"]+=1
            if i==0:top=d
            elif lower is None:lower=d
            else:lower={k:lower[k]+d[k] for k in d}
        out["semantic_cross_codec_top"]=top;out["semantic_cross_codec_lower"]=lower
    return out

def stage_source(a,source,targets,trace):
    packet=load(ROOT/"input.json");need(packet["run_id"]==a.run_id)
    keys={(x["guid"],x["file_id"]) for c in packet["cases"] for x in c["textures"]};rows=[]
    for k in sorted(targets):
        fid,guid,_=trace[(28,*k)]
        obj=source.obj(k,"Texture2D");t=obj.read_typetree(check_read=False);tex=obj.read();stream=getattr(tex,"m_StreamData",None)
        folder=source.a.original/"Raft_Data"
        if stream is not None and stream.size:folder=source.stream(Path(stream.path.replace(chr(92),"/")).name)
        raw,_=pixels.exact_payload(tex,folder,source.a.manifest);q=snapshot(t,bytes(raw));need(q["chain_status"]=="OBSERVED_BC_CHAIN")
        rows.append(dict(guid=guid,file_id=fid,source=q))
    need(len(rows)==len(keys)==13 and {(x["guid"],x["file_id"]) for x in rows}==keys and sum(x["source"]["mips"] for x in rows)==135 and sum(x["source"]["payload_bytes"] for x in rows)==10879256)
    p=ROOT/"source-mip-private.json";need(not p.exists())
    p.write_text(json.dumps(dict(run_id=a.run_id,input_sha256=sha((ROOT/"input.json").read_bytes()),targets=rows),sort_keys=True)+"\n")

def read_compiled(path,q,build,ordinal):
    import UnityPy
    expected,_=bundles.read_arm(path,q,build,ordinal,{})
    raw=path.read_bytes();need(sha(raw)==build["sha256"])
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=5000)
    rr=[o for o in objects if o.type.name=="MeshRenderer"];need(len(rr)==1)
    mr=rr[0];r=bundles.Resolver(objects);mt=mr.read_typetree()
    mat=r.ptr(mr,mt["m_Materials"][0],"Material");t=mat.read_typetree()
    slots=bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);before={x["name"]:x for x in q["materials"][0]["slots"]};need(set(slots)==set(before))
    observed={};ident={}
    for name,(pp,uv) in slots.items():
        x=before[name];o=r.ptr(mat,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
        if not x["file_id"]:need(o is None);continue
        need(o is not None);k=(x["guid"],x["file_id"]);identity=bundles.objkey(o)
        need(ident.setdefault(k,identity)==identity)
        if k in observed:continue
        t=o.read_typetree(check_read=False);raw=bytes(o.read().get_image_data());s=snapshot(t,raw)
        need((s["width"],s["height"],s["mips"],s["format"],s["payload_bytes"],s["payload_sha256"])==expected["textures"][k])
        observed[k]=s
    need(set(observed)==set(expected["textures"]) and len(set(ident.values()))==len(ident))
    return observed

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",cases=[],game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,full_mip_runtime_parity=False,original_payload_exported=False,XAPK=False)
    try:
        history();v=load(a.bundle_verify)
        for i in range(4):runtime.case_gate(v,i)
        packet=load(ROOT/"input.json");p=load(ROOT/"source-mip-private.json");b=load(ROOT/"scene-bundle-build.json")
        need(p["run_id"]==packet["run_id"]==b["run_id"]==a.run_id and p["input_sha256"]==b["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
        source={(x["guid"],x["file_id"]):x["source"] for x in p["targets"]};need(len(source)==13 and sum(x["mips"] for x in source.values())==135)
        seen=set()
        for i,q in enumerate(packet["cases"]):
            o["phase"]="case_"+str(i)
            root=ROOT/"scene-bundles"/f"case{i}";rows=b["arms"][3*i:3*i+3]
            need([x["name"] for x in rows]==list(NAMES) and all(x["case_index"]==i for x in rows))
            arms=[read_compiled(root/n/"wm01-traced-scene",q,rows[j],j) for j,n in enumerate(NAMES)]
            need(set(arms[0])==set(arms[1])==set(arms[2]) and not seen.intersection(arms[0]))
            seen.update(arms[0]);x=dict(case_index=i,compiled_payload_metadata_sampler_exact_across_arms=arms[0]==arms[1]==arms[2],textures=[])
            o["cases"].append(x)
            for k in sorted(arms[0]):
                x["textures"].append(dict(arms=[dict(arm=n,**compare(source[k],arm[k])) for n,arm in zip(NAMES,arms,strict=True)]))
        need(seen==set(source))
        rows=[t["arms"][1] for c in o["cases"] for t in c["textures"]]
        need(len(rows)==13 and sum(t["semantic_cross_codec_levels"] for t in rows)==135 and all(t["compiled_chain_status"]=="OBSERVED_ETC_CHAIN" for t in rows))
        o.update(status="OBSERVED_FIRST_COHORT_BC_TO_ETC_ALL_MIP_COLOR_CENSUS",candidate_semantic_cross_codec_levels=sum(t["semantic_cross_codec_levels"] for t in rows),candidate_semantic_cross_codec_top_pixels=sum(t["semantic_cross_codec_top"]["pixels"] for t in rows),candidate_semantic_cross_codec_lower_pixels=sum(t["semantic_cross_codec_lower"]["pixels"] for t in rows),candidate_semantic_normalmap_textures=sum(t["semantic_cross_codec_reference"]=="SOURCE_DECLARED_DXT5NM_UNPACK" for t in rows),phase="complete",source_textures=13,source_mips=135,compiled_texture_arm_comparisons=39,compiled_candidate_mips=sum(t["compiled_mips"] for t in rows),candidate_format_exact_textures=sum(t["metadata_exact"]["format"] is True for t in rows),candidate_mip_count_exact_textures=sum(t["metadata_exact"]["mips"] is True for t in rows),candidate_sampler_exact_textures=sum(t["sampler_fields_exact"]==t["sampler_fields_expected"]==6 for t in rows),candidate_raw_chain_exact_textures=sum(t["full_raw_chain_exact"] for t in rows),candidate_decoded_chain_exact_textures=sum(t["full_decoded_chain_exact"] for t in rows),candidate_raw_level_comparisons=sum(t["raw_level_comparisons"] for t in rows),candidate_raw_levels_exact=sum(t["raw_levels_exact"] for t in rows),candidate_decoded_level_comparisons=sum(t["decoded_level_comparisons"] for t in rows),candidate_decoded_levels_exact=sum(t["decoded_levels_exact"] for t in rows))
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAMPLE_MIP_CROSS_CODEC_CENSUS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self,fmt=10):
        raw,_=base.calibration(fmt,False)
        return dict(m_Width=8,m_Height=8,m_MipCount=4,m_TextureFormat=fmt,m_ColorSpace=0,m_LightmapFormat=0),raw
    def test_exact_chain(self):
        t,raw=self.fixture();q=snapshot(t,raw);r=compare(q,q)
        self.assertTrue(r["full_raw_chain_exact"]);self.assertTrue(r["full_decoded_chain_exact"]);self.assertEqual(r["raw_levels_exact"],4);self.assertIsNone(r["sampler_fields_exact"])
    def test_lower_mip_changed(self):
        t,raw=self.fixture();other=raw[:-8]+bytes(8);r=compare(snapshot(t,raw),snapshot(t,other))
        self.assertEqual(r["raw_levels_exact"],3);self.assertFalse(r["full_raw_chain_exact"]);self.assertFalse(r["full_decoded_chain_exact"])
    def test_etc_block_order_and_alpha(self):
        red=bytes((255,0,0,0,0,0,0,0));blue=bytes((0,0,255,0,0,0,0,0))
        im=decode(red+blue+blue+red,8,8,34)
        for x,y,isred in ((0,0,True),(7,0,False),(0,7,False),(7,7,True)):
            r,g,b,a=im.getpixel((x,y));self.assertEqual(a,255);self.assertGreater(r if isred else b,200);self.assertLess(b if isred else r,20)
        a=decode(bytes((123,0,0,0,0,0,0,0))+red,4,4,47)
        self.assertEqual(a.getpixel((0,0))[3],123)
    def test_bc_block_order(self):
        red=struct.pack("<HHI",0xf800,0,0);blue=struct.pack("<HHI",0x001f,0,0)
        im=decode(red+blue+blue+red,8,8,10)
        self.assertEqual([im.getpixel(p)[:3] for p in ((0,0),(7,0),(0,7),(7,7))],[(255,0,0),(0,0,255),(0,0,255),(255,0,0)])
    def test_diff_counts(self):
        a=Image.new("RGBA",(2,1));a.putdata([(10,20,30,255),(0,0,0,100)])
        b=Image.new("RGBA",(2,1));b.putdata([(11,20,33,255),(40,0,0,0)])
        q=difference(a,b);self.assertEqual(q["pixels"],2);self.assertEqual(q["rgb_max_le_3"],1);self.assertEqual(q["rgb_max_gt_32"],1);self.assertEqual(q["alpha_exact"],1)
    def test_unsupported_and_extent(self):
        t,raw=self.fixture();a=snapshot(t,raw);b=snapshot(dict(t,m_TextureFormat=48),raw)
        self.assertEqual(b["chain_status"],"UNSUPPORTED_FORMAT");self.assertEqual(compare(a,b)["decoded_level_comparisons"],0)
        self.assertEqual(snapshot(t,raw[:-1])["chain_status"],"UNPROVED_EXTENT")

def main():
    p=argparse.ArgumentParser()
    for n in ("out","bundle-verify"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);return verify(p.parse_args())
if __name__=="__main__":raise SystemExit(main())
