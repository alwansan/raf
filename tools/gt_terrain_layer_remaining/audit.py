"""Observe the disjoint eleven remaining TerrainLayers and their local texture descriptors.
Reuse pinned readers; report only fixed aggregate states, not object identities or raw paths.
"""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_texture_stream import audit as stream

ex=stream.ex
layer=ex.ext.layer
a,r,c,scene,prior=stream.a,stream.r,stream.c,stream.scene,stream.prior
SCOPE=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-remaining-scope.json")
SCOPE_BLOB="1f928e285d1a14a551cfc8670935273cc6e00940"
DONE=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-stream-export-actual-46925104029.json")
DONE_BLOB="2fc9ef710f62f490b4467bcd91eedafbdb3b59c3"
TOTAL=36043492
EXPECTED={"sharedassets29.assets":(5,199,10,5),
          "sharedassets35.assets":(6,383,11,7)}
PASS="OBSERVED_REMAINING_TERRAINLAYER_TEXTURE_DESCRIPTORS"
BOUNDED="stream_extent_within_manifest_not_staged"
STATES=frozenset(("tree_shape_unknown","inline_field_absent","inline_shape_unknown",
    "inline_budget_exceeded","inline_nonempty","stream_descriptor_absent_or_unknown",
    "stream_field_type_unknown","empty_inline_and_stream","stream_extent_or_path_invalid",
    "stream_path_shape_unknown","stream_provider_outside_fixed_scope",
    "stream_provider_manifest_missing","stream_extent_outside_manifest",BOUNDED,
    "target_header_unproven","strict_reader_unresolved"))

def plan():
    full,catalog=layer.plan()
    ex.ext.plan() # Retain exact-version public pointer schema and original census validation.
    q=c.pinned_json(SCOPE,SCOPE_BLOB)
    old=c.pinned_json(ex.ext.RECEIPT,ex.ext.RECEIPT_BLOB)
    d=c.pinned_json(DONE,DONE_BLOB)
    x=d["observed"]
    p=x["strict_prior_comparator"]
    a.require(q["status"]=="PREPARED_REMAINING_11_TERRAINLAYER_DESCRIPTOR_SCOPE_ONLY"
              and q["source_commit"]==scene.PIN and q["completed_cohort_receipt_blob"]==DONE_BLOB
              and q["source_census_receipt_blob"]==ex.ext.RECEIPT_BLOB
              and q["completed_scoped_layer_documents"]==14
              and q["totals"]=={"layers":11,"bytes":TOTAL,"local_texture_links":21,"exact_null":12,"external_links":0}
              and set(q["remaining"])==set(EXPECTED)
              and q["original_read"] is False,"remaining_scope")
    a.require(d["run"]==46925104029 and d["conclusion"]=="success"
              and x["status"]==ex.PASS and x["strict_prior_acceptance_unchanged"] is True
              and x["scoped_same_export_fields_verified"] is True
              and x["export_input_files_verified_unchanged"]==4
              and p["layer_documents_compared"]==14 and p["pointer_observations_equal"]==42
              and p["float32_observations_equal"]==42 and p["texture_export_files_verified"]==19
              and p["source_unchanged"] is True and p["same_instance_trace_mapping_proven"] is True
              and p["texture_payload_or_importer_verified"] is False
              and p["production_integration"] is False and p["XAPK"] is False,"completed_cohort")
    rows={}
    for owner,(n,headers,local,null) in EXPECTED.items():
        pin=full[owner]
        s=q["remaining"][owner]
        prior_owner=old["providers"][owner]
        fields=s["field_states"]
        a.require(pin["kind"]=="plain" and pin==catalog[owner]
                  and {k:v for k,v in s.items() if k not in ("layer_count","field_states")}==pin
                  and s["layer_count"]==n and prior_owner["counts"]=={"headers":n,"typed_headers":n,"strict_decoded":n}
                  and prior_owner["texture_headers"]==headers and prior_owner["field_states"]==fields
                  and set(fields)==set(layer.FIELDS)
                  and all(sum(v.values())==n and set(v)<={"local_typed_header","exact_null"} for v in fields.values())
                  and sum(v.get("local_typed_header",0) for v in fields.values())==local
                  and sum(v.get("exact_null",0) for v in fields.values())==null,"remaining_owner")
        rows[owner]=pin
    a.require(set(rows)==set(full)-{ex.ext.OWNER}
              and sum(v["bytes"] for v in rows.values())==TOTAL,"remaining_budget")
    return rows,catalog,q["remaining"]

def collect_targets(owner,obs,expected):
    n,headers,local,null=EXPECTED[owner]
    a.require(obs["counts"]=={"headers":n,"typed_headers":n,"strict_decoded":n}
              and len(obs["headers"])==headers and set(obs["candidates"])==set(layer.FIELDS),"typed_population")
    targets=Counter()
    states={}
    for key in layer.FIELDS:
        a.require(len(obs["candidates"][key])==n,"layer_field_population")
        counts=Counter()
        for ptr in obs["candidates"][key]:
            state,_=layer.resolve(ptr,{owner:obs["headers"]})
            counts[state]+=1
            if state=="local_typed_header":
                a.require(ptr[0]=="local_candidate" and ptr[1][0]==owner
                          and type(ptr[1][1]) is int,"local_target_identity")
                targets[ptr[1]]+=1
            else:
                a.require(state=="exact_null" and ptr[1] is None,"nonlocal_or_unresolved")
        states[key]=dict(counts)
    a.require(states==expected and sum(targets.values())==local
              and sum(v.get("exact_null",0) for v in states.values())==null
              and 0<len(targets)<=local,"pointer_partition")
    return targets

def summarize_owner(owner,targets,results):
    n,headers,local,null=EXPECTED[owner]
    a.require(set(targets)==set(results) and 0<len(targets)<=local
              and all(k[0]==owner and type(k[1]) is int and type(v) is int and v>0
                      for k,v in targets.items()) and sum(targets.values())==local,"descriptor_population")
    states,links,providers=Counter(),Counter(),Counter()
    decoded=0
    for target,weight in targets.items():
        state,provider,strict=results[target]
        a.require(state in STATES and type(strict) is bool
                  and strict==(state not in ("target_header_unproven","strict_reader_unresolved"))
                  and ((provider is None and state!=BOUNDED) or
                       (state==BOUNDED and isinstance(provider,str) and stream.NAME.fullmatch(provider))),"descriptor_state")
        decoded+=strict
        states[state]+=1
        links[state]+=weight
        if provider is not None: providers[provider]+=1
    a.require(sum(states.values())==len(targets) and sum(links.values())==local
              and sum(providers.values())==states[BOUNDED],"descriptor_partition")
    return {"layers":n,"texture_headers":headers,"local_links":local,"exact_null":null,
            "distinct_texture_targets":len(targets),"strict_decoded":decoded,
            "unique_target_states":dict(states),"link_weighted_states":dict(links),
            "manifest_stream_provider_candidate_counts":dict(providers)}

def summarize(rows):
    a.require(set(rows)==set(EXPECTED),"owner_partition")
    states,links,providers=Counter(),Counter(),Counter()
    distinct=decoded=0
    for owner,row in rows.items():
        n,headers,local,null=EXPECTED[owner]
        a.require((row["layers"],row["texture_headers"],row["local_links"],row["exact_null"])==(n,headers,local,null)
                  and 0<=row["strict_decoded"]<=row["distinct_texture_targets"]<=local
                  and row["distinct_texture_targets"]>0
                  and sum(row["unique_target_states"].values())==row["distinct_texture_targets"]
                  and sum(row["link_weighted_states"].values())==local
                  and sum(row["manifest_stream_provider_candidate_counts"].values())==row["unique_target_states"].get(BOUNDED,0),"owner_counts")
        distinct+=row["distinct_texture_targets"]
        decoded+=row["strict_decoded"]
        states.update(row["unique_target_states"])
        links.update(row["link_weighted_states"])
        providers.update(row["manifest_stream_provider_candidate_counts"])
    a.require(0<distinct<=21 and sum(states.values())==distinct and sum(links.values())==21
              and sum(providers.values())==states[BOUNDED],"aggregate_partition")
    complete=decoded==distinct and states["inline_nonempty"]+states[BOUNDED]==distinct
    return {"status":PASS if complete else "PARTIAL_REMAINING_TERRAINLAYER_TEXTURE_DESCRIPTORS",
            "source_commit":scene.PIN,"verified_owners":2,"unchanged_owners":2,
            "verified_bytes":TOTAL,"retained_completed_layers":14,"observed_remaining_layers":11,
            "local_texture_links":21,"exact_null_links":12,"distinct_texture_targets":distinct,
            "strict_decoded":decoded,"unique_target_states":dict(states),"link_weighted_states":dict(links),
            "manifest_stream_provider_candidate_counts":dict(providers),"owners":rows,
            "stream_payload_read":False,"texture_payload_decoded":False,
            "manifest_extent_is_not_payload_integrity":True,"actual_export":False,
            "same_export_mapping_proven":False,"full_dependency_closure_proven":False,
            "texture_payload_or_importer_verified":False,"terrain_layer_payload_verified":False,
            "Unity_import_verified":False,"production_integration":False,"device":False,"XAPK":False}

def run(source,dest):
    import UnityPy
    rows,catalog,expected=plan()
    ex.verify_original(source,rows)
    manifest=stream.manifest_streams(source)
    staged=ex.stage_files(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(staged["verified_bytes"]==TOTAL and len(staged["owners"])==2 and not staged["lfs_used"],"stage_budget")
    ex.verify_staged(dest,rows)
    reports={}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            obs=layer.inspect(env,owner,catalog)
            targets=collect_targets(owner,obs,expected[owner]["field_states"])
            results={}
            for target in targets:
                _,ident=target
                obj=env.file.objects.get(ident)
                state,provider,strict="target_header_unproven",None,False
                if obj is not None and prior.native_id(obj,ident,layer.TEXTURE):
                    try:
                        data=obj.read_typetree(check_read=True)
                        if not isinstance(data,dict): raise ValueError("tree")
                        state,provider=stream.descriptor(data,manifest)
                        strict=True
                    except Exception:
                        state,provider,strict="strict_reader_unresolved",None,False
                results[target]=(state,provider,strict)
            reports[owner]=summarize_owner(owner,targets,results)
            del env,obs,targets,results
    ex.verify_staged(dest,rows)
    ex.verify_original(source,rows)
    return summarize(reports)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x=p.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="gt-terrain-remaining-") as td:
            report=run(x.source,Path(td))
    except Exception:
        report={"status":"INCONCLUSIVE_REMAINING_TERRAINLAYER_DESCRIPTORS",
                "stream_payload_read":False,"actual_export":False,"production_integration":False,"XAPK":False}
    x.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_REMAINING_DESCRIPTORS "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    raise SystemExit(main())
