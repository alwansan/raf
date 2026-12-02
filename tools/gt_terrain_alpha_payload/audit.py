"""Compare native alpha Texture2D serialized payload bytes and selected integer metadata.
Only aggregate equality counts leave the runner; source data, hashes, GUIDs and paths remain private.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_export import audit as bind

alpha,ex,dep,scene,prior=bind.alpha,bind.ex,bind.dep,bind.scene,bind.prior
a,c=bind.a,bind.c
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-alpha-export-actual-46933049631.json")
RECEIPT_BLOB="f54f3f0ec1e57087a8a1c13a1cad7e14398a86e1"
FIELDS=("m_Width","m_Height","m_TextureFormat","m_MipCount","m_CompleteImageSize","m_ImageCount")
MAX_BYTES=64*1024**2
STAGE="PASS_ALPHA_PAYLOAD_EXPORT_STAGE"
PASS="PASS_SCOPED_ALPHA_SERIALIZED_PAYLOAD_AND_METADATA"
HEX=re.compile(r"[0-9a-fA-F]+")
DEC=re.compile(r"-?(?:0|[1-9][0-9]*)")

def plan():
    counts,rows,catalog,prior_rows=bind.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46933049631 and q["conclusion"]=="success"
              and q["code_and_receipt_pins_verified"]==82 and q["public_reference_pins_verified"]==6
              and x["status"]==bind.PASS and bind.qualified(x)
              and x["alpha_link_states"]=={"same_file_local_equal":66}
              and x["serialized_export_inputs_verified_unchanged"]==32
              and x["verified_export_input_bytes"]==alpha.TOTAL and x["stream_providers_admitted"]==0
              and x["source_unchanged"] is True and x["same_instance_trace_mapping_proven"] is True
              and x["alpha_texture_payload_verified"] is False and x["terrain_data_payload_verified"] is False
              and x["production_integration"] is False and x["XAPK"] is False,"prior_binding_receipt")
    return counts,rows,catalog,prior_rows

def source_bytes(data):
    value=data.get("image data")
    if isinstance(value,(bytes,bytearray,memoryview)):
        a.require(0<len(value)<=MAX_BYTES,"source_byte_budget")
        return bytes(value)
    a.require(isinstance(value,(list,tuple)) and 0<len(value)<=MAX_BYTES
              and all(type(v) is int and 0<=v<=255 for v in value),"source_byte_shape")
    return bytes(value)

def int_value(v):
    if type(v) is not int or not -(2**31)<=v<2**32:
        raise ValueError("integer_shape")
    return v

def snapshot(data):
    payload=source_bytes(data)
    return (len(payload),hashlib.sha256(payload).digest(),
            {k:int_value(data[k]) for k in FIELDS if k in data})

def fingerprints(dest,model,rows):
    import UnityPy
    wanted={p for items in model.values() for p in items}
    out={}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            a.require(getattr(env.file,"unity_version",None)==dep.shapes.EXPECTED_VERSION,"source_version")
            for name,ident in wanted:
                if name!=owner:continue
                obj=env.file.objects.get(ident)
                a.require(obj is not None and prior.native_id(obj,ident,alpha.TARGET),"source_alpha_class")
                data=obj.read_typetree(check_read=True)
                a.require(isinstance(data,dict),"source_alpha_tree")
                out[(name,ident)]=snapshot(data)
            del env
    a.require(set(out)==wanted and len(out)==66,"source_fingerprint_partition")
    return out

def node_mapping(node):
    import yaml
    a.require(isinstance(node,yaml.MappingNode),"yaml_mapping")
    result={}
    for key,val in node.value:
        a.require(isinstance(key,yaml.ScalarNode) and key.tag=="tag:yaml.org,2002:str"
                  and key.value not in result,"yaml_duplicate_or_invalid_key")
        result[key.value]=val
    return result

def scalar(node):
    import yaml
    a.require(isinstance(node,yaml.ScalarNode) and node.tag=="tag:yaml.org,2002:str","yaml_scalar")
    return node.value

def native_fields(path,cid,fid,kind):
    import yaml
    raw=path.read_text(encoding="utf-8-sig")
    a.require(raw.startswith("%YAML"),"yaml_header")
    hs=list(ex.yaml_audit.DOC.finditer(raw))
    ids=[int(h[2]) for h in hs]
    a.require(all(ex.yaml_audit.pid(i) for i in ids) and len(ids)==len(set(ids)),"yaml_anchors")
    found=[(i,h) for i,h in enumerate(hs) if int(h[2])==fid]
    a.require(len(found)==1 and int(found[0][1][1])==cid
              and "stripped" not in found[0][1].group(0),"native_doc")
    i,h=found[0]
    body=raw[h.end():hs[i+1].start() if i+1<len(hs) else len(raw)]
    # BaseLoader retains digit-only hex including leading zeroes; no implicit
    # integer coercion. Reject aliases, duplicate root or class field keys.
    a.require(not any(isinstance(e,yaml.AliasEvent) for e in yaml.parse(body,Loader=yaml.BaseLoader)),"yaml_alias")
    root=node_mapping(yaml.compose(body,Loader=yaml.BaseLoader))
    a.require(set(root)=={kind},"native_doc_kind")
    return node_mapping(root[kind])

def export_bytes(fields):
    # Exact byte-list scalar representation from pinned YamlWalker/CreateHex.
    # An unfamiliar counted or alternate representation is not silently
    # interpreted as the same payload.
    if "_typelessdata" in fields:
        return "counted_representation_unproven",None
    if "image data" not in fields:
        return "export_image_data_absent",None
    try:s=scalar(fields["image data"])
    except Exception:return "export_image_data_shape_unproven",None
    if not 0<len(s)<=2*MAX_BYTES or len(s)%2 or not HEX.fullmatch(s):
        return "export_hex_shape_unproven",None
    return "direct_hex_observed",bytes.fromhex(s)

def compare_bytes(source,fields):
    state,payload=export_bytes(fields)
    if payload is None:return state
    n,h,_=source
    if len(payload)!=n:return "byte_length_drift"
    return "serialized_bytes_sha256_equal" if hashlib.sha256(payload).digest()==h else "serialized_bytes_drift"

def compare_int(source,fields,key):
    if key not in source[2]:return "source_field_absent"
    if key not in fields:return "export_field_absent"
    try:
        raw=scalar(fields[key])
        a.require(len(raw)<=12 and DEC.fullmatch(raw),"decimal_integer")
        v=int_value(int(raw))
    except Exception:return "export_integer_shape_unproven"
    return "integer_equal" if v==source[2][key] else "integer_drift"

def qualified(q):
    return (q["native_alpha_documents_compared"]==66
            and q["payload_states"]=={"serialized_bytes_sha256_equal":66}
            and q["serialized_alpha_payloads_equal"]==66
            and q["integer_observations_equal"]==66*len(FIELDS)
            and q["integer_field_states"]=={k:{"integer_equal":66} for k in FIELDS})

def stage(args):
    plan()
    report=bind.stage(args)
    a.require(report["status"]==bind.STAGE and report["distinct_inline_alpha_targets"]==66,"binding_stage")
    return {**report,"status":STAGE}

def compare(args):
    counts,rows,catalog,prior_rows=plan()
    ex.verify_original(args.source,rows)
    ex.verify_staged(args.destination,rows)
    model=bind.source_model(args.destination,counts,rows,catalog,prior_rows)
    tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
    binding=bind.compare_fields(model,tr,w1,b02,args.project)
    a.require(bind.qualified(binding) and binding["alpha_link_states"]=={"same_file_local_equal":66},"binding_recheck")
    _,textures=bind.mappings(model,tr,w1,b02)
    source=fingerprints(args.destination,model,rows)
    states=Counter()
    integers={k:Counter() for k in FIELDS}
    docs=0
    for ident,ptr in textures.items():
        try:
            path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
            fields=native_fields(path,28,ptr[1],"Texture2D")
        except Exception:
            states["native_alpha_document_unproven"]+=1
            for k in FIELDS:integers[k]["native_alpha_document_unproven"]+=1
            continue
        docs+=1
        states[compare_bytes(source[ident],fields)]+=1
        for k in FIELDS:integers[k][compare_int(source[ident],fields,k)]+=1
    a.require(sum(states.values())==66 and all(sum(v.values())==66 for v in integers.values()),"observation_partition")
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    q={"native_alpha_documents_compared":docs,"payload_states":dict(states),
       "serialized_alpha_payloads_equal":states["serialized_bytes_sha256_equal"],
       "integer_field_states":{k:dict(v) for k,v in integers.items()},
       "integer_observations_equal":sum(v["integer_equal"] for v in integers.values())}
    ok=qualified(q)
    return {"status":PASS if ok else "PARTIAL_SCOPED_ALPHA_SERIALIZED_PAYLOAD_AND_METADATA",**q,
            "prior_binding_recheck":binding,"source_unchanged":True,"serialized_export_inputs_verified_unchanged":32,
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
        print("GT_TERRAIN_ALPHA_PAYLOAD_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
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
