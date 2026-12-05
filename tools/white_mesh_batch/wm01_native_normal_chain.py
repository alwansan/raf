"""Native RGBA32 packed/unpacked original DXT5nm mip-chain controls.
All originals and derived byte payloads remain runner-private.
Observe serialized Android bundles only, not sampled GPU values or production routes.
"""
import argparse,json,unittest
from pathlib import Path
from PIL import Image
from tools.white_mesh_batch import wm01_sample_mip_cross_codec as cross
from tools.white_mesh_batch import wm01_sample_scene_bundle as bundles
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import t3_normalmap_dxt5_semantic as normal
from tools.gt_top_engine_mip_import import audit as base
need=cross.need;load=cross.load;sha=cross.sha
ROOT=Path("wm01-normal-native-private")
MODES=("packed","unpacked")
def history():
    cross.history();a=load(Path("clients/WHITE_MESH/actual-47560999049.json"));q=a["observation"]
    need(a["run_id"]==47560999049 and a["job_id"]==145802004617 and a["head_sha"]=="022a7474822c5c6d938d005c3aa73b7ae6817a86" and a["conclusion"]=="success" and a["authored_controls"]==33)
    need(q["candidate_semantic_cross_codec_levels"]==135 and q["candidate_semantic_normalmap_textures"]==4 and q["candidate_semantic_cross_codec_top_pixels"]==11468800 and q["candidate_semantic_cross_codec_lower_pixels"]==3822929)
    rows=[t["arms"][1] for c in q["cases"] for t in c["textures"] if t["arms"][1]["semantic_cross_codec_reference"]=="SOURCE_DECLARED_DXT5NM_UNPACK"]
    need(len(rows)==4 and [x["source_mips"] for x in rows]==[11,9,11,10] and rows[2]["semantic_cross_codec_top"]["rgb_max_gt_32"]==26251 and rows[2]["semantic_cross_codec_lower"]["rgb_max_gt_32"]==16813)

def payloads(raw,w,h,n):
    levels=cross.layout(w,h,n,12);need(len(raw)==sum(x[3] for x in levels))
    outputs={k:bytearray() for k in MODES};shape=[]
    for i,(mw,mh,off,size) in enumerate(levels):
        im=cross.decode(raw[off:off+size],mw,mh,12);trans=normal.semantic_rgba_input(im,format_code=12,color_space=0,lightmap_format=3)
        need(im.size==trans.size==(mw,mh))
        outputs["packed"].extend(im.tobytes());outputs["unpacked"].extend(trans.tobytes());shape.append(mw*mh*4)
    need(all(len(v)==sum(shape) for v in outputs.values()))
    return {k:bytes(v) for k,v in outputs.items()},shape

def stage_source(a,source,chosen):
    history();need(not ROOT.exists() and len(chosen)==4);ROOT.mkdir(mode=0o700);items=[];seen=set()
    for i,c in enumerate(chosen):
        targets=[]
        for k in sorted(c["textures"]):
            obj=source.obj(k,"Texture2D");t=obj.read_typetree(check_read=False)
            if (t["m_TextureFormat"],t["m_ColorSpace"],t["m_LightmapFormat"])==(12,0,3):targets.append((k,obj,t))
        need(len(targets)==1);k,obj,t=targets[0];need(k not in seen);seen.add(k)
        tex=obj.read();stream=getattr(tex,"m_StreamData",None);folder=source.a.original/"Raft_Data"
        if stream is not None and stream.size:folder=source.stream(Path(stream.path.replace(chr(92),"/")).name)
        raw,_=pixels.exact_payload(tex,folder,source.a.manifest)
        w,h,n=t["m_Width"],t["m_Height"],t["m_MipCount"]
        need((w,h,n)==[(1024,1024,11),(256,256,9),(1024,1024,11),(512,512,10)][i])
        pp,shape=payloads(bytes(raw),w,h,n)
        sampler=base.source_sampler(t)
        for mode in MODES:
            label=f"wm01_normal_{i}_{mode}";file=label+".rgba";data=pp[mode]
            (ROOT/file).write_bytes(data)
            items.append(dict(case_index=i,mode=mode,label=label,file=file,width=w,height=h,mips=n,bytes=len(data),sha256=sha(data),sampler=sampler,level_bytes=shape))
    need(len(items)==8 and sum(x["mips"] for x in items)==82 and sum(x["bytes"] for x in items)==25864864)
    (ROOT/"input.json").write_text(json.dumps(dict(run_id=a.run_id,items=items),sort_keys=True)+"\n")
    return dict(normal_source_textures=4,native_controls=8,source_mips=41,native_control_mips=82,native_control_bytes=25864864)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,full_mip_runtime_parity=False,original_payload_exported=False,XAPK=False)
    try:
        history();p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
        need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["android_target"] is True and r["private_guard"] is True and r["native_assets_removed"] is True and int((ROOT/"editor-exit-code").read_text().strip())==0)
        need(len(p["items"])==len(r["items"])==8 and r["bundle_built"] is True)
        for x,y in zip(p["items"],r["items"],strict=True):
            need(x["label"]==y["label"] and y["persistent_exact"] is y["geometry_exact"] is y["sampler_exact"] is y["raw_exact"] is True and sha((ROOT/x["file"]).read_bytes())==x["sha256"])
        o["phase"]="independent_android_bundle"
        import UnityPy
        bundle=ROOT/"bundle"/"wm01-normal-controls";raw=bundle.read_bytes();need(0<len(raw)==r["bundle_bytes"]<=128*1024**2 and sha(raw)==r["bundle_sha256"])
        objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=64)
        tex=[x for x in objects if x.type.name=="Texture2D"];need(len(tex)==8)
        named={x.read_typetree()["m_Name"]:x for x in tex};need(set(named)=={x["label"] for x in p["items"]})
        rr=bundles.Resolver(objects);container_rows={}
        for owner in (x for x in objects if x.type.name=="AssetBundle"):
            for entry in owner.read_typetree()["m_Container"]:
                k,v=entry if isinstance(entry,(list,tuple)) else (entry["first"],entry["second"])
                label=Path(k).stem.lower();need(label in named and label not in container_rows)
                target=rr.ptr(owner,v["asset"],"Texture2D");need(bundles.objkey(target)==bundles.objkey(named[label]));container_rows[label]=True
        need(set(container_rows)==set(named))
        rows=[]
        for x in p["items"]:
            t=named[x["label"]];d=t.read_typetree(check_read=False);data=bytes(t.read().get_image_data());expected=(ROOT/x["file"]).read_bytes()
            dims=(d["m_Width"],d["m_Height"],d["m_MipCount"],d["m_TextureFormat"],d["m_ColorSpace"])
            row=dict(case_index=x["case_index"],mode=x["mode"],mips=x["mips"],geometry_format_space_exact=dims==(x["width"],x["height"],x["mips"],4,0),sampler_exact=base.source_sampler(d)==x["sampler"],payload_exact=data==expected,levels_exact=0)
            off=0
            for n in x["level_bytes"]:
                row["levels_exact"]+=data[off:off+n]==expected[off:off+n];off+=n
            need(off==len(expected)==len(data));rows.append(row)
        o.update(status="OBSERVED_NATIVE_RGBA32_NORMAL_CHAIN_ANDROID_BUNDLE",phase="complete",rows=rows,native_textures=8,observed_levels=82,geometry_format_space_exact_textures=sum(x["geometry_format_space_exact"] for x in rows),sampler_exact_textures=sum(x["sampler_exact"] for x in rows),payload_exact_textures=sum(x["payload_exact"] for x in rows),levels_exact=sum(x["levels_exact"] for x in rows))
        need(all(x["geometry_format_space_exact"] and x["sampler_exact"] and x["payload_exact"] and x["levels_exact"]==x["mips"] for x in rows))
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NATIVE_NORMAL_CHAIN "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_mips_and_normal_semantics(self):
        raw,_=base.calibration(12,False);p,shape=payloads(raw,8,8,4)
        self.assertEqual(shape,[256,64,16,4]);self.assertEqual(len(p["packed"]),340);self.assertEqual(len(p["unpacked"]),340)
        self.assertNotEqual(p["packed"],p["unpacked"])
        for i in range(0,340,4):
            self.assertEqual(p["unpacked"][i],p["packed"][i+3]);self.assertEqual(p["unpacked"][i+1],p["packed"][i+1]);self.assertEqual(p["unpacked"][i+3],p["packed"][i])
        with self.assertRaises(ValueError):payloads(raw[:-1],8,8,4)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);return verify(p.parse_args())
if __name__=="__main__":raise SystemExit(main())
