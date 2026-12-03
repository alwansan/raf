"""Private standalone native-alpha import diagnostic.

Exact class28 documents are extracted from a freshly authenticated same-instance
export. No TerrainData document or original asset GUID is admitted to the
editor. Standalone fixture identities are diagnostic, not restored subasset
identity. No raw payloads, hashes, identifiers or error strings are published.
"""
import argparse,contextlib,hashlib,json,os,re,struct
from pathlib import Path
from collections import Counter
from tools.gt_terrain_alpha_sampler import audit as s
p,binding,ex=s.prev,s.bind,s.ex
counted=s.counted
ROOT=Path("clients/GT/sessions/20261202-terrain-source")
PRIOR=ROOT/"terrain-alpha-sampler-actual-47016318307.json"
PRIOR_BLOB="e0640d581f178d54371d4f4c9efaf9c1da746c75"
MAX=128*1024**2
PASS="PASS_NATIVE_ALPHA_STANDALONE_SAVED"
STAGE="PREPARED_PRIVATE_NATIVE_ALPHA_STANDALONE"
FIELDS=tuple(p.FIELDS)
EXTRA=("m_ColorSpace","m_TextureDimension","m_IsReadable")
def need(ok):
    if not ok:raise ValueError("native_alpha_import_contract")
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path,limit=MAX):
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=limit)
    raw=path.read_bytes();need(0<len(raw)<=limit);return raw
def write(path,raw):
    with path.open("xb") as f:f.write(raw)
def history():
    plan=s.plan();r=s.c.pinned_json(PRIOR,PRIOR_BLOB);q=r["observed"]
    need(r["run"]==47016318307 and r["conclusion"]=="success" and r["new_controls_passed"]==10
         and q["status"]==s.PASS and q["sampler_observations_equal"]==396
         and q["sampler_documents_all_six_equal"]==66 and q["sampler_field_states"]=={k:{"equal":66} for k in s.FIELDS}
         and binding.qualified(q["prior_binding_recheck"]) and q["prior_binding_recheck"]["alpha_link_states"]=={"same_file_local_equal":66}
         and q["source_unchanged"] is True and q["verified_export_input_bytes"]==233248736 and q["serialized_export_inputs_verified_unchanged"]==32
         and q["Unity_import_verified"] is False and q["production_integration"] is False and q["XAPK"] is False)
    return plan
def typed_extra(tree):
    d={}
    for k in EXTRA:
        v=tree[k]
        if k=="m_IsReadable":need(type(v) in (bool,int) and v in (0,1));v=int(v)
        else:need(type(v) is int)
        d[k]=v
    need(d["m_TextureDimension"]==2 and d["m_ColorSpace"] in (0,1))
    return d
def snapshot(tree):
    data=p.source_bytes(tree);base=p.snapshot(tree);v=base[2]
    need(set(v)==set(FIELDS) and 0<v["m_Width"]<=8192 and 0<v["m_Height"]<=8192
         and 1<=v["m_MipCount"]<=16 and 0<v["m_TextureFormat"]<=255
         and v["m_ImageCount"]==1 and 0<v["m_CompleteImageSize"]<=p.MAX_BYTES)
    sample=s.source_values(tree);need(all(a=="admitted" for a,x in sample.values()))
    vals={k:(struct.unpack("<i",x)[0] if k=="m_MipBias" else x) for k,(a,x) in sample.items()}
    return dict(raw_bytes=len(data),raw_sha256=sha(data),integers=v,sampler=vals,extra=typed_extra(tree))
def extra_equal(src,f):
    for k,v in src.items():
        raw=p.scalar(f[k]);need(re.fullmatch(r"(?:0|[1-9][0-9]*)",raw) and len(raw)<=10 and int(raw)==v)
def null_pointers(node):
    import yaml
    if isinstance(node,yaml.MappingNode):
        d=p.node_mapping(node)
        if "fileID" in d:
            need(set(d)=={"fileID"} and p.scalar(d["fileID"])=="0")
        else:
            # A detached document must not keep an unresolved GUID pointer.
            need("guid" not in d)
            for x in d.values():null_pointers(x)
    elif isinstance(node,yaml.SequenceNode):
        for x in node.value:null_pointers(x)
    else:need(isinstance(node,yaml.ScalarNode))
def isolate(raw,fid):
    import yaml
    need(type(fid) is int and fid!=0 and -(2**63)<=fid<2**63 and 0<len(raw)<=MAX)
    text=raw.decode("utf-8");need(text.startswith("%YAML 1.1"))
    hs=list(ex.yaml_audit.DOC.finditer(text));need(0<len(hs)<=65536)
    ids=[int(h[2]) for h in hs];need(len(ids)==len(set(ids)) and all(ex.yaml_audit.pid(i) for i in ids))
    head=text[:hs[0].start()]
    need(head in ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n","%YAML 1.1\r\n%TAG !u! tag:unity3d.com,2011:\r\n"))
    found=[(i,h) for i,h in enumerate(hs) if int(h[2])==fid]
    need(len(found)==1 and int(found[0][1][1])==28 and "stripped" not in found[0][1].group(0))
    i,h=found[0];end=hs[i+1].start() if i+1<len(hs) else len(text);body=text[h.end():end]
    need(not any(isinstance(e,yaml.AliasEvent) for e in yaml.parse(body,Loader=yaml.BaseLoader)))
    root=yaml.compose(body,Loader=yaml.BaseLoader);fields=p.node_mapping(root);need(set(fields)=={"Texture2D"})
    null_pointers(fields["Texture2D"]);f=p.node_mapping(fields["Texture2D"])
    if "m_StreamData" in f:
        stream=p.node_mapping(f["m_StreamData"])
        need(set(stream)=={"offset","size","path"} and all(p.scalar(stream[k])=="0" for k in ("offset","size")) and p.scalar(stream["path"])=="")
    return (head+text[h.start():end]).encode("utf-8"),f
def meta(g,fid):
    need(re.fullmatch("[0-9a-f]{32}",g) and g!="0"*32 and type(fid) is int and fid!=0)
    return ("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  externalObjects: {}\n"
            "  mainObjectFileID: "+str(fid)+"\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()
def stage_sources(dest,model,rows):
    import UnityPy
    wanted={x for z in model.values() for x in z};out={};need(len(wanted)==66)
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            need(env.file.unity_version==s.dep.shapes.EXPECTED_VERSION)
            for key in sorted(wanted):
                if key[0]!=owner:continue
                obj=env.file.objects.get(key[1]);need(obj is not None and s.prior.native_id(obj,key[1],s.alpha.TARGET))
                out[key]=snapshot(obj.read_typetree(check_read=True))
            del env
    need(set(out)==wanted);return out
def protect(root,path,files):
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()))
    rel=path.relative_to(root).as_posix();digest=sha(read(path))
    need(rel not in files or files[rel]==digest);files[rel]=digest
def verify_protected(root,files):
    need(type(files) is dict and len(files)==66)
    for rel,digest in files.items():
        need(type(rel) is str and not rel.startswith("/") and "\\" not in rel and all(x not in ("",".","..") for x in rel.split("/")))
        path=root
        for part in rel.split("/"):
            path=path/part;need(not path.is_symlink())
        need(path.resolve().is_relative_to(root.resolve()) and sha(read(path))==digest)
def stage(args):
    counts,rows,catalog,prior_rows=history()
    ex.verify_original(args.source,rows);ex.verify_staged(args.destination,rows)
    need(not args.private.exists() and not args.seal.exists() and re.fullmatch(r"[0-9]+-[0-9]+-[0-9a-f]{40}",args.run_id))
    model=binding.source_model(args.destination,counts,rows,catalog,prior_rows)
    tr,w1,b02=[ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
    b=binding.compare_fields(model,tr,w1,b02,args.project)
    need(binding.qualified(b) and b["alpha_link_states"]=={"same_file_local_equal":66})
    _,textures=binding.mappings(model,tr,w1,b02);source=stage_sources(args.destination,model,rows)
    need(set(source)==set(textures))
    args.private.mkdir(mode=0o700);files={};items=[];used=set();total=0
    for i,key in enumerate(sorted(source)):
        src=source[key];ptr=textures[key];path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
        isolated,f=isolate(read(path),ptr[1]);payload_state,payload=counted.counted_bytes(f)
        need(payload_state=="counted_hex_length_verified" and len(payload)==src["raw_bytes"] and sha(payload)==src["raw_sha256"])
        expected=(src["raw_bytes"],bytes.fromhex(src["raw_sha256"]),src["integers"])
        need(all(p.compare_int(expected,f,k)=="integer_equal" for k in FIELDS))
        values={k:("admitted",struct.pack("<i",v) if k=="m_MipBias" else v) for k,v in src["sampler"].items()}
        need(all(v=="equal" for v in s.compare_values(values,s.export_values(f)).values()));extra_equal(src["extra"],f)
        g=sha(("GT_STANDALONE_ALPHA:"+args.run_id+":"+str(i)).encode())[:32]
        need(g not in used and g not in {v[0] for v in textures.values()});used.add(g)
        m=meta(g,ptr[1]);label=f"a{i:02d}";total+=len(isolated)
        need(total<=512*1024**2)
        write(args.private/(label+".asset.bytes"),isolated);write(args.private/(label+".meta.bytes"),m)
        protect(args.project,path,files);protect(args.project,path.with_name(path.name+".meta"),files)
        items.append(dict(index=i,guid=g,file_id=ptr[1],asset_bytes=len(isolated),asset_sha256=sha(isolated),
                          meta_sha256=sha(m),**src))
    need(len(items)==66 and len(files)==66)
    cfg=dict(run_id=args.run_id,items=items)
    raw=(json.dumps(cfg,separators=(",",":"))+"\n").encode();need(len(raw)<=256*1024)
    write(args.private/"input.json",raw);write(args.seal,(json.dumps(dict(input_sha256=sha(raw),protected=files))+"\n").encode())
    verify_protected(args.project,files);ex.verify_staged(args.destination,rows);ex.verify_original(args.source,rows)
    return dict(status=STAGE,native_alpha_inputs=66,protected_export_files=66,raw_payload_admitted=66,
                sampler_fields_admitted=396,integer_fields_admitted=396,extra_fields_admitted=198,
                original_assets_withheld_until_private_guard=True,terrain_documents_staged=0,
                source_unchanged=True,production_integration=False,device=False,XAPK=False)
def binary_snapshot(raw,fid):
    import UnityPy
    from UnityPy.files.SerializedFile import SerializedFile
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        file=UnityPy.load(raw).file;need(isinstance(file,SerializedFile) and file.unity_version=="2021.3.45f2")
        need(type(file.objects) is dict and len(file.objects)==1 and fid in file.objects)
        obj=file.objects[fid];need(obj.type.name=="Texture2D" and obj.type.value==28 and getattr(file,"_enable_type_tree",False) is True)
        return snapshot(obj.read_typetree(check_read=True))
def equal_snapshot(src,saved):
    return {k:saved[k]==src[k] for k in ("raw_bytes","raw_sha256","integers","sampler","extra")}
def verify(args):
    counts,rows,catalog,prior_rows=history()
    ex.verify_original(args.source,rows);ex.verify_staged(args.destination,rows)
    seal=json.loads(read(args.seal,256*1024));verify_protected(args.project,seal["protected"])
    q=dict(status="INCONCLUSIVE_NATIVE_ALPHA_STANDALONE",source_unchanged=True,protected_export_rehash=True,
           editor_guard=False,standalone_identity_only=True,original_terrain_links_loaded=False,
           original_guid_preservation_proven=False,runtime_gpu_pixels_proven=False,production_integration=False,device=False,XAPK=False)
    try:
        raw=read(args.private/"input.json",256*1024);need(sha(raw)==seal["input_sha256"])
        cfg=json.loads(raw);need(cfg["run_id"]==args.run_id and len(cfg["items"])==66)
        for i,x in enumerate(cfg["items"]):
            label=f"a{i:02d}";need(x["index"]==i and sha(read(args.private/(label+".asset.bytes")))==x["asset_sha256"]
                and sha(read(args.private/(label+".meta.bytes"),256*1024))==x["meta_sha256"])
        need(read(args.private/"editor-output-private",512).decode().strip()==args.run_id);q["editor_guard"]=True
        r=json.loads(read(args.private/"receipt.json",256*1024))
        need(r["run_id"]==args.run_id and r["input_sha256"]==seal["input_sha256"] and r["private_guard"] is True
             and r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan"
             and r["production_integration"] is False and r["original_terrain_links_loaded"] is False)
        need(type(r["items"]) is list and len(r["items"])==66 and r["cleanup_exact"] is True)
        fields=Counter();states=Counter();public=0;complete=0
        for i,(x,y) in enumerate(zip(cfg["items"],r["items"],strict=True)):
            need(y["index"]==i)
            state=y["state"];need(state in ("saved","import_rejected","public_metadata_rejected","save_rejected","cleanup_rejected"))
            states[state]+=1
            if state!="saved":continue
            need(y["public_exact"] is True);public+=1
            saved=read(args.private/f"a{i:02d}.saved.bytes");need(sha(saved)==y["saved_sha256"] and len(saved)==y["saved_bytes"])
            try:results=equal_snapshot(x,binary_snapshot(saved,x["file_id"]))
            except Exception:fields["binary_unproven"]+=1;continue
            fields.update(k for k,v in results.items() if v)
            complete+=all(results.values())
        ok=args.exit_code=="success" and r["status"]=="OBSERVED_STANDALONE_ALPHA" and complete==66 and public==66
        q.update(status=PASS if ok else "PARTIAL_NATIVE_ALPHA_STANDALONE",editor_state_counts=dict(states),
                 public_exact=public,independent_saved_matches=dict(fields),complete_saved=complete,cleanup_exact=True)
    except Exception:q["failure_category"]="private_import_receipt_unproven"
    finally:
        verify_protected(args.project,seal["protected"]);ex.verify_staged(args.destination,rows);ex.verify_original(args.source,rows)
    return q
def main():
    p0=argparse.ArgumentParser();p0.add_argument("mode",choices=("stage","verify"))
    for k in ("source","destination","project","trace","w1","b02","private","seal","report"):p0.add_argument("--"+k,type=Path)
    p0.add_argument("--run-id");p0.add_argument("--exit-code");args=p0.parse_args()
    try:q=stage(args) if args.mode=="stage" else verify(args)
    except Exception:q=dict(status="INCONCLUSIVE_NATIVE_ALPHA_STANDALONE",phase=args.mode,production_integration=False,device=False,XAPK=False)
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_ALPHA_NATIVE_IMPORT_"+args.mode.upper()+" "+json.dumps(q,sort_keys=True))
    return 0 if q["status"] in (PASS,STAGE) else 2
if __name__=="__main__":raise SystemExit(main())
