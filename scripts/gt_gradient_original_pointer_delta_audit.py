"""Read-only audit of the exact original-export pointer type candidate.

Keep original bytes and all staged inputs immutable. Candidate exists only
in memory. No Unity execution, no original resource loading or disk remap.
"""
import argparse
import copy
import json
import re
from pathlib import Path
from scripts import gt_gradient_pointer_type_delta as delta
from scripts import gt_gradient_original_import_boundary as boundary
from scripts import gt_gradient_external_pointer_join as join
from scripts.gt_zip2_payloads import safe, fingerprint

need=boundary.need
def read(p,limit=1048576):
    safe(p);return boundary.read(p,limit)
def jread(p,limit=1048576):return json.loads(read(p,limit))
def exact(p,pin):return list(fingerprint(p))==pin

def authenticate(a):
    p=jread(a.native_prior);q=p["observed"]
    need(p["run"]==48057187189 and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"],"native_prior")
    need(q["independent_native_saved_complete"] and q["native_type2_resolved"] and q["original_type3_png_resolved"] and not q["original_type3_native_resolved"] and not q["original_pointer_remapped"],"native_prior_scope")
    p=jread(a.delta_prior);q=p["observed"]
    need(p["run"]==48065796003 and p["conclusion"]=="success" and p["controls_passed"]==14 and p["independent_aggregate_pass"] and p["cleanup_pass"],"delta_prior")
    need(q["one_byte_change"] and q["reverse_exact"] and not q["original_inputs_acquired"] and not q["original_pointer_remapped"],"delta_prior_scope")

def audit(a):
    authenticate(a)
    private=a.private
    s=jread(private/"stage-state.json",16*1048576)
    need(s["run"]==a.run and set(s["private_pins"])=={"source.asset","source.asset.meta","query.json"},"stage_identity")
    need(all(exact(private/k,v) for k,v in s["private_pins"].items()),"private_pin")
    need(len(s["export_pins"])==4 and all(exact(Path(k),v) for k,v in s["export_pins"].items()),"export_pin")
    need(len(s["managed_pins"])==21 and all(exact(a.managed/(k+".dll"),v) for k,v in s["managed_pins"].items()),"managed_pin")
    q=jread(private/"query.json");raw=read(private/"source.asset",boundary.LIMIT);meta=read(private/"source.asset.meta")
    need(q["runId"]==a.run and q["assetSha"]==boundary.digest(raw) and q["metaSha"]==boundary.digest(meta),"query_pin")
    c=jread(private/"texture-coordinate.json")
    need(set(c)=={"path","generated_texture2d_type_exact"} and c["generated_texture2d_type_exact"] is True,"coordinate_pin")
    payload=jread(a.payload);field=jread(a.field)
    need(payload["prior_reciprocal_pointer_replay"] and payload["source_payload_authenticated"] and payload["source_full_mip_layout_exact"] and payload["source_payload_bytes"]==4194304 and payload["source_texture_format"]==10 and payload["export_unique_meta"],"payload_replay")
    need(field["original_assembly_pin_exact"] and field["original_declared_texture2d_field_exact"] and field["result"]["CoordinateResolved"] and field["result"]["ExactTexture2D"],"field_replay")
    path=tuple(c["path"])
    d=boundary.decode_asset(raw,q["assetId"])
    p,ep=join.exported_pointer(d)
    need(p==path and ep[1:]==(2800000,3),"original_coordinate")
    original=boundary.audit(raw,meta,q)
    prior=jread(a.boundary_prior)
    need(prior["run"]==48023767817 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and original==prior["observed"]["serialized"],"original_boundary_replay")
    # Only the returned memory buffer contains the proposed change.
    candidate=delta.roundtrip(raw,document_sha=q["assetSha"],fid=q["assetId"],path=path,expected=ep)
    diffs=[i for i,(x,y) in enumerate(zip(raw,candidate)) if x!=y]
    need(len(raw)==len(candidate) and len(diffs)==1 and raw[diffs[0]]==51 and candidate[diffs[0]]==50,"independent_byte_delta")
    after=boundary.decode_asset(candidate,q["assetId"])
    need(join.exported_pointer(after)==(path,(ep[0],ep[1],2)),"independent_tuple")
    expected=copy.deepcopy(d);node=expected
    for k in path:node=node[k]
    node["type"]=2
    need(after==expected and d["m_Script"]==after["m_Script"],"independent_semantics")
    q2=dict(q,assetSha=boundary.digest(candidate))
    candidate_census=boundary.audit(candidate,meta,q2)
    need(candidate_census==original,"unchanged_serialized_census")
    need(all(exact(private/k,v) for k,v in s["private_pins"].items()) and all(exact(Path(k),v) for k,v in s["export_pins"].items()) and all(exact(a.managed/(k+".dll"),v) for k,v in s["managed_pins"].items()),"post_pin")
    need(not (a.stage/"Library").exists() and not (private/"editor-output-private").exists(),"no_editor")
    return dict(scope="original_same_export_readonly_pointer_type_candidate",prior_native_run=48057187189,prior_delta_run=48065796003,
                exact_original_boundary_replay=True,source_texture_payload_replayed=True,original_declared_texture2d_field_exact=True,
                private_pins_exact=True,export_pins_exact=True,managed_pins_exact=True,coordinate_exact=True,
                byte_delta_count=1,original_type=3,candidate_type=2,reverse_exact=True,independent_semantic_delta_exact=True,
                guid_and_local_id_unchanged=True,script_pointer_unchanged=True,serialized_census_unchanged=True,
                candidate_in_memory_only=True,original_inputs_unchanged=True,original_pointer_remapped=False,
                original_gradient_asset_loaded=False,callback_safety_verified=False,unity_executed=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("private","managed","stage","payload","field","native-prior","delta-prior","boundary-prior","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True)
    a=p.parse_args()
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_ORIGINAL_POINTER_DELTA_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        code=str(e);print("GT_ORIGINAL_POINTER_DELTA_INCONCLUSIVE="+(code if re.fullmatch(r"[a-z0-9_]{1,80}",code) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
