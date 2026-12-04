"""Authored-only actual exercise of the original 32-frame capture helper.
No original payload or claim. Verify exact binary color/rollback and independent
hash commitments; the silhouette check is bounded, not an exact geometry oracle.
"""
import json,hashlib,struct
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
from tools.white_mesh_batch.d_android_mesh_raster_contract import SIZE,ORDINALS,CLEAR,measure_receipt,read_capture_file
from tools.white_mesh_batch.wm01_transport_control import gpu_failure
SYNTHETIC_MESH_SHA=hashlib.sha256(b"WM01 authored surrogate mesh texture v2").hexdigest()
COLORS=(bytes((255,0,0,255)),bytes((0,255,0,255)),bytes((0,0,255,255)),bytes((255,255,255,255)))
def expected_texture_route():
    def block(color,alpha):
        return (bytes((255,0))+bytes(6) if alpha else b"")+struct.pack("<HHI",color,0,0)
    raw=(block(0xf800,False)+block(0x07e0,False),block(0x001f,True)+block(0xffff,True))
    def bits(x):return struct.unpack("<i",struct.pack("<f",x))[0]
    return dict(version="BC1_BC3_UV_V2",two_distinct_textures=True,rows=[
        dict(ordinal=i,format=10 if k<2 else 12,width=8,height=4,mips=1,
             raw_sha256=hashlib.sha256(raw[k//2]).hexdigest(),
             scale_bits=[bits(.5),bits(1)],offset_bits=[bits((k%2)*.5),bits(0)],
             binding_exact=True,sampler_exact=True,linear=True,raw_exact=True,post_exact=True)
        for k,i in enumerate(ORDINALS)])
def texture_route_exact(r):
    return strict_equal(json.loads(r.get("authored_original_texture_route_json") or "{}"),expected_texture_route())
def color_observation(captures):
    rows=[]
    for i,color in zip(ORDINALS,COLORS,strict=True):
        for v in (0,1):
            draw=captures[i,v,"draw"]
            px=[draw[j:j+4] for j in range(0,len(draw),4)]
            assert len(px)==SIZE*SIZE
            count=px.count(color)
            exact=all(p in (bytes(CLEAR),color) for p in px)
            center=all(px[y*SIZE+x]==color for y in range(56,72) for x in range(56,72))
            corners=all(px[y*SIZE+x]==bytes(CLEAR) for x,y in ((0,0),(127,0),(0,127),(127,127)))
            coverage=SIZE*SIZE//20<=count<=SIZE*SIZE*3//4
            rows.append(dict(ordinal=i,view=v,color_pixels=count,color_exact=exact,center_exact=center,corners_exact=corners,coverage_bounded=coverage))
    return rows
def observe(r,g,path):
    out=dict(authored_original_helper_exact=False,authored_original_helper_frames=0,authored_original_helper_rows=[],
        authored_original_helper_failure=None,authored_original_texture_route_exact=False,original_renderer_draw_verified=False,game_runtime=False)
    try:
        q=json.loads(r.get("authored_original_helper_json") or "{}")
        out["authored_original_helper_failure"]=gpu_failure(q.get("failure_category"))
        assert r.get("transport_control") is True and not r.get("raster_receipt_json")
        out["authored_original_texture_route_exact"]=texture_route_exact(r)
        assert out["authored_original_texture_route_exact"] and g.get("authored_original_helper_raster_pulled") is True
        captures=read_capture_file(path)
        m=measure_receipt(r["run_id"],r["bundle_sha256"],SYNTHETIC_MESH_SHA,r["input_sha256"],q,captures)
        rows=color_observation(captures)
        out.update(authored_original_helper_frames=m["captures_compared"],authored_original_helper_rows=rows,
            authored_original_helper_exact=m["mesh_cases_visible"]==4 and all(all(x[k] for k in ("color_exact","center_exact","corners_exact","coverage_bounded")) for x in rows))
    except (ValueError,KeyError,TypeError,AssertionError,AttributeError,OSError):
        pass # bounded public aggregate only; never report raw frames or hashes
    return out
