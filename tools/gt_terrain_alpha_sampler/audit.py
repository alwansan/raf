"""Strict six-field native Alpha Texture2D sampler parity, separate from payload.

Reuse the authenticated 32-owner, same-instance native subasset mapping.
No original identifiers, values, hashes or exception details leave the runner.
No global import defaults or alias fallback.
"""
import argparse,contextlib,math,os,re,struct,json
from collections import Counter
from pathlib import Path
from tools.gt_terrain_alpha_counted_payload import audit as counted
prev,bind,ex,a,c=counted.prev,counted.bind,counted.ex,counted.a,counted.c
alpha,dep,prior=prev.alpha,prev.dep,prev.prior
FIELDS=("m_FilterMode","m_Aniso","m_MipBias","m_WrapU","m_WrapV","m_WrapW")
RANGES={"m_FilterMode":2,"m_Aniso":16,"m_WrapU":3,"m_WrapV":3,"m_WrapW":3}
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-alpha-counted-payload-actual-46934236827.json")
BLOB="7120030ff06e8155d6c004029d7b5c941b5ba3bd"
PASS="PASS_SCOPED_NATIVE_ALPHA_SAMPLER"
PARTIAL="PARTIAL_SCOPED_NATIVE_ALPHA_SAMPLER"
FLOAT=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
DEC=re.compile(r"(?:0|[1-9][0-9]*)")
STATES=("equal","drift","source_field_absent","source_schema_unproven","source_value_unproven",
        "export_field_absent","export_schema_unproven","export_value_unproven","native_document_unproven")
def need(ok):
    if not ok:raise ValueError("native_alpha_sampler_contract")
def plan():
    p=counted.plan();r=c.pinned_json(RECEIPT,BLOB);q=r["observed"]
    need(r["run"]==46934236827 and r["conclusion"]=="success" and r["code_and_receipt_pins_verified"]==88
         and r["public_reference_pins_verified"]==10 and counted.qualified(q)
         and bind.qualified(q["prior_binding_recheck"]) and q["prior_binding_recheck"]["alpha_link_states"]=={"same_file_local_equal":66}
         and q["source_unchanged"] is True and q["serialized_export_inputs_verified_unchanged"]==32
         and q["verified_export_input_bytes"]==233248736 and q["stream_providers_admitted"]==0
         and q["full_texture_metadata_verified"] is False and q["production_integration"] is False and q["XAPK"] is False)
    return p
def bias(v):
    need(type(v) in (float,int) and math.isfinite(v) and v!=-100.0)
    b=struct.pack("<f",v);x=struct.unpack("<f",b)[0]
    need(math.isfinite(x) and x!=-100.0);return b
def native_value(k,v):
    if k=="m_MipBias":return bias(v)
    need(type(v) is int and 0<=v<=RANGES[k]);return v
def source_values(tree):
    s=tree.get("m_TextureSettings") if type(tree) is dict else None
    if type(s) is not dict or set(s)-set(FIELDS):
        return {k:("source_schema_unproven",None) for k in FIELDS}
    out={}
    for k in FIELDS:
        if k not in s:out[k]=("source_field_absent",None);continue
        try:out[k]=("admitted",native_value(k,s[k]))
        except (ValueError,TypeError,OverflowError,struct.error):out[k]=("source_value_unproven",None)
    return out
def export_values(fields):
    try:
        s=prev.node_mapping(fields["m_TextureSettings"])
        # Modern generated native YAML uses serializedVersion: 2. Distinguish
        # missing/wrong version and unknown fields, never importer aliases.
        need(prev.scalar(s["serializedVersion"])=="2" and not set(s)-set(FIELDS)-{"serializedVersion"})
    except Exception:return {k:("export_schema_unproven",None) for k in FIELDS}
    out={}
    for k in FIELDS:
        if k not in s:out[k]=("export_field_absent",None);continue
        try:
            raw=prev.scalar(s[k]);need(0<len(raw)<=64)
            if k=="m_MipBias":
                need(FLOAT.fullmatch(raw) is not None);v=float(raw)
            else:
                need(DEC.fullmatch(raw) is not None);v=int(raw)
            out[k]=("admitted",native_value(k,v))
        except Exception:out[k]=("export_value_unproven",None)
    return out
def compare_values(before,after):
    out={}
    for k in FIELDS:
        sa,x=before[k];sb,y=after[k]
        out[k]=sa if sa!="admitted" else sb if sb!="admitted" else "equal" if x==y else "drift"
        need(out[k] in STATES)
    return out
def source_samplers(dest,model,rows):
    import UnityPy
    wanted={p for items in model.values() for p in items};out={}
    need(len(wanted)==66)
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            need(getattr(env.file,"unity_version",None)==dep.shapes.EXPECTED_VERSION)
            for name,ident in wanted:
                if name!=owner:continue
                obj=env.file.objects.get(ident)
                need(obj is not None and prior.native_id(obj,ident,alpha.TARGET))
                need((name,ident) not in out)
                out[(name,ident)]=source_values(obj.read_typetree(check_read=True))
            del env
    need(set(out)==wanted)
    return out
def aggregate(results):
    need(type(results) is list and len(results)==66 and all(type(r) is dict and set(r)==set(FIELDS) for r in results))
    counts={k:Counter(r[k] for r in results) for k in FIELDS}
    need(all(set(v)<=set(STATES) and sum(v.values())==66 for v in counts.values()))
    total=sum(v["equal"] for v in counts.values());docs=sum(all(r[k]=="equal" for k in FIELDS) for r in results)
    ok=total==396 and docs==66
    return dict(status=PASS if ok else PARTIAL,sampler_observations_equal=total,sampler_documents_all_six_equal=docs,
                sampler_field_states={k:dict(v) for k,v in counts.items()},scoped_sampler_parity=ok)
def compare(args):
    counts,rows,catalog,prior_rows=plan()
    ex.verify_original(args.source,rows);ex.verify_staged(args.destination,rows)
    try:
        model=bind.source_model(args.destination,counts,rows,catalog,prior_rows)
        tr,w1,b02=[ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
        binding=bind.compare_fields(model,tr,w1,b02,args.project)
        need(bind.qualified(binding) and binding["alpha_link_states"]=={"same_file_local_equal":66})
        _,textures=bind.mappings(model,tr,w1,b02)
        before=source_samplers(args.destination,model,rows)
        need(set(textures)==set(before) and len(textures)==66)
        results=[];docs=0
        for ident,ptr in textures.items():
            try:
                path=ex.yaml_audit.file_for_guid(args.project,ptr[0],{".asset"})
                f=prev.native_fields(path,28,ptr[1],"Texture2D")
            except Exception:
                results.append({k:"native_document_unproven" for k in FIELDS});continue
            docs+=1;results.append(compare_values(before[ident],export_values(f)))
        q=aggregate(results)
    finally:
        ex.verify_staged(args.destination,rows);ex.verify_original(args.source,rows)
    return {**q,"native_alpha_documents_compared":docs,"prior_binding_recheck":binding,
            "prior_payload_receipt_retained_not_recompared":True,"source_unchanged":True,
            "serialized_export_inputs_verified_unchanged":32,"verified_export_input_bytes":233248736,
            "stream_providers_admitted":0,"actual_export":True,"full_texture_metadata_verified":False,
            "texture_pixel_decode_verified":False,"full_dependency_closure_proven":False,
            "Unity_import_verified":False,"production_integration":False,"device":False,"XAPK":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","destination","project","trace","w1","b02","report"):p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    try:
        if args.mode=="stage":plan();r=counted.stage(args)
        else:r=compare(args)
    except Exception:r=dict(status="INCONCLUSIVE_NATIVE_ALPHA_SAMPLER",phase=args.mode,production_integration=False,device=False,XAPK=False)
    args.report.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_ALPHA_SAMPLER_"+args.mode.upper()+" "+json.dumps(r,sort_keys=True))
    return 0 if r["status"] in (PASS,counted.STAGE) else 2
if __name__=="__main__":raise SystemExit(main())
