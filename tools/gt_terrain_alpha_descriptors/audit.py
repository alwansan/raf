"""Observe only alpha Texture2D descriptors attached to the retained TerrainData census."""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_layer_remaining import audit as rem

dep=rem.layer.dep
ex,stream,a,c,scene,prior=rem.ex,rem.stream,rem.a,rem.c,rem.scene,rem.prior
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-data-dependencies-actual-46916059412.json")
RECEIPT_BLOB="954b36cf265d599fe1ef0b36ae03514ca6e9241d"
COHORT=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-cohort-accounting.json")
COHORT_BLOB="434ce3f43372a990c7bef6774c71d5ff6f18f5cb"
PASS="OBSERVED_TERRAINDATA_ALPHA_TEXTURE_DESCRIPTORS"
FIELD="m_AlphaTextures"
TARGET=dep.LIST_FIELDS[FIELD]
TOTAL=233248736

def plan():
    counts,rows,catalog=dep.selected_plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    cohort=c.pinned_json(COHORT,COHORT_BLOB)
    a.require(q["run"]==46916059412 and x["status"]==dep.PASS and x["source_commit"]==scene.PIN
              and x["verified_providers"]==x["unchanged_providers"]==x["observed_providers"]==32
              and x["counts"]=={"headers":33,"strict_decoded":33,"typed_headers":33}
              and x["dependency_pointer_states"][FIELD]=={"local_typed_header":66}
              and x["terrain_data_payload_verified"] is False and set(q["providers"])==set(rows)
              and cohort["status"]=="ACCOUNTED_ALL_25_SCOPED_TERRAINLAYER_EXPORT_FIELD_COMPARISONS"
              and cohort["source_commit"]==scene.PIN
              and cohort["totals"]=={"layer_documents":25,"pointer_equal":75,"nonnull_pointer_equal":47,
                                    "null_pointer_equal":28,"float32_equal":75,"distinct_mapped_nonempty_texture_files":40}
              and cohort["terrain_data_next"]["prior_blob"]==RECEIPT_BLOB
              and cohort["terrain_data_next"]["local_alpha_texture_links"]==66
              and cohort["production_integration"] is False,"retained_scope")
    a.require(sum(counts.values())==33 and len(rows)==32 and sum(v["bytes"] for v in rows.values())==TOTAL,"scope_budget")
    for name,n in counts.items():
        p=q["providers"][name]
        a.require(p["status"]=="OBSERVED" and p["source_verified"] is True and p["source_unchanged"] is True
                  and p["counts"]=={"headers":n,"typed_headers":n,"strict_decoded":n}
                  and p["dependency_pointer_states"][FIELD]=={"local_typed_header":2*n}
                  and p["dependency_list_states"][FIELD]=={"array_nonempty":n},"retained_owner")
    return counts,rows,catalog,q["providers"]

def collect_targets(name,obs,n,texture_headers):
    a.require(obs["counts"]=={"headers":n,"typed_headers":n,"strict_decoded":n}
              and obs["dependency_list_states"][FIELD]=={"array_nonempty":n}
              and len(obs["headers"][TARGET])==texture_headers,"typed_population")
    targets=Counter()
    for candidate in obs["candidates"][FIELD]:
        state=dep.resolve(FIELD,candidate,{name:obs["headers"]})
        a.require(state=="local_typed_header" and candidate[0]=="local_candidate"
                  and candidate[1][0]==name and type(candidate[1][1]) is int,"local_alpha_identity")
        targets[candidate[1]]+=1
    a.require(sum(targets.values())==2*n and 0<len(targets)<=2*n,"alpha_link_partition")
    return targets

def owner_summary(name,n,targets,results):
    a.require(set(targets)==set(results) and all(k[0]==name and type(k[1]) is int
              and type(w) is int and w>0 for k,w in targets.items())
              and sum(targets.values())==2*n and 0<len(targets)<=2*n,"target_partition")
    states,links,providers,provider_links=Counter(),Counter(),Counter(),Counter()
    decoded=0
    for target,w in targets.items():
        state,provider,strict=results[target]
        a.require(state in rem.STATES and type(strict) is bool
                  and strict==(state not in ("target_header_unproven","strict_reader_unresolved"))
                  and ((provider is None and state!=rem.BOUNDED) or
                       (state==rem.BOUNDED and isinstance(provider,str) and stream.NAME.fullmatch(provider))),"descriptor_state")
        decoded+=strict
        states[state]+=1
        links[state]+=w
        if provider is not None:
            providers[provider]+=1
            provider_links[provider]+=w
    a.require(sum(providers.values())==states[rem.BOUNDED] and sum(provider_links.values())==links[rem.BOUNDED],"provider_partition")
    return {"terrain_data_objects":n,"alpha_links":2*n,"distinct_alpha_targets":len(targets),"strict_decoded":decoded,
            "unique_target_states":dict(states),"link_weighted_states":dict(links),
            "manifest_stream_provider_candidate_counts":dict(providers),
            "manifest_stream_provider_link_counts":dict(provider_links)}

def summarize(counts,rows):
    a.require(set(counts)==set(rows) and len(rows)==32 and sum(counts.values())==33,"owner_partition")
    states,links,providers,provider_links=Counter(),Counter(),Counter(),Counter()
    distinct=decoded=0
    for name,row in rows.items():
        n=counts[name]
        a.require(row["terrain_data_objects"]==n and row["alpha_links"]==2*n
                  and 0<=row["strict_decoded"]<=row["distinct_alpha_targets"]<=2*n
                  and row["distinct_alpha_targets"]>0
                  and sum(row["unique_target_states"].values())==row["distinct_alpha_targets"]
                  and sum(row["link_weighted_states"].values())==2*n
                  and sum(row["manifest_stream_provider_candidate_counts"].values())==row["unique_target_states"].get(rem.BOUNDED,0)
                  and sum(row["manifest_stream_provider_link_counts"].values())==row["link_weighted_states"].get(rem.BOUNDED,0),"owner_counts")
        distinct+=row["distinct_alpha_targets"]
        decoded+=row["strict_decoded"]
        states.update(row["unique_target_states"])
        links.update(row["link_weighted_states"])
        providers.update(row["manifest_stream_provider_candidate_counts"])
        provider_links.update(row["manifest_stream_provider_link_counts"])
    a.require(0<distinct<=66 and sum(states.values())==distinct and sum(links.values())==66
              and sum(providers.values())==states[rem.BOUNDED] and sum(provider_links.values())==links[rem.BOUNDED],"aggregate_partition")
    complete=decoded==distinct and states["inline_nonempty"]+states[rem.BOUNDED]==distinct
    return {"status":PASS if complete else "PARTIAL_TERRAINDATA_ALPHA_TEXTURE_DESCRIPTORS",
            "source_commit":scene.PIN,"verified_owners":32,"unchanged_owners":32,"verified_bytes":TOTAL,
            "terrain_data_objects":33,"local_alpha_links":66,"distinct_alpha_targets":distinct,"strict_decoded":decoded,
            "unique_target_states":dict(states),"link_weighted_states":dict(links),
            "manifest_stream_provider_candidate_counts":dict(providers),
            "manifest_stream_provider_link_counts":dict(provider_links),"owners":rows,
            "manifest_extent_is_not_payload_integrity":True,"stream_payload_read":False,"texture_payload_decoded":False,
            "alpha_texture_payload_verified":False,"terrain_data_payload_verified":False,"actual_export":False,
            "same_export_mapping_proven":False,"full_dependency_closure_proven":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False}

def run(source,dest):
    import UnityPy
    counts,rows,catalog,prior_rows=plan()
    ex.verify_original(source,rows)
    manifest=stream.manifest_streams(source)
    staged=ex.stage_files(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(staged["verified_bytes"]==TOTAL and len(staged["owners"])==32 and not staged["lfs_used"],"stage_budget")
    ex.verify_staged(dest,rows)
    reports={}
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for name in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/name))
            obs=dep.inspect(env,name,catalog)
            targets=collect_targets(name,obs,counts[name],prior_rows[name]["target_class_headers"]["Texture2D"])
            results={}
            for target in targets:
                _,ident=target
                obj=env.file.objects.get(ident)
                state,provider,strict="target_header_unproven",None,False
                if obj is not None and prior.native_id(obj,ident,TARGET):
                    try:
                        data=obj.read_typetree(check_read=True)
                        if not isinstance(data,dict):raise ValueError("tree")
                        state,provider=stream.descriptor(data,manifest)
                        strict=True
                    except Exception:
                        state,provider,strict="strict_reader_unresolved",None,False
                results[target]=(state,provider,strict)
            reports[name]=owner_summary(name,counts[name],targets,results)
            del env,obs,targets,results
    ex.verify_staged(dest,rows)
    ex.verify_original(source,rows)
    return summarize(counts,reports)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x=p.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="gt-terrain-alpha-") as td:report=run(x.source,Path(td))
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAINDATA_ALPHA_DESCRIPTORS","stream_payload_read":False,
                "actual_export":False,"production_integration":False,"XAPK":False}
    x.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_ALPHA_DESCRIPTORS "+json.dumps({k:v for k,v in report.items() if k!="owners"},sort_keys=True,separators=(",",":")))
    if "owners" in report:print("GT_TERRAIN_ALPHA_OWNERS "+json.dumps(report["owners"],sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    raise SystemExit(main())
