"""Same-export comparison for the disjoint eleven remaining TerrainLayers."""
import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path
from tools.gt_terrain_layer_remaining import audit as rem

ex,layer=rem.ex,rem.layer
a,c,scene,prior=rem.a,rem.c,rem.scene,rem.prior
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-remaining-descriptors-actual-46927818454.json")
RECEIPT_BLOB="b17fcfb69b86a6644cb818b488592341ee0f9ba2"
PINS=Path("clients/GT/sessions/20261202-terrain-source/terrain-remaining-stream-provider-pins.json")
PINS_BLOB="1e85f3743d7c3bb4dcf177217f96af5cb1111961"
EXPECTED={"sharedassets29.assets.resS":(295782704,7,10),
          "sharedassets35.assets.resS":(731390320,16,11)}
STREAM=1027173024
TOTAL=1063216516
STAGE="PASS_REMAINING_TERRAINLAYER_EXPORT_STAGE"
PASS="PASS_REMAINING_TERRAINLAYER_SAME_EXPORT_FIELDS"

def validate_pins(q):
    a.require(q["status"]=="PINNED_EXACT_REMAINING_TWO_STREAM_PROVIDER_METADATA_NOT_PAYLOAD"
              and q["source_commit"]==scene.PIN
              and q["manifest_blob"]=="4201fda426d80caba36c275ceaddb440b05c5b4e"
              and q["provider_count"]==2 and q["total_provider_bytes"]==STREAM
              and q["total_parts"]==23 and q["raw_provider_bytes_read_in_session"] is False,"stream_receipt")
    rows=q["providers"]
    a.require(set(rows)==set(EXPECTED),"provider_population")
    for name,(size,n,_) in EXPECTED.items():
        pin=rows[name]
        parts=pin["parts"]
        a.require(pin["kind"]=="split" and pin["bytes"]==size
                  and re.fullmatch("[0-9a-f]{64}",pin["sha256"])
                  and re.fullmatch("[0-9a-f]{40}",pin["git_object"])
                  and len(parts)==n and sum(p["bytes"] for p in parts)==size
                  and all(p["name"]==f"part-{i:05d}" and type(p["bytes"]) is int
                          and 0<p["bytes"]<=47185920 and re.fullmatch("[0-9a-f]{40}",p["blob"])
                          for i,p in enumerate(parts)),"stream_part_pins")
    return rows

def plan():
    owners,catalog,scope=rem.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46927818454 and q["conclusion"]=="success"
              and x["status"]==rem.PASS and x["source_commit"]==scene.PIN
              and x["verified_owners"]==x["unchanged_owners"]==2
              and x["verified_bytes"]==rem.TOTAL and x["retained_completed_layers"]==14
              and x["observed_remaining_layers"]==11 and x["local_texture_links"]==21
              and x["exact_null_links"]==12 and x["strict_decoded"]==x["distinct_texture_targets"]==21
              and x["unique_target_states"]==x["link_weighted_states"]=={rem.BOUNDED:21}
              and x["manifest_stream_provider_candidate_counts"]=={k:v[2] for k,v in EXPECTED.items()}
              and x["stream_payload_read"] is False and x["texture_payload_decoded"] is False
              and x["production_integration"] is False and x["XAPK"] is False,"descriptor_receipt")
    a.require(set(x["owners"])==set(owners),"owner_partition")
    for name,v in x["owners"].items():
        n,headers,local,null=rem.EXPECTED[name]
        a.require((v["layers"],v["texture_headers"],v["local_links"],v["exact_null"])==(n,headers,local,null)
                  and v["strict_decoded"]==v["distinct_texture_targets"]==local
                  and v["unique_target_states"]==v["link_weighted_states"]=={rem.BOUNDED:local}
                  and v["manifest_stream_provider_candidate_counts"]=={name+".resS":local},"owner_descriptors")
    resources=validate_pins(c.pinned_json(PINS,PINS_BLOB))
    a.require(not (set(owners)&set(resources)) and sum(p["bytes"] for p in (*owners.values(),*resources.values()))==TOTAL,"combined_budget")
    return owners,resources,catalog,scope

def source_model(dest,owners,catalog,scope):
    import UnityPy
    model={}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for name in sorted(owners):
            env=UnityPy.load(str(dest/"Raft_Data"/name))
            obs=layer.inspect(env,name,catalog)
            targets=rem.collect_targets(name,obs,scope[name]["field_states"])
            seen=Counter()
            for ident,obj in env.file.objects.items():
                if scene.kind(obj)!=layer.LAYER: continue
                a.require(prior.native_id(obj,ident,layer.LAYER),"layer_identity")
                data=obj.read_typetree(check_read=True)
                a.require(isinstance(data,dict),"layer_shape")
                ptrs={}
                for key in ex.FIELDS:
                    candidate=prior.pointer(env,name,data,key,catalog)
                    state,_=layer.resolve(candidate,{name:obs["headers"]})
                    a.require(state in ("local_typed_header","exact_null"),"local_pointer")
                    ptrs[key]=candidate[1]
                    if candidate[1] is not None: seen[candidate[1]]+=1
                model[(name,ident)]={"pointers":ptrs,"scalars":{k:data[k] for k in ex.SCALARS if k in data}}
            a.require(seen==targets and len(seen)==rem.EXPECTED[name][2],"source_target_partition")
            del env,obs
    a.require(len(model)==11 and sum(sum(v is not None for v in row["pointers"].values()) for row in model.values())==21,"model_population")
    return model

def verify_sources(args,owners,resources):
    ex.verify_original(args.source,owners)
    ex.verify_original(args.stream_source,resources)

def verify_inputs(args,owners,resources):
    ex.verify_staged(args.destination,owners)
    ex.verify_staged(args.export_source,{**owners,**resources})

def stage(args):
    owners,resources,catalog,scope=plan()
    verify_sources(args,owners,resources)
    a.require(shutil.disk_usage(args.export_source.parent).free>=TOTAL+6*1024**3,"stage_disk_budget")
    def stage_exact(source,dest,rows,total):
        result=ex.stage_files(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
        a.require(result["verified_bytes"]==total and len(result["owners"])==len(rows) and not result["lfs_used"],"stage_budget")
    stage_exact(args.source,args.destination,owners,rem.TOTAL)
    ex.verify_staged(args.destination,owners)
    model=source_model(args.destination,owners,catalog,scope)
    a.require(not args.export_source.exists(),"export_source_already_exists")
    root=args.export_source/"Raft_Data"
    root.mkdir(parents=True)
    for name,pin in owners.items():
        src=args.destination/"Raft_Data"/name
        dst=root/name
        ex.safe(src);ex.safe(dst)
        shutil.copyfile(src,dst)
        a.require(ex.fingerprint(dst)==(pin["bytes"],pin["sha256"]),"serialized_copy_digest")
    stage_exact(args.stream_source,args.export_source,resources,STREAM)
    verify_inputs(args,owners,resources)
    verify_sources(args,owners,resources)
    a.require(shutil.disk_usage(args.export_source.parent).free>=6*1024**3,"export_disk_budget")
    return {"status":STAGE,"verified_serialized_bytes":rem.TOTAL,"verified_stream_bytes":STREAM,
            "verified_export_input_bytes":TOTAL,"serialized_owners":2,"stream_providers":2,"split_parts":23,
            "source_layer_objects":len(model),"source_nonnull_texture_links":21,"source_null_texture_links":12,
            "stream_provider_sha256_verified":True,"actual_export":False,"production_integration":False,"XAPK":False}

def render(raw):
    s=ex.render(raw).decode("utf8")
    s=ex.once(s,'asset.Collection.Name != "sharedassets1.assets"',
              '(asset.Collection.Name != "sharedassets29.assets" && asset.Collection.Name != "sharedassets35.assets")')
    a.require(s.count('json.WriteString("export_instance", exportInstance);')==3
              and s.count("FileMode.CreateNew")==3,"trace_preservation")
    return s.encode("utf8")

def compare_fields(model,trace,w1,b02,project):
    layers,textures=ex.maps(model,trace,w1,b02)
    a.require(len(layers)==11 and len(textures)==21,"trace_population")
    states={k:Counter() for k in (*ex.FIELDS,*ex.SCALARS)}
    checked=set()
    documents=0
    def texture_file(p):
        if p in checked:return
        path=ex.yaml_audit.file_for_guid(project,p[0],{".png",".tga",".jpg",".jpeg",".dds",".exr",".asset"})
        a.require(path.stat().st_size>0,"empty_texture_file")
        checked.add(p)
    for ident,row in model.items():
        p=layers[ident]
        try:
            doc=ex.yaml_audit.doc_body(ex.yaml_audit.file_for_guid(project,p[0],{".terrainlayer",".asset"}),layer.LAYER[1],p[1],"TerrainLayer")
        except Exception:
            for k in states:states[k]["layer_document_unproven"]+=1
            continue
        documents+=1
        for k in ex.FIELDS:states[k][ex.pointer_state(row["pointers"],doc,k,textures,texture_file)]+=1
        for k in ex.SCALARS:states[k][ex.scalar_state(row["scalars"],doc,k)]+=1
    a.require(all(sum(v.values())==11 for v in states.values()),"field_partition")
    pointers=sum(states[k]["same_instance_pointer_equal"]+states[k]["null_equal"] for k in ex.FIELDS)
    scalars=sum(states[k]["float32_equal"] for k in ex.SCALARS)
    return {"layer_documents_compared":documents,"pointer_observations_equal":pointers,
            "float32_observations_equal":scalars,"distinct_texture_targets_mapped":len(textures),
            "texture_export_files_verified":len(checked),"field_states":{k:dict(v) for k,v in states.items()}}

def qualified(q):
    return (q["layer_documents_compared"]==11 and q["pointer_observations_equal"]==33
            and q["float32_observations_equal"]==33 and q["distinct_texture_targets_mapped"]==21
            and q["texture_export_files_verified"]==21
            and q["field_states"]=={"m_DiffuseTexture":{"same_instance_pointer_equal":11},
                "m_NormalMapTexture":{"same_instance_pointer_equal":10,"null_equal":1},
                "m_MaskMapTexture":{"null_equal":11},
                **{k:{"float32_equal":11} for k in ex.SCALARS}})

def compare(args):
    owners,resources,catalog,scope=plan()
    verify_sources(args,owners,resources)
    verify_inputs(args,owners,resources)
    model=source_model(args.destination,owners,catalog,scope)
    tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    q=compare_fields(model,tr,w1,b02,args.project)
    verify_inputs(args,owners,resources)
    verify_sources(args,owners,resources)
    ok=qualified(q)
    return {"status":PASS if ok else "PARTIAL_REMAINING_TERRAINLAYER_SAME_EXPORT_FIELDS",
            **q,"actual_export":True,"same_instance_trace_mapping_proven":True,
            "source_unchanged":True,"export_input_files_verified_unchanged":4,
            "stream_providers_verified_unchanged":2,"verified_export_input_bytes":TOTAL,
            "scoped_same_export_fields_verified":ok,"same_export_mapping_proven":ok,
            "full_dependency_closure_proven":False,"texture_payload_or_importer_verified":False,
            "terrain_layer_payload_verified":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","trace","compare"))
    for k in ("source","stream-source","destination","export-source","project","trace","w1","b02","report","base-helper"):
        p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    if args.mode=="trace":
        a.require(args.base_helper.is_file() and not args.base_helper.is_symlink()
                  and not args.destination.exists() and not args.destination.is_symlink()
                  and not args.destination.parent.is_symlink(),"trace_path")
        raw=render(args.base_helper.read_bytes())
        with args.destination.open("xb") as f:f.write(raw)
        print("GT_REMAINING_TERRAIN_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:
        report=stage(args) if args.mode=="stage" else compare(args)
    except Exception:
        report={"status":"INCONCLUSIVE_REMAINING_TERRAINLAYER_EXPORT","phase":args.mode,
                "production_integration":False,"XAPK":False}
    args.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_REMAINING_TERRAIN_EXPORT_"+args.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
