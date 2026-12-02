"""Compare original TerrainData ordered TerrainLayer links in one export.
No texture payload admission or original identifiers in aggregate output.
"""
import argparse
import contextlib
import hashlib
import json
import os
import shutil
from collections import Counter
from pathlib import Path
from tools.gt_terrain_height_values import audit as height

bind,alpha,dep,ex,scene,prior=height.bind,height.alpha,height.dep,height.ex,height.scene,height.prior
a,c=height.a,height.c
FIELD="m_TerrainLayers"
LAYER=dep.LIST_FIELDS[FIELD]
HEIGHT_RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-height-values-actual-46934887928.json")
HEIGHT_BLOB="aa5780f31a81b60cae5162202a6f2b65175bcfb2"
GUARD_RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-ledger-repair-actual-46935376948.json")
GUARD_BLOB="fc96e7802aa9096491870223284793902f838bd3"
DEP_RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-data-dependencies-actual-46916059412.json")
DEP_BLOB="954b36cf265d599fe1ef0b36ae03514ca6e9241d"
COHORT_RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-cohort-accounting.json")
COHORT_BLOB="434ce3f43372a990c7bef6774c71d5ff6f18f5cb"
SOURCE_COUNTS={"local_typed_header":25,"external_typed_header":181}
OWNER_COUNTS={"sharedassets1.assets":14,"sharedassets29.assets":5,"sharedassets35.assets":6}
STAGE="PASS_TERRAINDATA_LAYER_LINK_STAGE"
PASS="PASS_SCOPED_TERRAINDATA_ORDERED_LAYER_LINKS"

def plan():
    counts,rows,catalog,_=height.counted.plan()
    q=c.pinned_json(HEIGHT_RECEIPT,HEIGHT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46934887928 and q["conclusion"]=="success"
              and q["plan_conclusion"]=="failure" and q["plan_failure"]=="unsafe_or_oversized_plan_document"
              and x["status"]==height.PASS and height.qualified(x)
              and x["source_sample_count"]==8684577 and x["source_unchanged"] is True
              and x["serialized_export_inputs_verified_unchanged"]==32
              and x["verified_export_input_bytes"]==alpha.TOTAL and x["stream_providers_admitted"]==0
              and x["same_instance_trace_mapping_proven"] is True
              and x["scoped_height_samples_resolution_scale_equal"] is True
              and x["terrain_layer_list_verified"] is False and x["production_integration"] is False
              and x["XAPK"] is False,"retained_height_receipt")
    g=c.pinned_json(GUARD_RECEIPT,GUARD_BLOB)
    a.require(g["run"]==46935376948 and g["conclusion"]=="success"
              and g["status"]=="PASS_BOUNDED_LEDGER_ROUNDTRIP_REVALIDATED"
              and g["observed"]["status"]=="GT_SOURCE_BACKED_RESTORATION_LEDGER_VALID"
              and g["plan_tests_passed"]==11 and g["guard_unchanged"] is True
              and g["per_document_limit"]==262144,"repaired_guard_receipt")
    q=c.pinned_json(DEP_RECEIPT,DEP_BLOB)
    x=q["observed"]
    a.require(q["run"]==46916059412 and x["status"]==dep.PASS and x["source_commit"]==scene.PIN
              and x["dependency_pointer_states"][FIELD]==SOURCE_COUNTS
              and x["target_class_headers"]["TerrainLayer"]==25,"prior_dependency_partition")
    p=c.pinned_json(COHORT_RECEIPT,COHORT_BLOB)
    a.require(p["source_commit"]==scene.PIN and p["totals"]["layer_documents"]==25
              and p["totals"]["pointer_equal"]==75 and p["totals"]["float32_equal"]==75
              and p["terrain_data_next"]["local_layer_links"]==25
              and p["terrain_data_next"]["external_layer_links"]==181
              and p["terrain_data_next"]["serialized_owners"]==32,"prior_layer_cohorts")
    return counts,rows,catalog

def resolve_model(model,index):
    totals=Counter()
    for ident,items in model.items():
        for item in items:
            state=dep.resolve(FIELD,item,index)
            a.require(state in SOURCE_COUNTS and item[1] is not None,"typed_layer_reference")
            if state=="local_typed_header":
                a.require(item[0]=="local_candidate" and item[1][0]==ident[0],"local_source_identity")
            else:
                a.require(item[0]=="external_candidate" and item[1][0]!=ident[0],"external_source_identity")
            totals[state]+=1
    a.require(totals==SOURCE_COUNTS,"original_layer_link_partition")
    return totals

def source_model(dest,counts,rows,catalog):
    import UnityPy
    model,index={},{}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            table=env.file.objects
            a.require(isinstance(table,dict) and len(table)<=scene.MAX_OBJECTS
                      and getattr(env.file,"unity_version",None)==dep.shapes.EXPECTED_VERSION,"owner_scope")
            headers=set()
            n=0
            for ident,obj in table.items():
                kind=scene.kind(obj)
                if kind[0]==LAYER[0] or kind[1]==LAYER[1]:
                    a.require(prior.native_id(obj,ident,LAYER),"layer_header_identity")
                    headers.add(ident)
                if kind[0]!=dep.TARGET[0] and kind[1]!=dep.TARGET[1]:continue
                a.require(prior.native_id(obj,ident,dep.TARGET),"terrain_header_identity")
                data=obj.read_typetree(check_read=True)
                a.require(isinstance(data,dict),"source_tree")
                state,items=dep.list_observation(env,owner,data.get("m_SplatDatabase"),FIELD,catalog)
                a.require(state=="array_nonempty" and 0<len(items)<=206,"source_layer_list")
                model[(owner,ident)]=tuple(items)
                n+=1
            a.require(n==counts[owner] and len(headers)==OWNER_COUNTS.get(owner,0),"owner_population")
            index[owner]={LAYER:headers}
            del env
    a.require(len(model)==33,"terrain_population")
    layers={(name,i) for name,header in index.items() for i in header[LAYER]}
    a.require(len(layers)==25,"layer_header_population")
    totals=resolve_model(model,index)
    return model,layers,totals

def render(raw):
    s=bind.render(raw).decode("utf8")
    s=ex.once(s,"if (asset.ClassID != 156) // Exact native TerrainData class.",
              "if (asset.ClassID is not (156 or 1953259897)) // Exact native TerrainData and TerrainLayer classes.")
    s=ex.once(s,"if (asset.ClassID == 156) nonExportable++;",
              "if (asset.ClassID is (156 or 1953259897)) nonExportable++;")
    s=ex.once(s,'"nonexportable_terrain_data_objects_skipped"','"nonexportable_terrain_and_layer_objects_skipped"')
    a.require(s.count('json.WriteString("export_instance", exportInstance);')==3
              and s.count("FileMode.CreateNew")==3 and s.count("if (asset.ClassID != 28)")==1,"trace_preservation")
    return s.encode("utf8")

def mappings(model,layers,tr,w1,b02):
    ex.yaml_audit.same_instance(tr,w1,b02)
    a.require(tr.get("nonexportable_terrain_and_layer_objects_skipped")==0
              and tr.get("nonexportable_gameobjects_skipped")==0,"native_nonexportable")
    objects=tr["objects"]
    a.require(isinstance(objects,list) and len(objects)==58
              and all(isinstance(v,dict) and type(v.get("class_id")) is int
                      and v["class_id"] in (156,LAYER[1]) for v in objects),"mixed_trace_population")
    terrain=ex.map_rows({**tr,"objects":[v for v in objects if v["class_id"]==156]},156,set(model),exact=True)
    layer=ex.map_rows({**tr,"objects":[v for v in objects if v["class_id"]==LAYER[1]]},LAYER[1],layers,exact=True)
    a.require(len(terrain)==33 and len(layer)==25
              and not ({p[:2] for p in terrain.values()} & {p[:2] for p in layer.values()}),"cross_class_trace_alias")
    return terrain,layer

def compare_list(items,raw,terrain,layer,native):
    out={k:Counter() for k in SOURCE_COUNTS}
    def category(item):
        return "local_typed_header" if item[0]=="local_candidate" else "external_typed_header"
    if not isinstance(raw,list) or len(raw)!=len(items):
        for item in items:out[category(item)]["ordered_layer_list_unproven"]+=1
        return out
    for item,actual in zip(items,raw):
        key=category(item)
        target=item[1]
        status=bind.pointer_state(actual,terrain,layer[target])
        if status in ("same_file_local_equal","external_native_equal") and target not in native:
            status="native_layer_document_unproven"
        out[key][status]+=1
    return out

def qualified(q):
    expected=q["source_link_states"]
    x=q["link_states_by_source_category"]
    equal=("same_file_local_equal","external_native_equal")
    return (expected==SOURCE_COUNTS and q["terrain_documents_compared"]==33
            and q["native_layer_documents_verified"]==25 and q["distinct_layer_targets_mapped"]==25
            and type(q["distinct_referenced_layers"]) is int and 1<=q["distinct_referenced_layers"]<=25
            and q["ordered_layer_links_observed"]==206 and q["ordered_layer_links_equal"]==206
            and set(x)==set(SOURCE_COUNTS)
            and all(set(x[k])<=set(equal) and all(type(v) is int and v>=0 for v in x[k].values())
                    and sum(x[k].values())==SOURCE_COUNTS[k] for k in SOURCE_COUNTS))

def stage(args):
    counts,rows,catalog=plan()
    ex.verify_original(args.source,rows)
    a.require(shutil.disk_usage(args.destination.parent).free>=alpha.TOTAL+6*1024**3,"stage_disk_budget")
    result=ex.stage_files(args.source,args.destination,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(result["verified_bytes"]==alpha.TOTAL and len(result["owners"])==32 and not result["lfs_used"],"stage_budget")
    ex.verify_staged(args.destination,rows)
    model,layers,totals=source_model(args.destination,counts,rows,catalog)
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    a.require(shutil.disk_usage(args.destination.parent).free>=6*1024**3,"export_disk_budget")
    return {"status":STAGE,"verified_serialized_bytes":alpha.TOTAL,"serialized_owners":32,
            "terrain_data_objects":len(model),"typed_layer_headers":len(layers),"source_link_states":dict(totals),
            "distinct_referenced_layers":len({item[1] for items in model.values() for item in items}),
            "stream_providers_admitted":0,"actual_export":False,"production_integration":False,"XAPK":False}

def compare(args):
    counts,rows,catalog=plan()
    ex.verify_original(args.source,rows)
    ex.verify_staged(args.destination,rows)
    model,layers,totals=source_model(args.destination,counts,rows,catalog)
    tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    terrain,layer=mappings(model,layers,tr,w1,b02)
    native=set()
    for ident,ptr in layer.items():
        try:
            p=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".terrainlayer",".asset"})
            ex.yaml_audit.doc_body(p,LAYER[1],ptr[1],"TerrainLayer")
        except Exception:continue
        native.add(ident)
    states={k:Counter() for k in SOURCE_COUNTS}
    docs=0
    for ident,items in model.items():
        ptr=terrain[ident]
        try:
            p=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
            doc=ex.yaml_audit.doc_body(p,156,ptr[1],"TerrainData")
        except Exception:
            for item in items:
                key="local_typed_header" if item[0]=="local_candidate" else "external_typed_header"
                states[key]["terrain_document_unproven"]+=1
            continue
        docs+=1
        db=doc.get("m_SplatDatabase")
        raw=db.get(FIELD) if isinstance(db,dict) else None
        obs=compare_list(items,raw,ptr,layer,native)
        for k,v in obs.items():states[k].update(v)
    a.require(all(sum(v.values())==SOURCE_COUNTS[k] for k,v in states.items()),"ordered_link_partition")
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    q={"terrain_documents_compared":docs,"native_layer_documents_verified":len(native),
       "distinct_layer_targets_mapped":len(layer),"distinct_referenced_layers":len({item[1] for items in model.values() for item in items}),
       "source_link_states":dict(totals),"link_states_by_source_category":{k:dict(v) for k,v in states.items()},
       "ordered_layer_links_observed":sum(totals.values()),
       "ordered_layer_links_equal":sum(v["same_file_local_equal"]+v["external_native_equal"] for v in states.values())}
    ok=qualified(q)
    return {"status":PASS if ok else "PARTIAL_SCOPED_TERRAINDATA_ORDERED_LAYER_LINKS",**q,
            "source_unchanged":True,"serialized_export_inputs_verified_unchanged":32,
            "verified_export_input_bytes":alpha.TOTAL,"stream_providers_admitted":0,"actual_export":True,
            "same_instance_trace_mapping_proven":True,"terrain_layer_list_verified":ok,
            "alpha_payload_replayed":False,"height_payload_replayed":False,"layer_texture_payload_verified":False,
            "terrain_data_payload_verified":False,"full_dependency_closure_proven":False,"Unity_import_verified":False,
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
        print("GT_TERRAIN_LAYER_LINKS_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:report=stage(args) if args.mode=="stage" else compare(args)
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAINDATA_ORDERED_LAYER_LINKS","phase":args.mode,
                "production_integration":False,"XAPK":False}
    args.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_LAYER_LINKS_"+args.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
