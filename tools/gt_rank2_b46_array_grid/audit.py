"""Correct only source-proven class187 flipbook grid metadata in a disposable B export.
Exact source PPtr and pixel orientation, original GUID/fileID, strict B46 and rollback.
No guessed slices, format substitutions, or production asset writes.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from PIL import ImageOps
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_bc3_array_layout as bc3
from scripts import gt_compare_original_bc3_to_flipbook_pixels as layout
from scripts import b45_install_original_blur as atomic
from tools.gt_top_resource_closure import texture_observation as obs,prestage
from tools.gt_rank2_b46_provider_export import audit as prior

old=prior.old
need=old.need
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-provider-export-actual-47310443882.json")
MAX_ARRAY=32*1024**2
GUARD_CODES={"missing_texture_guid","reference_target_not_verified_texture","oversized_asset","large_native_texture2d_document",
    "missing_serialized_texture_headers","malformed_serialized_texture_header","invalid_serialized_texture_object_id",
    "duplicate_serialized_texture_object_id","invalid_utf8","missing_material_meta","invalid_saved_properties",
    "missing_or_duplicate_texenv","invalid_external_texture_type","duplicate_or_reserved_meta_guid","orphan_asset_meta"}

def guard(project):
    try:return "PASS",old.reg.audit(project)
    except old.reg.GuardError as e:return str(e) if str(e) in GUARD_CODES else "other_strict_guard_failure",None

def fields(meta):
    need(len(re.findall(r"(?m)^TextureImporter:[ \t]*$",meta))==1,"array_importer")
    result={}
    for k in ("textureShape","flipbookRows","flipbookColumns"):
        hits=re.findall(r"(?m)^[ \t]+"+k+r":[ \t]*(\d+)[ \t]*$",meta)
        need(len(hits)==1,"array_grid_field")
        result[k]=int(hits[0])
    need(result["textureShape"]==4,"array_shape")
    return result

def geometry(source,png_size):
    w,h,d=(source[k] for k in ("width","height","depth"))
    aw,ah=png_size
    need(w>0 and h>0 and 0<d<=2048 and aw%w==ah%h==0,"source_grid_geometry")
    rows,cols=ah//h,aw//w
    need(rows>0 and cols>0 and rows*cols==d,"source_grid_incomplete")
    return rows,cols

def repair_bytes(raw,guid,rows,cols):
    need(type(raw) is bytes and 0<len(raw)<=old.reg.TEXT_LIMIT,"meta_extent")
    need(re.findall(rb"(?m)^guid: ([0-9a-f]{32})\r?$",raw)==[guid.encode()],"meta_guid")
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    f=fields(text)
    need(0<rows and 0<cols and rows*cols<=2048,"grid_extent")
    result=raw
    for k,n in (("flipbookRows",rows),("flipbookColumns",cols)):
        need(f[k] in (0,n),"nonzero_inconsistent_grid")
        m=list(re.finditer(rb"(?m)^[ \t]+"+k.encode()+rb":[ \t]*(\d+)[ \t]*\r?$",result))
        need(len(m)==1,"grid_field")
        lo,hi=m[0].span(1)
        if f[k]!=n:result=result[:lo]+str(n).encode()+result[hi:]
    need(result!=raw,"no_grid_change")
    after=fields(result.decode("utf-8-sig").replace("\r\n","\n"))
    need(after==dict(textureShape=4,flipbookRows=rows,flipbookColumns=cols),"grid_postcondition")
    return result

def source_payload(a,src,key):
    obj=src.obj(key,"Texture2DArray")
    tree=obj.read_typetree(check_read=False);source=obs.array_source(tree)
    w,h,d,n=(source[k] for k in ("width","height","depth","mipcount"))
    fmt=source["format_enum"]
    expected=bc3.array_payload_bytes(w,h,d,n,fmt)
    need(0<expected<=MAX_ARRAY and w*h*d<=pixels.MAX_PIXELS,"array_payload_budget")
    raw=tree.get("m_ImageData",tree.get("image data"))
    if raw is None:raw=b""
    need(isinstance(raw,(list,tuple,bytes,bytearray)) and len(raw)<=MAX_ARRAY,"array_inline_shape")
    inline=bytes(raw)
    if "m_ImageData" in tree and "image data" in tree:
        need(bytes(tree["m_ImageData"])==bytes(tree["image data"]),"array_inline_alias")
    stream=tree.get("m_StreamData")
    need(isinstance(stream,dict),"array_stream_descriptor")
    name=prestage.stream_name(stream.get("path"),stream.get("offset"),stream.get("size"))
    if name is None:
        need(len(inline)==expected,"array_inline_extent")
        return source,inline
    rec=src.records.get(prestage.exact_rel(name))
    need(not inline and rec is not None and stream["size"]==expected and stream["offset"]+expected<=rec[1],"array_stream_extent")
    path=a.original/prestage.exact_rel(name)
    need(path.is_file(),"array_provider_not_staged")
    return source,pixels.verified_range(path,(rec[1],rec[2]),stream["offset"],expected)

def compare_cells(source,raw,atlas,rows,cols):
    w,h,d,n=(source[k] for k in ("width","height","depth","mipcount"))
    need(atlas.size==(w*cols,h*rows) and rows*cols==d,"array_atlas_extent")
    cursor=0;exact=0;wrong_orientation=0;wrong_order=0
    for layer in range(d):
        for mip in range(n):
            off,size=layout.mip_range(w,h,d,n,layer,mip,"slice_major")
            need(off==cursor and off+size<=len(raw),"array_mip_extent")
            cursor+=size
        off,size=layout.mip_range(w,h,d,n,layer,0,"slice_major")
        decoded=layout.dds_bc3(raw[off:off+size],w,h)
        flipped=ImageOps.flip(decoded)
        def tile(i):
            x=(i%cols)*w;y=(i//cols)*h
            return atlas.crop((x,y,x+w,y+h)).convert("RGBA").tobytes()
        target=tile(layer)
        exact+=flipped.tobytes()==target
        wrong_orientation+=decoded.tobytes()==target
        wrong_order+=flipped.tobytes()==tile(d-1-layer)
    need(cursor==len(raw),"array_payload_extent")
    return dict(layers=d,top_layers_exact=exact,wrong_orientation_exact=wrong_orientation,
        reversed_layers_exact=wrong_order,byte_extents=d*n)

def array_targets(a,packet,w,b,src):
    ptr,guid,mats=old.trace_indexes(w,b)
    meta=prior.registry(a.project)
    reverse=defaultdict(list)
    for group in mats.values():
        for m in group:reverse[old.row_source(m)].append(m)
    rows=[tuple(r) for r in packet["slots"] if r[3]==187]
    need(len(rows)==len({r[4:] for r in rows})==4,"array_source_population")
    result=[];cache={}
    for row in rows:
        mo,mid,prop,cls,to,tid=row
        need(prior.check_b_slot(row,src,a.project,meta,ptr,guid,mats,reverse,cache,{})=="target_type_unresolved","prior_array_state")
        m=reverse[(mo,mid)];need(len(m)==1,"material_trace")
        fid,g,_=old.row_pointer(m[0]);p=meta[g][0]
        docs=old.material_slots(a.project,p.relative_to(a.project).as_posix())
        d=[d for d in docs if d[:2]==(fid,g)];need(len(d)==1,"material_document")
        i=[i for i,(name,_) in enumerate(d[0][2]) if name==prop];need(len(i)==1,"array_property")
        pointer=d[0][2][i[0]][1][0]
        label,t=old.category(pointer,ptr,guid)
        need(t is not None and t["class_id"]==187 and old.row_source(t)==(to,tid)
            and old.prove_slot(src,mats,d[0],i[0],t,pointer),"array_source_identity")
        entry=meta[pointer[1]]
        need(not entry[2],"array_folder")
        result.append((row,pointer,entry[0],entry[1]))
    need(len({r[1] for r in result})==4,"array_export_alias")
    return result,ptr,guid,mats,reverse

def run(a,out):
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47310443882 and h["conclusion"]=="success" and o["all_texture2d_slots_restored"]
         and o["after_missing"]["missing_slots"]==0 and o["source_slot_results_by_class"]==[
         {"class_id":28,"counts":{"exact_source_slot_resolved":559}},{"class_id":187,"counts":{"target_type_unresolved":4}}],"prior_receipt")
    verified=old.load(a.verified)
    need(verified["status"]=="OBSERVED_B46_EXACT_PROVIDER_REEXPORT" and verified["all_texture2d_slots_restored"]
         and verified["source_slot_results_by_class"]==o["source_slot_results_by_class"],"current_B_receipt")
    packet=old.load(a.packet);need(packet["run"]==a.run,"packet_run")
    records=zip2.manifest(a.manifest.parent);need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_before")
    w,b=old.load(a.w1),old.load(a.b02);need(w["export_instance"]!=packet["export_instance"],"new_export")
    src=old.probe.Source(a);need(src.records==records,"manifest_drift")
    out["phase"]="array_source_join"
    entries,ptr,guid,mats,reverse=array_targets(a,packet,w,b,src)
    before_status,_=guard(a.project);need(before_status!="PASS","baseline_guard")
    need(not old.census.census(a.project,set()),"missing_guid_regression")
    out["before_b46"]=before_status
    planned=[];categories=Counter();metrics=Counter();seen=set()
    out["phase"]="array_payload_and_grid"
    for row,pointer,path,meta in entries:
        phase="unsupported_target_storage"
        try:
            fid,g,kind=pointer
            need(fid==18700000 and kind in (2,3) and path.suffix.lower()==".png","array_pointer_storage")
            phase="source_payload_unproven"
            source,raw=source_payload(a,src,row[4:])
            phase="grid_geometry_unproven"
            atlas=pixels.read_export_png(path)
            rows,cols=geometry(source,atlas.size)
            phase="source_pixel_mismatch"
            result=compare_cells(source,raw,atlas,rows,cols)
            need(result["top_layers_exact"]==result["layers"],"array_top_pixels")
            # Require order and vertical orientation discrimination when possible.
            # A constant or symmetric source remains unadmitted, not fabricated.
            need(result["wrong_orientation_exact"]<result["layers"] and
                 (result["layers"]==1 or result["reversed_layers_exact"]<result["layers"]),"array_order_or_orientation_ambiguous")
            phase="grid_metadata_unproven"
            mp=path.with_name(path.name+".meta")
            original=mp.read_bytes()
            need(mp not in seen and original.decode("utf-8-sig").replace("\r\n","\n")==meta,"array_meta_snapshot")
            patched=repair_bytes(original,g,rows,cols)
            pin=zip2.fingerprint(path)
            planned.append((row,pointer,path,mp,original,patched,pin))
            seen.add(mp);categories["source_grid_repair_admitted"]+=1
            metrics["layers_exact"]+=result["layers"];metrics["mip_byte_extents"]+=result["byte_extents"]
            metrics["source_payload_bytes"]+=len(raw)
        except Exception:categories[phase]+=1
    out.update(array_categories=dict(categories),**dict(metrics),admitted_array_targets=len(planned))
    out["phase"]="private_grid_transaction"
    applied=[]
    try:
        for row,pointer,path,mp,original,patched,pin in planned:
            need(mp.read_bytes()==original,"meta_changed")
            atomic._atomic_replace_bytes(mp,patched,".gt-b46-array-grid-")
            applied.append((mp,original))
            need(mp.read_bytes()==patched and zip2.fingerprint(path)==pin,"array_mutation")
            need(old.reg.is_texture(path,old.reg.read(mp),pointer[0]),"strict_target_rejected")
        corrected=prior.registry(a.project)
        exact=0
        for row,_,_,_ in entries:
            exact+=prior.check_b_slot(row,src,a.project,corrected,ptr,guid,mats,reverse,{}, {})=="exact_source_slot_resolved"
        state,result=guard(a.project)
        out.update(exact_array_slots_resolved=exact,after_b46=state,full_export_b46_pass=state=="PASS",
            no_missing_guids_after=not old.census.census(a.project,set()))
        if result:out["b46_resolved_slots"]=result["resolved_local_texture_refs"]
    finally:
        for mp,original in reversed(applied):
            atomic._atomic_replace_bytes(mp,original,".gt-b46-array-rollback-")
        need(all(mp.read_bytes()==original and zip2.fingerprint(path)==pin for _,_,path,mp,original,patched,pin in planned),"array_rollback")
        need(guard(a.project)[0]==before_status,"guard_rollback")
    need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_after")
    out.update(status="OBSERVED_B46_ARRAY_GRID_TRANSACTION",phase="complete",source_unchanged=True,
        original_array_png_and_meta_restored=True,rollback_verified=True)

class Controls(unittest.TestCase):
    def meta(self,r=0,c=0):
        return ("fileFormatVersion: 2\nguid: "+"a"*32+"\nTextureImporter:\n  textureShape: 4\n  flipbookRows: "+str(r)+"\n  flipbookColumns: "+str(c)+"\n").encode()
    def test_repair(self):
        raw=self.meta();after=repair_bytes(raw,"a"*32,4,1)
        self.assertEqual(after,self.meta(4,1))
    def test_nonzero_wrong(self):
        with self.assertRaises(ValueError):repair_bytes(self.meta(2,0),"a"*32,4,1)
    def test_guid(self):
        with self.assertRaises(ValueError):repair_bytes(self.meta(),"b"*32,4,1)
    def test_duplicate(self):
        with self.assertRaises(ValueError):repair_bytes(self.meta()+b"  flipbookRows: 0\n","a"*32,4,1)
    def test_geometry(self):
        self.assertEqual(geometry(dict(width=4,height=4,depth=2),(4,8)),(2,1))
        with self.assertRaises(ValueError):geometry(dict(width=4,height=4,depth=2),(4,4))
    def test_no_change(self):
        with self.assertRaises(ValueError):repair_bytes(self.meta(4,1),"a"*32,4,1)
    def test_multiple_digits(self):
        self.assertEqual(repair_bytes(self.meta(),"a"*32,12,1),self.meta(12,1))
    def test_bc3_cells(self):
        from PIL import Image
        source=dict(width=4,height=4,depth=2,mipcount=1)
        raw=bytes(32);tile=ImageOps.flip(layout.dds_bc3(raw[:16],4,4))
        atlas=Image.new("RGBA",(4,8));atlas.paste(tile,(0,0));atlas.paste(tile,(0,4))
        r=compare_cells(source,raw,atlas,2,1)
        self.assertEqual((r["top_layers_exact"],r["byte_extents"]),(2,2))
        self.assertEqual(r["reversed_layers_exact"],2)

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","packet","verified","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_ARRAY_GRID_TRANSACTION",phase="start",production=False,device=False,XAPK=False,
        unity=False,guard_relaxed=False,full_export_b46_pass=False,original_identifiers_exported=False,original_payload_exported=False,
        native_mip_install_verified=False,lower_mip_pixel_parity_verified=False)
    try:
        with (a.out.parent/"gt-b46-array-grid-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_ARRAY_GRID "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_B46_ARRAY_GRID_TRANSACTION" else 2
if __name__=="__main__":raise SystemExit(main())
