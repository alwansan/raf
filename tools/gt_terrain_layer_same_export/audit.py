"""First bounded TerrainLayer same-export pointer and scalar comparison.
No original asset, source identity, export GUID or payload is published.
"""
import argparse
import contextlib
import hashlib
import json
import math
import os
import struct
from collections import Counter
from pathlib import Path
from tools.gt_terrain_layer_external import audit as ext
from tools.gt_ambient_level38_same_export import audit as yaml_audit
from scripts import b21_stage_light_lineage as b21
from scripts.w1_stage_zip2_owners import stage as stage_files, fingerprint, safe

a,r,c,scene,prior=ext.a,ext.r,ext.c,ext.scene,ext.prior
OWNER,PROVIDER=ext.OWNER,ext.PROVIDER
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-external-actual-46919774473.json")
RECEIPT_BLOB="15a4648b4eeea074cd15f8a9c116fa563a8c714e"
FIELDS=ext.layer.FIELDS
SCALARS=("m_Metallic","m_Smoothness","m_NormalScale")
STAGE="PASS_BOUNDED_TERRAINLAYER_EXPORT_SOURCE_STAGE"
PASS="PASS_SCOPED_TERRAINLAYER_SAME_EXPORT_FIELDS"

def plan():
    rows,catalog=ext.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46919774473 and x["status"]==ext.PASS
              and x["source_commit"]==scene.PIN
              and x["verified_owners"]==x["unchanged_owners"]==x["observed_owners"]==2
              and x["scoped_five_external_links_resolved"] is True
              and x["all_75_retained_layer_pointer_states_accounted"] is True
              and x["distinct_candidate_target_count"]==x["distinct_resolved_target_count"]==3
              and x["external_candidate_counts"]==ext.EXPECTED
              and x["baseline_replay_matches_retained_owner"] is True
              and x["reobserved_owner_field_states"]==ext.BASELINE
              and x["owners"][PROVIDER]["texture_headers"]==1123
              and x["owners"][OWNER]["texture_headers"]==416
              and x["full_dependency_closure_proven"] is False
              and x["terrain_layer_payload_verified"] is False
              and x["same_export_mapping_proven"] is False,"prior_external_receipt")
    return rows,catalog

def verify_original(source,rows):
    r.authenticate_manifest(source)
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({p.name for p in root.iterdir()}==set(rows),"source_population")
    for k,pin in rows.items():
        r.verify_payload(source,{"provider":k,"pin":pin})

def verify_staged(dest,rows):
    root=scene.safe(dest/"Raft_Data",True)
    a.require({p.name for p in root.iterdir()}==set(rows),"staged_population")
    for k,p in rows.items():
        path=root/k
        safe(path)
        a.require(fingerprint(path)==(p["bytes"],p["sha256"]),"staged_digest")

def source_model(dest,catalog):
    import UnityPy
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        env=UnityPy.load(str(dest/"Raft_Data"/OWNER))
        provider=UnityPy.load(str(dest/"Raft_Data"/PROVIDER))
        obs=ext.layer.inspect(env,OWNER,catalog)
        targets=ext.target_headers(provider)
        a.require(obs["counts"]=={"headers":14,"strict_decoded":14,"typed_headers":14}
                  and len(obs["headers"])==416 and len(targets["headers"])==1123
                  and targets["invalid_headers"]==0,"source_header_population")
        index={OWNER:obs["headers"],PROVIDER:targets["headers"]}
        model={}
        state={k:Counter() for k in FIELDS}
        unique=set()
        for ident,obj in env.file.objects.items():
            if scene.kind(obj)!=ext.layer.LAYER: continue
            a.require(prior.native_id(obj,ident,ext.layer.LAYER),"layer_identity")
            data=obj.read_typetree(check_read=True)
            a.require(isinstance(data,dict),"source_layer_shape")
            ptrs={}
            for key in FIELDS:
                candidate=prior.pointer(env,OWNER,data,key,catalog)
                s,_=ext.layer.resolve(candidate,index)
                state[key][s]+=1
                a.require(s in ("exact_null","local_typed_header","external_typed_header"),"unresolved_source_pointer")
                ptrs[key]=candidate[1]
                if s=="external_typed_header": unique.add(candidate[1])
            model[(OWNER,ident)]={"pointers":ptrs,"scalars":{k:data[k] for k in SCALARS if k in data}}
        a.require(len(model)==14 and len(unique)==3
                  and {k:dict(v) for k,v in state.items()}==
                    {"m_DiffuseTexture":{"local_typed_header":11,"external_typed_header":3},
                     "m_NormalMapTexture":{"local_typed_header":10,"external_typed_header":2,"exact_null":2},
                     "m_MaskMapTexture":{"exact_null":14}},"source_pointer_partition")
        return model

def stage(source,dest):
    rows,catalog=plan()
    verify_original(source,rows)
    staged=stage_files(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(staged["verified_bytes"]==ext.TOTAL and len(staged["owners"])==2 and not staged["lfs_used"],"stage_budget")
    verify_staged(dest,rows)
    model=source_model(dest,catalog)
    verify_original(source,rows)
    return {"status":STAGE,"selected_owners":2,"verified_bytes":ext.TOTAL,"split_parts":3,
            "source_layer_objects":len(model),"source_pointer_observations":42,
            "source_nonnull_texture_links":26,"source_null_texture_links":16,
            "actual_export":False,"full_dependency_closure_proven":False,"XAPK":False}

def once(s,old,new):
    a.require(s.count(old)==1,"trace_anchor")
    return s.replace(old,new)

def render(raw):
    s=b21.render(raw).decode("utf8")
    s=once(s,'if (asset.ClassID is not (1 or 108)) // Native GameObject1 and Light108 only.',
           'if (asset.ClassID != 1953259897 || asset.Collection.Name != "sharedassets1.assets") // Selected TerrainLayer only.')
    s=once(s,"if (asset.ClassID == 108) nonExportable++;","if (asset.ClassID == 1953259897) nonExportable++;")
    s=once(s,'"nonexportable_light_objects_skipped"','"nonexportable_terrain_layer_objects_skipped"')
    s=once(s,"RAFT_PRIVATE_EXPORT_LIGHT_LINEAGE","RAFT_PRIVATE_EXPORT_TERRAIN_LAYER_LINEAGE")
    a.require(s.count('json.WriteString("export_instance", exportInstance);')==3
              and s.count("FileMode.CreateNew")==3 and s.count("if (asset.ClassID != 28)")==1,"trace_preservation")
    return s.encode("utf8")

def map_rows(trace,cls,wanted,exact=False):
    out={}
    seen=set()
    # Count aliases against all rows in the same typed trace, not merely selected targets.
    all_pointers=Counter()
    for row in trace["objects"]:
        a.require(isinstance(row,dict) and type(row.get("class_id")) is int
                  and row["class_id"]==cls,"trace_class")
        src=row.get("source")
        a.require(isinstance(src,dict) and set(src)=={"owner","path_id"}
                  and isinstance(src["owner"],str) and yaml_audit.pid(src["path_id"]),"trace_identity")
        ident=(src["owner"],src["path_id"])
        a.require(ident not in seen,"duplicate_trace_source")
        seen.add(ident)
        if ident not in wanted:
            a.require(not exact,"unexpected_layer_trace")
            # Only a valid external trace can be a relevant alias.
            try:
                p=yaml_audit.trace_pointer(row["export"])
                all_pointers[p[:2]]+=1
            except Exception: continue
            continue
        p=yaml_audit.trace_pointer(row["export"])
        out[ident]=p
        all_pointers[p[:2]]+=1
    a.require(set(out)==set(wanted) and all(all_pointers[p[:2]]==1 for p in out.values()),"missing_or_aliased_trace")
    return out

def maps(model,tr,w1,b02):
    yaml_audit.same_instance(tr,w1,b02)
    a.require(tr.get("nonexportable_terrain_layer_objects_skipped")==0,"layer_nonexportable")
    wanted={v for row in model.values() for v in row["pointers"].values() if v is not None}
    layers=map_rows(tr,ext.layer.LAYER[1],set(model),exact=True)
    textures=map_rows(b02,ext.layer.TEXTURE[1],wanted)
    a.require(not ({p[:2] for p in layers.values()} & {p[:2] for p in textures.values()}),"cross_class_trace_alias")
    return layers,textures

def pointer_state(source,actual,field,textures,texture_file):
    if field not in actual: return "export_field_absent"
    try:
        got=yaml_audit.export_pointer(actual[field])
    except Exception: return "export_pointer_unproven"
    target=source[field]
    if target is None: return "null_equal" if got is None else "pointer_drift"
    want=textures[target]
    if got!=want: return "pointer_drift"
    try: texture_file(want)
    except Exception: return "export_texture_file_unproven"
    return "same_instance_pointer_equal"

def bits(v):
    if type(v) not in (int,float) or not math.isfinite(v): raise ValueError("scalar_shape")
    return struct.pack("<f",v)

def scalar_state(source,actual,key):
    if key not in source: return "source_field_absent"
    if key not in actual: return "export_field_absent"
    try: return "float32_equal" if bits(source[key])==bits(actual[key]) else "float32_drift"
    except Exception: return "scalar_shape_unproven"

def compare(args):
    rows,catalog=plan()
    verify_original(args.source,rows)
    verify_staged(args.destination,rows)
    model=source_model(args.destination,catalog)
    tr,w1,b02=[yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    layers,textures=maps(model,tr,w1,b02)
    states={k:Counter() for k in (*FIELDS,*SCALARS)}
    checked=set()
    documents=0
    def texture_file(p):
        if p in checked: return
        path=yaml_audit.file_for_guid(args.project,p[0],{".png",".tga",".jpg",".jpeg",".dds",".exr",".asset"})
        a.require(path.stat().st_size>0,"empty_texture_file")
        checked.add(p)
    for ident,row in model.items():
        p=layers[ident]
        try:
            doc=yaml_audit.doc_body(yaml_audit.file_for_guid(args.project,p[0],{".terrainlayer",".asset"}),
                                    ext.layer.LAYER[1],p[1],"TerrainLayer")
        except Exception:
            for k in states: states[k]["layer_document_unproven"]+=1
            continue
        documents+=1
        for k in FIELDS: states[k][pointer_state(row["pointers"],doc,k,textures,texture_file)]+=1
        for k in SCALARS: states[k][scalar_state(row["scalars"],doc,k)]+=1
    a.require(all(sum(v.values())==14 for v in states.values()),"field_partition")
    pointers=sum(states[k]["same_instance_pointer_equal"]+states[k]["null_equal"] for k in FIELDS)
    scalars=sum(states[k]["float32_equal"] for k in SCALARS)
    verify_staged(args.destination,rows)
    verify_original(args.source,rows)
    complete=documents==14 and pointers==42 and scalars==42
    return {"status":PASS if complete else "PARTIAL_TERRAINLAYER_SAME_EXPORT_FIELDS",
            "actual_export":True,"same_instance_trace_mapping_proven":True,
            "source_unchanged":True,"layer_documents_compared":documents,
            "pointer_observations_equal":pointers,"float32_observations_equal":scalars,
            "distinct_texture_targets_mapped":len(textures),"texture_export_files_verified":len(checked),
            "field_states":{k:dict(v) for k,v in states.items()},
            "scoped_layer_fields_match":complete,"same_export_mapping_proven":documents==14 and pointers==42,
            "full_dependency_closure_proven":False,"texture_payload_or_importer_verified":False,
            "terrain_layer_payload_verified":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","trace","compare"))
    for key in ("source","destination","project","trace","w1","b02","report","base-helper"):
        p.add_argument("--"+key,type=Path)
    x=p.parse_args()
    if x.mode=="trace":
        a.require(x.base_helper.is_file() and not x.base_helper.is_symlink() and not x.destination.exists()
                  and not x.destination.is_symlink() and not x.destination.parent.is_symlink(),"trace_path")
        raw=render(x.base_helper.read_bytes())
        with x.destination.open("xb") as f: f.write(raw)
        print("GT_TERRAINLAYER_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:
        report=stage(x.source,x.destination) if x.mode=="stage" else compare(x)
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAINLAYER_EXPORT","phase":x.mode,
                "same_export_mapping_proven":False,"production_integration":False,"XAPK":False}
    x.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAINLAYER_EXPORT_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
