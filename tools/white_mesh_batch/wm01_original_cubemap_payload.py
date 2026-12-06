"""Authenticate the exact source RenderSettings Cubemap dependency.

The previous closure proved a typed direct Cubemap but no payload.
Reproduce the admitted scene selection, capture the one exact PPtr and
manifest-pinned stream extent; no guesses, export, or public source bytes.
Byte geometry alone never establishes face order or sampling semantics.
"""
import argparse,contextlib,json,re,shutil,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_second_cohort_ambient_closure as closure
from tools.gt_top_resource_closure.prestage import stream_name
from tools.gt_top_engine_cohort_payload.mip_census import capture as capture_ranges
from scripts import gt_zip2_payloads as zip2
from scripts.w1_probe_original_shader_links import resolve_pointer

base=closure.base
ambient=closure.ambient
need=base.need
MAX_PROVIDER=1024**3
MAX_PAYLOAD=32*1024**2
# Only fixed block/texel layouts already supported by the bounded classifier.
# Unknown formats remain unproved rather than being interpreted as RGBA.
BLOCK_BYTES={10:8,12:16,34:8,47:16}
PIXEL_BYTES={3:3,4:4,5:4,17:8,20:16}
def history():
    old,sp,previous=closure.history()
    r=base.tx.load(Path("clients/WHITE_MESH/actual-47600176635.json"))
    need(r["run_id"]==47600176635 and r["job_id"]==145926342837 and r["head_sha"]=="209fb3eb250a510a82a40bb7af96ef13d3266e27" and r["conclusion"]=="success")
    q=r["observation"];c=q["closure"]
    need(q["status"]=="OBSERVED_SECOND_COHORT_AMBIENT_CLOSURE" and q["historical_ambient_exact"] is q["source_owners_rehashed"] is True)
    need(c["direct_edge_counts"]["typed_Cubemap"]==1 and c["distinct_typed_targets"]["Cubemap"]==1 and c["reflection_texture_payload_verified"] is False)
    return old,sp,previous,c

def bounded_int(d,k,lo,hi):
    v=d.get(k)
    return v if type(v) is int and lo<=v<=hi else None

def layout(w,n,fmt):
    need(type(w) is int and 0<w<=4096 and type(n) is int and 1<=n<=w.bit_length())
    if fmt not in BLOCK_BYTES and fmt not in PIXEL_BYTES:return None
    sizes=[]
    for i in range(n):
        m=max(1,w>>i)
        sizes.append(((m+3)//4)**2*BLOCK_BYTES[fmt] if fmt in BLOCK_BYTES else m*m*PIXEL_BYTES[fmt])
    return sizes

def descriptor(d):
    w=bounded_int(d,"m_Width",1,4096);h=bounded_int(d,"m_Height",1,4096)
    n=bounded_int(d,"m_MipCount",1,13);fmt=bounded_int(d,"m_TextureFormat",1,255)
    need(w is not None and h==w and n is not None and n<=w.bit_length() and fmt is not None)
    im=bounded_int(d,"m_ImageCount",1,4096)
    dim=bounded_int(d,"m_TextureDimension",0,16)
    complete=bounded_int(d,"m_CompleteImageSize",0,2**31-1)
    sd=d.get("m_StreamData");need(type(sd) is dict and all(k in sd for k in ("path","offset","size")))
    off,size=sd["offset"],sd["size"];name=stream_name(sd["path"],off,size)
    need(size<=MAX_PAYLOAD)
    raw=d.get("image data",d.get("m_ImageData",None))
    if raw is None:raw=b""
    need(isinstance(raw,(bytes,bytearray,list)) and len(raw)<=MAX_PAYLOAD)
    if isinstance(raw,list):need(all(type(x) is int and 0<=x<=255 for x in raw))
    inline=bytes(raw)
    need(not (size and inline))
    extent=size if size else len(inline)
    levels=layout(w,n,fmt)
    if levels is None:shape="unsupported_format"
    elif im!=6:shape="six_faces_not_serialized"
    elif extent==6*sum(levels):shape="six_full_face_chains_extent_exact"
    else:shape="extent_not_six_full_face_chains"
    if complete is None:complete_state="unproved"
    elif complete==extent:complete_state="total_payload"
    elif extent>0 and im==6 and complete*6==extent:complete_state="one_face_payload"
    else:complete_state="different"
    public=dict(width=w,height=h,mips=n,format=fmt,raw_color_space=bounded_int(d,"m_ColorSpace",0,1),
        image_count=im,texture_dimension_raw=dim,storage="stream" if name else "inline" if inline else "empty",
        payload_bytes=extent,complete_image_size_relation=complete_state,
        six_face_chain_extent_state=shape,face_order_verified=False,orientation_verified=False,
        shader_hdr_decode_verified=False,runtime_sample_verified=False)
    return public,name,off,size,inline,levels

def observe_payload(public,raw,levels):
    need(type(raw) is bytes and 0<len(raw)==public["payload_bytes"]<=MAX_PAYLOAD)
    out=dict(authenticated_payload_bytes=len(raw),payload_all_zero=not any(raw),raw_payload_authenticated=True,
        face_mip_layout_verified=False,decoded_face_mips_verified=False)
    if public["six_face_chain_extent_state"]=="six_full_face_chains_extent_exact":
        need(levels and len(levels)==public["mips"] and len(raw)==6*sum(levels))
        # Both candidate serial orders exhaust the same verified extent.
        # Neither is selected as authoritative without separate provenance.
        out.update(face_mip_extent_count=6*len(levels),face_major_and_mip_major_extent_compatible=True)
    return out

def run(a,o):
    old,sp,previous,c=history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
    cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    original=base.illumination
    def hook(*args):
        root,records=args[1],args[3]
        def observe(g,chosen,chains,owner,paths,file):
            q=original(g,chosen,chains,owner,paths,file)
            need(q==old and ambient.spatial.spatial(g,chosen,chains,owner,paths,file)==sp)
            need(closure.audit(g,chosen,chains,owner,paths,file,records,previous)==c)
            o["phase"]="exact_cubemap_pointer"
            ids=[i for i,x in g.table.items() if x.type.name=="RenderSettings"];need(len(ids)==1)
            d=g.body(ids[0]);keys=[]
            for p in base.context.pointers(d):
                k=resolve_pointer(owner,[x.path for x in file(owner).externals],p)
                if k is None or k[0] not in paths:continue
                obj=file(k[0]).objects.get(k[1])
                if obj is not None and obj.type.name=="Cubemap":keys.append(k)
            need(len(keys)==1);k=keys[0];obj=file(k[0]).objects[k[1]]
            t,state=closure.safe_read(obj);need(state=="decoded")
            public,name,off,size,inline,levels=descriptor(t)
            o["descriptor"]=public;o["historical_context_exact"]=True;o["unique_render_settings_cubemap_edge"]=True
            if name is not None:
                o["phase"]="provider_admission"
                rec=records.get("Raft_Data/"+name)
                need(rec is not None and 0<rec[1] and off+size<=rec[1])
                o["source_extent_inside_manifest"]=True
                if rec[1]>MAX_PROVIDER or shutil.disk_usage(root).free<2*rec[1]+3*1024**3:
                    o["payload_status"]="provider_budget_unadmitted";return q
                o["phase"]="provider_authentication"
                with tempfile.TemporaryDirectory(prefix="cubemap-stream-",dir=root) as temp:
                    work=Path(temp);progress={}
                    p=base.direct.acquire_streams(cfg,work,records,{name},progress)/name
                    need(progress["stream_provider_bytes_authenticated"]==rec[1])
                    raw=bytes(capture_ranges(p,tuple(rec[1:]),[(0,off,size)])[0])
                    need(zip2.fingerprint(p)==tuple(rec[1:]))
                    o["provider_authenticated_and_rehashed"]=True
                    o["payload"]=observe_payload(public,raw,levels)
                o["payload_status"]="authenticated_stream_extent"
            elif inline:
                o["phase"]="inline_payload";o["payload"]=observe_payload(public,inline,levels)
                o["payload_status"]="authenticated_inline_owner"
            else:o["payload_status"]="empty_unproved"
            return q
        base.illumination=observe
        try:base.capture(*args[:-1],{})
        finally:base.illumination=original
    stage={};base.direct.run(cfg,stage,multi_geometry_hook=hook)
    need(stage["source_owners_rehashed"] is True and o["historical_context_exact"] is True)
    o.update(status="OBSERVED_ORIGINAL_CUBEMAP_PAYLOAD_CONTRACT",phase="complete",source_owners_rehashed=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,
        original_lighting_reproduced=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:
        o.pop("payload",None);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ORIGINAL_CUBEMAP_PAYLOAD "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        return dict(m_Width=4,m_Height=4,m_MipCount=3,m_TextureFormat=12,m_ImageCount=6,m_TextureDimension=4,m_CompleteImageSize=48,
            m_ColorSpace=0,m_StreamData=dict(path="a.resS",offset=12,size=288))
    def test_layout(self):
        self.assertEqual(layout(4,3,12),[16,16,16]);self.assertEqual(layout(4,3,4),[64,16,4])
        self.assertIsNone(layout(4,3,255))
        with self.assertRaises(ValueError):layout(4,4,12)
    def test_extent(self):
        p,n,o,s,b,l=descriptor(self.fixture())
        self.assertEqual((n,o,s),("a.resS",12,288))
        self.assertEqual(p["complete_image_size_relation"],"one_face_payload")
        self.assertEqual(p["six_face_chain_extent_state"],"six_full_face_chains_extent_exact")
        self.assertEqual(observe_payload(p,bytes(288),l)["face_mip_extent_count"],18)
        self.assertFalse(observe_payload(p,bytes(288),l)["face_mip_layout_verified"])
        with self.assertRaises(ValueError):observe_payload(p,bytes(287),l)
    def test_reject_mixed_and_invalid(self):
        d=self.fixture();d["image data"]=[1]
        with self.assertRaises(ValueError):descriptor(d)
        d=self.fixture();d["m_StreamData"]["path"]="../a.resS"
        with self.assertRaises(ValueError):descriptor(d)
    def test_unproved_format_and_inline(self):
        d=self.fixture();d["m_StreamData"]=dict(path="",offset=0,size=0);d["image data"]=[1]*288;d["m_TextureFormat"]=255
        p,n,o,s,b,l=descriptor(d)
        self.assertEqual(p["storage"],"inline");self.assertIsNone(n);self.assertIsNone(l)
        self.assertEqual(p["six_face_chain_extent_state"],"unsupported_format")
        self.assertTrue(observe_payload(p,b,l)["raw_payload_authenticated"])
if __name__=="__main__":raise SystemExit(main())
