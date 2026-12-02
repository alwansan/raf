"""Source-to-PNG top-mip parity for the bounded detail cohort.

Independent Pillow BC1/BC3 decoder, exactly one public converter-directed
vertical flip; no search for a matching orientation or channel transform.
No source pixels, identifiers, paths, values or digests in aggregate results.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from importlib.metadata import version
import json
import re
import struct

from detail_ordered_comparator import require
from detail_yaml_adapter import safe_bytes, strict_meta, helper
from detail_export_identity import output_kind
from tools.gt_top_engine_cohort_payload import mip_census as mip
from scripts.t3_normalmap_dxt5_semantic import unpack_original_dxt5nm_rgba

MAX_PIXELS=16*1024*1024
MAX_BYTES=128*1024*1024
PC_PLATFORMS=frozenset(('StandaloneWindows','StandaloneWindows64','StandaloneLinux64','StandaloneOSX'))
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')


def enum_table(rows):
    require(type(rows) is list and 0<len(rows)<=128)
    result={}
    for row in rows:
        require(type(row) is dict and set(row)=={'name','code'})
        name,code=row['name'],row['code']
        require(type(name) is str and NAME.fullmatch(name) and name not in result
                and type(code) is int and -(2**31)<=code<2**31)
        result[name]=code
    return result


def enum_contract(q):
    require(type(q) is dict)
    usage=enum_table(q['texture_usage_codes'])
    color=enum_table(q['color_space_codes'])
    normal=q['normal_usage_codes']
    require(type(normal) is list and len(normal)==len(set(normal))==3
            and all(type(v) is int for v in normal))
    require(set(normal)=={usage[k] for k in ('NormalmapDXT5nm','NormalmapPlain','NormalmapASTCnm')})
    require(type(q['format_bc1']) is int and q['format_bc1']==10 and
            type(q['format_bc3']) is int and q['format_bc3']==12)
    require(type(q['dxt5nm_usage']) is int and q['dxt5nm_usage']==usage['NormalmapDXT5nm']==3)
    require(type(q['srgb_color_space']) is int and q['srgb_color_space']==color['Linear']
            and color['Gamma']!=color['Linear'])
    require(type(q['default_importer_type']) is int and type(q['normal_importer_type']) is int
            and q['default_importer_type']!=q['normal_importer_type'])
    return dict(usage=usage,color=color,normal=set(normal),dxt5nm=q['dxt5nm_usage'],
                srgb=q['srgb_color_space'],default_type=q['default_importer_type'],
                normal_type=q['normal_importer_type'])


def enum_state(value, table, prefix):
    if type(value) is not int:
        return prefix+'_absent_or_type_unproven'
    names=sorted(k for k,v in table.items() if v==value)
    return prefix+'__'+'__'.join(names) if names else prefix+'_value_unproven'


def source_input(data, record, chain, platform):
    n,digest,fields=record
    require(chain[0]=='extent_equal' and chain[1]=='zero' and len(chain[3])==fields['m_MipCount'])
    raw=bytes(data['image data'])
    require(len(raw)==n and sha256(raw).digest()==digest)
    w,h,fmt=(fields[k] for k in ('m_Width','m_Height','m_TextureFormat'))
    size=mip.layout(w,h,1,fmt)[0][3]
    top=raw[:size]
    require((len(top),sha256(top).digest())==chain[3][0])
    return dict(width=w,height=h,format=fmt,top=top,platform=platform,
                usage=data.get('m_LightmapFormat'),color=data.get('m_ColorSpace'),
                mip_count=fields['m_MipCount'],legacy_mipmap=data.get('m_MipMap',False))


def decode_top(source):
    from PIL import Image
    require(version('Pillow')=='12.3.0')
    w,h,fmt=source['width'],source['height'],source['format']
    require(type(w) is int and type(h) is int and 0<w*h<=MAX_PIXELS and w>0 and h>0
            and type(fmt) is int and fmt in mip.FORMATS
            and source['platform'] in PC_PLATFORMS)
    raw=source['top']
    require(type(raw) is bytes and len(raw)==mip.layout(w,h,1,fmt)[0][3])
    fourcc=mip.FORMATS[fmt][1]
    header=(b'DDS '+struct.pack('<7I',124,0x00081007,h,w,len(raw),0,1)
            +bytes(44)+struct.pack('<8I',32,4,int.from_bytes(fourcc,'little'),0,0,0,0,0)
            +struct.pack('<5I',0x1000,0,0,0,0))
    require(len(header)==128)
    with Image.open(BytesIO(header+raw)) as image:
        require(image.format=='DDS' and image.size==(w,h))
        # TextureConverter.TryConvertToBitmap(ITexture2D) flips non-cubemaps.
        # The prior exact source descriptor requires dimension2, imageCount1.
        return image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def read_png(path):
    from PIL import Image
    raw=safe_bytes(path,MAX_BYTES)
    require(len(raw)>=33 and raw[:8]==b'\x89PNG\r\n\x1a\n'
            and raw[8:16]==b'\0\0\0\rIHDR' and raw[24]==8)
    w,h=struct.unpack('>II',raw[16:24])
    require(w>0 and h>0 and w*h<=MAX_PIXELS)
    with Image.open(BytesIO(raw)) as image:
        require(image.format=='PNG' and image.size==(w,h))
        image.verify()
    with Image.open(BytesIO(raw)) as image:
        require(getattr(image,'n_frames',1)==1 and image.getexif().get(274,1)==1)
        image.load()
        return image.convert('RGBA')


def compare_images(a,b):
    from PIL import ImageChops
    if a.size!=b.size:
        return 'geometry_drift',0,0,0
    require(a.mode==b.mode=='RGBA')
    n=a.width*a.height
    ar,ag,ab,aa=a.split();br,bg,bb,ba=b.split()
    rgb=ImageChops.lighter(ImageChops.lighter(ImageChops.difference(ar,br),ImageChops.difference(ag,bg)),
                          ImageChops.difference(ab,bb))
    alpha=ImageChops.difference(aa,ba)
    r=n-rgb.histogram()[0];s=n-alpha.histogram()[0]
    return ('rgba8_equal' if r==s==0 else 'rgba8_drift'),n,r,s


def route(source,enums):
    u,c=source['usage'],source['color']
    if type(u) is not int or u not in enums['usage'].values():
        return 'source_usage_unproven'
    if type(c) is not int or c not in enums['color'].values():
        return 'source_color_unproven'
    if source['platform'] not in PC_PLATFORMS:
        return 'source_platform_unproven'
    if u==enums['dxt5nm']:
        return 'dxt5nm_unpack' if source['format']==12 else 'normal_codec_unproven'
    return 'raw_rgba'


def expected_image(source,enums):
    r=route(source,enums)
    require(r in ('raw_rgba','dxt5nm_unpack'))
    before=decode_top(source)
    return before,unpack_original_dxt5nm_rgba(before) if r=='dxt5nm_unpack' else before


def importer_states(source,meta,enums):
    result={}
    im=meta.get('TextureImporter')
    if type(im) is not dict:
        return {k:'unproven' for k in ('srgb','texture_type','mipmap_enabled')}
    m=im.get('mipmaps')
    u,c=source['usage'],source['color']
    def compare(actual,expected):
        if type(actual) is not int or expected is None:
            return 'unproven'
        return 'equal' if actual==expected else 'drift'
    legacy=source['legacy_mipmap']
    enabled=(1 if source['mip_count']>1 else int(legacy)) if type(legacy) in (bool,int) and legacy in (False,True,0,1) else None
    result['mipmap_enabled']=compare(m.get('enableMipMap') if type(m) is dict else None,enabled)
    result['srgb']=compare(m.get('sRGBTexture') if type(m) is dict else None,
                           int(c==enums['srgb']) if type(c) is int and c in enums['color'].values() else None)
    result['texture_type']=compare(im.get('textureType'),
        (enums['normal_type'] if u in enums['normal'] else enums['default_type'])
        if type(u) is int and u in enums['usage'].values() else None)
    return result


def audit(project,targets,inputs,texture_map,enums):
    require(set(inputs)==set(targets) and len(targets)==13 and sum(v[0] for v in targets.values())==196)
    states,weighted,routes,usage,color,raw_states=Counter(),Counter(),Counter(),Counter(),Counter(),Counter()
    old_unknown_routes=Counter()
    importer={k:Counter() for k in ('srgb','texture_type','mipmap_enabled')}
    metrics=Counter()
    for key,(weight,_) in targets.items():
        s=inputs[key]
        r=route(s,enums)
        routes[r]+=1
        usage[enum_state(s['usage'],enums['usage'],'usage')]+=1
        color[enum_state(s['color'],enums['color'],'color')]+=1
        from detail_export_identity import candidate
        if candidate(targets[key][1])[0]=='unproven':
            old_unknown_routes[r]+=1
        state='missing_trace'
        im={k:'unproven' for k in importer}
        raw_state='not_compared'
        if key in texture_map:
            try:
                ptr=texture_map[key]
                require(output_kind(project,ptr,helper,strict_meta)=='png_texture_importer')
                path=helper.file_for_guid(project,ptr[0],{'.png'})
                meta=strict_meta(path)
                require(meta.get('guid')==ptr[0])
                im=importer_states(s,meta,enums)
                after=read_png(path)
                state=r
                if r in ('raw_rgba','dxt5nm_unpack'):
                    before,expected=expected_image(s,enums)
                    raw_state,_,_,_=compare_images(before,after)
                    state,n,rgb,alpha=compare_images(expected,after)
                    metrics['pixel_coordinates_compared']+=n
                    metrics['rgb_mismatch_pixels']+=rgb
                    metrics['alpha_mismatch_pixels']+=alpha
            except Exception:
                state='decode_or_output_unproven'
        states[state]+=1;weighted[state]+=weight;raw_states[raw_state]+=1
        for k,v in im.items():importer[k][v]+=1
    require(sum(states.values())==sum(routes.values())==sum(usage.values())==sum(color.values())==sum(raw_states.values())==13
            and sum(weighted.values())==196 and sum(old_unknown_routes.values())==7
            and all(sum(v.values())==13 for v in importer.values()))
    ok=states=={'rgba8_equal':13} and all(v=={'equal':13} for v in importer.values())
    return dict(status='PASS_SCOPED_TOP_MIP_PNG_AND_IMPORTER' if ok else 'PARTIAL_SCOPED_TOP_MIP_PNG_AND_IMPORTER',
                texture_targets=13,weighted_links=196,pixel_states=dict(states),weighted_pixel_states=dict(weighted),
                converter_routes=dict(routes),prior_unproven_candidate_routes=dict(old_unknown_routes),
                public_usage_states=dict(usage),public_color_states=dict(color),raw_rgba_states=dict(raw_states),
                importer_field_states={k:dict(v) for k,v in importer.items()},pixel_counts=dict(metrics),
                top_mip_rgba8_all_equal=states=={'rgba8_equal':13},importer_fields_all_equal=all(v=={'equal':13} for v in importer.values()),
                private_pixels_or_digests_published=False,lower_mip_export_parity_verified=False,
                native_mip_order_independently_proven=False,unity=False,device=False,production_integration=False,XAPK=False)
