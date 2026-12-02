"""Strict original TerrainData height samples, resolution and scale comparison."""
import argparse
import array
import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import struct
import sys
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_payload import audit as payload
from tools.gt_terrain_alpha_counted_payload import audit as counted

bind,alpha,dep,ex,scene,prior=payload.bind,payload.alpha,payload.dep,payload.ex,payload.scene,payload.prior
a,c=payload.a,payload.c
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-alpha-counted-payload-actual-46934236827.json")
RECEIPT_BLOB="7120030ff06e8155d6c004029d7b5c941b5ba3bd"
AXES=("x","y","z")
FLOAT=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
STAGE="PASS_TERRAINDATA_HEIGHT_EXPORT_STAGE"
PASS="PASS_SCOPED_TERRAINDATA_HEIGHT_VALUES"

def plan():
    counts,rows,catalog,prior_rows=counted.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46934236827 and q["conclusion"]=="success" and counted.qualified(x)
              and x["status"]==counted.PASS and bind.qualified(x["prior_binding_recheck"])
              and x["prior_binding_recheck"]["alpha_link_states"]=={"same_file_local_equal":66}
              and x["serialized_export_inputs_verified_unchanged"]==32
              and x["verified_export_input_bytes"]==alpha.TOTAL and x["stream_providers_admitted"]==0
              and x["strict_prior_payload_acceptance_unchanged"] is True
              and x["source_unchanged"] is True and x["actual_export"] is True
              and x["scoped_serialized_alpha_payload_and_metadata_equal"] is True
              and x["height_payload_verified"] is False and x["production_integration"] is False
              and x["XAPK"] is False,"retained_alpha_evidence")
    return counts,rows

def float32(v):
    a.require(type(v) in (int,float) and math.isfinite(v),"finite_scale")
    return struct.pack("<f",v)

def source_height(data):
    a.require(dep.height_cardinality(data)=="resolution_square_matches","source_height_cardinality")
    h=data["m_Heightmap"]
    n=h["m_Resolution"]
    values=h["m_Heights"]
    # Public exact pinned TerrainHeatmap/GlbTerrainBuilder use AssetList<short>.
    # Require signed 16-bit values and canonical little endian serialized order.
    a.require(all(-32768<=v<=32767 for v in values),"signed_short_range")
    packed=array.array("h",values)
    a.require(packed.itemsize==2,"short_size")
    if sys.byteorder!="little":packed.byteswap()
    raw=packed.tobytes()
    scale=h.get("m_Scale")
    a.require(isinstance(scale,dict) and set(scale)==set(AXES),"source_scale_shape")
    return {"resolution":n,"samples":len(values),"sha256":hashlib.sha256(raw).digest(),
            "scale":{k:float32(scale[k]) for k in AXES}}

def source_model(dest,counts,rows):
    import UnityPy
    model={}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            table=env.file.objects
            a.require(isinstance(table,dict) and len(table)<=scene.MAX_OBJECTS
                      and getattr(env.file,"unity_version",None)==dep.shapes.EXPECTED_VERSION,"owner_scope")
            n=0
            for ident,obj in table.items():
                kind=scene.kind(obj)
                if kind[0]!=dep.TARGET[0] and kind[1]!=dep.TARGET[1]:continue
                a.require(prior.native_id(obj,ident,dep.TARGET),"source_native_class")
                data=obj.read_typetree(check_read=True)
                a.require(isinstance(data,dict),"source_tree")
                model[(owner,ident)]=source_height(data)
                n+=1
            a.require(n==counts[owner],"owner_height_population")
            del env
    a.require(len(model)==33,"height_population")
    return model

def export_resolution(fields,source):
    if "m_Resolution" not in fields:return "resolution_absent"
    try:
        raw=payload.scalar(fields["m_Resolution"])
        a.require(len(raw)<=12 and payload.DEC.fullmatch(raw),"resolution_integer")
        n=int(raw)
        a.require(n>0 and n*n<=dep.MAX_SAMPLES,"resolution_budget")
    except Exception:return "resolution_shape_unproven"
    return "resolution_equal" if n==source["resolution"] else "resolution_drift"

def export_samples(fields,source):
    if "m_Heights" not in fields:return "height_samples_absent"
    try:raw=payload.scalar(fields["m_Heights"])
    except Exception:return "height_hex_shape_unproven"
    if not 0<len(raw)<=dep.MAX_SAMPLES*4 or len(raw)%4 or not payload.HEX.fullmatch(raw):
        return "height_hex_shape_unproven"
    if len(raw)!=4*source["samples"]:return "height_sample_count_drift"
    return ("height_sample_sha256_equal" if hashlib.sha256(bytes.fromhex(raw)).digest()==source["sha256"]
            else "height_sample_bytes_drift")

def export_scale(fields,source):
    try:
        scale=payload.node_mapping(fields["m_Scale"])
        a.require(set(scale)==set(AXES),"scale_axes")
    except Exception:return {k:"scale_shape_unproven" for k in AXES}
    result={}
    for k in AXES:
        try:
            raw=payload.scalar(scale[k])
            a.require(0<len(raw)<=64 and FLOAT.fullmatch(raw),"scale_decimal")
            value=float32(float(raw))
            result[k]="float32_equal" if value==source["scale"][k] else "float32_drift"
        except Exception:result[k]="float32_shape_unproven"
    return result

def qualified(q):
    return (q["terrain_documents_compared"]==33
            and q["height_sample_states"]=={"height_sample_sha256_equal":33}
            and q["resolution_states"]=={"resolution_equal":33}
            and q["scale_field_states"]=={k:{"float32_equal":33} for k in AXES}
            and q["height_arrays_equal"]==33 and q["resolution_values_equal"]==33
            and q["scale_values_equal"]==99
            and type(q["source_sample_count"]) is int and q["source_sample_count"]>0)

def stage(args):
    counts,rows=plan()
    ex.verify_original(args.source,rows)
    a.require(shutil.disk_usage(args.destination.parent).free>=alpha.TOTAL+6*1024**3,"stage_disk_budget")
    result=ex.stage_files(args.source,args.destination,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(result["verified_bytes"]==alpha.TOTAL and len(result["owners"])==32 and not result["lfs_used"],"stage_budget")
    ex.verify_staged(args.destination,rows)
    model=source_model(args.destination,counts,rows)
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    a.require(shutil.disk_usage(args.destination.parent).free>=6*1024**3,"export_disk_budget")
    return {"status":STAGE,"verified_serialized_bytes":alpha.TOTAL,"serialized_owners":32,
            "terrain_data_objects":len(model),"source_height_sample_count":sum(v["samples"] for v in model.values()),
            "signed_short_source_arrays":33,"stream_providers_admitted":0,
            "actual_export":False,"production_integration":False,"XAPK":False}

def compare(args):
    counts,rows=plan()
    ex.verify_original(args.source,rows)
    ex.verify_staged(args.destination,rows)
    model=source_model(args.destination,counts,rows)
    tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    ex.yaml_audit.same_instance(tr,w1,b02)
    a.require(tr.get("nonexportable_terrain_data_objects_skipped")==0,"terrain_nonexportable")
    mapping=ex.map_rows(tr,156,set(model),exact=True)
    a.require(len(mapping)==33,"terrain_trace_population")
    heights,resolution=Counter(),Counter()
    scales={k:Counter() for k in AXES}
    docs=0
    for ident,ptr in mapping.items():
        try:
            path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
            root=payload.native_fields(path,156,ptr[1],"TerrainData")
            h=payload.node_mapping(root["m_Heightmap"])
        except Exception:
            heights["native_height_document_unproven"]+=1
            resolution["native_height_document_unproven"]+=1
            for k in AXES:scales[k]["native_height_document_unproven"]+=1
            continue
        docs+=1
        source=model[ident]
        heights[export_samples(h,source)]+=1
        resolution[export_resolution(h,source)]+=1
        for k,v in export_scale(h,source).items():scales[k][v]+=1
    a.require(sum(heights.values())==sum(resolution.values())==33 and all(sum(v.values())==33 for v in scales.values()),"height_partition")
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    q={"terrain_documents_compared":docs,"source_sample_count":sum(v["samples"] for v in model.values()),
       "height_sample_states":dict(heights),"resolution_states":dict(resolution),
       "scale_field_states":{k:dict(v) for k,v in scales.items()},
       "height_arrays_equal":heights["height_sample_sha256_equal"],
       "resolution_values_equal":resolution["resolution_equal"],
       "scale_values_equal":sum(v["float32_equal"] for v in scales.values())}
    ok=qualified(q)
    return {"status":PASS if ok else "PARTIAL_SCOPED_TERRAINDATA_HEIGHT_VALUES",**q,
            "source_unchanged":True,"serialized_export_inputs_verified_unchanged":32,
            "verified_export_input_bytes":alpha.TOTAL,"stream_providers_admitted":0,"actual_export":True,
            "same_instance_trace_mapping_proven":True,"scoped_height_samples_resolution_scale_equal":ok,
            "alpha_payload_replayed":False,"holes_payload_verified":False,"terrain_data_payload_verified":False,
            "terrain_layer_list_verified":False,"full_dependency_closure_proven":False,"Unity_import_verified":False,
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
        raw=bind.render(args.base_helper.read_bytes())
        with args.destination.open("xb") as f:f.write(raw)
        print("GT_TERRAIN_HEIGHT_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:report=stage(args) if args.mode=="stage" else compare(args)
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAINDATA_HEIGHT_VALUES","phase":args.mode,
                "production_integration":False,"XAPK":False}
    args.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_HEIGHT_"+args.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
