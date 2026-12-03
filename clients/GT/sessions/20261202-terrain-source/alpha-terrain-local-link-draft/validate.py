"""Independent authored TerrainData local-alpha link fixture; fixed aggregates only."""
import contextlib,copy,hashlib,json,os,re,sys,tempfile
from pathlib import Path

MAX=16*1024*1024
GUID=re.compile(r"[0-9a-f]{32}")
SHA=re.compile(r"[0-9a-f]{64}")
RUN=re.compile(r"[0-9]+-[0-9]+-[0-9a-f]{40}")
PHASES={"start","author","author_capture","baseline_persist","copy_import","copy_capture",
        "copy_observe","copy_persist","baseline_rehash","complete"}
PHASES.update(p+s for p in ("author","copy","baseline_saved","copy_saved")
              for s in ("_terrain_identity","_weights","_alpha_population","_alpha_identity","_alpha_payload"))
PHASES.update(p+s for p in ("baseline","copy") for s in ("_force_binary","_saved_equal"))
REASONS={"receipt","identity","public_sample","public_order","weights","snapshot_bound","snapshot_hash",
         "authored_representation","meta_guid","meta_exact","copy_exact_observation",
         "binary_version","binary_objects","binary_terrain","embedded_tree","binary_texture","alpha_database",
         "alpha_population","local_pointer","alpha_order","texture_metadata","texture_payload","texture_stream",
         "public_raw","binary_payload_parity","guard"}
class Reject(ValueError):pass
def need(ok,why):
    if not ok:raise Reject(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def integer(v):return type(v) is int
def guid(v):return type(v) is str and GUID.fullmatch(v) is not None and v!="0"*32
def digest(v):return type(v) is str and SHA.fullmatch(v) is not None
def bound(path,limit=MAX):
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=limit,"snapshot_bound")
    raw=path.read_bytes();need(0<len(raw)<=limit,"snapshot_bound");return raw
def captured(path,size,h):
    raw=bound(path)
    need(integer(size) and len(raw)==size and digest(h) and sha(raw)==h,"snapshot_hash")
    return raw
def sample(s):
    need(type(s) is dict and guid(s.get("guid")) and integer(s.get("terrain_id")) and s["terrain_id"]!=0,"identity")
    need(integer(s.get("weights_verified")) and s["weights_verified"]==5120 and
         integer(s.get("layer_count")) and s["layer_count"]==5,"weights")
    rows=s.get("alpha");need(type(rows) is list and len(rows)==2,"public_sample")
    seen={s["terrain_id"]}
    for a in rows:
        need(type(a) is dict and integer(a.get("id")) and a["id"]!=0 and a["id"] not in seen,"identity")
        seen.add(a["id"])
        need(all(integer(a.get(k)) for k in ("width","height","format","mips","raw_bytes")) and
             a["width"]==a["height"]==32 and 0<a["format"]<=255 and 1<=a["mips"]<=16 and
             type(a.get("readable")) is bool,"public_sample")
        need((a["readable"] and 0<a["raw_bytes"]<=MAX and digest(a.get("raw_sha256"))) or
             (not a["readable"] and a["raw_bytes"]==0 and a.get("raw_sha256")==""),"public_raw")
    return rows
def same(a,b,same_guid):
    sample(a);sample(b)
    need((a["guid"]==b["guid"]) is same_guid and a["terrain_id"]==b["terrain_id"] and
         a["alpha"]==b["alpha"],"public_order")
def meta_replace(raw,old,new):
    need(guid(old) and guid(new) and old!=new,"meta_guid")
    pattern=rb"(?m)^guid: "+old.encode()+rb"(?=\r?$)"
    need(len(re.findall(pattern,raw))==1,"meta_guid")
    return re.sub(pattern,b"guid: "+new.encode(),raw)
def payload(data):
    p=data.get("image data")
    if isinstance(p,(bytes,bytearray,memoryview)):
        raw=bytes(p)
    else:
        need(type(p) in (list,tuple) and 0<len(p)<=MAX and
             all(integer(v) and 0<=v<=255 for v in p),"texture_payload")
        raw=bytes(p)
    need(0<len(raw)<=MAX,"texture_payload")
    stream=data.get("m_StreamData")
    need(type(stream) is dict and set(stream)=={"offset","size","path"} and
         integer(stream["offset"]) and integer(stream["size"]) and
         stream["offset"]==stream["size"]==0 and stream["path"]=="","texture_stream")
    return raw
def local_rows(data,textures,s):
    rows=sample(s)
    need(type(data) is dict and type(data.get("m_SplatDatabase")) is dict,"alpha_database")
    p=data["m_SplatDatabase"].get("m_AlphaTextures")
    need(type(p) in (list,tuple) and len(p)==2,"alpha_population")
    result=[]
    for a,ptr in zip(rows,p,strict=True):
        need(type(ptr) is dict and set(ptr)=={"m_FileID","m_PathID"} and
             integer(ptr["m_FileID"]) and ptr["m_FileID"]==0 and integer(ptr["m_PathID"]),"local_pointer")
        need(ptr["m_PathID"]==a["id"],"alpha_order")
        t=textures.get(a["id"]);need(type(t) is dict,"binary_texture")
        fields=("m_Width","m_Height","m_TextureFormat","m_MipCount","m_TextureDimension")
        need(all(integer(t.get(k)) for k in fields) and
             [t[k] for k in fields]==[a["width"],a["height"],a["format"],a["mips"],2],"texture_metadata")
        read=t.get("m_IsReadable")
        need(type(read) in (bool,int) and read in (0,1) and bool(read)==a["readable"],"texture_metadata")
        raw=payload(t)
        if a["readable"]:need(len(raw)==a["raw_bytes"] and sha(raw)==a["raw_sha256"],"public_raw")
        result.append((a["id"],tuple(t[k] for k in fields),bool(read),len(raw),sha(raw)))
    return result
def reader(raw,s):
    import UnityPy
    from UnityPy.files.SerializedFile import SerializedFile
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        f=UnityPy.load(raw).file
        need(isinstance(f,SerializedFile) and f.unity_version=="2021.3.45f2","binary_version")
        need(type(f.objects) is dict and 3<=len(f.objects)<=128,"binary_objects")
        need(getattr(f,"_enable_type_tree",False) is True,"embedded_tree")
        t=f.objects.get(s["terrain_id"])
        need(t is not None and t.type.value==156 and t.type.name=="TerrainData" and
             sum(v.type.value==156 for v in f.objects.values())==1,"binary_terrain")
        data=t.read_typetree(check_read=True);textures={}
        for a in s["alpha"]:
            o=f.objects.get(a["id"])
            need(o is not None and o.type.value==28 and o.type.name=="Texture2D","binary_texture")
            textures[a["id"]]=o.read_typetree(check_read=True)
        return data,textures
def validate(r,run,root,read_binary=reader):
    need(type(r) is dict and type(run) is str and RUN.fullmatch(run) and
         r.get("run_id")==run and r.get("status")=="OBSERVED_AUTHORED_ALPHA_LOCAL_LINK" and
         r.get("phase")=="complete" and r.get("unity_version")=="2021.3.45f2" and r.get("backend")=="Vulkan","receipt")
    need(all(r.get(k) is True for k in ("private_guard","cleanup_exact","baseline_unchanged","copy_meta_exact")) and
         all(r.get(k) is False for k in ("original_inputs","production_integration","setter_after_authoring")) and
         type(r.get("copy_asset_exact")) is bool,"receipt")
    a=r.get("authored");c=r.get("copy_import");same(a,c,False)
    original=captured(root/"authored.input.bytes",r.get("authored_bytes"),r.get("authored_sha256"))
    imported=captured(root/"copy.import.bytes",r.get("copy_import_bytes"),r.get("copy_import_sha256"))
    need(r.get("authored_representation")==("yaml" if original.startswith(b"%YAML 1.1") else "non_yaml"),"authored_representation")
    need((original==imported) is r["copy_asset_exact"],"copy_exact_observation")
    meta=bound(root/"authored.meta.bytes",262144)
    need(bound(root/"copy.meta.bytes",262144)==meta_replace(meta,a["guid"],c["guid"]),"meta_exact")
    results=[];public_raw=0
    for label,before in (("baseline",a),("copy",c)):
        item=r.get(label+"_saved")
        need(type(item) is dict,"receipt")
        s=item.get("sample");same(before,s,True)
        raw=captured(root/(label+".saved.bytes"),item.get("bytes"),item.get("sha256"))
        data,textures=read_binary(raw,s);results.append(local_rows(data,textures,s))
        public_raw+=sum(x["readable"] for x in s["alpha"])
    need(results[0]==results[1],"binary_payload_parity")
    return dict(status="OBSERVED_AUTHORED_ALPHA_LOCAL_LINK",diagnostic_complete=True,
        authored_representation=r["authored_representation"],copy_asset_exact=r["copy_asset_exact"],
        copy_meta_guid_only=True,public_ordered_alpha_rows=8,public_weight_observations=20480,
        binary_snapshots=2,binary_ordered_local_alpha_rows=4,binary_texture_descriptors_equal=4,
        binary_payload_pair_matches=2,public_raw_saved_matches=public_raw,baseline_unchanged=True,
        original_inputs=False,original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        production_integration=False,device=False,XAPK=False)
def controls():
    run="1-1-"+"a"*40
    raw=b"\x11\x22\x33\x44"
    a=dict(id=28,width=32,height=32,format=4,mips=1,readable=True,raw_bytes=len(raw),raw_sha256=sha(raw))
    b=dict(a,id=29,readable=False,raw_bytes=0,raw_sha256="")
    base=dict(guid="b"*32,terrain_id=156,alpha=[a,b],weights_verified=5120,layer_count=5)
    dest=dict(copy.deepcopy(base),guid="c"*32)
    data={"m_SplatDatabase":{"m_AlphaTextures":[{"m_FileID":0,"m_PathID":28},{"m_FileID":0,"m_PathID":29}]}}
    t={"m_Width":32,"m_Height":32,"m_TextureFormat":4,"m_MipCount":1,"m_TextureDimension":2,
       "m_IsReadable":True,"image data":raw,"m_StreamData":{"offset":0,"size":0,"path":""}}
    textures={28:t,29:dict(t,m_IsReadable=False)}
    n=0
    def check(x):
        nonlocal n;need(x,"control");n+=1
    def reject(fn,reason):
        try:fn()
        except Reject as e:check(str(e)==reason);return
        raise AssertionError("negative control accepted")
    check(len(local_rows(data,textures,base))==2)
    def ptr_change(idx,k,v):
        d=copy.deepcopy(data);d["m_SplatDatabase"]["m_AlphaTextures"][idx][k]=v;return d
    reject(lambda:local_rows(ptr_change(0,"m_FileID",1),textures,base),"local_pointer")
    reject(lambda:local_rows(ptr_change(0,"m_PathID",29),textures,base),"alpha_order")
    reject(lambda:local_rows({"m_SplatDatabase":{}},textures,base),"alpha_population")
    reject(lambda:local_rows(data,{29:textures[29]},base),"binary_texture")
    reject(lambda:local_rows(data,{28:dict(t,m_MipCount=2),29:textures[29]},base),"texture_metadata")
    reject(lambda:local_rows(data,{28:dict(t,**{"image data":b"bad"}),29:textures[29]},base),"public_raw")
    reject(lambda:local_rows(data,{28:dict(t,m_StreamData={"offset":0,"size":4,"path":"external"}),29:textures[29]},base),"texture_stream")
    bad=copy.deepcopy(base);bad["alpha"][1]["id"]=28
    reject(lambda:sample(bad),"identity")
    reject(lambda:same(base,base,False),"public_order")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);orig=b"%YAML 1.1\nfixture";meta=b"fileFormatVersion: 2\nguid: "+base["guid"].encode()+b"\n"
        (root/"authored.input.bytes").write_bytes(orig);(root/"copy.import.bytes").write_bytes(orig)
        (root/"authored.meta.bytes").write_bytes(meta);(root/"copy.meta.bytes").write_bytes(meta_replace(meta,base["guid"],dest["guid"]))
        (root/"baseline.saved.bytes").write_bytes(b"A");(root/"copy.saved.bytes").write_bytes(b"B")
        r=dict(run_id=run,status="OBSERVED_AUTHORED_ALPHA_LOCAL_LINK",phase="complete",unity_version="2021.3.45f2",backend="Vulkan",
            private_guard=True,cleanup_exact=True,baseline_unchanged=True,copy_meta_exact=True,original_inputs=False,
            production_integration=False,setter_after_authoring=False,copy_asset_exact=True,authored_representation="yaml",
            authored_bytes=len(orig),authored_sha256=sha(orig),copy_import_bytes=len(orig),copy_import_sha256=sha(orig),
            authored=base,copy_import=dest,baseline_saved=dict(bytes=1,sha256=sha(b"A"),sample=base),
            copy_saved=dict(bytes=1,sha256=sha(b"B"),sample=dest))
        def rd(_raw,_s):return data,textures
        q=validate(r,run,root,rd);check(q["binary_ordered_local_alpha_rows"]==4 and q["public_raw_saved_matches"]==2 and not q["original_terrain_links_loaded"])
        for k,v,why in (("original_inputs",True,"receipt"),("setter_after_authoring",True,"receipt"),
            ("copy_asset_exact",False,"copy_exact_observation"),("authored_representation","non_yaml","authored_representation"),
            ("copy_import_sha256","0"*64,"snapshot_hash"),("cleanup_exact",False,"receipt")):
            reject(lambda k=k,v=v:validate(dict(r,**{k:v}),run,root,rd),why)
        reject(lambda:validate(r,run,root,lambda blob,_s:(data,textures if blob==b"A" else {28:t,29:dict(textures[29],**{"image data":b"diff"})})),"binary_payload_parity")
        (root/"copy.meta.bytes").write_bytes(meta)
        reject(lambda:validate(r,run,root,rd),"meta_exact")
    return n
def main():
    if len(sys.argv)==2 and sys.argv[1]=="--self-test":
        print("PASS alpha local-link controls "+str(controls()));return 0
    root=Path(sys.argv[1]);run=sys.argv[2];outcome=sys.argv[3]
    out=dict(status="INCONCLUSIVE_AUTHORED_ALPHA_LOCAL_LINK",diagnostic_complete=False,private_guard=False,
             original_inputs=False,original_terrain_links_loaded=False,full_dependency_closure_proven=False,
             production_integration=False,device=False,XAPK=False)
    try:
        need(root.is_dir() and not root.is_symlink() and bound(root/"editor-output-private",512).decode("ascii").strip()==run,"guard")
        out["private_guard"]=True
        r=json.loads(bound(root/"receipt.json",65536));need(type(r) is dict and r.get("run_id")==run,"receipt")
        phase=r.get("phase");out["editor_phase"]=phase if type(phase) is str and phase in PHASES else "unknown"
        need(outcome=="success","receipt")
        out.update(validate(r,run,root))
    except Reject as e:out["failure_category"]=str(e) if str(e) in REASONS else "contract_rejected"
    except Exception:out["failure_category"]="reader_or_receipt_unproven"
    print("GT_ALPHA_LOCAL_LINK "+json.dumps(out,sort_keys=True));return 0 if out["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
