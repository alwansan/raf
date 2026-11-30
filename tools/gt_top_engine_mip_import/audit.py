"""Same-export three-route mip diagnostic. Raw source compressed chain versus
actual PNG/TextureImporter in isolated Unity/Vulkan. All original identities,
bytes, expected values and readbacks stay runner-private. No game or player.
"""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json,math,struct
from pathlib import Path
from tools.gt_top_engine_cohort_payload import mip_census as mip

STATUS="OBSERVED_SELECTED_NATIVE_PNG_MIP_READBACK"
TRANSACTION_STATUS="OBSERVED_SAVED_NATIVE_TEXTURE2D_REVERSIBLE_TRANSACTION"
LINK_STATUS="OBSERVED_SAVED_NATIVE_TEXTURE2D_AND_EXACT_MATERIAL_PPTR_TRANSACTION"
CLASSES=("bc1_color","bc3_color","bc3_normal")
LIMIT=4096
AUTHORED_SAMPLER=dict(filter_mode=0,aniso=1,mip_bias_bits=0,wrap_u=1,wrap_v=1,wrap_w=1)
STORAGE_FIELDS=("saved_persistent","saved_main_asset","saved_main_type_texture2d","saved_main_object_exact","saved_path_exact")
TRANSACTION_FIELDS=("readable","source_sampler_exact","png_restored","meta_restored","native_removed","restored_identity","source_guid_only_one_path","delete_returned_true","png_files_absent","existing_png_guid_absent","png_object_absent","existing_native_guid_absent_after_rollback")
SAMPLER_FIELDS=tuple(AUTHORED_SAMPLER)
FAILURE_REASONS=frozenset(("native_transaction_identity","native_transaction_descriptor","native_transaction_gate","native_storage_identity","native_sampler_bits","deleted_guid_lookup","native_transaction_level_population","native_transaction_level_identity","saved_native_source_oracle","saved_native_gpu_drift","rollback_imported_gpu_drift","native_transaction_nonvacuous","transaction_sample_population","transaction_nonfinite_sample","readback_population","nonfinite_or_out_of_range_read","comparison_population","nonfinite_comparison","authored_lifecycle_fixture","authored_lifecycle_identity","authored_lifecycle_oracle","authored_lifecycle_samples","native_identity","level_population","level_identity","editor_receipt","calibration_population","calibration_oracle","route_population","imported_identity","no_accepted_lower_comparison","original_png_meta_not_restored","native_transaction_population","editor_receipt_guard_unproved","run_identity","private_input_missing","editor_guard_missing","editor_guard_run_mismatch","editor_receipt_missing"))
class Failure(ValueError):pass
def need(ok,reason):
    if not ok:raise Failure(reason)
def digest(b):return sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+"\n")
def route(fmt,usage,color):
    if type(fmt) is not int or type(usage) is not int or type(color) is not int or color not in (0,1):return None
    return {(10,0):"bc1_color",(12,0):"bc3_color",(12,3):"bc3_normal"}.get((fmt,usage)) if usage!=3 or color==0 else None
def coords(w,h):
    def lane(n):return list(range(n)) if n<=8 else sorted({i*(n-1)//7 for i in range(8)})
    return [(x,y) for y in lane(h) for x in lane(w)]
def decode(raw,w,h,fmt):
    from PIL import Image
    need(len(raw)==mip.layout(w,h,1,fmt)[0][3],"decode_extent")
    code=mip.FORMATS[fmt][1]
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,h,w,len(raw),0,1)+bytes(44)
        +struct.pack("<8I",32,4,int.from_bytes(code,"little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0))
    need(len(header)==128,"dds_header_extent")
    with Image.open(BytesIO(header+raw)) as im:
        rgba=im.convert("RGBA")
        need(rgba.size==(w,h),"decoded_mip_geometry")
        return rgba.copy()
def reference(raw,w,h,n,fmt):
    rows=mip.layout(w,h,n,fmt);need(len(raw)==sum(r[3] for r in rows),"source_chain_extent")
    out=[]
    for i,(mw,mh,off,size) in enumerate(rows):
        image=decode(raw[off:off+size],mw,mh,fmt);points=coords(mw,mh)
        out.append(dict(level=i,width=mw,height=mh,points=[dict(x=x,y=y) for x,y in points],
                        expected=[v for p in points for v in image.getpixel(p)]))
    return out
def calibration(fmt,srgb):
    # Each raw block has a distinct color/alpha and the lower mips differ.
    # The expected values come from the independent single-level DDS reader.
    raw=bytearray()
    for level,(w,h,_,size) in enumerate(mip.layout(8,8,4,fmt)):
        for i in range(((w+3)//4)*((h+3)//4)):
            c=(0xf800,0x07e0,0x001f,0x8410,0xffe0,0x7bef,0xf81f)[(i+3*level)%7]
            if fmt==12:raw.extend(bytes([31+17*i+29*level,0])+bytes(6))
            raw.extend(struct.pack("<HHI",c,0,0))
    return bytes(raw),dict(label="calibration",format=fmt,srgb=srgb,width=8,height=8,mips=4,
                            levels=reference(bytes(raw),8,8,4,fmt))
def raw_match(values,expected,srgb,tolerance=3/255):
    need(len(values)==len(expected)>0 and len(values)%4==0,"readback_population")
    bad=[0]*4
    for j,(v,x) in enumerate(zip(values,expected)):
        need(type(v) in (float,int) and math.isfinite(v) and -1e-5<=v<=1.00001,"nonfinite_or_out_of_range_read")
        if srgb and j%4!=3:v=12.92*v if v<=.0031308 else 1.055*max(v,0)**(1/2.4)-.055
        if abs(v-x/255)>tolerance:bad[j%4]+=1
    return bad
def diff(a,b,tolerance=3/255):
    need(len(a)==len(b)>0 and len(a)%4==0,"comparison_population")
    need(all(type(x) in (int,float) and math.isfinite(x) for x in [*a,*b]),"nonfinite_comparison")
    channels=[0]*4;pixels=0
    for i in range(0,len(a),4):
        d=[abs(a[i+c]-b[i+c])>tolerance for c in range(4)]
        pixels+=any(d)
        for c in range(4):channels[c]+=d[c]
    return pixels,channels
def prior():
    p=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46361422211.json").read_text())
    need(p["run"]==46361422211 and p["head"]=="8b659308fb2bd1daff3aa7d0b78cae224ac13721" and p["artifact_digest_independently_verified"] is True
        and p["all_source_chain_byte_extents_verified"] is True and p["source_texture2d"]==124
        and p["metrics"]["decoded_lower_mips"]==1254 and p["export_lower_mip_equivalence_verified"] is False,"prior_mip_receipt")
def transaction_prior():
    p=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46364675109.json").read_text())
    need(p["run"]==46364675109 and p["head"]=="8402f9a5311655d81da213c2b553fad639be1277"
         and p["artifact_digest_independently_verified"] is True and p["exact_source_native_raw_and_oracle_routes"]==3
         and p["lower_sample_pixels"]==1215 and p["lower_different_pixels"]==647
         and p["top_different_pixels"]==0 and p["white_mesh_repair_verified"] is False,"prior_import_difference_receipt")

def signed_binary32_transport(bits):
    need(type(bits) is int and 0<=bits<2**32,"source_sampler_bias_bits")
    return bits if bits<2**31 else bits-2**32

def source_sampler(tree):
    from scripts.gt_native_texture_route_sampler import proof
    values=proof(tree).values
    # The existing typed sampler proof uses binary32 bits for mip bias.
    return dict(filter_mode=values[0],aniso=values[1],mip_bias_bits=signed_binary32_transport(values[2]),
                wrap_u=values[3],wrap_v=values[4],wrap_w=values[5])

def saved_native_prior():
    p=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46370838625.json").read_text())
    need(p["run"]==46370838625 and p["head"]=="5e536d3b8f54db31b1ff35f952ddbe78f1fcd1db" and p["artifact_digest_independently_verified"] is True and
         p["status"]==TRANSACTION_STATUS and p["all_four_native_transactions_accepted"] is True and
         p["source_mip_levels"]==30 and p["source_native_gpu_exact_samples"]==1407 and
         p["lower_before_different_pixels"]==647 and p["lower_after_different_pixels"]==0 and
         p["original_material_pointer_conversion_verified"] is False,"prior_saved_native_receipt")

def patch_texture_pointer(raw,guid,file_id):
    import re
    need(type(raw) is bytes and type(guid) is str and re.fullmatch("[0-9a-f]{32}",guid) is not None and file_id==2800000,
         "material_pointer_input")
    pattern=rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: "+guid.encode()+rb", type: )3(\}[ \t]*\r?)$"
    fixed,n=re.subn(pattern,lambda m:m[1]+b"2"+m[2],raw)
    need(n==1 and len(fixed)==len(raw) and sum(x!=y for x,y in zip(raw,fixed,strict=True))==1,"material_pointer_byte")
    return fixed

def stage_material_links(a,cfg,source,selected,weights,mats,trace,sg):
    # Original material and dummy shader from this very export instance.
    # The dummy is only the original serialized binding context, NOT an
    # original shader implementation or a render proof.
    from tools.gt_top_resource_closure import probe as resources
    from tools.gt_top_engine_projected_cohort import audit as cohort
    from scripts.gt_particle108_local_texture_document import strict_mapping
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    idx=resources.file_index(a.project,{g for g,_ in mats.values()}|{sg[0]})
    def put(name,data):
        p=a.private/name
        if p.exists():need(p.read_bytes()==data,"material_blob_alias")
        else:p.write_bytes(data)
    def blob(path,prefix,asset_path,guid,fid):
        raw=path.read_bytes();meta=path.with_name(path.name+".meta").read_bytes()
        need(len(raw)>0 and len(raw)<=16*1024*1024 and 0<len(meta)<=256*1024,"material_blob_extent")
        put(prefix+".bytes",raw);put(prefix+".meta.bytes",meta)
        return dict(asset_path=asset_path,blob=prefix+".bytes",meta_blob=prefix+".meta.bytes",sha256=digest(raw),meta_sha256=digest(meta),guid=guid,file_id=fid)
    sp=idx[sg[0]][0]
    need(sp.suffix.lower()==".shader" and b"DummyShaderTextExporter" in sp.read_bytes(),"exported_dummy_shader_identity")
    cfg["link_shader"]=blob(sp,"link-shader","Assets/GTLink/Shader/"+sp.name,sg[0],sg[1])
    linked_materials={}
    for item in cfg["items"]:
        label=item["label"];key,_,exp=selected[label]
        need(len(weights[(key,28)])==1,"selected_unique_material_owner")
        matkey=next(iter(weights[(key,28)]));dest=mats[matkey];path=idx[dest[0]][0]
        need(path.suffix.lower()==".mat" and dest[1]==2100000,"selected_material_native_id")
        original=source.obj(matkey,"Material").read_typetree(check_read=False)
        before=normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
        body=resources.document(path,dest[1],21)
        actual=strict_mapping(body)["Material"]
        after=normalize_texenvs(actual["m_SavedProperties"]["m_TexEnvs"],exported=True)
        matched=[]
        for name in before:
            status,edge=cohort.slot(before[name],after[name],matkey[0],dest[0],source,trace)
            need(status in ("null_exact","typed_exact"),"selected_material_source_edge")
            if edge is not None and edge[0]==key and edge[3]==28:
                need(edge[1]==exp and edge[2]==3 and after[name][0]==(item["file_id"],item["guid"],3),"selected_material_pointer")
                matched.append(name)
        need(len(matched)==1 and before[matched[0]][1] is not None,"selected_material_slot_population")
        name=matched[0];raw=path.read_bytes();fixed=patch_texture_pointer(raw,item["guid"],item["file_id"])
        # Exact source/serialized UV and property identity already proved;
        # one changed ASCII byte means every other material byte is retained.
        n=linked_materials.setdefault(dest,len(linked_materials))
        m=blob(path,"link-mat"+str(n),"Assets/GTLink/Materials/"+str(n)+".mat",dest[0],dest[1])
        fixed_name="link-fixed-"+label+".bytes";put(fixed_name,fixed)
        item["material_link_enabled"]=True
        item["material_link"]=dict(m,property_name=name,uv_bits=[signed_binary32_transport(struct.unpack("<I",struct.pack("<f",x))[0]) for x in before[name][1]],
            fixed_blob=fixed_name,fixed_sha256=digest(fixed),shader_guid=sg[0],shader_file_id=sg[1])
    need(len(linked_materials) in (1,2,3),"material_link_population")
    return len(linked_materials)

def stage(a,out):
    from tools.gt_top_engine_cohort_payload import audit as payload
    from tools.gt_top_engine_projected_cohort import audit as cohort
    from tools.gt_top_engine_export_transaction import audit as tx
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_resource_closure import probe as resources,prestage
    from scripts import gt_particle108_source_pixel_parity as pixels
    prior();transaction_prior();saved_native_prior();payload.history()
    need(not a.unity_project.exists() and not a.private.exists(),"fresh_private_stage")
    plan=json.loads(a.plan.read_text());rp=json.loads(a.resource_plan.read_text());shader=tuple(plan["shader"])
    source,objects,weights,freq=payload.source_population(a,shader)
    need(rp["schema"]==1 and tuple(rp["shader"])==shader and len(rp["items"])==125
        and {(tuple(x["key"]),x["cls"]) for x in rp["items"]}==set(objects.items()),"prepared_population")
    w,b,r=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    need(w["schema_version"]==b["schema_version"]==r["schema_version"]==1 and graph.GUID.fullmatch(w["export_instance"])
        and w["export_instance"]==b["export_instance"]==r["export_instance"],"same_export_instance")
    mt=graph.trace_map(w,{21,48});rr=graph.trace_map(r,{23,33,43});trace=graph.trace_map(b,set(prestage.TYPES.values()))
    sg=graph.native_key(mt[(48,*shader)])
    need(sg[1]==4800000 and mt[(48,*shader)][2]=="3","shader_trace")
    candidates,_=graph.source_candidates(a.original,shader,mt,rr)
    graphs,mats,_=tx.exact_graphs(a.project,candidates,sg[0])
    safe,resource_hashes=cohort.census(a,candidates,graphs,mats,b)
    need(safe["all_cohort_material_values_exact"] and safe["all_cohort_saved_texenv_edges_exact"]
        and safe["unique_typed_texture_edge_identities"]==125 and safe["source_texture_target_alias_conflicts"]==0
        and safe["physical_target_classifications"]=={"array_grid_incomplete":1,"texture2d_importer_identity":124},"cohort_join")
    mat_hashes=tx.file_snapshot(a.project,graphs)
    choices={};counts=Counter()
    for key,cls in sorted(objects.items()):
        if cls!=28:continue
        t=source.obj(key,"Texture2D").read_typetree(check_read=False)
        label=route(t.get("m_TextureFormat"),t.get("m_LightmapFormat"),t.get("m_ColorSpace"))
        if label is None:continue
        width,height,n=t["m_Width"],t["m_Height"],t["m_MipCount"]
        if n<2 or max(width,height)>LIMIT:continue
        counts[label]+=1
        rank=(width*height,key)
        if label not in choices or rank<choices[label][0]:choices[label]=(rank,key,t)
    need(set(choices)==set(CLASSES),"three_route_population")
    out.update(phase="stage_selected_exact_resources",eligible_route_population=dict(counts),exact_graphs=855,exact_materials=41)
    selected={}
    for label,(_,key,t) in choices.items():
        ptr=trace[(28,*key)];exp=graph.native_key(ptr)
        need(exp[1]==2800000 and ptr[2]=="3","source_export_texture_anchor")
        selected[label]=(key,t,exp)
    targets=resources.file_index(a.project,{x[2][0] for x in selected.values()})
    need(len(targets)==3,"unique_selected_targets")
    a.private.mkdir(mode=0o700);assets=a.unity_project/"Assets";assets.mkdir(parents=True)
    here=Path(__file__).parent
    (assets/"Editor").mkdir();(assets/"Editor/MipImportValidation.cs").write_bytes((here/"MipImportValidation.cs").read_bytes())
    (assets/"MipRead.compute").write_bytes((here/"MipRead.compute").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',
        "ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTMipImport\n  m_ActiveColorSpace: 1\n"}.items():
        f=a.unity_project/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    cfg=dict(run_id=a.run_id,items=[],calibration=[])
    for i,(fmt,srgb) in enumerate(((10,False),(12,True))):
        raw,row=calibration(fmt,srgb);name="cal%d.raw"%i
        row.update(raw_file=name,raw_sha256=digest(raw),material_link_enabled=False);(a.private/name).write_bytes(raw);cfg["calibration"].append(row)
    for i,label in enumerate(CLASSES):
        key,t,(guid,anchor)=selected[label];path,meta=targets[guid]
        need(path.suffix.lower()==".png" and not path.is_symlink() and path.name not in (".","..") and "/" not in path.name and "\\" not in path.name,"png_target")
        metapath=path.with_name(path.name+".meta")
        need(not metapath.is_symlink(),"png_meta_target")
        res=resources.texture_check(source,key,path,meta,anchor,3,semantic_observation=True)
        expected_class="declared_dxt5nm_exact" if label=="bc3_normal" else "raw_rgba_exact"
        need(payload.classify_texture(res)==expected_class,"top_mip_source_export_parity")
        tex=source.obj(key,"Texture2D").read();stream=prestage.stream_extent(t)
        need(stream is not None,"source_stream")
        raw,_=pixels.exact_payload(tex,source.stream(stream),a.manifest)
        w,h,n,fmt=t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"]
        need(t.get("m_CompleteImageSize")==len(raw)==sum(x[3] for x in mip.layout(w,h,n,fmt)),"source_full_chain")
        png=path.read_bytes();metabytes=metapath.read_bytes()
        raw_name="source%d.raw"%i;png_name="source%d.png.bytes"%i;meta_name="source%d.meta.bytes"%i
        for name,data in ((raw_name,raw),(png_name,png),(meta_name,metabytes)):(a.private/name).write_bytes(data)
        cfg["items"].append(dict(label=label,format=fmt,srgb=t["m_ColorSpace"]==1,width=w,height=h,mips=n,
            raw_file=raw_name,raw_sha256=digest(raw),png_file=png_name,meta_file=meta_name,
            png_sha256=digest(png),meta_sha256=digest(metabytes),asset_path="Assets/GTSource/%d/"%i+path.name,
            guid=guid,file_id=anchor,levels=reference(raw,w,h,n,fmt),
            source_sampler=source_sampler(t),
            weighted_graphs=sum(freq[m] for m in weights[(key,28)])))
    linked_count=stage_material_links(a,cfg,source,selected,weights,mats,trace,sg)
    need(all(tx.sha_file(p)==s for p,s in resource_hashes.items()) and tx.file_snapshot(a.project,graphs)==mat_hashes,"original_export_unchanged")
    validate_link_modes(cfg)
    dump(a.private/"input.json",cfg)
    out.update(status="PREPARED_ONLY",phase="complete",selected_routes=list(CLASSES),
        selected_top_mip_exact=3,selected_full_source_chains=3,source_assets_outside_unity_until_private_guard=True,
        original_export_files_unchanged=True,planned_reversible_native_transactions=3,planned_original_material_edges=3,selected_material_documents=linked_count)
def check_native(expected,actual):
    need(actual["raw_sha256"]==expected["raw_sha256"] and actual["native_width"]==expected["width"]
        and actual["native_height"]==expected["height"] and actual["native_mips"]==expected["mips"]
        and actual["native_format"]==expected["format"] and actual["native_srgb"]==expected["srgb"],"native_identity")
    need(len(actual["levels"])==len(expected["levels"]),"level_population")
    count=0;bad=0
    for er,ar in zip(expected["levels"],actual["levels"],strict=True):
        need(er["level"]==ar["level"] and er["width"]==ar["width"] and er["height"]==ar["height"],"level_identity")
        b=raw_match(ar["native"],er["expected"],expected["srgb"]);count+=len(er["expected"])//4;bad+=sum(b)
    return count,bad
def evaluate(cfg,r,unchanged,code):
    need(code==0 and r["status"]=="OBSERVED" and r["run_id"]==cfg["run_id"] and r["backend"]=="Vulkan"
        and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear" and r["private_guard"] is True,"editor_receipt")
    need(len(cfg["calibration"])==len(r["calibration"])==2,"calibration_population")
    cal=0
    for x,y in zip(cfg["calibration"],r["calibration"],strict=True):
        n,b=check_native(x,y);need(b==0,"calibration_oracle");cal+=n
    need([x["label"] for x in cfg["items"]]==[x["label"] for x in r["items"]]==list(CLASSES),"route_population")
    rows=[]
    for x,y,same in zip(cfg["items"],r["items"],unchanged,strict=True):
        n,b=check_native(x,y)
        need(y["guid"]==x["guid"] and y["file_id"]==x["file_id"] and y["texture_importer"] is True,"imported_identity")
        row=dict(route=x["label"],native_sample_pixels=n,native_oracle_mismatch_channels=b,
            source_mips=x["mips"],imported_mips=y["imported_mips"],imported_dimensions_match=(y["imported_width"],y["imported_height"])==(x["width"],x["height"]),
            imported_srgb_matches=y["imported_srgb"]==x["srgb"],imported_format_matches=y["imported_format"]==x["format"],
            imported_mipmap_enabled=y["mipmap_enabled"],exact_imported_png_meta_after=same,weighted_graphs=x["weighted_graphs"],
            top_sample_pixels=0,top_different_pixels=0,lower_sample_pixels=0,lower_different_pixels=0,
            lower_compared_levels=0,lower_levels_with_differences=0,raw_channel_differences=[0]*4)
        # Native oracle must be validated for this source before comparison.
        # For normals raw channel equality is not normal vector equivalence.
        if b==0 and row["imported_dimensions_match"]:
            for m in y["levels"]:
                if not m.get("imported"):continue
                k="top" if m["level"]==0 else "lower"
                d,channels=diff(m["native"],m["imported"])
                row[k+"_sample_pixels"]+=len(m["native"])//4
                row[k+"_different_pixels"]+=d
                row["raw_channel_differences"]=[a+b for a,b in zip(row["raw_channel_differences"],channels)]
                if k=="lower":row["lower_compared_levels"]+=1;row["lower_levels_with_differences"]+=int(d>0)
        rows.append(row)
    need(any(x["lower_compared_levels"]>0 for x in rows),"no_accepted_lower_comparison")
    authored=verify_authored_lifecycle(cfg,r)
    txrows=verify_transactions(cfg,r,unchanged)
    links=[verify_material_link(x,t) for x,t in zip(cfg["items"],r["transactions"],strict=True)]
    return dict(status=LINK_STATUS,phase="complete",calibration_pixels=cal,routes=rows,
        native_transactions=txrows,authored_lifecycle=authored,authored_lifecycle_verified=True,all_saved_native_transactions_verified=True,
        all_three_exact_raw_chains_restored_in_disposable_native_assets=True,
        original_png_rollback_verified=True,original_material_pointer_conversion_verified=True,material_links=links,material_link_context="same_export_dummy_only",
        original_readability_policy_restored=False,
        exact_source_native_raw_and_oracle_routes=sum(x["native_oracle_mismatch_channels"]==0 for x in rows),
        all_imported_asset_meta_unchanged=all(unchanged),normal_vector_equivalence_verified=False,
        original_shader_verified=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,
        original_identifiers_exported=False,original_pixels_or_payloads_exported=False,android_device=False,production=False,XAPK=False)
def exact_samples(a,b):
    need(type(a) is list and type(b) is list and len(a)==len(b)>0 and len(a)%4==0,"transaction_sample_population")
    need(all(type(x) in (int,float) and math.isfinite(x) for x in [*a,*b]),"transaction_nonfinite_sample")
    return all(x==y for x,y in zip(a,b,strict=True))

def verify_transactions(cfg,r,unchanged):
    need(len(unchanged)==3 and all(x is True for x in unchanged),"original_png_meta_not_restored")
    txs=r.get("transactions",[])
    need([x.get("label") for x in txs]==list(CLASSES),"native_transaction_population")
    return [verify_one_transaction(x,base,t) for x,base,t in zip(cfg["items"],r["items"],txs,strict=True)]

def snapshot_proof(private,t):
    # Independent exact snapshot digest and native meta structure, no data
    # or original identity exposed by this function's output.
    import re
    label=t.get("label")
    out=dict(saved_asset_snapshot_sha_match=False,saved_meta_snapshot_sha_match=False,
             saved_native_meta_guid_match=False,saved_native_meta_schema_match=False,
             saved_native_meta_main_id_match=False)
    if label not in (*CLASSES,"calibration"):return out
    asset=private/f"saved-{label}.asset.bytes"
    meta=private/f"saved-{label}.meta.bytes"
    if asset.is_file() and not asset.is_symlink() and 0<asset.stat().st_size<=64*1024*1024:
        out["saved_asset_snapshot_sha_match"]=digest(asset.read_bytes())==t.get("saved_asset_sha256")
    if meta.is_file() and not meta.is_symlink() and 0<meta.stat().st_size<=256*1024:
        raw=meta.read_bytes()
        out["saved_meta_snapshot_sha_match"]=digest(raw)==t.get("saved_meta_sha256")
        try:body=raw.decode("utf-8-sig")
        except UnicodeError:return out
        guid=re.findall(r"(?m)^guid: ([0-9a-f]{32})\r?$",body)
        out["saved_native_meta_guid_match"]=guid==[t.get("guid")]
        out["saved_native_meta_schema_match"]=len(re.findall(r"(?m)^NativeFormatImporter:[ \t]*\r?$",body))==1 and re.search(r"(?m)^TextureImporter:",body) is None
        ids=re.findall(r"(?m)^  mainObjectFileID: ([0-9]+)\r?$",body)
        out["saved_native_meta_main_id_match"]=ids==[str(t.get("file_id"))]
    return out

def storage_identity(t):
    proof=t.get("snapshot_proof",{})
    kind=t.get("importer_kind")
    # Unity 2021 can expose generic AssetImporter for a native .asset.
    # Accept it only with stronger affirmative persisted-object and exact
    # independently parsed NativeFormatImporter metadata evidence.
    return ((kind=="native_format" and t.get("native_importer") is True) or
            (kind=="generic_asset" and t.get("native_importer") is False)) and all(t.get(k) is True for k in STORAGE_FIELDS) and all(
        proof.get(k) is True for k in ("saved_asset_snapshot_sha_match","saved_meta_snapshot_sha_match",
        "saved_native_meta_guid_match","saved_native_meta_schema_match","saved_native_meta_main_id_match"))

def sampler_fields(x,t):
    a=x.get("source_sampler",{});b=t.get("saved_sampler",{})
    return {k:type(a.get(k)) is int and type(b.get(k)) is int and a[k]==b[k] for k in SAMPLER_FIELDS}

def reason(exc):
    allow=FAILURE_REASONS|{"material_link_mode_population","material_link_calibration_mode","material_link_original_mode","material_link_blob_conflict","material_link_transaction","material_link_phase_population","material_link_identity","material_link_saved_pointer","material_link_final_file_parity","material_pointer_input","material_pointer_byte","material_blob_alias","material_blob_extent","exported_dummy_shader_identity","selected_unique_material_owner","selected_material_native_id","selected_material_source_edge","selected_material_pointer","selected_material_slot_population","material_link_population","prior_saved_native_receipt"}
    return str(exc) if isinstance(exc,Failure) and str(exc) in allow else "other_or_schema_failure"

def transaction_diagnosis(x,base,t):
    # Retain every independently observed gate even if acceptance stops
    # at the first failure. No identity, bytes, raw pixels or scalar values.
    out=dict(route=x["label"],phase_complete=t.get("phase")=="complete",
        guid_match=t.get("guid")==x.get("guid"),file_id_match=t.get("file_id")==x.get("file_id"),
        raw_sha_match=t.get("raw_sha256")==x.get("raw_sha256"),
        descriptor_matches={k:t.get(k)==x.get(k) for k in ("width","height","mips","format","srgb")},
        importer_kind=t.get("importer_kind") if t.get("importer_kind") in ("native_format","generic_asset","missing","other") else "unobserved",
        native_importer_type_matches=t.get("native_importer") is True,storage_identity_verified=storage_identity(t),
        storage_fields={k:t.get(k) is True for k in STORAGE_FIELDS},
        snapshot_checks={k:t.get("snapshot_proof",{}).get(k) is True for k in ("saved_asset_snapshot_sha_match","saved_meta_snapshot_sha_match","saved_native_meta_guid_match","saved_native_meta_schema_match","saved_native_meta_main_id_match")},
        transaction_fields={k:t.get(k) is True for k in TRANSACTION_FIELDS},sampler_fields=sampler_fields(x,t),
        compared_levels=0,source_oracle_mismatch_channels=0,native_exact_sample_levels=0,rollback_exact_sample_levels=0,
        sampled_pixels=0,lower_before_different_pixels=0,lower_after_different_pixels=0,sample_population_valid=False,
        accepted=False)
    try:
        need(len(t["levels"])==len(base["levels"])==len(x["levels"]),"native_transaction_level_population")
        for er,br,tr in zip(x["levels"],base["levels"],t["levels"],strict=True):
            need((er["level"],er["width"],er["height"])==(br["level"],br["width"],br["height"])==
                 (tr["level"],tr["width"],tr["height"]),"native_transaction_level_identity")
            out["source_oracle_mismatch_channels"]+=sum(raw_match(tr["saved"],er["expected"],x["srgb"]))
            out["native_exact_sample_levels"]+=int(exact_samples(br["native"],tr["saved"]))
            out["rollback_exact_sample_levels"]+=int(exact_samples(br["imported"],tr["restored"]))
            out["compared_levels"]+=1;out["sampled_pixels"]+=len(tr["saved"])//4
            if er["level"]:
                out["lower_before_different_pixels"]+=diff(br["native"],br["imported"])[0]
                out["lower_after_different_pixels"]+=diff(br["native"],tr["saved"])[0]
        out["sample_population_valid"]=True
    except (Failure,KeyError,TypeError,ValueError) as exc:out["sample_failure_reason"]=reason(exc)
    try:
        verify_one_transaction(x,base,t);out["accepted"]=True
    except (Failure,KeyError,TypeError,ValueError) as exc:out["first_failed_gate"]=reason(exc)
    return out

def verify_one_transaction(x,base,t):
    need(t["phase"]=="complete" and t["guid"]==x["guid"] and t["file_id"]==x["file_id"]
         and t["raw_sha256"]==x["raw_sha256"],"native_transaction_identity")
    need((t["width"],t["height"],t["mips"],t["format"],t["srgb"])==
         (x["width"],x["height"],x["mips"],x["format"],x["srgb"]),"native_transaction_descriptor")
    need(all(t.get(k) is True for k in TRANSACTION_FIELDS),"native_transaction_gate")
    need(storage_identity(t),"native_storage_identity")
    need(all(sampler_fields(x,t).values()),"native_sampler_bits")
    need(t.get("deleted_guid_lookup") in ("empty","cached_deleted_path"),"deleted_guid_lookup")
    need(len(t["levels"])==len(base["levels"])==len(x["levels"]),"native_transaction_level_population")
    count=0;lower=0;fixed=0
    for er,br,tr in zip(x["levels"],base["levels"],t["levels"],strict=True):
        need((er["level"],er["width"],er["height"])==(br["level"],br["width"],br["height"])==
             (tr["level"],tr["width"],tr["height"]),"native_transaction_level_identity")
        need(raw_match(tr["saved"],er["expected"],x["srgb"])==[0,0,0,0],"saved_native_source_oracle")
        need(exact_samples(br["native"],tr["saved"]),"saved_native_gpu_drift")
        need(exact_samples(br["imported"],tr["restored"]),"rollback_imported_gpu_drift")
        n=len(tr["saved"])//4;count+=n
        if er["level"]:
            lower+=n;fixed+=diff(br["native"],br["imported"])[0]
    need(lower>0 and fixed>0,"native_transaction_nonvacuous")
    return dict(route=x["label"],source_mips=x["mips"],native_exact_raw_payload=True,
        native_guid_file_id_exact=True,source_sampler_exact=True,source_native_gpu_exact_samples=count,
        lower_samples=lower,lower_preexisting_different_samples=fixed,lower_after_native_different_samples=0,
        original_png_meta_and_gpu_restored=True,native_asset_removed_after_test=True,temporary_readable=True,deleted_guid_lookup=t["deleted_guid_lookup"],importer_kind=t["importer_kind"],native_importer_type_matches=t["native_importer"],native_storage_identity_verified=True)

def verify_authored_lifecycle(cfg,r):
    x=cfg["calibration"][0]
    base=r["authored_transaction_base"];t=r["authored_transaction"]
    import re
    need(x.get("material_link_enabled") is False and t.get("material_link_requested") is False,"material_link_calibration_mode")
    need(x["label"]==base["label"]==t["label"]=="calibration" and x["format"]==10 and
         x["width"]==x["height"]==8 and x["mips"]==4 and x["srgb"] is False,"authored_lifecycle_fixture")
    need(base["texture_importer"] is True and base["file_id"]==2800000 and
         type(base["guid"]) is str and re.fullmatch("[0-9a-f]{32}",base["guid"]) is not None,"authored_lifecycle_identity")
    n,b=check_native(x,base);need(n==85 and b==0,"authored_lifecycle_oracle")
    result=verify_one_transaction(dict(x,guid=base["guid"],file_id=base["file_id"],source_sampler=AUTHORED_SAMPLER),base,t)
    need(result["source_native_gpu_exact_samples"]==85,"authored_lifecycle_samples")
    return result

def safe_checkpoint(t,labels):
    allowed=("start","verify_png_identity","delete_png","verify_png_files_absent","verify_png_existing_guid_absent",
        "verify_png_object_absent","verify_deleted_guid_lookup","material_before_png","material_native","create_native","save_native","unload_generated_native",
        "rebind_native_guid","refresh_rebound_native","read_saved_native","complete")
    if type(t) is not dict or t.get("label") not in labels or t.get("phase") not in allowed or type(t.get("levels")) is not list or len(t["levels"])>15:
        return None
    return dict(route=t["label"],phase=t["phase"],levels_observed=len(t["levels"]),material_link_requested=t.get("material_link_requested") is True,
        deleted_guid_lookup=t["deleted_guid_lookup"] if t.get("deleted_guid_lookup") in ("empty","cached_deleted_path","unexpected_path","unobserved") else "unobserved",
        **{k:t.get(k) is True for k in ("delete_returned_true","png_files_absent","existing_png_guid_absent","png_object_absent",
            "rollback_attempted","png_restored","meta_restored","restored_identity","existing_native_guid_absent_after_rollback")})

def validate_link_modes(cfg):
    need([x.get("label") for x in cfg["items"]]==list(CLASSES) and
         [x.get("label") for x in cfg["calibration"]]==["calibration","calibration"],"material_link_mode_population")
    for x in cfg["calibration"]:
        need(x.get("material_link_enabled") is False and "material_link" not in x,"material_link_calibration_mode")
    for x in cfg["items"]:
        need(x.get("material_link_enabled") is True and type(x.get("material_link")) is dict and
             type(x["material_link"].get("property_name")) is str and bool(x["material_link"]["property_name"]) and
             len(x["material_link"].get("uv_bits",[]))==4,"material_link_original_mode")

def link_file_diagnosis(project,mats):
    expected={}
    for m in mats:
        p=m["asset_path"]
        pair=(m["sha256"],m["meta_sha256"])
        need(p not in expected or expected[p]==pair,"material_link_blob_conflict")
        expected[p]=pair
    present=exact=0
    for name,(sha,meta_sha) in expected.items():
        p=project/name;mp=p.with_name(p.name+".meta")
        if p.is_file() and mp.is_file():
            present+=1
            exact+=int(digest(p.read_bytes())==sha and digest(mp.read_bytes())==meta_sha)
    return dict(original_material_and_dummy_files_expected=len(expected),
                original_material_and_dummy_files_present=present,
                original_material_and_dummy_files_exact_after=exact,
                material_link_final_file_parity=present==exact==len(expected))

def link_diagnosis(x,t):
    r=t.get("material_link") or {}
    if type(r) is not dict:r={}
    phases=("before","uncorrected","corrected","restored")
    result=dict(route=x["label"],link_requested=t.get("material_link_requested") is True,phase=r.get("phase") if r.get("phase") in ("start","baseline_png","uncorrected_native","corrected_native","await_png_restore","complete") else "unobserved",phase_complete=r.get("phase")=="complete",one_byte_verified=r.get("one_byte_verified") is True,
                material_file_rollback=r.get("material_file_rollback") is True,observations={})
    for phase in phases:
        q=r.get(phase)
        if type(q) is not dict:continue
        result["observations"][phase]=dict(pointer=q.get("pointer") if q.get("pointer") in ("expected","missing","other") else "unobserved",
            runtime_pointer=q.get("runtime_pointer") if q.get("runtime_pointer") in ("expected","missing","other","undeclared","not_texture_property") else "unobserved",
            entries=q.get("entries") if type(q.get("entries")) is int and 0<=q["entries"]<=32 else -1,
            **{k:q.get(k) is True for k in ("material_identity","shader_identity","material_file_exact","meta_exact","saved_uv_exact","property_declared")})
    return result

def verify_material_link(x,t):
    q=link_diagnosis(x,t)
    need(x.get("material_link_enabled") is True and q["link_requested"] and q["phase_complete"] and q["one_byte_verified"] and q["material_file_rollback"],"material_link_transaction")
    obs=q["observations"];need(set(obs)=={"before","uncorrected","corrected","restored"},"material_link_phase_population")
    for k,v in obs.items():
        need(v["entries"]==1 and all(v[z] for z in ("material_identity","shader_identity","material_file_exact","meta_exact","saved_uv_exact")),"material_link_identity")
        need(v["pointer"] in (("expected","missing") if k=="uncorrected" else ("expected",)),"material_link_saved_pointer")
    q["accepted"]=True;q["weighted_graphs"]=x["weighted_graphs"]
    return q

def private_receipt_state(private,run_id):
    # Publish only run-bound presence facts, never marker/log/input contents.
    input_present=(private/"input.json").is_file()
    marker=private/"editor-output-private"
    marker_present=marker.is_file()
    marker_matches=False
    if marker_present:
        try:marker_matches=marker.stat().st_size<=256 and marker.read_text().strip()==run_id
        except (OSError,UnicodeError):pass
    receipt_present=(private/"receipt.json").is_file()
    reason=("private_input_missing" if not input_present else
        "editor_guard_missing" if not marker_present else
        "editor_guard_run_mismatch" if not marker_matches else
        "editor_receipt_missing" if not receipt_present else "ready_for_receipt_validation")
    return dict(input_present=input_present,editor_guard_present=marker_present,
        editor_guard_run_matches=marker_matches,editor_receipt_present=receipt_present,
        receipt_readiness=reason)

def verify(a,out):
    out.update(phase="verify_receipt",unity_step_exit=a.exit_code)
    state=private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation",state["receipt_readiness"])
    cfg=json.loads((a.private/"input.json").read_text())
    validate_link_modes(cfg)
    r=json.loads((a.private/"receipt.json").read_text())
    need(cfg["run_id"]==a.run_id and r.get("run_id")==a.run_id,"run_identity")
    if r.get("phase") in ("start","environment","guard","calibration","authored_lifecycle","stage","compare","native_transaction","complete"):
        out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","ArgumentNullException","ArgumentOutOfRangeException","IOException",
            "FileNotFoundException","DirectoryNotFoundException","UnauthorizedAccessException","UnityException","NullReferenceException","MissingReferenceException","IndexOutOfRangeException"):
        out["editor_failure_category"]=r["failure_category"]
    authored=safe_checkpoint(r.get("authored_transaction"),("calibration",))
    if authored is not None:out["authored_lifecycle_checkpoint"]=authored
    if type(r.get("transactions")) is list:
        out["native_transaction_checkpoints"]=[q for t in r["transactions"][:3]
            if (q:=safe_checkpoint(t,CLASSES)) is not None]
    need(r.get("private_guard") is True,"editor_receipt_guard_unproved")
    unchanged=[]
    for x in cfg["items"]:
        p=a.unity_project/x["asset_path"]
        unchanged.append(p.is_file() and p.with_name(p.name+".meta").is_file()
            and digest(p.read_bytes())==x["png_sha256"] and digest(p.with_name(p.name+".meta").read_bytes())==x["meta_sha256"])
    out["original_png_meta_file_parity_after_rollback"]=sum(unchanged)
    mats=[x["material_link"] for x in cfg["items"]]+[cfg["link_shader"]]
    out.update(link_file_diagnosis(a.unity_project,mats))
    out["material_link_diagnoses"]=[link_diagnosis(x,t) for x,t in zip(cfg["items"],r.get("transactions",[])) if t.get("label")==x["label"]]
    if r.get("status")=="OBSERVED" and a.exit_code==0:
        base=r.get("authored_transaction_base");t=r.get("authored_transaction")
        if type(base) is dict and type(t) is dict:
            t["snapshot_proof"]=snapshot_proof(a.private,t)
            x=dict(cfg["calibration"][0],guid=base.get("guid"),file_id=base.get("file_id"),source_sampler=AUTHORED_SAMPLER)
            out["authored_lifecycle_diagnosis"]=transaction_diagnosis(x,base,t)
        diagnostics=[]
        bases=r.get("items",[]);txs=r.get("transactions",[])
        if [y.get("label") for y in bases]==[y.get("label") for y in txs]==list(CLASSES):
            for x,base,t in zip(cfg["items"],bases,txs,strict=True):
                t["snapshot_proof"]=snapshot_proof(a.private,t)
                diagnostics.append(transaction_diagnosis(x,base,t))
        out["native_transaction_diagnoses"]=diagnostics
    result=evaluate(cfg,r,unchanged,a.exit_code)
    need(out["material_link_final_file_parity"],"material_link_final_file_parity")
    out.update(result)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","resource-plan","unity-project","private","out"):
        p.add_argument("--"+name,type=Path,required=name in ("unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,white_mesh_repair_verified=False)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:out.update(status="INCONCLUSIVE",failure_type=type(exc).__name__,failure_reason=reason(exc))
    dump(a.out,out);print("GT_TOP_MIP_IMPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",LINK_STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
