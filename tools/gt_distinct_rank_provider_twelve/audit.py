"""Exact second rank2 provider: 12 previously deferred source Texture2D chains.

Rejoin typed descriptors, verify immutable manifest, capture all twelve ranges
in one full SHA-checked provider read. No other texture stream acquisition,
export, rendering, or installation. No private identifiers or data published.
"""
import argparse,contextlib,hashlib,json,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_distinct_rank_provider_closure import audit as prior
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_top_resource_closure import prestage
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.w1_stage_zip2_owners import ZIP2_SHA

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46592372724.json")
CAP=600*1024**2
SIZE=538497440
POP=((3,95361248),(12,SIZE),(24,1779131136))
STATUS="OBSERVED_RANK2_TWELVE_SOURCE_BC3_CHAINS"

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    prior.prior()
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46592372724 and h["job"]==142453095010 and
         h["head"]=="22e9cb653a85e77459241aa843da95dc6b70dab7" and
         h["conclusion"]==h["compact_plan_guard_conclusion"]=="success" and
         r["status"]==prior.STATUS and r["source_population_counts_match"] is True and
         r["descriptors_verified"]==39 and r["source_payloads_authenticated"]==3 and
         r["format_counts"]=={"12":39} and r["stream_targets"]==39 and
         r["all_39_source_payloads_authenticated"] is False and
         r["same_export_membership_reverified"] is False and
         r["integration_install_performed"] is False,"prior_provider_receipt")
    rows=r["provider_observations"]
    need(tuple(sorted((x["targets"],x["provider_bytes"]) for x in rows))==POP and
         all(x["selection"]==("selected" if x["targets"]==3 else "single_cap") and
             x["payloads_authenticated"]==(3 if x["targets"]==3 else 0) and
             x["provider_sha_verified"]==(x["targets"]==3) for x in rows),"prior_provider_partition")
    return r

def select(groups,records,total):
    rows=[]
    for name,keys in groups.items():
        rec=records.get(prestage.exact_rel(name))
        need(rec is not None and rec[0] in ("plain","split"),"provider_manifest")
        rows.append((name,keys,rec))
    need(tuple(sorted((len(keys),rec[1]) for _,keys,rec in rows))==POP,"provider_partition_drift")
    selected=[x for x in rows if len(x[1])==12 and x[2][1]==SIZE]
    need(len(selected)==1 and type(total) is int and 0<=total and total+SIZE<=CAP,"isolated_provider_budget")
    return selected[0]

def descriptor(tree,reader,name,pin):
    tex,stream=closure.source_adapter(tree,reader)
    need(stream==name and not tex.image_data and tree.get("m_TextureFormat")==12 and
         tree.get("m_TextureDimension")==2 and tree.get("m_ImageCount")==1 and
         tree.get("m_MipsStripped",0) in (None,0),"source_texture_shape")
    sd=tex.m_StreamData
    rows=mip.layout(tex.m_Width,tex.m_Height,tex.m_MipCount,12)
    need(sd.size==tree["m_CompleteImageSize"]==sum(x[3] for x in rows) and
         sd.offset+sd.size<=pin[0],"source_range_layout")
    return sd.offset,sd.size,rows

def run(a,out):
    history()
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"zip2_head")
    out["phase"]="typed_source_scope"
    src,sh,mat,tree,rows,groups,pins,old=exp.census(a)
    more=exp.selected_providers(src,groups,pins)
    for name,rec in more:src.acquire(name)
    root=a.original/"Raft_Data"
    owners=set(pins)|{"globalgamemanagers"}|{name for name,_ in more}
    need(all((root/name).is_file() and not (root/name).is_symlink() for name in owners),"owner_stage")
    docs,targets,slots,nulls,bad,bad_slots=prior.material_targets(src,sh,mat,owners)
    known=set(closure.texture_targets(src,mat,tree))
    need(prior.matching_population(docs,targets,slots,nulls,bad,bad_slots,known),"source_population_drift")
    groups=defaultdict(list)
    for k in sorted(set(targets)-known):
        d=prior.describe(src,k)
        need(d[1] and d[2]==12,"source_descriptor_drift")
        groups[d[0]].append(k)
    name,keys,rec=select(groups,src.records,src.total)
    need(src.total==467520 and src.total+SIZE<=CAP,"owner_scope_budget")
    pin=pixels.authenticated_provider_pins(a.manifest).get(name)
    need(pin==(rec[1],rec[2]),"provider_manifest")
    out.update(source_material_documents=len(docs),source_texture_slots=slots,
        source_distinct_texture_targets=len(targets),source_new_descriptors=39,
        prior_provider_partition_matched=True,selected_targets=12,selected_provider_bytes=SIZE,
        budget_bytes=CAP,planned_additional_bytes=src.total+SIZE,phase="exact_selected_ranges")
    requests=[];layouts={}
    for i,k in enumerate(sorted(keys)):
        obj=src.obj(k,"Texture2D")
        t=obj.read_typetree(check_read=False)
        off,n,layout=descriptor(t,obj,name,pin)
        layouts[i]=layout
        requests.append((i,off,n))
    need(len(requests)==12 and len({(off,n) for _,off,n in requests})==12,"range_identity")
    ordered=sorted((off,off+n) for _,off,n in requests)
    need(all(x[1]<=y[0] for x,y in zip(ordered,ordered[1:])),"range_overlap")
    need(sum(n for _,_,n in requests)<=mip.MAX_CAPTURE,"range_capture_budget")
    out.update(exact_selected_ranges=12,requested_payload_bytes=sum(n for _,_,n in requests),
        phase="authenticate_selected_provider")
    src.acquire(name)
    need(src.total==SIZE+467520 and src.total<=CAP and not (root/name).is_symlink(),"isolated_provider_budget")
    # A single SHA-checked sequential read returns ranges only after the
    # complete provider matches the immutable manifest, not an unchecked seek.
    buffers=mip.capture(root/name,pin,requests)
    out.update(provider_sha_verified=True,authenticated_payloads=len(buffers),
        acquired_additional_bytes=src.total,phase="decode_source_mip_layouts")
    observations=[];digests={}
    for i in sorted(buffers):
        raw=buffers[i];layout=layouts[i]
        row=dict(target_index=i,payload_bytes=len(raw),payload_sha_computed=True,
            declared_mips=len(layout),declared_lower_mips=len(layout)-1,
            decoded_top_mip=False,decoded_lower_mips=0,nonconstant_lower_mips=0,
            bc3_layout_exact=False)
        digests[i]=hashlib.sha256(raw).hexdigest()
        observations.append(row)
        try:
            stats=mip.observe(raw,layout,12)
            row.update(bc3_layout_exact=True,decoded_lower_mips=stats["decoded_lower_mips"],
                nonconstant_lower_mips=stats["nonconstant_lower_mips"])
            w,h,off,n=layout[0]
            row["top_mip_nonconstant"]=mip.decode_level(bytes(raw[off:off+n]),w,h,12)
            row["decoded_top_mip"]=True
        except Exception as exc:row["decode_failure_type"]=type(exc).__name__
    out.update(target_observations=observations,payload_sha_computed=len(digests),
        bc3_chains_exact=sum(x["bc3_layout_exact"] for x in observations),
        top_mips_decoded=sum(x["decoded_top_mip"] for x in observations),
        declared_mips=sum(x["declared_mips"] for x in observations),
        declared_lower_mips=sum(x["declared_lower_mips"] for x in observations),
        decoded_lower_mips=sum(x["decoded_lower_mips"] for x in observations),
        nonconstant_lower_mips=sum(x["nonconstant_lower_mips"] for x in observations),
        authenticated_payload_bytes=sum(len(v) for v in buffers.values()))
    need(len(digests)==out["bc3_chains_exact"]==out["top_mips_decoded"]==12 and
         out["declared_lower_mips"]==out["decoded_lower_mips"],"mip_chain_acceptance")
    out.update(status=STATUS,phase="complete",new_source_payloads_authenticated=12,
        cumulative_new_source_payload_observations=15,remaining_unproved_targets=24)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",provider_sha_verified=False,
        prior_three_payloads_replayed=False,large_24_provider_acquired=False,
        geometry_payload_replayed=False,export_replayed=False,unity_executed=False,
        same_export_membership_reverified=False,binary_or_runtime_reference_closure_verified=False,
        original_payload_exported=False,original_identifiers_exported=False,
        integration_install_performed=False,white_mesh_repair_verified=False,
        production=False,android_device=False,XAPK=False)
    safe={"prior_provider_receipt","prior_provider_partition","zip2_head","owner_stage",
        "source_population_drift","provider_manifest","provider_partition_drift",
        "isolated_provider_budget","owner_scope_budget","source_descriptor_drift",
        "source_texture_shape","source_range_layout","range_identity","range_overlap",
        "range_capture_budget","mip_chain_acceptance"}
    try:
        with (a.out.parent/"gt-provider-twelve-private.log").open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_DISTINCT_RANK_PROVIDER_TWELVE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
