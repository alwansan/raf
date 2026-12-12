"""Read-only exact DXT5nm semantic census for the 53 restored source normal maps."""
import argparse,contextlib,json,math,re
from collections import Counter,defaultdict
from pathlib import Path
from PIL import Image
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import verify_exported_material_texture_links as reg
from scripts import t3_normalmap_dxt5_semantic as norm
from tools.gt_rank2_b46_provider_reexport import audit as prev,residual as res
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_distinct_rank_shared_texture_export import audit as shared
from tools.gt_top_resource_closure import prestage
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_rank2_b46_missing_guid import census
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-array-inline-storage-actual-49029808895.json")
EXPORT=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-provider-reexport-actual-49023829701.json")
RESIDUAL=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-residual-texture-parity-actual-49026723864.json")
MAX_TOTAL=256*1024**2
def need(ok,s):prev.need(ok,s)
def z_integer(a,g):
    return (255+math.isqrt(65025-min(65025,(2*a-255)**2+(2*g-255)**2)))//2
def reference(image):
    need(image.mode=="RGBA" and 0<image.width*image.height<=pixels.MAX_PIXELS,"normal_input")
    raw=image.tobytes()
    lut=bytes(z_integer(a,g) for a in range(256) for g in range(256))
    out=bytearray(len(raw))
    for i in range(0,len(raw),4):
        r,g,_,a=raw[i:i+4]
        out[i:i+4]=bytes((a,g,lut[(a<<8)|g],r))
    return Image.frombytes("RGBA",image.size,bytes(out))
def selftest():
    # Exhaustively check all 65536 XY byte pairs, not only neutral normals.
    expected=bytes(z_integer(a,g) for a in range(256) for g in range(256))
    assert norm._z_blue_table()==expected
    im=Image.new("RGBA",(3,1));im.putdata([(10,255,33,255),(44,128,123,128),(255,0,7,0)])
    assert list(reference(im).getdata())==[(255,255,127,10),(128,128,254,44),(0,0,127,255)]
    assert norm.semantic_rgba_input(im,format_code=12,color_space=0,lightmap_format=3).tobytes()==reference(im).tobytes()
    assert im.getpixel((0,0))==(10,255,33,255)
    for f,c,u in ((10,0,3),(12,1,3),(12,0,True)):
        try:norm.semantic_rgba_input(im,format_code=f,color_space=c,lightmap_format=u)
        except ValueError:pass
        else:raise AssertionError("invalid semantic mode admitted")
    print("GT_B46_NORMAL_SEMANTIC_AUTHORED_CONTROLS_PASS=7;Z_PAIRS=65536")

def run(a,out):
    b=json.loads(PRIOR.read_text());q=json.loads(EXPORT.read_text());r=json.loads(RESIDUAL.read_text());p=json.loads(a.reexport_report.read_text())
    for rec,number in ((b,49029808895),(q,49023829701),(r,49026723864)):
        need(rec["run"]==number and rec["artifact_digest_locally_verified"] and rec["independent_aggregate_pass"]
             and prev.canonical(rec["observed"])==rec["canonical_observed_json_digest"],"normal_receipt")
    need(b["observed"]["zero_source_structural_arm"]["b46_structural_pass"] and p==q["observed"],"normal_prior")
    before=census.census(a.project,set());bp,bg,bm=old.trace_indexes(old.load(a.w1),old.load(a.b02));src=old.probe.Source(a)
    _,candidates=old.classify(before,bp,bg,bm,a.project,src)
    need(len(candidates)==283 and sum(x[2] for x in candidates)==559,"normal_population")
    after=a.work/"after"/"ExportedProject";ap,ag,am=old.trace_indexes(old.load(a.work/"w1.json"),old.load(a.work/"b02.json"));idx=prev.index(after)
    need(not census.census(after,set()),"normal_missing")
    targets=defaultdict(list)
    for ptr,rr in ap.items():
        for t in rr:
            if t["class_id"]==28 and t["exportable"]:targets[old.row_source(t)].append(ptr)
    rows=[];data={};providers=set();population=Counter()
    for label,key,nslots in candidates:
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False);u=tree.get("m_LightmapFormat")
        need(type(u) is int and u in (0,3,6),"normal_source_usage");population[str(u)]+=1
        if u!=3:continue
        tex,name=closure.source_adapter(tree,obj);rel=prestage.exact_rel(name);rec=src.records[rel];n,off,layout=prev.descriptor(tex,tree,name,rec)
        need(tex.m_TextureFormat==12,"normal_codec")
        rows.append((key,nslots,n,off));data[key]=(tree,tex,layout);providers.add(rel)
    need(dict(population)==r["observed"]["source_usage_counts"] and len(rows)==53 and len(providers)==1
         and sum(x[2] for x in rows)<=MAX_TOTAL,"normal_selection")
    rel=next(iter(providers));rec=src.records[rel];path=a.original/rel
    need(rec[1]==388054288 and res.digest(path)==(rec[1],rec[2]),"normal_provider")
    out["phase"]="actual_source_semantics"
    counts=Counter();slots=Counter();samplers=Counter();settings=Counter();cs=Counter();rawmodes=Counter();seen=set();coordinates=rgb_bad=alpha_bad=0;batch_count=0
    for batch in res.batches(sorted(rows)):
        batch_count+=1
        ranges=[(i,x[3],x[2]) for i,x in enumerate(batch)]
        raw=mip.capture(path,(rec[1],rec[2]),ranges)
        for i,(key,nslots,n,off) in enumerate(batch):
            tree,tex,layout=data[key];payload=bytes(raw.pop(i))
            source=pixels.decode_payload(tex,payload).convert("RGBA")
            dual=res.dds(payload[:layout[0][3]],tex.m_Width,tex.m_Height,12)
            need(dual.tobytes()==source.tobytes(),"normal_dual_decoder")
            pp=targets[key];need(len(pp)==1,"normal_target_join")
            fid,guid,kind=pp[0];p,meta,folder=idx[guid]
            need(not folder and p not in seen and p.suffix.lower()==".png" and fid==2800000 and reg.is_texture(p,meta,fid),"normal_physical_target")
            seen.add(p);exported=pixels.read_export_png(p)
            need(res.enum(meta,"textureType",range(13))==1,"normal_importer_type")
            mode=res.delta(source,exported);rawmodes[mode]+=1
            space=tree.get("m_ColorSpace");cs[str(space) if type(space) is int and space in (0,1) else "unknown"]+=1
            o=shared.importer_observation(tree,p,meta)
            if o.get("importer_fields_unproved"):samplers["unproved_target"]+=1
            else:
                samplers.update(o["sampler_field_states"].values())
                settings["|".join((str(o["source_color_space"]),str(o["source_usage"]),str(o["importer_srgb"]),str(o["importer_texture_type"])))]+=1
            if (tree.get("m_TextureFormat"),space,tree.get("m_LightmapFormat"))!=(12,0,3):
                state="source_semantics_not_admitted"
            else:
                transformed=norm.semantic_rgba_input(source,format_code=12,color_space=space,lightmap_format=3)
                independent=reference(source)
                need(transformed.tobytes()==independent.tobytes(),"normal_transform_reference")
                c=pixels.compare_pixels(transformed,exported)
                coordinates+=c["pixel_coordinates_compared"]
                rgb_bad+=c["rgb_mismatch_pixels"];alpha_bad+=c["alpha_mismatch_pixels"]
                state="exact_semantic_rgba" if c["rgba8_samples_equal"] else "semantic_mismatch"
            counts[state]+=1;slots[state]+=nslots
    need(len(seen)==53 and rawmodes=={"rgb_and_alpha":53} and sum(counts.values())==53
         and sum(slots.values())==sum(x[1] for x in rows),"normal_final_partition")
    need(res.digest(path)==(rec[1],rec[2]) and not census.census(after,set()),"normal_unchanged")
    out.update(status="OBSERVED_B46_NORMAL_SEMANTIC_CENSUS",phase="complete",prior_exact=True,source_population=dict(population),
               normal_targets=53,source_consumer_slots=sum(x[1] for x in rows),source_capture_bytes=sum(x[2] for x in rows),
               source_capture_batches=batch_count,dual_source_decoder_exact=53,raw_modes=dict(rawmodes),semantic_states=dict(counts),
               semantic_consumer_slots=dict(slots),source_color_space=dict(cs),importer_settings=dict(settings),sampler_states=dict(samplers),
               transformed_pixel_coordinates=coordinates,transformed_rgb_mismatch_pixels=rgb_bad,transformed_alpha_mismatch_pixels=alpha_bad,
               independent_transform_exact=sum(counts[k] for k in ("exact_semantic_rgba","semantic_mismatch")),
               source_provider_unchanged=True,asset_writes_performed=False,normal_runtime_sampling_verified=False,
               b46_full_pass_from_prior_not_reexecuted=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("original","manifest","project","w1","b02","work","reexport-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission",**prev.FLAGS)
    try:
        with (a.out.parent/"gt-b46-normal-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:
        s=str(e);out.update(failure_reason=s if re.fullmatch("normal_[a-z_]{1,80}",s) else "private_failure",failure_type=type(e).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_NORMAL_SEMANTICS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
