"""Counted native alpha payload retry; retain all prior strict comparison gates."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_payload import audit as prev

bind,alpha,ex,a,c,scene=prev.bind,prev.alpha,prev.ex,prev.a,prev.c,prev.scene
FIELDS,MAX_BYTES,HEX,DEC=prev.FIELDS,prev.MAX_BYTES,prev.HEX,prev.DEC
STAGE,PASS=prev.STAGE,prev.PASS
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-alpha-payload-actual-46933657697.json")
RECEIPT_BLOB="18b6a9be3efb005e7f111ca4052a13efd9d5fabb"

def plan():
    counts,rows,catalog,prior_rows=prev.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46933657697 and q["conclusion"]=="failure" and q["failed_phase"]=="compare"
              and q["code_and_receipt_pins_verified"]==85 and q["public_reference_pins_verified"]==9
              and x["status"]=="PARTIAL_SCOPED_ALPHA_SERIALIZED_PAYLOAD_AND_METADATA"
              and x["native_alpha_documents_compared"]==66 and x["serialized_alpha_payloads_equal"]==0
              and x["payload_states"]=={"counted_representation_unproven":66}
              and x["integer_observations_equal"]==396
              and x["integer_field_states"]=={k:{"integer_equal":66} for k in FIELDS}
              and bind.qualified(x["prior_binding_recheck"])
              and x["prior_binding_recheck"]["alpha_link_states"]=={"same_file_local_equal":66}
              and x["serialized_export_inputs_verified_unchanged"]==32
              and x["verified_export_input_bytes"]==alpha.TOTAL and x["stream_providers_admitted"]==0
              and x["source_unchanged"] is True and x["actual_export"] is True
              and x["scoped_serialized_alpha_payload_and_metadata_equal"] is False
              and x["production_integration"] is False and x["XAPK"] is False,"prior_counted_representation_receipt")
    return counts,rows,catalog,prior_rows

def counted_bytes(fields):
    # Prior run observed _typelessdata on every mapped document. Require
    # exact decimal count and contiguous hex, not a guessed alias or coercion.
    if "_typelessdata" not in fields:return "counted_data_absent",None
    if "image data" not in fields:return "declared_count_absent",None
    try: count=prev.scalar(fields["image data"])
    except Exception:return "declared_count_shape_unproven",None
    if not 0<len(count)<=9 or not DEC.fullmatch(count):
        return "declared_count_shape_unproven",None
    n=int(count)
    if not 0<n<=MAX_BYTES:return "declared_count_out_of_bounds",None
    try: raw=prev.scalar(fields["_typelessdata"])
    except Exception:return "typeless_hex_shape_unproven",None
    if not 0<len(raw)<=2*MAX_BYTES or len(raw)%2 or not HEX.fullmatch(raw):
        return "typeless_hex_shape_unproven",None
    if len(raw)!=2*n:return "declared_count_hex_length_drift",None
    return "counted_hex_length_verified",bytes.fromhex(raw)

def compare_bytes(source,fields):
    representation,payload=counted_bytes(fields)
    if payload is None:return representation,representation
    n,h,_=source
    if len(payload)!=n:return representation,"byte_length_drift"
    return representation,"serialized_bytes_sha256_equal" if hashlib.sha256(payload).digest()==h else "serialized_bytes_drift"

def qualified(q):
    return prev.qualified(q) and q["representation_states"]=={"counted_hex_length_verified":66}

def stage(args):
    plan()
    return prev.stage(args)

def compare(args):
    counts,rows,catalog,prior_rows=plan()
    ex.verify_original(args.source,rows)
    ex.verify_staged(args.destination,rows)
    model=bind.source_model(args.destination,counts,rows,catalog,prior_rows)
    tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    binding=bind.compare_fields(model,tr,w1,b02,args.project)
    a.require(bind.qualified(binding) and binding["alpha_link_states"]=={"same_file_local_equal":66},"binding_recheck")
    _,textures=bind.mappings(model,tr,w1,b02)
    source=prev.fingerprints(args.destination,model,rows)
    states=Counter()
    representations=Counter()
    integers={k:Counter() for k in FIELDS}
    docs=0
    for ident,ptr in textures.items():
        try:
            path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
            fields=prev.native_fields(path,28,ptr[1],"Texture2D")
        except Exception:
            states["native_alpha_document_unproven"]+=1
            representations["native_alpha_document_unproven"]+=1
            for k in FIELDS:integers[k]["native_alpha_document_unproven"]+=1
            continue
        docs+=1
        representation,state=compare_bytes(source[ident],fields)
        representations[representation]+=1
        states[state]+=1
        for k in FIELDS:integers[k][prev.compare_int(source[ident],fields,k)]+=1
    a.require(sum(states.values())==sum(representations.values())==66 and all(sum(v.values())==66 for v in integers.values()),"observation_partition")
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    q={"native_alpha_documents_compared":docs,"payload_states":dict(states),"representation_states":dict(representations),
       "serialized_alpha_payloads_equal":states["serialized_bytes_sha256_equal"],
       "integer_field_states":{k:dict(v) for k,v in integers.items()},
       "integer_observations_equal":sum(v["integer_equal"] for v in integers.values())}
    ok=qualified(q)
    return {"status":PASS if ok else "PARTIAL_SCOPED_ALPHA_SERIALIZED_PAYLOAD_AND_METADATA",**q,
            "prior_binding_recheck":binding,"strict_prior_payload_acceptance_unchanged":True,"source_unchanged":True,"serialized_export_inputs_verified_unchanged":32,
            "verified_export_input_bytes":alpha.TOTAL,"stream_providers_admitted":0,"actual_export":True,
            "scoped_serialized_alpha_payload_and_metadata_equal":ok,"texture_pixel_decode_verified":False,
            "terrain_data_payload_verified":False,"full_texture_metadata_verified":False,
            "height_payload_verified":False,"full_dependency_closure_proven":False,"Unity_import_verified":False,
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
        print("GT_TERRAIN_ALPHA_COUNTED_PAYLOAD_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:report=stage(args) if args.mode=="stage" else compare(args)
    except Exception:
        report={"status":"INCONCLUSIVE_ALPHA_SERIALIZED_PAYLOAD_AND_METADATA","phase":args.mode,
                "production_integration":False,"XAPK":False}
    args.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_ALPHA_PAYLOAD_"+args.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
