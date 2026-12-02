"""Six detail BC3 chains: private all-lower-texel Unity oracle and native A/B/A.

Reuse the reviewed explicit Load and reversible saved-native lifecycle. This
adapter does not import TerrainData, materials or shaders from the game.
All identities, raw compressed bytes and per-coordinate readbacks stay private.
"""
from collections import Counter
import json
import struct
from pathlib import Path
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_engine_cohort_payload import mip_census as mip

LABELS=tuple('detail_tex%d'%i for i in range(6))
MAX_LOWER_PIXELS=82080
MAX_LEVEL_PIXELS=65536
TOL=3/255
STATUS='OBSERVED_SCOPED_DETAIL_NATIVE_MIP_ABA'
need=base.need

def editor_source(text):
    def once(old,new):
        nonlocal text
        need(text.count(old)==1,'editor_source_anchor')
        text=text.replace(old,new)
    lo=' static bool OriginalLinkMode(Item i){'
    hi=' static void NativeTransaction(Item i,string priv,string root,ComputeShader compute,Transaction tr){'
    need(text.count(lo)==text.count(hi)==1 and text.index(lo)<text.index(hi),'editor_source_anchor')
    allowed='||'.join('i.label=="'+x+'"' for x in ('calibration',*LABELS))
    text=text[:text.index(lo)]+''' static bool OriginalLinkMode(Item i){
   Need(i!=null&&!i.material_link_enabled&&('''+allowed+'''));
   return false;
 }
'''+text[text.index(hi):]
    once('Need(i.label=="calibration"||i.label=="bc1_color"||i.label=="bc3_color"||i.label=="bc3_normal");','Need('+allowed+');')
    once('cfg.items.Length==3&&cfg.calibration.Length==2','cfg.items.Length==6&&cfg.calibration.Length==3')
    once('l.points.Length<=64','l.points.Length<=65536')
    once('foreach(var item in cfg.items)Need(OriginalLinkMode(item));',
         'for(int n=0;n<cfg.items.Length;n++){var item=cfg.items[n];Need(item.label=="detail_tex"+n&&!OriginalLinkMode(item));}')
    once('StageBlob(cfg.link_shader,root,priv);foreach(var item in cfg.items)StageBlob(item.material_link,root,priv);',
         'Need(!Directory.Exists(Path.Combine(root,"Assets","GTLink")));')
    # Retain baseline observation even if PNG geometry or generated mip count
    # differs. Do not attempt a transaction for an unsupported rollback read.
    once('       var tr=new Transaction{label=item.label};r.transactions.Add(tr);\n       NativeTransaction(item,priv,root,compute,tr);',
         '''       var tr=new Transaction{label=item.label};r.transactions.Add(tr);
       var row=r.items[r.transactions.Count-1];
       if(row.imported_width!=item.width||row.imported_height!=item.height||row.imported_mips!=item.mips){
         tr.phase="imported_geometry_unproven";
         continue;
       }
       NativeTransaction(item,priv,root,compute,tr);''')
    return text

def reference(raw,w,h,n,fmt):
    rows=mip.layout(w,h,n,fmt)
    need(type(raw) is bytes and len(raw)==sum(r[3] for r in rows),'source_chain_extent')
    out=[]
    for i,(mw,mh,off,size) in enumerate(rows):
        im=base.decode(raw[off:off+size],mw,mh,fmt)
        points=base.coords(mw,mh) if i==0 else [(x,y) for y in range(mh) for x in range(mw)]
        need(0<len(points)<=MAX_LEVEL_PIXELS,'source_level_budget')
        out.append(dict(level=i,width=mw,height=mh,points=[dict(x=x,y=y) for x,y in points],
                        expected=[v for p in points for v in im.getpixel(p)]))
    return out

def rectangular_calibration():
    w,h,n,fmt=16,8,5,12
    raw=bytearray()
    colors=(0xf800,0x07e0,0x001f,0xffe0,0xf81f,0x07ff,0x8410)
    for i,(mw,mh,_,size) in enumerate(mip.layout(w,h,n,fmt)):
        for j in range(size//16):
            a=19+37*i+3*j;c=colors[(3*i+j)%len(colors)]
            raw.extend(bytes([a,a])+bytes(6)+struct.pack('<HHI',c,c,0))
    payload=bytes(raw)
    return payload,dict(label='calibration',format=fmt,srgb=True,width=w,height=h,mips=n,
                        levels=reference(payload,w,h,n,fmt),material_link_enabled=False)

def validate_reference(item):
    rows=mip.layout(item['width'],item['height'],item['mips'],item['format'])
    need(len(item['levels'])==len(rows),'reference_level_population')
    lower=0
    for i,(l,(w,h,_,size)) in enumerate(zip(item['levels'],rows,strict=True)):
        need((l['level'],l['width'],l['height'])==(i,w,h),'reference_level_identity')
        expected=base.coords(w,h) if i==0 else [(x,y) for y in range(h) for x in range(w)]
        need(l['points']==[dict(x=x,y=y) for x,y in expected] and len(expected)<=MAX_LEVEL_PIXELS,
             'reference_point_population')
        need(type(l['expected']) is list and len(l['expected'])==4*len(expected)
             and all(type(v) is int and 0<=v<=255 for v in l['expected']),'reference_channel_population')
        if i:lower+=len(expected)
    return lower

def validate_population(items):
    need([x['label'] for x in items]==list(LABELS),'source_label_population')
    need(all(x['format']==12 and x['srgb'] is True and type(x['mips']) is int and x['mips']>1
             and x.get('material_link_enabled') is False for x in items),'source_route_population')
    need(len({x['guid'] for x in items})==6 and all(x['file_id']==2800000 for x in items),'source_pointer_population')
    need(sum(x['mips']-1 for x in items)==45,'source_lower_level_population')
    need(sum(sum(r[3] for r in mip.layout(x['width'],x['height'],x['mips'],12)[1:]) for x in items)==82080,
         'source_lower_byte_population')
    lower=sum(validate_reference(x) for x in items)
    need(0<lower<=MAX_LOWER_PIXELS,'source_lower_texel_population')
    return lower

def verify_row(x,b,t):
    expected_lower=validate_reference(x)
    need(x['label']==b['label']==t['label'] and t.get('material_link_requested') is False,'texture_identity')
    n,bad=base.check_native(x,b)
    need(b['guid']==x['guid'] and b['file_id']==x['file_id'] and b['texture_importer'] is True,'imported_identity')
    geometry=(b['imported_width'],b['imported_height'],b['imported_mips'])==(x['width'],x['height'],x['mips'])
    row=dict(source_levels=x['mips'],source_lower_levels=x['mips']-1,expected_lower_texels=expected_lower,
             native_oracle_texels=n,native_oracle_mismatch_channels=bad,
             imported_geometry_equal=geometry,imported_srgb_equal=b['imported_srgb']==x['srgb'],
             imported_format_equal=b['imported_format']==x['format'],imported_mipmap_enabled=b['mipmap_enabled'] is True,
             lower_levels_compared=0,lower_texels_compared=0,lower_texels_different=0,
             lower_levels_different=0,lower_channel_differences=[0]*4,
             native_saved_chain_verified=False,png_gpu_rollback_exact=False)
    if not geometry:
        need(t.get('phase')=='imported_geometry_unproven','geometry_transaction_gate')
        return row
    need(t['phase']=='complete' and t['guid']==x['guid'] and t['file_id']==x['file_id']
         and t['raw_sha256']==x['raw_sha256'],'native_transaction_identity')
    need(all(t[k]==x[k] for k in ('width','height','mips','format','srgb'))
         and all(t.get(k) is True for k in base.TRANSACTION_FIELDS)
         and base.storage_identity(t) and all(base.sampler_fields(x,t).values())
         and t['deleted_guid_lookup'] in ('empty','cached_deleted_path'),'native_transaction_storage')
    need(len(t['levels'])==len(b['levels'])==len(x['levels']),'level_population')
    saved_ok=bad==0
    rollback_ok=True
    for i,(er,br,tr) in enumerate(zip(x['levels'],b['levels'],t['levels'],strict=True)):
        need((er['level'],er['width'],er['height'])==(br['level'],br['width'],br['height'])==(tr['level'],tr['width'],tr['height']),
             'level_identity')
        need(len(br['imported'])==len(br['native'])==len(er['expected']),'imported_sample_population')
        saved_ok &= base.raw_match(tr['saved'],er['expected'],x['srgb'])==[0,0,0,0] and base.exact_samples(br['native'],tr['saved'])
        rollback_ok &= base.exact_samples(br['imported'],tr['restored'])
        if i and bad==0:
            d,channels=base.diff(br['native'],br['imported'],tolerance=TOL)
            row['lower_levels_compared']+=1;row['lower_texels_compared']+=len(er['expected'])//4
            row['lower_texels_different']+=d;row['lower_levels_different']+=int(d>0)
            row['lower_channel_differences']=[a+b for a,b in zip(row['lower_channel_differences'],channels,strict=True)]
    row['native_saved_chain_verified']=saved_ok
    row['png_gpu_rollback_exact']=rollback_ok
    need(row['lower_texels_compared']==(expected_lower if bad==0 else 0),'lower_coverage')
    return row

def aggregate(rows,expected):
    need(len(rows)==6 and sum(x['source_lower_levels'] for x in rows)==45 and
         sum(x['expected_lower_texels'] for x in rows)==expected and 0<expected<=MAX_LOWER_PIXELS,'result_population')
    totals=Counter()
    for row in rows:
        need(0<=row['lower_texels_different']<=row['lower_texels_compared']<=row['expected_lower_texels']
             and 0<=row['lower_levels_different']<=row['lower_levels_compared']<=row['source_lower_levels'],'result_partition')
        for k in ('lower_texels_compared','lower_texels_different','lower_levels_compared','lower_levels_different','native_oracle_mismatch_channels'):
            totals[k]+=row[k]
    complete=totals['lower_texels_compared']==expected and totals['lower_levels_compared']==45
    native=sum(x['native_saved_chain_verified'] is True for x in rows)
    rollback=sum(x['png_gpu_rollback_exact'] is True for x in rows)
    return dict(status=STATUS if complete and native==rollback==6 else 'PARTIAL_SCOPED_DETAIL_NATIVE_MIP_ABA',
                source_chains=6,source_lower_levels=45,source_lower_bytes=82080,
                expected_lower_texels=expected,**dict(totals),all_lower_texels_compared=complete,
                saved_native_chains_verified=native,png_gpu_rollbacks_verified=rollback,
                imported_geometry_matches=sum(x['imported_geometry_equal'] is True for x in rows),
                all_png_lower_mips_equal_within_tolerance=complete and totals['lower_texels_different']==0
                    and all(x['imported_srgb_equal'] is True and x['imported_mipmap_enabled'] is True for x in rows),
                tolerance_in_normalized_gpu_samples=TOL,
                source_native_storage_exact_and_calibrated=native==6,
                original_runtime_mip_order_proven=False,all_mip_export_parity_verified=False,
                original_terrain_texture_links_loaded=False,production_integration=False,device=False,XAPK=False,
                private_pixels_or_digests_published=False)
