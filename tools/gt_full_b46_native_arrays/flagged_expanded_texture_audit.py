"""Read-only audit of 507 direct texture targets in the expanded source cohort.

Authenticate full provider streams while capturing only declared ranges to a
private disk spool, not a 699MB in-memory bytearray. PNG decoded top mip and
native full-chain parity are distinct gates. Unknown class/format/trace stays
unproved. No asset writes and no raw bytes, identities or names in receipts.
"""
import hashlib,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.gt_particle108_local_texture_document import strict_mapping
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_texture_closure as closure
from tools.gt_full_b46_native_arrays import flagged_missing_scene_resource_expansion as exp
from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as expanded
from tools.gt_full_b46_native_arrays.flagged_expanded_scene_link_audit import target_maps
from tools.gt_top_resource_closure import probe,texture_observation as obs
from tools.gt_rank2_b46_array_grid import audit as grid

MAX_TOTAL=768*1024**2
MAX_RANGES=507
CHUNK=2*1024**2
def need(ok,code):gate.need(ok,code)

def spool_ranges(path,pin,ranges,dest):
    need(type(pin) is tuple and len(pin)==2 and type(pin[0]) is int and pin[0]>0 and zip2.PIN.fullmatch(pin[1]),"texture_spool_pin")
    need(0<len(ranges)<=MAX_RANGES and len({k for k,_,_ in ranges})==len(ranges),"texture_spool_count")
    need(all(type(off) is int and type(n) is int and 0<=off and 0<n<=pixels.MAX_PAYLOAD and off+n<=pin[0] for _,off,n in ranges),"texture_spool_extent")
    need(sum(n for _,_,n in ranges)<=MAX_TOTAL,"texture_spool_budget")
    zip2.safe(path);zip2.safe(dest)
    need(path.is_file() and dest.is_dir() and not any(dest.iterdir()),"texture_spool_paths")
    ordered=sorted(ranges,key=lambda r:r[1]);files={}
    for i,(key,off,n) in enumerate(ordered):
        q=dest/str(i)
        with q.open("xb"):pass
        files[key]=q
    h=hashlib.sha256();active=[];i=0;pos=0
    try:
        with path.open("rb") as f:
            need(path.stat().st_size==pin[0],"texture_spool_size")
            while pos<pin[0]:
                block=f.read(min(CHUNK,pin[0]-pos));need(bool(block),"texture_spool_truncated")
                end=pos+len(block);h.update(block)
                while i<len(ordered) and ordered[i][1]<end:active.append(ordered[i]);i+=1
                for key,off,n in active:
                    lo,hi=max(off,pos),min(end,off+n)
                    if lo<hi:
                        with files[key].open("ab") as q:q.write(block[lo-pos:hi-pos])
                active=[r for r in active if r[1]+r[2]>end];pos=end
            need(not f.read(1) and h.hexdigest()==pin[1],"texture_spool_hash")
        need(all(files[k].stat().st_size==n for k,_,n in ranges),"texture_spool_readback")
    except Exception:
        for q in files.values():q.unlink(missing_ok=True)
        raise
    return files

def trace_types(trace,keys,maps):
    result={}
    for row in trace["objects"]:
        cls=row.get("class_id")
        if cls not in (28,84,89,117,187):continue
        try:key=(cls,*gate.trace_source(row["source"]))
        except (ValueError,KeyError,TypeError):continue
        if key not in keys or key not in maps:continue
        need(key not in result and gate.trace_target(row["export"])==maps[key],"texture_trace_type")
        result[key]=row["export"]["type"]
    need(set(result)==set(maps),"texture_trace_type")
    return result

def decoder_adapter(tex):
    reader=tex.object_reader
    return SimpleNamespace(m_Width=tex.m_Width,m_Height=tex.m_Height,m_TextureFormat=tex.m_TextureFormat,m_TextureDimension=tex.m_TextureDimension,m_ImageCount=tex.m_ImageCount,m_MipCount=tex.m_MipCount,m_MipsStripped=getattr(tex,"m_MipsStripped",0),m_PlatformBlob=getattr(tex,"m_PlatformBlob",None),object_reader=SimpleNamespace(version=reader.version,platform=reader.platform))

def source_metadata(root,known,plan,keys):
    import UnityPy
    byowner=defaultdict(list);rows={};ranges=defaultdict(list);counts=Counter()
    for cls,owner,pid in keys:byowner[owner].append((cls,pid))
    for owner,items in sorted(byowner.items()):
        rel="Raft_Data/"+owner
        need(rel in plan["owners"] and zip2.fingerprint(root/rel)==(known[rel][1],known[rel][2]),"texture_owner_hash")
        env=UnityPy.load(str(root/rel));f=env.file
        for cls,pid in items:
            key=(cls,owner,pid);counts["source_class_"+str(cls)]+=1
            try:
                o=f.objects.get(pid);need(o is not None and int(o.type)==cls,"texture_source_class")
                t=o.read_typetree(check_read=False);stream=t["m_StreamData"]
                r,off,n=exp.provider_extent(stream["path"],stream["offset"],stream["size"],known)
                need(r in plan["providers"] and 0<n<=pixels.MAX_PAYLOAD,"texture_provider_extent")
            except (KeyError,ValueError,TypeError,AttributeError,OverflowError):
                counts["source_extent_unproved"]+=1;continue
            # Preserve only bounded decode metadata, not the original owner.
            rec=None;desc=None;tex=None
            if cls in (28,187):
                try:
                    rec=expanded.texture_record(t,"Texture2D" if cls==28 else "Texture2DArray",known)
                    need((rec["provider"],rec["offset"],rec["bytes"])==(r,off,n),"texture_chain_extent")
                    if cls==28:desc=(t["m_Width"],t["m_Height"],1,rec["mips"],rec["format"])
                    else:desc=(t["m_Width"],t["m_Height"],t["m_Depth"],rec["mips"],rec["format"])
                except (KeyError,ValueError,TypeError,AttributeError,OverflowError):
                    rec=None;desc=None
            if cls==28:
                try:tex=decoder_adapter(o.read())
                except (KeyError,ValueError,TypeError,AttributeError,OverflowError):pass
            semantic={k:t.get(k) for k in ("m_TextureFormat","m_ColorSpace","m_LightmapFormat")}
            rows[key]=dict(provider=r,offset=off,bytes=n,desc=desc,rec=rec,tex=tex,semantic=semantic)
            ranges[r].append((key,off,n));counts["source_declared_extent"]+=1;counts["source_declared_bytes"]+=n
            if rec is not None:counts["source_layout_exact"]+=1;counts["source_mip_layer_extents"]+=rec["mips"]*rec["layers"]
        del f,env
    need(len(rows)+counts["source_extent_unproved"]==len(keys),"texture_source_partition")
    need(sum(v["bytes"] for v in rows.values())<=MAX_TOTAL,"texture_spool_budget")
    return rows,ranges,counts

def observe_one(key,row,raw,path,meta,fid,kind,c):
    cls=key[0];desc=row["desc"];suffix=path.suffix.lower()
    if suffix==".png":
        c["png_targets"]+=1
        if cls==28:
            need(kind==3 and fid==2800000 and meta.count("\nTextureImporter:")==1,"texture_png_identity")
            need(row["tex"] is not None,"texture_decoder_unproved")
            before=pixels.decode_payload(row["tex"],raw);after=pixels.read_export_png(path)
            q=pixels.compare_pixels(before,after)
            c["png_tex2d_pixel_coordinates"]+=q["pixel_coordinates_compared"]
            c["png_tex2d_rgb_drift_pixels"]+=q["rgb_mismatch_pixels"];c["png_tex2d_alpha_drift_pixels"]+=q["alpha_mismatch_pixels"]
            result=closure.semantic_result(obs.semantic_observation(row["semantic"],before,after,q))
            return "png_tex2d_"+result
        if cls==187:
            need(desc is not None and kind in (2,3) and fid==18700000 and meta.count("\nTextureImporter:")==1,"texture_array_identity")
            a=dict(width=desc[0],height=desc[1],depth=desc[2],mipcount=desc[3],format_enum=desc[4])
            image=pixels.read_export_png(path);nr,nc=grid.geometry(a,image.size)
            q=grid.compare_cells(a,raw,image,nr,nc)
            c["array_top_layers_compared"]+=q["layers"];c["array_top_layers_exact"]+=q["top_layers_exact"]
            c["array_grid_meta_exact"]+=int(grid.fields(meta)==dict(textureShape=4,flipbookRows=nr,flipbookColumns=nc))
            return "png_array_top_layers_exact" if q["top_layers_exact"]==q["layers"] else "png_array_top_layers_drift"
        return "png_other_texture_class_unproved"
    if suffix in (".asset",".mat",".unity",".prefab") and cls in (28,187):
        c["native_targets"]+=1
        need(desc is not None,"texture_native_layout_unproved")
        root="Texture2D" if cls==28 else "Texture2DArray";data=strict_mapping(probe.document(path,fid,cls))
        need(set(data)=={root} and type(data[root]) is dict,"texture_native_document")
        if closure.native_payload(data[root],raw,desc):
            c["native_exact_mip_layer_extents"]+=row["rec"]["mips"]*row["rec"]["layers"]
            return "native_full_chain_exact"
        return "native_full_chain_drift"
    return "other_export_storage_unproved"

def audit(root,known,plan,project,tt,rt,mt,private):
    instance=tt.get("export_instance")
    need(type(instance) is str and gate.GUID.fullmatch(instance) and instance!=gate.ZERO and instance==rt.get("export_instance")==mt.get("export_instance"),"texture_instance")
    keys={tuple(x[1:]) for x in plan["direct_dependencies"] if x[0]=="texture"}
    need(len(keys)==507,"texture_scope")
    needed=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in needed),"texture_source_hash")
    rows,ranges,c=source_metadata(root,known,plan,keys)
    maps,bad,aliases=target_maps(((tt,{28,84,89,117,187}),),keys)
    kinds=trace_types(tt,keys,maps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases})
    states=Counter()
    states["source_extent_unproved"]+=len(keys)-len(rows)
    # Full provider hashes and selected source bytes are authenticated before
    # use, then each provider's private spool is destroyed after comparison.
    for rel,rs in sorted(ranges.items()):
        rec=known[rel]
        with tempfile.TemporaryDirectory(prefix="texture-spool-",dir=private) as tmp:
            files=spool_ranges(root/rel,(rec[1],rec[2]),rs,Path(tmp))
            for key,off,n in rs:
                c["authenticated_source_payloads"]+=1;c["authenticated_source_bytes"]+=n
                if key in bad:states["trace_unproved"]+=1;continue
                if key in aliases:states["trace_alias"]+=1;continue
                if key not in maps:states["trace_missing"]+=1;continue
                g,fid=maps[key]
                if g not in paths:states["export_file_missing"]+=1;continue
                try:
                    raw=pixels.bounded_snapshot(files[key],pixels.MAX_PAYLOAD)
                    need(len(raw)==n,"texture_spool_extent")
                    path,meta=paths[g]
                    state=observe_one(key,rows[key],raw,path,meta,fid,kinds[key],c)
                except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError,NotImplementedError,RuntimeError):
                    state="export_comparison_unproved"
                states[state]+=1
                if "raw" in locals():del raw
    need(sum(states.values())==507 and c["authenticated_source_payloads"]==len(rows),"texture_result_partition")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in needed),"texture_source_hash")
    return dict(status="OBSERVED_EXPANDED_TEXTURE_PAYLOAD_AUDIT",counts=dict(c),texture_states=dict(states),all_source_declared_extents_authenticated=c["authenticated_source_payloads"]==507,all_native_full_chains_exact=states["native_full_chain_exact"]==507,actual_imported_mips_sampler_gpu_verified=False,source_unchanged=True,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_spool_overlap_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"provider";raw=bytes(range(256))*10000;p.write_bytes(raw);d=Path(tmp)/"spool";d.mkdir()
            r=[("a",CHUNK-4,9),("b",CHUNK-1,4),("c",0,1)]
            out=spool_ranges(p,(len(raw),hashlib.sha256(raw).hexdigest()),r,d)
            self.assertEqual({k:v.read_bytes() for k,v in out.items()},{k:raw[o:o+n] for k,o,n in r})
    def test_spool_bad_hash_cleans(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"provider";p.write_bytes(b"abcd");d=Path(tmp)/"spool";d.mkdir()
            with self.assertRaises(ValueError):spool_ranges(p,(4,"0"*64),[("a",0,1)],d)
            self.assertEqual(list(d.iterdir()),[])
            with self.assertRaises(ValueError):spool_ranges(p,(4,hashlib.sha256(b"abcd").hexdigest()),[("a",3,2)],d)
    def test_trace_type_no_guess(self):
        k=(28,"a",1);g="a"*32
        tr=dict(objects=[dict(class_id=28,source=dict(owner="a",path_id=1),export=dict(file_id=2800000,guid=g,type=3))])
        self.assertEqual(trace_types(tr,{k},{k:(g,2800000)}),{k:3})
        with self.assertRaises(ValueError):trace_types(tr,{k},{k:(g,2800001)})
