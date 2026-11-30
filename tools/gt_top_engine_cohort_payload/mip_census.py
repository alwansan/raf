"""Source-only rank-one Texture2D mip chain extent/decode census.

Rejoin the exact 41/855 cohort through the immutable original source. Capture
all requested compressed ranges in the SAME SHA-verified sequential provider
read, not by implicit decoder resource lookup. BC1/BC3 only; no export, Unity
import, native asset writes, original pixels, GUIDs, names or payloads published.
Mip order is a format-layout interpretation, not an observed game runtime fact.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json
import struct

MAX_CAPTURE=512*1024*1024
FORMATS={10:(8,b"DXT1"),12:(16,b"DXT5")}
STATUS="OBSERVED_SOURCE_COHORT_BC1_BC3_MIP_CHAINS"
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46239251601.json")

class CensusError(ValueError):
    pass

def need(ok, reason):
    if not ok:
        raise CensusError(reason)

def layout(w,h,mips,fmt):
    need(type(w) is int and type(h) is int and 0<w<=16384 and 0<h<=16384
         and type(mips) is int and 0<mips<=max(w,h).bit_length()
         and type(fmt) is int and fmt in FORMATS,"unsupported_source_mip_descriptor")
    block,_=FORMATS[fmt]
    rows=[];offset=0
    for level in range(mips):
        mw,mh=max(1,w>>level),max(1,h>>level)
        size=((mw+3)//4)*((mh+3)//4)*block
        rows.append((mw,mh,offset,size))
        offset+=size
    need(offset<=MAX_CAPTURE,"source_mip_extent_budget")
    return rows

def capture(path,pin,ranges,*,opener=None,chunk=2*1024*1024):
    """Ranges use anonymous request positions. All are returned only after hash check."""
    if opener is None:
        from scripts.gt_particle108_source_pixel_parity import regular_open
        opener=regular_open
    need(type(pin) is tuple and len(pin)==2 and type(pin[0]) is int and pin[0]>0
         and type(pin[1]) is str and len(pin[1])==64 and all(c in "0123456789abcdef" for c in pin[1])
         and type(chunk) is int and 0<chunk<=8*1024*1024,"invalid_provider_pin")
    need(0<len(ranges)<=124 and len(set(k for k,_,_ in ranges))==len(ranges),"range_population")
    need(all(type(o) is int and type(n) is int and o>=0 and n>0 and o+n<=pin[0]
             for _,o,n in ranges),"range_outside_provider")
    need(sum(n for _,_,n in ranges)<=MAX_CAPTURE,"range_capture_budget")
    buffers={k:bytearray() for k,_,_ in ranges}
    stream,size=opener(path)
    digest=sha256();pos=0
    with stream:
        need(size==pin[0],"provider_size_mismatch")
        while pos<size:
            data=stream.read(min(chunk,size-pos))
            need(bool(data),"provider_truncated")
            end=pos+len(data);digest.update(data)
            for key,off,n in ranges:
                lo,hi=max(pos,off),min(end,off+n)
                if lo<hi:buffers[key].extend(data[lo-pos:hi-pos])
            pos=end
        need(not stream.read(1) and pos==size and digest.hexdigest()==pin[1],"provider_digest_mismatch")
    need(all(len(buffers[k])==n for k,_,n in ranges),"range_capture_mismatch")
    return buffers

def decode_level(raw,w,h,fmt):
    from PIL import Image
    need(len(raw)==layout(w,h,1,fmt)[0][3],"mip_decode_extent_mismatch")
    fourcc=FORMATS[fmt][1]
    # Ordinary single-mip DDS wrapper, same independent BC3 decoder family
    # as the previously accepted array test, with exact BC1/BC3 fourcc.
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,h,w,len(raw),0,1)
            +bytes(44)+struct.pack("<8I",32,4,int.from_bytes(fourcc,"little"),0,0,0,0,0)
            +struct.pack("<5I",0x1000,0,0,0,0))
    need(len(header)==128,"dds_header_extent")
    with Image.open(BytesIO(header+raw)) as img:
        rgba=img.convert("RGBA")
        need(rgba.size==(w,h),"decoded_mip_geometry")
        extrema=rgba.getextrema()
    return any(lo!=hi for lo,hi in extrema)

def observe(raw,rows,fmt):
    need(len(raw)==sum(x[3] for x in rows),"source_full_chain_extent_mismatch")
    cursor=0;lower=0;decoded=0;varying=0
    for level,(w,h,off,size) in enumerate(rows):
        need(off==cursor and size>0,"noncontiguous_mip_extent")
        cursor+=size
        if level:
            lower+=size
            if decode_level(bytes(raw[off:cursor]),w,h,fmt):varying+=1
            decoded+=1
    need(cursor==len(raw),"source_full_chain_extent_mismatch")
    return dict(mips=len(rows),lower_mips=len(rows)-1,lower_bytes=lower,
                decoded_lower_mips=decoded,nonconstant_lower_mips=varying)

def history():
    h=json.loads(PRIOR.read_text())
    need(h["run"]==46239251601 and h["head"]=="fe1750b5b6ac2b1a52d725d8e796018356ead87c"
         and h["conclusion"]=="success" and h["exact_graphs"]==855 and h["exact_materials"]==41
         and h["all_texture2d_top_mips_semantically_exact"] is True
         and h["all_lower_mip_pixels_verified"] is False
         and h["format_classifications"]=={"10_raw_rgba_exact":29,"12_raw_rgba_exact":54,"12_declared_dxt5nm_exact":41},
         "prior_cohort_receipt")
    return h

def run(a,out):
    from tools.gt_top_engine_cohort_payload import audit as cohort
    from tools.gt_top_resource_closure import prestage
    from scripts import gt_particle108_source_pixel_parity as pixels
    history();cohort.history()
    shader,_=prestage.original_choice(a.original,a.manifest)
    source,objects,weights,freq=cohort.source_population(a,shader)
    acquisition=prestage.Source(a);pins=pixels.authenticated_provider_pins(a.manifest)
    out.update(source_graphs=855,source_materials=41,source_texture2d=124,phase="collect_exact_descriptors")
    requests=defaultdict(list);private={};formats=Counter();status=Counter();declared=Counter()
    exposed=defaultdict(set);totals=Counter();by_format=defaultdict(Counter)
    def classify(key,label):
        status[label]+=1;exposed[label].update(weights[(key,28)])
    for key,cls in sorted(objects.items()):
        if cls!=28:continue
        try:
            obj=source.obj(key,"Texture2D")
            tree=obj.read_typetree(check_read=False);tex=obj.read()
            fmt=tree.get("m_TextureFormat")
            need(type(fmt) is int and fmt in FORMATS,"unsupported_source_format")
            formats[str(fmt)]+=1
            rows=layout(tree.get("m_Width"),tree.get("m_Height"),tree.get("m_MipCount"),fmt)
            need(tree.get("m_TextureDimension")==2 and tree.get("m_ImageCount")==1
                 and tree.get("m_MipsStripped",0) in (None,0),"unsupported_source_texture_shape")
            name=prestage.stream_extent(tree)
            need(name is not None and name in pins,"source_stream_not_pinned")
            sd=tree["m_StreamData"];offset,size=sd["offset"],sd["size"]
            raw=tex.m_StreamData
            need(raw.path==sd["path"] and raw.offset==offset and raw.size==size
                 and type(tex.image_data) in (bytes,bytearray,memoryview) and len(tex.image_data)==0,
                 "ambiguous_source_stream_descriptor")
            need(size==sum(x[3] for x in rows),"source_full_chain_extent_mismatch")
            need(offset+size<=pins[name][0],"range_outside_provider")
            complete=tree.get("m_CompleteImageSize")
            declared["absent" if complete is None else "exact" if type(complete) is int and complete==size else "different"]+=1
            token=len(private)
            private[token]=(key,fmt,rows,size)
            requests[name].append((token,offset,size))
        except CensusError as exc:
            classify(key,str(exc))
        except Exception:
            classify(key,"descriptor_unproven")
    need(sum(len(v) for v in requests.values())==len(private)<=124,"request_population")
    need(sum(x[3] for x in private.values())<=MAX_CAPTURE,"range_capture_budget")
    out.update(phase="capture_authenticated_streams",format_population=dict(formats),
               complete_image_size_observation=dict(declared),requested_textures=len(private))
    providers_ok=0
    for name,ranges in requests.items():
        try:
            acquisition.acquire(name)
            captured=capture(a.original/"Raft_Data"/name,pins[name],ranges)
            providers_ok+=1
        except Exception:
            for token,_,_ in ranges:classify(private[token][0],"provider_unproven")
            continue
        for token,_,_ in ranges:
            key,fmt,rows,size=private[token]
            raw=captured.pop(token)
            try:
                result=observe(raw,rows,fmt)
                label="complete_chain_with_lower_mips" if result["lower_mips"] else "complete_single_mip"
                classify(key,label)
                totals.update(result);totals["source_bytes"]+=size
                by_format[str(fmt)].update(result);by_format[str(fmt)]["textures"]+=1
            except Exception:
                classify(key,"mip_decode_or_partition_unproven")
    need(sum(status.values())==124,"cohort_population")
    exact=status["complete_chain_with_lower_mips"]+status["complete_single_mip"]
    out.update(status=STATUS if exact>0 else "INCONCLUSIVE_NO_COMPLETE_CHAIN",phase="complete",
        stream_providers_requested=len(requests),stream_providers_authenticated=providers_ok,
        classification=dict(status),metrics=dict(totals),format_metrics={k:dict(v) for k,v in by_format.items()},
        material_exposure_by_status={k:len(v) for k,v in exposed.items()},
        renderer_exposure_by_status={k:sum(freq[m] for m in v) for k,v in exposed.items()},
        exposure_groups_may_overlap=True,all_source_chain_byte_extents_verified=exact==124,
        source_lower_mip_decoding_observed=totals["decoded_lower_mips"]>0,
        source_mip_order_runtime_verified=False,export_lower_mip_equivalence_verified=False,
        unity_gpu_verified=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,
        original_identifiers_exported=False,original_pixels_or_payloads_exported=False,production=False,android_device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("original","manifest","out"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,android_device=False,XAPK=False,
        original_identifiers_exported=False,original_pixels_or_payloads_exported=False,white_mesh_repair_verified=False)
    try:run(a,out)
    except Exception as exc:
        # Never emit exception strings, filenames, source IDs or raw tracebacks.
        out.update(status="INCONCLUSIVE",failure_type=type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_COHORT_MIP_SOURCE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2

if __name__=="__main__":raise SystemExit(main())
