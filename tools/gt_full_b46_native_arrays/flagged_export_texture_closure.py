"""Same-instance texture storage and pixel/payload fidelity for the exact 49 targets.
PNG top mip and native raw chain are distinct proof levels. Never infer missing
mips or importer behavior from PNG. All original identifiers and bytes stay private.
"""
import unittest
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

def need(ok,code):gate.need(ok,code)

def trace_types(trace,requested):
    tt,bad,_=gate.trace_index(trace,{28,187},requested)
    need(not bad and set(tt)==requested and len(set(tt.values()))==len(requested),"texture_export_trace_scope")
    kinds={}
    for row in trace["objects"]:
        cls=row.get("class_id")
        if cls not in (28,187):continue
        try:k=(cls,*gate.trace_source(row["source"]))
        except (ValueError,KeyError,TypeError):continue
        if k in requested:
            need(k not in kinds and gate.trace_target(row["export"])==tt[k],"texture_export_trace_scope")
            kinds[k]=row["export"]["type"]
    need(set(kinds)==requested,"texture_export_trace_scope")
    return tt,kinds

def native_payload(tree,raw,desc):
    # Only a typed explicit unstreamed native payload with the exact source
    # descriptor is admissible. PNG/importer identity is not a raw-chain proof.
    from scripts.gt_verify_original_mesh_export import hex_payload
    w,h,d,m,fmt=desc
    need(all(type(x) is int for x in desc),"texture_native_descriptor")
    if d==1 and "m_TextureFormat" in tree and "m_Depth" not in tree:
        observed=tuple(tree.get(k) for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
        need(observed==(w,h,m,fmt) and tree.get("m_ImageCount")==1 and tree.get("m_TextureDimension")==2,"texture_native_descriptor")
    else:
        observed=tuple(tree.get(k) for k in ("m_Width","m_Height","m_Depth","m_MipCount","m_Format"))
        need(observed==(w,h,d,m,fmt),"texture_native_descriptor")
    need(tree.get("m_MipsStripped",0)==0,"texture_native_descriptor")
    stream=tree.get("m_StreamData")
    need(type(stream) is dict and type(stream.get("offset")) is int and stream["offset"]==0 and type(stream.get("size")) is int and stream["size"]==0 and stream.get("path") in ("",None),"texture_native_stream_unproved")
    size=tree.get("image data")
    need(type(size) is int and size==len(raw),"texture_native_extent")
    export=hex_payload(tree.get("_typelessdata"))
    need(len(export)==len(raw),"texture_native_extent")
    return export==raw

def audit(root,plan,b02,project,known):
    import UnityPy
    from tools.gt_top_resource_closure import probe,texture_observation as obs
    from tools.gt_rank2_b46_array_grid import audit as grid
    from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as expanded
    from tools.gt_full_b46_native_arrays.flagged_remaining_draw_stage import verified_remaining_ranges
    from scripts.gt_particle108_local_texture_document import strict_mapping
    from scripts import gt_particle108_source_pixel_parity as pixels
    from scripts.gt_verify_original_mesh_export import source_byte_array
    keys={tuple(k) for k in plan["texture_targets"]}
    need(len(keys)==49,"texture_export_scope")
    grouped=defaultdict(set);rows={};ranges=defaultdict(list)
    for owner,pid in keys:grouped[owner].add(pid)
    for owner,pids in sorted(grouped.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        for pid in sorted(pids):
            o=env.file.objects.get(pid)
            need(o is not None and o.type.name in ("Texture2D","Texture2DArray"),"texture_export_source_class")
            key=(owner,pid);tree=o.read_typetree(check_read=False);kind=o.type.name
            rec=expanded.texture_record(tree,kind,known)
            if kind=="Texture2DArray":
                a,inline=expanded.arrays.source_record(tree,known)
                desc=(a["width"],a["height"],a["depth"],a["mips"],a["format"])
                cls=187;tex=None
            else:
                inline=source_byte_array(tree["image data"]);cls=28
                desc=(tree["m_Width"],tree["m_Height"],1,rec["mips"],rec["format"])
                tex=o.read()
            if rec["provider"]:
                rel=rec["provider"];need(rel in plan["providers"] and rel in known,"texture_export_provider")
                ranges[rel].append((key,rec["offset"],rec["bytes"]))
            rows[key]=(cls,desc,rec,inline,tex)
        del env
    need(len(rows)==49 and sum(x[0]==28 for x in rows.values())==48 and sum(x[2]["bytes"] for x in rows.values())==128102208 and sum(x[2]["mips"]*x[2]["layers"] for x in rows.values())==566,"texture_export_source_population")
    captures={}
    for rel,rs in ranges.items():
        rec=known[rel]
        captures.update(verified_remaining_ranges(root/rel,(rec[1],rec[2]),rs))
    requested={(v[0],*k) for k,v in rows.items()}
    traced,kinds=trace_types(b02,requested)
    paths=probe.file_index(project,{v[0] for v in traced.values()})
    c=Counter()
    for key,(cls,desc,rec,inline,tex) in sorted(rows.items()):
        raw=bytes(captures.pop(key)) if key in captures else inline
        need(len(raw)==rec["bytes"],"texture_export_source_extent")
        c["source_payload_bytes"]+=len(raw);c["source_mip_layer_extents"]+=rec["mips"]*rec["layers"]
        tk=(cls,*key);guid,fid=traced[tk];kind=kinds[tk]
        try:
            path,meta=paths[guid]
            suffix=path.suffix.lower()
            if suffix==".png":
                c["png_targets"]+=1
                if cls==28:
                    need(kind==3 and fid==2800000 and meta.count("\nTextureImporter:")==1,"texture_png_importer_identity")
                    c["texture2d_importer_identity"]+=1
                    before=pixels.decode_payload(tex,raw);after=pixels.read_export_png(path)
                    q=pixels.compare_pixels(before,after)
                    c["texture2d_pixel_coordinates"]+=q["pixel_coordinates_compared"]
                    c["texture2d_rgb_mismatch_pixels"]+=q["rgb_mismatch_pixels"]
                    c["texture2d_alpha_mismatch_pixels"]+=q["alpha_mismatch_pixels"]
                    c["texture2d_top_mip_exact" if q["rgba8_samples_equal"] else "texture2d_top_mip_drift"]+=1
                    c["png_top_mip_only_targets"]+=1
                else:
                    need(fid==18700000 and kind in (2,3),"texture_array_importer_identity")
                    a=dict(width=desc[0],height=desc[1],depth=desc[2],mipcount=desc[3],format_enum=desc[4])
                    after=pixels.read_export_png(path)
                    rows_n,cols=grid.geometry(a,after.size)
                    q=grid.compare_cells(a,raw,after,rows_n,cols)
                    c["array_top_layers_compared"]+=q["layers"]
                    c["array_top_layers_exact"]+=q["top_layers_exact"]
                    c["array_top_layers_orientation_only_exact"]+=q["wrong_orientation_exact"]
                    c["array_top_layers_reverse_order_exact"]+=q["reversed_layers_exact"]
                    c["array_top_mip_exact" if q["top_layers_exact"]==q["layers"] else "array_top_mip_drift"]+=1
                    try:
                        f=grid.fields(meta)
                        c["array_importer_grid_exact" if (f["flipbookRows"],f["flipbookColumns"])==(rows_n,cols) else "array_importer_grid_drift"]+=1
                    except ValueError:c["array_importer_grid_unproved"]+=1
                    c["png_top_mip_only_targets"]+=1
            elif suffix in (".asset",".mat",".unity",".prefab"):
                c["native_targets"]+=1
                root_name="Texture2D" if cls==28 else "Texture2DArray"
                data=strict_mapping(probe.document(path,fid,cls))
                need(set(data)=={root_name} and type(data[root_name]) is dict,"texture_native_root")
                c["native_typed_documents"]+=1
                exact=native_payload(data[root_name],raw,desc)
                c["native_full_chain_exact" if exact else "native_full_chain_drift"]+=1
                if exact:c["native_exact_mip_layer_extents"]+=rec["mips"]*rec["layers"]
            else:c["other_export_storage"]+=1
        except (KeyError,TypeError,ValueError,OverflowError,OSError,AttributeError,NotImplementedError,RuntimeError):
            c["texture_export_comparison_unproved"]+=1
    need(c["source_payload_bytes"]==128102208 and c["source_mip_layer_extents"]==566 and not captures,"texture_export_source_population")
    full=c["native_full_chain_exact"]==49 and c["native_exact_mip_layer_extents"]==566
    return dict(actual_export_texture_closure_observed=True,texture_closure_counts=dict(c),all_actual_export_texture_raw_chains_exact=full,actual_texture_payload_verified=full,actual_texture_native_document_class_verified=c["native_typed_documents"]==49,actual_imported_sampler_or_gpu_verified=False)

class Controls(unittest.TestCase):
    def test_native_exact_and_drift(self):
        raw=b"\x01\x02";d=(1,1,1,1,10)
        tree=dict(m_Width=1,m_Height=1,m_MipCount=1,m_TextureFormat=10,m_ImageCount=1,m_TextureDimension=2,m_StreamData=dict(offset=0,size=0,path=""),**{"image data":2,"_typelessdata":"0102"})
        self.assertTrue(native_payload(tree,raw,d))
        tree["_typelessdata"]="0103";self.assertFalse(native_payload(tree,raw,d))
        tree["m_MipCount"]=2
        with self.assertRaises(ValueError):native_payload(tree,raw,d)
    def test_native_stream_and_extent_fail_closed(self):
        d=(1,1,2,1,100);t=dict(m_Width=1,m_Height=1,m_Depth=2,m_MipCount=1,m_Format=100,m_StreamData=dict(offset=0,size=0,path=""),**{"image data":2,"_typelessdata":"0102"})
        self.assertTrue(native_payload(t,b"\x01\x02",d))
        t["m_StreamData"]["size"]=1
        with self.assertRaises(ValueError):native_payload(t,b"\x01\x02",d)
    def test_trace_kind(self):
        row=dict(class_id=28,source=dict(owner="a",path_id=1),export=dict(guid="1"*32,file_id=2800000,type=3))
        t=dict(schema_version=1,objects=[row])
        _,k=trace_types(t,{(28,"a",1)})
        self.assertEqual(k,{(28,"a",1):3})
        with self.assertRaises(ValueError):trace_types(t,{(187,"a",1)})
