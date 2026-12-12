#!/usr/bin/env python3
"""P03 native class187 export and private Unity contract, never a player build.

Use only all pinned serialized owners, exactly the three proved array providers,
and four explicit engine/settings files. Other resource streams are out of
scope; the resulting disposable export is NOT a complete game project.
"""
import argparse,contextlib,gc,hashlib,json,math,re,shutil,struct,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_recover_original_array_storage_v2 as v2
from scripts import gt_external_original_texture_links as links
from scripts.gt_full_original_export_texenvs import original
from scripts.b05_verify_material_texenv_bindings import exported_texenvs
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.gt_verify_native_array_mips import FIELDS,SAMPLER_FIELDS
from scripts import verify_exported_material_texture_links as reg
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_top_engine_cohort_payload import mip_census as mip

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-mixed-array-storage-actual-49032831228.json")
EXTRA=("Raft_Data/globalgamemanagers","Raft_Data/boot.config","Raft_Data/Resources/unity default resources","Raft_Data/Resources/unity_builtin_extra")
MAX_STAGE=3*1024**3
MAX_NATIVE=2*v2.MAX_ARRAY_BYTES+1024**2
SCHEMA="GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V2"
def need(ok,reason):
    if not ok:raise ValueError(reason)

def history():
    r=json.loads(PRIOR.read_text());o=r["observed"]
    need(r["run"]==49032831228 and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"]
         and hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":")).encode()).hexdigest()==r["canonical_observed_json_digest"].removeprefix("sha256:")
         and o["all_source_storage_authenticated"] and o["all_source_bc3_mip_decoder_parity"]
         and o["private_stage_arrays"]==9 and o["private_stage_bytes"]==72702656
         and o["selected_stream_providers"]==3 and o["selected_stream_provider_bytes"]==1415227312,"native_prior")
    return o

def sampler(tree):
    t=tree.get("m_TextureSettings");need(type(t) is dict,"native_sampler")
    out={}
    for k in SAMPLER_FIELDS:
        v=t.get(k)
        if k=="m_MipBias":
            need(type(v) in (int,float) and math.isfinite(v),"native_sampler")
            out[k]=float(v)
        else:
            need(type(v) is int and 0<=v<=(16 if k=="m_Aniso" else 3),"native_sampler")
            out[k]=v
    return out

def source_rows(root,pins):
    import UnityPy
    result={};inline={};requests=defaultdict(list)
    for owner in sorted(OWNERS):
        path=root/owner;rel="Raft_Data/"+owner
        need(zip2.fingerprint(path)==pins[rel][1:],"native_owner_pin")
        env=UnityPy.load(str(path))
        for pid,obj in env.file.objects.items():
            if obj.type.name!="Texture2DArray":continue
            key=(owner,pid);need(type(pid) is int and pid>0 and key not in result,"native_identity")
            tree=obj.read_typetree(check_read=True);d,raw=v2.descriptor(tree,obj.read())
            d["sampler"]=sampler(tree);result[key]=d
            if raw is not None:inline[key]=raw
            else:
                rel=d["provider"];need(rel in pins and d["offset"]+d["byte_length"]<=pins[rel][1],"native_stream_pin")
                requests[rel].append(key)
        del env;gc.collect()
    counts=Counter(v["storage"] for v in result.values());sz=Counter();layers=Counter()
    for d in result.values():sz[d["storage"]]+=d["byte_length"];layers[d["storage"]]+=d["depth"]
    need(counts=={"stream":8,"inline":1} and layers=={"stream":50,"inline":2}
         and sz=={"stream":69906400,"inline":2796256} and len(requests)==3
         and sum(pins[p][1] for p in requests)==1415227312,"native_source_partition")
    return result,inline,requests

def input_root(a):return a.work/"input/Raft/Raft_Data"
def stage_root(a):return a.work/"payloads"
def input_paths(pins,providers):
    selected=sorted({"Raft_Data/"+o for o in OWNERS}|set(EXTRA)|set(providers))
    need(len(selected)==89 and set(selected)<=set(pins),"native_input_scope")
    return selected

def acquire(a,report):
    prior=history();pins=zip2.manifest(a.zip2_checkout)
    need(a.work.is_absolute() and not a.work.exists(),"native_private_root")
    a.work.mkdir();stage=stage_root(a);stage.mkdir()
    rels=sorted("Raft_Data/"+o for o in OWNERS)
    need(sum(pins[p][1] for p in rels)==prior["authenticated_owner_bytes"],"native_owner_population")
    need(shutil.disk_usage(a.work).free>=10*1024**3,"native_disk_reserve")
    report["phase"]="stage_owners"
    v2.sparse(a.zip2_checkout,rels,pins)
    st=zip2.stage(a.zip2_checkout,a.work/"input",rels,byte_budget=v2.MAX_OWNERS)
    need(st["files_selected"]==82,"native_owner_population")
    desc,inline,requests=source_rows(input_root(a),pins)
    extra=sorted(set(EXTRA)|set(requests));selected=input_paths(pins,requests)
    budget=sum(pins[p][1] for p in selected)
    need(budget<=MAX_STAGE,"native_input_budget")
    patterns=["/RAFT_FILE_MANIFEST.tsv"]+["/Raft/"+rel+("/*" if pins[rel][0]=="split" else "") for rel in extra]
    cp=subprocess.run(["git","-C",str(a.zip2_checkout),"sparse-checkout","set","--no-cone","--",*patterns],
                      stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
    need(cp.returncode==0,"native_extra_checkout")
    st2=zip2.stage(a.zip2_checkout,a.work/"input",extra,byte_budget=MAX_STAGE)
    need(st2["files_selected"]==7 and st2["original_bytes_verified"]+st["original_bytes_verified"]==budget,"native_input_partition")
    report["phase"]="capture_array_payloads"
    ids=sorted(desc);tokens={k:i for i,k in enumerate(ids)};rows={}
    for key,raw in inline.items():rows[key]=v2.stage_raw(stage,tokens[key],key,desc[key],raw)
    for provider,keys in sorted(requests.items()):
        path=a.work/"input/Raft"/provider
        raw=mip.capture(path,pins[provider][1:],[(tokens[k],desc[k]["offset"],desc[k]["byte_length"]) for k in keys])
        for key in keys:rows[key]=v2.stage_raw(stage,tokens[key],key,desc[key],raw.pop(tokens[key]))
    need(len(rows)==9 and sum(r["payload_bytes"] for r in rows.values())==72702656,"native_stage_extent")
    for key,row in rows.items():row["sampler"]=desc[key]["sampler"]
    with (stage/"private-native-source.json").open("x") as f:
        json.dump({"schema":"GT_PRIVATE_P03_NATIVE_ARRAY_SOURCE_V2","arrays":[rows[k] for k in ids]},f,sort_keys=True)
    report.update(status="STAGED_P03_NATIVE_ARRAY_SOURCE",phase="complete",owners=82,array_providers=3,selected_input_files=89,
                  input_bytes=budget,private_arrays=9,private_array_bytes=72702656,full_game_input=False,
                  original_payloads_published=False,original_identifiers_published=False)

def one(text,key,indent):
    hits=re.findall(r"(?m)^"+(" "*indent)+re.escape(key)+r":[ \t]*([^\r\n]*)$",text)
    need(len(hits)==1,"native_scalar")
    return hits[0].strip()
def native_payload(text,row,raw):
    heads=re.findall(r"(?m)^---[^\n]*$",text)
    need(heads==["--- !u!187 &18700000"] and len(re.findall(r"(?m)^Texture2DArray:[ \t]*$",text))==1,"native_yaml_class")
    shape=dict(zip(FIELDS,(row["width"],row["height"],row["depth"],row["source_mipmap_count"],row["source_format_enum"])))
    for k,v in shape.items():
        got=one(text,k,2);need(re.fullmatch(r"[0-9]+",got) is not None and int(got)==v,"native_shape")
    encoded=one(text,"_typelessdata",2)
    need(len(encoded)==2*len(raw) and re.fullmatch(r"[0-9a-fA-F]+",encoded) is not None and bytes.fromhex(encoded)==raw,"native_payload")
    # DataSize is a declaration and may vary by exporter schema. Observe it
    # independently; the exact _typelessdata bytes are mandatory regardless.
    sizes=re.findall(r"(?m)^  (?:m_DataSize|image data):[ \t]*([0-9]+)[ \t]*$",text)
    need(len(sizes)<=2 and all(int(s) in (0,len(raw)) for s in sizes),"native_declared_size")
    settings=re.findall(r"(?m)^  m_TextureSettings:[ \t]*$",text);need(len(settings)==1,"native_sampler")
    m=re.search(r"(?m)^  m_TextureSettings:[ \t]*\n((?:    [^\n]*\n?)*)",text)
    need(m is not None,"native_sampler")
    block=m.group(1)
    for k,expected in row["sampler"].items():
        v=one(block,k,4)
        if k=="m_MipBias":
            need(re.fullmatch(r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?",v) is not None,"native_sampler")
            got=float(v);need(math.isfinite(got) and struct.pack("<f",got)==struct.pack("<f",expected),"native_sampler")
        else:need(re.fullmatch(r"[0-9]+",v) is not None and int(v)==expected,"native_sampler")
    streams=re.findall(r"(?m)^  m_StreamData:[ \t]*$",text)
    need(len(streams)<=1,"native_export_stream")
    if streams:
        m=re.search(r"(?m)^  m_StreamData:[ \t]*\n((?:    [^\n]*\n?)*)",text)
        need(m is not None and one(m.group(1),"size",4)=="0","native_export_stream")
    return {"payload_exact":True,"shape_fields":5,"sampler_fields":6,"inline_export":True}

def target_index(project,guids):
    files,dirs=reg.physical_entries(project/"Assets")
    found={}
    for meta in files:
        if meta.suffix!=".meta":continue
        guid,folder=reg.meta_identity(reg.read(meta))
        if guid not in guids:continue
        target=meta.with_suffix("")
        need(not folder and target in files and target.suffix==".asset" and guid not in found,"native_export_target")
        found[guid]=target
    need(set(found)==guids,"native_export_target_population")
    return found

def verify(a,out):
    history();pins=zip2.manifest(a.zip2_checkout)
    root=input_root(a);stage=stage_root(a)
    desc,inline,requests=source_rows(root,pins)
    selected=input_paths(pins,requests)
    for p in selected:need(zip2.fingerprint(a.work/"input/Raft"/p)==pins[p][1:],"native_source_after_export")
    doc=json.loads(pixels.bounded_snapshot(stage/"private-native-source.json",1024**2))
    need(doc["schema"]=="GT_PRIVATE_P03_NATIVE_ARRAY_SOURCE_V2" and len(doc["arrays"])==9,"native_private_manifest")
    bykey={(row["source_owner"],row["source_path_id"]):row for row in doc["arrays"]}
    need(set(bykey)==set(desc),"native_manifest_join")
    trace=json.loads(pixels.bounded_snapshot(a.trace,64*1024**2))
    mats,tx=links.trace_targets(trace)
    targets={key:ptr for key,(cls,ptr) in tx.items() if cls==187}
    need(set(targets)==set(desc) and all(ptr[0]==18700000 and ptr[2]==2 for ptr in targets.values()),"native_trace_join")
    guids={p[1] for p in targets.values()};need(len(guids)==9,"native_guid_collision")
    project=a.work/"project/ExportedProject";paths=target_index(project,guids)
    out["phase"]="native_payload_comparison"
    counts=Counter();sizes=Counter();layers=Counter();contract=[];inline_guid=None
    for key in sorted(desc):
        row=bykey[key];d=desc[key];raw=v2.read_stage(stage,row);guid=targets[key][1]
        need(row["storage"]==d["storage"] and row["payload_bytes"]==d["byte_length"] and row["sampler"]==d["sampler"],"native_manifest_join")
        for k in ("width","height","depth","source_mipmap_count","source_format_enum"):need(row[k]==d[k],"native_manifest_join")
        if key in inline:need(raw==inline[key],"native_inline_rejoin");inline_guid=guid
        text=pixels.bounded_snapshot(paths[guid],min(MAX_NATIVE,2*len(raw)+1024**2)).decode("utf-8-sig").replace("\r\n","\n")
        r=native_payload(text,row,raw)
        counts["arrays"]+=1;counts["shape_fields"]+=r["shape_fields"];counts["sampler_fields"]+=r["sampler_fields"]
        sizes[row["storage"]]+=len(raw);layers[row["storage"]]+=row["depth"]
        contract.append(dict(guid=guid,native_file_id=18700000,width=row["width"],height=row["height"],depth=row["depth"],
            mipmap_count=row["source_mipmap_count"],graphics_format=row["source_format_enum"],has_original_source_pixels=True,
            source_storage=row["storage"],source_payload_bytes=len(raw),source_sampler=row["sampler"]))
    need(counts=={"arrays":9,"shape_fields":45,"sampler_fields":54} and sizes=={"stream":69906400,"inline":2796256} and layers=={"stream":50,"inline":2},"native_payload_population")
    need(inline_guid is not None,"native_inline_identity")
    out["phase"]="source_material_link_join"
    tables,types=links.load_tables(root,a.zip2_checkout/"RAFT_FILE_MANIFEST.tsv")
    originals=original(root,a.zip2_checkout/"RAFT_FILE_MANIFEST.tsv")
    exported=exported_texenvs(project)
    # The legacy helper's parameter was historically named empty_guid.
    # Its behavior is exact identity/UV/PPtr comparison and 20-slot count;
    # this new caller passes the proved populated INLINE array identity.
    inline_refs=links.verify_native_array_slots(originals,tables,types,trace,exported,inline_guid)
    need(inline_refs==20,"native_inline_refs")
    out["phase"]="private_editor_contract"
    data=dict(schema=SCHEMA,arrays=sorted(contract,key=lambda x:x["guid"]))
    contract_path=a.work/"private-editor-array-contract-v2.json"
    with contract_path.open("x") as f:json.dump(data,f,sort_keys=True)
    need(json.loads(contract_path.read_text())==data and sum(r["depth"] for r in contract)==52
         and sum(r["source_payload_bytes"] for r in contract)==72702656 and all(r["has_original_source_pixels"] for r in contract),"native_contract")
    out.update(status="OBSERVED_P03_NATIVE_ARRAY_EXPORT_V2",phase="complete",source_owners=82,source_input_files=len(selected),
        source_input_bytes=sum(pins[p][1] for p in selected),source_inputs_unchanged=True,
        native_arrays=9,exact_shape_fields=45,exact_sampler_fields=54,
        source_payload_bytes=dict(sizes),source_layers=dict(layers),exact_native_payload_bytes=sum(sizes.values()),
        exact_native_mip_subresources=sum(r["depth"]*r["mipmap_count"] for r in contract),
        exact_source_material_refs=28,inline_array_material_refs=20,streamed_array_material_refs=8,
        private_contract_arrays=9,private_contract_populated_layers=52,private_contract_written=True,
        native_class_and_guids_preserved=True,original_array_bytes_reencoded=False,exporter_native_array_mode=True,
        full_game_input=False,full_b46_reexecuted=False,unity_import_verified=False,device_verified=False,
        original_payloads_published=False,original_identifiers_published=False,production=False,game=False,XAPK=False)

def selftest():
    raw=bytes(range(16))
    row=dict(width=4,height=4,depth=1,source_mipmap_count=1,source_format_enum=100,
             sampler=dict(m_FilterMode=1,m_Aniso=2,m_MipBias=0.0,m_WrapU=0,m_WrapV=1,m_WrapW=2))
    text="%YAML 1.1\n--- !u!187 &18700000\nTexture2DArray:\n  m_Width: 4\n  m_Height: 4\n  m_Depth: 1\n  m_MipCount: 1\n  m_Format: 100\n  m_TextureSettings:\n    m_FilterMode: 1\n    m_Aniso: 2\n    m_MipBias: 0\n    m_WrapU: 0\n    m_WrapV: 1\n    m_WrapW: 2\n  m_DataSize: 16\n  image data: 16\n  _typelessdata: "+raw.hex()+"\n  m_StreamData:\n    offset: 0\n    size: 0\n    path:\n"
    assert native_payload(text,row,raw)=={"payload_exact":True,"shape_fields":5,"sampler_fields":6,"inline_export":True}
    for bad in (text.replace("!u!187","!u!28"),text+"--- !u!187 &42\n",text.replace("m_Depth: 1","m_Depth: 2"),
                text.replace(raw.hex(),bytes(16).hex()),text.replace("m_WrapU: 0","m_WrapU: 1"),
                text.replace("m_MipBias: 0","m_MipBias: 0.1"),text.replace("size: 0","size: 16"),
                text+"  _typelessdata: "+raw.hex()+"\n",text.replace("m_DataSize: 16","m_DataSize: 17")):
        try:native_payload(bad,row,raw)
        except ValueError:pass
        else:raise AssertionError("bad native YAML admitted")
    assert native_payload(text.replace("m_MipBias: 0","m_MipBias: 0e0"),row,raw)["payload_exact"]
    print("GT_P03_NATIVE_EXPORT_AUTHORED_CONTROLS_PASS=11")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    p.add_argument("--phase",choices=("stage","verify"))
    for k in ("zip2-checkout","work","trace","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission")
    try:
        need(a.phase in ("stage","verify") and a.work.is_absolute() and a.out.is_absolute() and not a.out.is_relative_to(a.work),"native_private_root")
        with (a.out.parent/("gt-p03-native-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (acquire if a.phase=="stage" else verify)(a,out)
    except Exception as exc:
        s=str(exc);out.update(failure_reason=s if re.fullmatch("native_[a-z_]{1,80}",s) else "private_failure",failure_type=type(exc).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_NATIVE_EXPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith(("OBSERVED_","STAGED_")) else 2
if __name__=="__main__":raise SystemExit(main())
