"""Compare exact ordered TerrainData alpha pointers and native Texture2D documents.
Only scoped aggregate results leave the disposable exporter runner.
"""
import argparse
import contextlib
import hashlib
import json
import os
import shutil
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_descriptors import audit as alpha

ex,dep,stream=alpha.ex,alpha.dep,alpha.stream
a,c,scene,prior=alpha.a,alpha.c,alpha.scene,alpha.prior
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-alpha-descriptors-actual-46932302903.json")
RECEIPT_BLOB="d62f798f1a2f7403efee8ce2a6c993408d2bc3e2"
STAGE="PASS_TERRAINDATA_ALPHA_EXPORT_STAGE"
PASS="PASS_TERRAINDATA_ALPHA_SAME_EXPORT_BINDINGS"
FIELD=alpha.FIELD

def plan():
    counts,rows,catalog,prior_rows=alpha.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46932302903 and q["conclusion"]=="success"
              and x["status"]==alpha.PASS and x["source_commit"]==scene.PIN
              and x["verified_owners"]==x["unchanged_owners"]==32
              and x["verified_bytes"]==alpha.TOTAL and x["terrain_data_objects"]==33
              and x["local_alpha_links"]==x["distinct_alpha_targets"]==x["strict_decoded"]==66
              and x["unique_target_states"]==x["link_weighted_states"]=={"inline_nonempty":66}
              and x["manifest_stream_provider_candidate_counts"]==x["manifest_stream_provider_link_counts"]=={}
              and x["stream_payload_read"] is False and x["texture_payload_decoded"] is False
              and x["alpha_texture_payload_verified"] is False and x["production_integration"] is False
              and x["XAPK"] is False and set(x["owners"])==set(rows),"descriptor_receipt")
    for name,n in counts.items():
        v=x["owners"][name]
        a.require(v["terrain_data_objects"]==n and v["alpha_links"]==v["distinct_alpha_targets"]==v["strict_decoded"]==2*n
                  and v["unique_target_states"]==v["link_weighted_states"]=={"inline_nonempty":2*n}
                  and v["manifest_stream_provider_candidate_counts"]==v["manifest_stream_provider_link_counts"]=={},"owner_descriptor")
    return counts,rows,catalog,prior_rows

def source_model(dest,counts,rows,catalog,prior_rows):
    import UnityPy
    model={}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for name in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/name))
            obs=dep.inspect(env,name,catalog)
            targets=alpha.collect_targets(name,obs,counts[name],prior_rows[name]["target_class_headers"]["Texture2D"])
            seen=Counter()
            for ident,obj in env.file.objects.items():
                if scene.kind(obj)!=dep.TARGET:continue
                a.require(prior.native_id(obj,ident,dep.TARGET),"terrain_identity")
                data=obj.read_typetree(check_read=True)
                a.require(isinstance(data,dict),"terrain_shape")
                state,items=dep.list_observation(env,name,data.get("m_SplatDatabase"),FIELD,catalog)
                a.require(state=="array_nonempty" and len(items)==2,"ordered_alpha_shape")
                ptrs=[]
                for ptr in items:
                    a.require(dep.resolve(FIELD,ptr,{name:obs["headers"]})=="local_typed_header"
                              and ptr[0]=="local_candidate","ordered_local_target")
                    ptrs.append(ptr[1])
                    seen[ptr[1]]+=1
                model[(name,ident)]=tuple(ptrs)
            a.require(seen==targets and len(seen)==2*counts[name],"target_partition")
            for _,ident in seen:
                obj=env.file.objects[ident]
                a.require(prior.native_id(obj,ident,alpha.TARGET),"alpha_identity")
                tree=obj.read_typetree(check_read=True)
                a.require(stream.descriptor(tree,{})==("inline_nonempty",None),"inline_alpha_contract")
            del env,obs,targets,seen
    a.require(len(model)==33 and len({p for v in model.values() for p in v})==66,"model_population")
    return model

def stage(args):
    counts,rows,catalog,prior_rows=plan()
    ex.verify_original(args.source,rows)
    a.require(shutil.disk_usage(args.destination.parent).free>=alpha.TOTAL+6*1024**3,"stage_disk_budget")
    result=ex.stage_files(args.source,args.destination,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(result["verified_bytes"]==alpha.TOTAL and len(result["owners"])==32 and not result["lfs_used"],"stage_budget")
    ex.verify_staged(args.destination,rows)
    model=source_model(args.destination,counts,rows,catalog,prior_rows)
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    a.require(shutil.disk_usage(args.destination.parent).free>=6*1024**3,"export_disk_budget")
    return {"status":STAGE,"verified_serialized_bytes":alpha.TOTAL,"serialized_owners":32,
            "terrain_data_objects":len(model),"alpha_links":66,"distinct_inline_alpha_targets":66,
            "stream_providers_admitted":0,"actual_export":False,"production_integration":False,"XAPK":False}

def render(raw):
    s=ex.b21.render(raw).decode("utf8")
    s=ex.once(s,'if (asset.ClassID is not (1 or 108)) // Native GameObject1 and Light108 only.',
              'if (asset.ClassID != 156) // Exact native TerrainData class.')
    s=ex.once(s,"if (asset.ClassID == 108) nonExportable++;","if (asset.ClassID == 156) nonExportable++;")
    s=ex.once(s,'"nonexportable_light_objects_skipped"','"nonexportable_terrain_data_objects_skipped"')
    s=ex.once(s,"RAFT_PRIVATE_EXPORT_LIGHT_LINEAGE","RAFT_PRIVATE_EXPORT_TERRAIN_DATA_LINEAGE")
    a.require(s.count('json.WriteString("export_instance", exportInstance);')==3
              and s.count("FileMode.CreateNew")==3 and s.count("if (asset.ClassID != 28)")==1,"trace_preservation")
    return s.encode("utf8")

def mappings(model,tr,w1,b02):
    ex.yaml_audit.same_instance(tr,w1,b02)
    a.require(tr.get("nonexportable_terrain_data_objects_skipped")==0,"terrain_nonexportable")
    targets={p for v in model.values() for p in v}
    terrain=ex.map_rows(tr,156,set(model),exact=True)
    textures=ex.map_rows(b02,28,targets)
    a.require(len(terrain)==33 and len(textures)==66
              and not ({p[:2] for p in terrain.values()} & {p[:2] for p in textures.values()}),"typed_trace_population")
    return terrain,textures

def pointer_state(raw,terrain,target):
    try: actual=ex.yaml_audit.export_pointer(raw)
    except Exception:return "pointer_shape_unproven"
    if terrain[0]==target[0]:
        return "same_file_local_equal" if actual==("local",target[1],0) else "pointer_drift"
    return "external_native_equal" if actual==target else "pointer_drift"

def compare_fields(model,tr,w1,b02,project):
    terrain,textures=mappings(model,tr,w1,b02)
    documents=0
    native=set()
    states=Counter()
    for ident,targets in model.items():
        p=terrain[ident]
        try:
            body=ex.yaml_audit.doc_body(ex.yaml_audit.file_for_guid(project,p[0],{".asset"}),156,p[1],"TerrainData")
        except Exception:
            states["terrain_document_unproven"]+=len(targets)
            continue
        documents+=1
        db=body.get("m_SplatDatabase")
        items=db.get(FIELD) if isinstance(db,dict) else None
        if not isinstance(items,list) or len(items)!=len(targets):
            states["ordered_alpha_list_unproven"]+=len(targets)
            continue
        for raw,target in zip(items,targets):
            ptr=textures[target]
            state=pointer_state(raw,p,ptr)
            if state in ("same_file_local_equal","external_native_equal"):
                try:
                    ex.yaml_audit.doc_body(ex.yaml_audit.file_for_guid(project,ptr[0],{".asset"}),28,ptr[1],"Texture2D")
                    native.add(target)
                except Exception:
                    state="native_alpha_document_unproven"
            states[state]+=1
    a.require(sum(states.values())==66,"ordered_pointer_partition")
    return {"terrain_documents_compared":documents,"distinct_alpha_targets_mapped":len(textures),
            "native_alpha_texture_documents_verified":len(native),"ordered_alpha_links_observed":66,
            "ordered_alpha_links_equal":states["same_file_local_equal"]+states["external_native_equal"],
            "alpha_link_states":dict(states)}

def qualified(q):
    s=q["alpha_link_states"]
    return (q["terrain_documents_compared"]==33 and q["distinct_alpha_targets_mapped"]==66
            and q["native_alpha_texture_documents_verified"]==66 and q["ordered_alpha_links_observed"]==66
            and q["ordered_alpha_links_equal"]==66 and set(s)<={"same_file_local_equal","external_native_equal"}
            and all(type(v) is int and v>0 for v in s.values()) and sum(s.values())==66)

def compare(args):
    counts,rows,catalog,prior_rows=plan()
    ex.verify_original(args.source,rows)
    ex.verify_staged(args.destination,rows)
    model=source_model(args.destination,counts,rows,catalog,prior_rows)
    tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    q=compare_fields(model,tr,w1,b02,args.project)
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    ok=qualified(q)
    return {"status":PASS if ok else "PARTIAL_TERRAINDATA_ALPHA_SAME_EXPORT_BINDINGS",**q,
            "actual_export":True,"same_instance_trace_mapping_proven":True,"source_unchanged":True,
            "serialized_export_inputs_verified_unchanged":32,"verified_export_input_bytes":alpha.TOTAL,
            "scoped_alpha_same_export_bindings_verified":ok,"stream_providers_admitted":0,
            "alpha_texture_payload_verified":False,"terrain_data_payload_verified":False,
            "height_payload_verified":False,"terrain_layer_list_verified":False,
            "full_dependency_closure_proven":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","trace","compare"))
    for k in ("source","destination","project","trace","w1","b02","report","base-helper"):
        p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    if args.mode=="trace":
        a.require(args.base_helper.is_file() and not args.base_helper.is_symlink()
                  and not args.destination.exists() and not args.destination.is_symlink()
                  and not args.destination.parent.is_symlink(),"trace_path")
        raw=render(args.base_helper.read_bytes())
        with args.destination.open("xb") as f:f.write(raw)
        print("GT_TERRAIN_ALPHA_EXPORT_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:report=stage(args) if args.mode=="stage" else compare(args)
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAINDATA_ALPHA_EXPORT","phase":args.mode,
                "production_integration":False,"XAPK":False}
    args.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_ALPHA_EXPORT_"+args.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
