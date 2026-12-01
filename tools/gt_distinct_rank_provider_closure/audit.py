"""Bounded original Texture2D provider census after the shared-shader audit.

Use only SHA-pinned source. No geometry payloads, export, Unity, game or install.
Source census is a separate observation: equal counts do not establish the
previous same-export identities. Report anonymous provider counts and statuses.
"""
import argparse, contextlib, hashlib, json, re, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_resource_closure import prestage
from scripts import gt_zip2_payloads as zip2
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_stage_zip2_owners import ZIP2_SHA

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46590043288.json")
CAP=512*1024**2
SINGLE_CAP=256*1024**2
STATUS="OBSERVED_RANK2_SOURCE_TEXTURE_PROVIDER_CENSUS"

def need(ok, code):
    if not ok: raise ValueError(code)

def prior():
    d=json.loads(HISTORY.read_text());r=d["actual_report"]
    need(d["run"]==46590043288 and d["job"]==142445364131 and
         d["head"]=="93a52c5a667a9f00d06f269fc3a712c1f8e79826" and d["conclusion"]=="success" and
         r["status"]=="OBSERVED_RANK2_POSTEXPORT_INTEGRATION_SCOPE" and
         r["affected_material_documents"]==14 and r["affected_serialized_renderer_slots"]==254 and
         r["affected_prefab_slots"]==133 and r["source_texenv_exact"]==r["source_texenv_slots"]==56 and
         r["distinct_observed_nonnull_texture_targets"]==42 and r["new_unproved_texture_targets"]==39 and
         r["new_texture_target_slot_classes"]=={"Texture2D":39} and r["known_native_texenv_slots"]==3 and
         r["all_three_texture_guid_ascii_occurrences_classified"] is True and
         r["native_reference_plan_admitted"] is False and r["integration_install_performed"] is False,
         "prior_scope_receipt")
    return r

def provider_plan(groups,records,already,total=0,cap=CAP,single=SINGLE_CAP):
    """Unique providers, weighted by number of exact referenced targets."""
    rows=[]
    for name,keys in sorted(groups.items(),key=lambda x:(-len(x[1]),records.get(prestage.exact_rel(x[0]),(None,2**63))[1],x[0])):
        rec=records.get(prestage.exact_rel(name))
        if rec is None or rec[1]<=0: state="missing_manifest"
        elif name in already: state="already_verified"
        elif rec[1]>single: state="single_cap"
        elif total+rec[1]>cap: state="aggregate_cap"
        else: state="selected";total+=rec[1]
        rows.append((name,keys,rec,state))
    return rows,total

def material_targets(src,sh,known_mat,owners):
    docs={};bad=0
    for name in sorted(owners):
        f=src.file(name)
        for obj in f.objects.values():
            if obj.type.name!="Material":continue
            try:
                t=obj.read_typetree()
                if src.resolve(name,t["m_Shader"])==sh:
                    key=(name,obj.path_id)
                    need(key not in docs,"material_alias")
                    docs[key]=t
            except Exception:bad+=1
        # Texture source owners can be loaded again only when referenced.
        src.cache.pop(name,None)
    out={};slots=0;nulls=0;bad_slots=0
    for k,t in docs.items():
        try:
            tex=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
            slots+=len(tex)
            if len(tex)!=4 or sum(v[0][1]==0 for v in tex.values())!=1:bad_slots+=1
            for _,((fid,pid),uv) in sorted(tex.items()):
                if not pid:nulls+=1;continue
                key=src.resolve(k[0],dict(m_FileID=fid,m_PathID=pid))
                need(key is not None,"nonnull_pointer")
                out.setdefault(key,[]).append(k)
        except Exception:bad_slots+=1
    return docs,out,slots,nulls,bad,bad_slots

def matching_population(docs,targets,slots,nulls,bad,bad_slots,known):
    return (len(docs)==14 and len(targets)==42 and slots==56 and nulls==14 and
            bad==bad_slots==0 and len(known)==3 and known<=set(targets) and
            all(len(v)==1 for v in targets.values()))

def describe(src,key):
    o=src.obj(key,"Texture2D");tree=o.read_typetree(check_read=False)
    tex,stream=closure.source_adapter(tree,o)
    if stream:
        rec=src.records.get(prestage.exact_rel(stream))
        need(rec is not None and tex.m_StreamData.offset+tex.m_StreamData.size<=rec[1],"stream_extent")
        need(len(tex.image_data)==0 and tex.m_StreamData.size==tree["m_CompleteImageSize"],"stream_size")
    else:
        need(len(tex.image_data)>0 and len(tex.image_data)==tree["m_CompleteImageSize"],"inline_size")
    return stream or key[0],bool(stream),tree["m_TextureFormat"],tree["m_MipCount"],tree["m_CompleteImageSize"]

def run(a,out):
    prior()
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"zip2_head")
    out["phase"]="reauthenticate_serialized_scope"
    # Census resolves typed scene links only to recover the exact two extra
    # serialized owners from the prior bounded export. No Mesh bytes/streams.
    src,sh,mat,tree,rows,groups,pins,old=exp.census(a)
    more=exp.selected_providers(src,groups,pins)
    for name,rec in more:src.acquire(name)
    root=a.original/"Raft_Data"
    owners=set(pins)|{"globalgamemanagers"}|{name for name,_ in more}
    need(all((root/name).is_file() and not (root/name).is_symlink() for name in owners),"owner_stage")
    docs,targets,slots,nulls,bad,bad_slots=material_targets(src,sh,mat,owners)
    known=set(closure.texture_targets(src,mat,tree))
    out.update(source_material_documents=len(docs),source_texture_slots=slots,source_null_slots=nulls,
        source_distinct_texture_targets=len(targets),unreadable_materials=bad,bad_texture_materials=bad_slots,
        prior_known_texture_targets_found=len(known&set(targets)),
        source_population_counts_match=matching_population(docs,targets,slots,nulls,bad,bad_slots,known),
        same_export_membership_reverified=False)
    need(out["source_population_counts_match"],"source_population_drift")
    out["phase"]="typed_texture_descriptors"
    new=set(targets)-known
    groups=defaultdict(list);desc={};fail=Counter()
    for k in sorted(new):
        try:
            d=describe(src,k);desc[k]=d;groups[d[0]].append(k)
        except Exception:fail["descriptor_or_owner_unproved"]+=1
    out.update(new_targets=len(new),descriptors_verified=len(desc),descriptor_blocked=dict(fail),
        inline_targets=sum(not v[1] for v in desc.values()),stream_targets=sum(v[1] for v in desc.values()),
        format_counts=dict(Counter(str(v[2]) for v in desc.values())))
    # Preserve plan even for partial descriptor coverage. Only stage proven
    # manifest providers, once each, bounded across the new acquisition.
    existing={n for n in groups if (root/n).is_file() and not (root/n).is_symlink()}
    plan,planned=provider_plan(groups,src.records,existing,total=src.total)
    out.update(phase="bounded_source_payload_authentication",provider_groups=len(plan),planned_additional_bytes=planned,
        provider_budget_bytes=CAP,provider_single_cap_bytes=SINGLE_CAP)
    obs=[];private_digests={}
    for i,(name,keys,rec,state) in enumerate(plan):
        row=dict(provider_index=i,targets=len(keys),provider_bytes=rec[1] if rec else None,
            stream_targets=sum(desc[k][1] for k in keys),selection=state,provider_sha_verified=False,payloads_authenticated=0,
            payload_bytes=0,bc_mip_chains_observed=0,blocked_payloads=0)
        obs.append(row)
        if state not in ("already_verified","selected"):continue
        try:
            src.acquire(name)
            need(not (root/name).is_symlink() and zip2.fingerprint(root/name)==(rec[1],rec[2]),"provider_sha")
            row["provider_sha_verified"]=True
        except Exception:row["selection"]="acquisition_or_sha_failed";continue
        for k in keys:
            try:
                t,tex,raw,storage=closure.payload(a,src,k,acquire=False)
                need(len(raw)==desc[k][4],"payload_extent")
                private_digests[k]=hashlib.sha256(raw).hexdigest()
                row["payloads_authenticated"]+=1;row["payload_bytes"]+=len(raw)
                try:
                    mip=closure.source_mip_observation(t,raw)
                    row["bc_mip_chains_observed"]+=int(mip["status"]=="OBSERVED_BC_CHAIN")
                except Exception:pass
            except Exception:row["blocked_payloads"]+=1
        out.update(provider_observations=obs,source_payloads_authenticated=len(private_digests),
            acquired_additional_bytes=src.total)
        # Checkpoint aggregate evidence before any subsequent group.
        a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    out.update(provider_observations=obs,source_payloads_authenticated=len(private_digests),
        acquired_additional_bytes=src.total,all_39_source_payloads_authenticated=len(private_digests)==39,
        status=STATUS,phase="complete")

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",geometry_payload_replayed=False,export_replayed=False,
        unity_executed=False,original_identifiers_exported=False,original_payload_exported=False,
        binary_or_runtime_reference_closure_verified=False,integration_install_performed=False,
        white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    safe={"prior_scope_receipt","zip2_head","owner_stage","source_population_drift"}
    try:
        with (a.out.parent/"gt-provider-private.log").open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as exc:
        out.update(status="INCONCLUSIVE",failure_type=type(exc).__name__,failure_reason=str(exc) if str(exc) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_DISTINCT_RANK_PROVIDER_CLOSURE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
