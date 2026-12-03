"""Generate and observe an authored-only TerrainData YAML cohort.

The YAML is a deliberately narrow authored fixture, not an exported game
TerrainData or a claim of the full editor serialization schema. It tests the
new direct-import route without the earlier public-setter fallback.
"""
import hashlib,json,struct,zlib,re,sys
from pathlib import Path
import terrain_cohort_binary as binary
import terrain_cohort_post_editor as post
MARKER="AUTHORED_TERRAIN_COHORT_ONLY_V1"
def need(ok):
    if not ok:raise ValueError("synthetic_cohort_contract")
def guid(label):
    return hashlib.sha256(("GT_AUTHORED_ONLY:"+label).encode()).hexdigest()[:32]
def png(w,h,i):
    def chunk(tag,raw):
        return struct.pack(">I",len(raw))+tag+raw+struct.pack(">I",zlib.crc32(tag+raw)&0xffffffff)
    row=bytes([0])+bytes([20+i*13,100,210-i*9,255])*w
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(row*h))+chunk(b"IEND",b"")
def raw_bc3(w,h,mips):
    block=bytes([255,255,0,0,0,0,0,0,0,248,0,248,0,0,0,0])
    result=[]
    for i in range(mips):
        x=max(1,w>>i);y=max(1,h>>i)
        result.append(block*((x+3)//4)*((y+3)//4))
    return b"".join(result)
def png_meta(g):
    return ("fileFormatVersion: 2\nguid: "+g+"\nTextureImporter:\n  externalObjects: {}\n"
            "  serializedVersion: 12\n  mipmaps:\n    mipMapMode: 0\n    enableMipMap: 1\n    sRGBTexture: 1\n"
            "  isReadable: 1\n  textureType: 0\n  textureShape: 1\n  maxTextureSize: 2048\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()
def terrain_meta(g):
    return ("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  externalObjects: {}\n"
            "  mainObjectFileID: 15600000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()
def yaml_doc(row,tex,candidate):
    # Public detail element fields from the retained authored schema fixture.
    # No copied original owner data, terrain geometry or guessed full schema.
    s=["%YAML 1.1","%TAG !u! tag:unity3d.com,2011:","--- !u!156 &15600000","TerrainData:",
       "  m_ObjectHideFlags: 0","  m_CorrespondingSourceObject: {fileID: 0}",
       "  m_PrefabInstance: {fileID: 0}","  m_PrefabAsset: {fileID: 0}","  m_Name: GTAuthored",
       "  serializedVersion: 5","  m_DetailDatabase:"]
    def ptr(i):
        x=tex[i]
        return "{fileID: 2800000, guid: "+x["guid"]+", type: "+str(2 if candidate and x["selected"] else 3)+"}"
    p=row["prototype_indices"]
    s.append("    m_DetailPrototypes:"+("" if p else " []"))
    for i in p:
        s+=["    - serializedVersion: 2","      prototype: {fileID: 0}","      prototypeTexture: "+ptr(i)]
        for k in ("dryColor","healthyColor"):s.append("      "+k+": {r: 1, g: 1, b: 1, a: 1}")
        for k in ("holeTestRadius","noiseSpread"):s.append("      "+k+": 0.5")
        for k in ("minHeight","minWidth"):s.append("      "+k+": 0.5")
        for k in ("maxHeight","maxWidth"):s.append("      "+k+": 1")
        for k,v in (("noiseSeed",0),("renderMode",2),("useInstancing",0),("usePrototypeMesh",0)):s.append(f"      {k}: {v}")
    l=row["preload_indices"];s.append("    m_PreloadTextureAtlasData:"+("" if l else " []"))
    s+=["    - "+ptr(i) for i in l]
    return ("\n".join(s)+"\n").encode()
def generate(root,run):
    need(not root.exists() and not root.is_symlink() and root.parent.is_dir())
    root.mkdir(mode=0o700)
    tex=[];terr=[];blobs=set()
    def put(name,raw):
        need(name not in blobs);blobs.add(name)
        with (root/name).open("xb") as f:f.write(raw)
        return dict(blob=name,bytes=len(raw),sha256=binary.sha(raw))
    for i in range(13):
        selected=i<6;mips=(9 if i<3 else 8) if selected else 1
        w=1<<(mips-1) if selected else 8
        g=guid("texture:"+str(i));label=f"t{i:02d}"
        x=dict(index=i,guid=g,file_id=2800000,selected=selected,asset_path="Assets/GTOriginal/Textures/"+label+".png",
               png=put(label+"_png.bytes",png(w,w,i)),meta=put(label+"_meta.bytes",png_meta(g)))
        if selected:
            x.update(width=w,height=w,mips=mips,format=12,srgb=True,
                     sampler=dict(filter_mode=0,aniso=1,mip_bias_bits=0,wrap_u=1,wrap_v=1,wrap_w=1),
                     raw=put(label+"_raw.bytes",raw_bc3(w,w,mips)))
        tex.append(x)
    seq=[i%6 for i in range(145)]+[6+i%7 for i in range(51)]
    for i in range(33):
        rows=seq[i::27] if i<27 else [];label=f"d{i:02d}";g=guid("terrain:"+str(i))
        x=dict(index=i,guid=g,file_id=15600000,asset_path="Assets/GTOriginal/Terrain/"+label+".asset",
               prototype_indices=rows,preload_indices=list(rows),exact_type_tokens=2*sum(j<6 for j in rows))
        x.update(before=put(label+"_before.bytes",yaml_doc(x,tex,False)),
                 after=put(label+"_after.bytes",yaml_doc(x,tex,True)),meta=put(label+"_meta.bytes",terrain_meta(g)))
        terr.append(x)
    m=dict(run_id=run,synthetic_only=True,fixture_marker=MARKER,textures=tex,terrains=terr)
    binary.manifest(m);need(len(blobs)==131)
    (root/"input.json").write_text(json.dumps(m,separators=(",",":"))+"\n")
    verify_input(root,run)
    return m
def verify_input(root,run):
    raw=binary.bounded(root/"input.json",256*1024);m=json.loads(raw,object_pairs_hook=post.unique)
    t,d=binary.manifest(m)
    need(m["run_id"]==run and m.get("synthetic_only") is True and m.get("fixture_marker")==MARKER)
    seen=set()
    def check(desc,name):
        need(type(desc) is dict and set(desc)=={"blob","bytes","sha256"} and desc["blob"]==name and name not in seen)
        seen.add(name);b=binary.bounded(root/name,binary.MAX)
        need(type(desc["bytes"]) is int and len(b)==desc["bytes"] and binary.sha(b)==desc["sha256"])
        return b
    for x in t:
        i=x["index"];label=f"t{i:02d}";sel=i<6;mips=(9 if i<3 else 8) if sel else 1;w=1<<(mips-1) if sel else 8
        need(x["guid"]==guid("texture:"+str(i)) and x["selected"] is sel and x["asset_path"]=="Assets/GTOriginal/Textures/"+label+".png")
        need(check(x["png"],label+"_png.bytes")==png(w,w,i))
        meta=check(x["meta"],label+"_meta.bytes").decode("utf-8")
        need(re.findall(r"(?m)^guid: ([0-9a-f]{32})\r?$",meta)==[x["guid"]] and "TextureImporter:" in meta)
        if sel:
            need((x["width"],x["height"],x["mips"],x["format"],x["srgb"])==(w,w,mips,12,True))
            need(check(x["raw"],label+"_raw.bytes")==raw_bc3(w,w,mips))
    for x in d:
        i=x["index"];label=f"d{i:02d}"
        need(x["guid"]==guid("terrain:"+str(i)) and x["file_id"]==15600000 and x["asset_path"]=="Assets/GTOriginal/Terrain/"+label+".asset")
        a=check(x["before"],label+"_before.bytes");b=check(x["after"],label+"_after.bytes")
        need(a==yaml_doc(x,t,False) and b==yaml_doc(x,t,True) and len(a)==len(b))
        need(sum(a!=b for a,b in zip(a,b,strict=True))==x["exact_type_tokens"])
        meta=check(x["meta"],label+"_meta.bytes").decode("utf-8")
        need(re.findall(r"(?m)^guid: ([0-9a-f]{32})\r?$",meta)==[x["guid"]] and "NativeFormatImporter:" in meta and "mainObjectFileID: 15600000" in meta)
    need(len(seen)==131)
    return m,binary.sha(raw)
PHASES={"start","environment","guard","manifest","baseline_import","baseline_capture","native_conversion","candidate_import","candidate_capture","restored_capture","rollback","complete"}
FAILURES={"","InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException","DecoderFallbackException"}
def enum(x,choices):return x if type(x) is str and x in choices else "unknown"
def diagnostic(root,run,outcome,reader=binary.read_binary):
    q=dict(status="INCONCLUSIVE_AUTHORED_COHORT",compiled=False,private_guard=False,authored_meta_ready=False,
           public_aba_proven=False,binary_order_type_proven=False,source_export_rehash_exact=False,
           runtime_preload_semantics_proven=False,original_source_read=False,original_terrain_links_loaded=False,
           full_dependency_closure_proven=False,production_integration=False,device=False,XAPK=False)
    try:
        need(binary.bounded(root/"editor-output-private",512).decode("ascii").strip()==run);q["private_guard"]=True
        bridge=post.read_json(root/"fixture-bridge.json")
        need(bridge.get("run_id")==run and bridge.get("synthetic_only") is True and bridge.get("compiled") is True and
             bridge.get("unity_version")=="2021.3.45f2" and bridge.get("backend")=="Vulkan")
        q["compiled"]=True
        q["bridge_phase"]=enum(bridge.get("phase"),{"compiled","texture_metas","terrain_metas","ready"})
        q["bridge_failure"]=enum(bridge.get("failure_category"),FAILURES)
        need(bridge.get("phase")=="ready" and bridge.get("failure_category")=="" and
             bridge.get("texture_metas")==13 and bridge.get("terrain_metas")==33)
        m,input_hash=verify_input(root,run);q["authored_meta_ready"]=True
        r=post.read_json(root/"editor-cohort-raw.json")
        need(r.get("run_id")==run and r.get("input_sha256")==input_hash and r.get("private_guard") is True)
        q["editor_phase"]=enum(r.get("phase"),PHASES);q["editor_failure"]=enum(r.get("failure_category"),FAILURES)
        for k,maxval in (("baseline_links",196),("candidate_links",196),("restored_links",196),("native_storage_exact",6),("restored_textures",13)):
            v=r.get(k);q[k]=v if type(v) is int and 0<=v<=maxval else None
        q["rollback_attempted"]=r.get("rollback_attempted") is True;q["rollback_bytes_exact"]=r.get("rollback_bytes_exact") is True
        need(outcome=="success")
        receipt=post.raw_receipt(r,run,input_hash)
        # The actual receipt gate requires source rehash; never manufacture
        # that flag for this synthetic input. Inspect the snapshots directly.
        t,d=binary.manifest(m);modes=set(binary.MODES);counts={}
        q["public_aba_proven"]=True;q["status"]="OBSERVED_AUTHORED_PUBLIC_COHORT_ABA"
        for phase in binary.PHASES:
            q["binary_phase"]=phase;sums=[0,0,0];rows=receipt["snapshots"][phase]
            need(type(rows) is list and len(rows)==33)
            for i,(row,s) in enumerate(zip(d,rows,strict=True)):
                need(type(s) is dict and set(s)=={"index","blob","bytes","sha256"} and s["index"]==i and
                     s["blob"]==f"{phase}_d{i:02d}.terrain.bytes")
                raw=binary.bounded(root/s["blob"],binary.MAX)
                need(len(raw)==s["bytes"] and binary.sha(raw)==s["sha256"])
                data,ext=reader(raw,row);valid={}
                for mode in modes:
                    try:valid[mode]=binary.observe(data,ext,t,row,phase,mode)
                    except binary.Reject:pass
                if not valid:
                    db=data.get("m_DetailDatabase") if type(data) is dict else None
                    preload=db.get("m_PreloadTextureAtlasData") if type(db) is dict else None
                    q["binary_diagnostic"]="preload_absent" if type(db) is dict and "m_PreloadTextureAtlasData" not in db else (
                        "preload_population_mismatch" if type(preload) in (list,tuple) and len(preload)!=len(row["preload_indices"]) else "ordered_identity_or_type_unproven")
                    raise ValueError("binary_order")
                modes.intersection_update(valid);sums=[a+b for a,b in zip(sums,next(iter(valid.values())),strict=True)]
            need(sums==[196,196,290 if phase=="B" else 0])
            if phase=="A":need(len(modes)==1)
            counts[phase]=dict(zip(("prototype_rows","preload_rows","type2_rows"),sums,strict=True))
        q.update(status="OBSERVED_AUTHORED_PUBLIC_BINARY_COHORT_ABA",binary_order_type_proven=True,binary_phase="complete",
                 phase_counts=counts,guid_encoding=next(iter(modes)))
    except Exception:
        q.setdefault("failure_category","authored_cohort_gate_not_complete")
    return q
def main():
    mode,root,run=sys.argv[1:4];root=Path(root)
    if mode=="stage":
        generate(root,run);print("GT_AUTHORED_TERRAIN_COHORT_STAGE_PASS 33 13 6 131 290");return 0
    if mode=="verify":
        out=diagnostic(root,run,sys.argv[4]);print("GT_AUTHORED_TERRAIN_COHORT "+json.dumps(out,sort_keys=True))
        return 0 if out["binary_order_type_proven"] else 2
    return 2
if __name__=="__main__":raise SystemExit(main())
