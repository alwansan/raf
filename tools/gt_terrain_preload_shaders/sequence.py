"""Read-only exact ordinal and external-slot metadata diagnostic.

Retain all previous admission decisions. Only aggregate comparisons leave the
private reader; no identifiers, paths, GUIDs, shader bodies or exceptions.
External path spelling is evidence, never a provider identity admission.
"""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import audit as a

d=a.d
need=a.need
PROVIDER="sharedassets1.assets"
RECEIPT=a.ROOT/"terrain-preload-shader-source-actual-47032139164.json"
RECEIPT_SHA="9ad658181d599af8baefa7adaa6003e19d58e714"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_SEQUENCE_AND_SLOTS"

def retained():
    counts,rows,catalog=a.retained()
    r=d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=r["observed"]
    need(r["run"]==47032139164 and r["job"]==143999310125 and r["conclusion"]=="success"
         and r["new_controls_passed"]==9 and q["status"]=="OBSERVED_TERRAIN_PRELOAD_SHADER_SOURCE_TARGETS"
         and q["ordered_source_preload_rows"]==363 and q["terrain_documents"]==33
         and q["source_state_counts"]==a.EXPECTED
         and q["ordinal_state_counts"]==[{"engine_builtin_extra":33}]+[{"local_shader_header":2,"other_external":31}]*10
         and q["catalog_candidate_provider_link_counts"]=={PROVIDER:310}
         and q["distinct_catalog_target_union"]==q["distinct_local_shader_targets"]==q["distinct_catalog_external_targets"]==10
         and q["weighted_target_header_states"]=={"typed_shader48_header":330}
         and q["source_unchanged"] is True and q["additional_catalog_candidate_bytes"]==0
         and q["external_candidate_provider_identity_proven"] is q["shader_program_parity_proven"] is False
         and q["strict_acceptance_changed"] is q["original_terrain_links_loaded"] is False)
    need(PROVIDER in rows and len(rows)==32 and sum(v["bytes"] for v in rows.values())==233248736)
    return counts,rows,catalog

def spelling(raw):
    state,name=a.external_name(raw)
    need(state=="other_external" and name==PROVIDER)
    if raw==PROVIDER:return "exact_bare_filename"
    if raw.startswith("archive:/") and raw.rsplit("/",1)[-1]==PROVIDER:return "archive_path_suffix"
    if "/" in raw or chr(92) in raw:return "other_path_suffix"
    return "other_spelling"

def descriptor(ref):
    # Observe only bounded metadata shapes; no GUID contents are exported.
    typ=getattr(ref,"type",None);guid=getattr(ref,"guid",None)
    if type(typ) is int and -(2**31)<=typ<2**31:t=("int",typ);ts="integer"
    else:t=("unproven",None);ts="unproven"
    if isinstance(guid,(bytes,bytearray)) and len(guid)==16:
        g=bytes(guid);gs="zero16" if not any(g) else "nonzero16"
    else:g=None;gs="unproven"
    return (t,g),ts,gs

def row(env,owner,raw,catalog):
    state,key,route=a.classify(env,owner,raw,catalog)
    f,p=raw["m_FileID"],raw["m_PathID"]
    if state=="engine_builtin_extra":
        need(route=="engine" and key is None and f>0)
        return (state,None,f,p,None,None,None,None,None)
    need(key is not None and key[0]==PROVIDER)
    if state=="local_shader_header":
        need(owner==PROVIDER and f==0 and route=="local")
        return (state,key,f,p,None,None,None,None,None)
    need(state=="other_external" and route=="catalog_candidate" and owner!=PROVIDER and f>0)
    ref=env.file.externals[f-1];path=getattr(ref,"path",None)
    kind=spelling(path);meta,ts,gs=descriptor(ref)
    return (state,key,f,p,path,kind,meta,ts,gs)

def observe(env,owner,catalog,n):
    need(env.file.unity_version==d.shapes.EXPECTED_VERSION and type(env.file.objects) is dict
         and len(env.file.objects)<=d.scene.MAX_OBJECTS)
    docs={}
    for ident,obj in env.file.objects.items():
        kind=d.scene.kind(obj)
        if kind[0]!=d.TARGET[0] and kind[1]!=d.TARGET[1]:continue
        need(d.prior.native_id(obj,ident,d.TARGET))
        tree=obj.read_typetree(check_read=True);need(type(tree) is dict)
        arr=tree.get(a.FIELD);need(type(arr) in (list,tuple) and len(arr)==11)
        docs[(owner,ident)]=[row(env,owner,v,catalog) for v in arr]
    need(len(docs)==n)
    return docs

def sequence_state(seq,anchor):
    if anchor is None:return "no_unanimous_distinct_local_anchor"
    if seq==anchor:return "ordered_equal_local_anchor"
    if Counter(seq)==Counter(anchor):return "same_multiset_different_order"
    return "different_target_multiset"

def summarize(docs,headers):
    need(len(docs)==33 and all(len(v)==11 for v in docs.values()))
    states=Counter();ordinals=[Counter() for _ in range(11)]
    keys=set();localkeys=set();externalkeys=set();local=[];sequences=[];engine=set()
    per_doc=Counter();spell=Counter();types=Counter();guids=Counter();slots={};raw_paths=set();owner_slots={}
    ext_slot_hist=Counter();target_hist=Counter()
    for owner_ident,arr in docs.items():
        owner=owner_ident[0];seq=[];ext=set();nlocal=0
        need(arr[0][0]=="engine_builtin_extra" and all(r[0]!="engine_builtin_extra" for r in arr[1:]))
        engine.add(arr[0][3])
        for i,r in enumerate(arr):
            st,key,f,p,path,kind,meta,ts,gs=r
            states[st]+=1;ordinals[i][st]+=1
            if i==0:continue
            need(key is not None and key[0]==PROVIDER)
            seq.append(key);keys.add(key)
            if st=="local_shader_header":
                need(f==0 and owner==PROVIDER);localkeys.add(key);nlocal+=1
            else:
                need(st=="other_external" and f>0 and owner!=PROVIDER)
                externalkeys.add(key);ext.add(f);spell[kind]+=1;types[ts]+=1;guids[gs]+=1
                sk=(owner,f);data=(path,meta)
                need(sk not in slots or slots[sk]==data)
                slots[sk]=data;raw_paths.add(path);owner_slots.setdefault(owner,set()).add(f)
        seq=tuple(seq);sequences.append(seq);target_hist[len(set(seq))]+=1
        ext_slot_hist[len(ext)]+=1
        per_doc["all_local" if nlocal==10 else "all_external" if nlocal==0 else "mixed"]+=1
        if nlocal==10:local.append(seq)
    need(states==a.EXPECTED and ordinals==[{"engine_builtin_extra":33}]+[{"local_shader_header":2,"other_external":31}]*10)
    need(len(keys)==len(localkeys)==len(externalkeys)==10 and keys==localkeys==externalkeys
         and set(headers)==keys and all(headers.values())
         and sum(spell.values())==sum(types.values())==sum(guids.values())==310)
    anchor=local[0] if len(local)==2 and len(set(local[0]))==10 and local[0]==local[1] else None
    comparison=Counter(sequence_state(s,anchor) for s in sequences)
    matches=sum(sum(x==y for x,y in zip(s,anchor)) for s in sequences) if anchor is not None else 0
    def hist(counter):return {str(k):v for k,v in sorted(counter.items())}
    metadata_distinct=len({v[1] for v in slots.values()})
    return dict(terrain_documents=33,source_preload_rows=363,distinct_typed_shader48_targets=10,
        source_route_counts=dict(states),route_document_counts=dict(per_doc),
        distinct_ordered_target_sequences=len(set(sequences)),unique_target_count_per_document=hist(target_hist),
        local_anchor_documents=len(local),unanimous_distinct_local_anchor=anchor is not None,
        sequence_comparison_counts=dict(comparison),ordinal_matches_to_local_anchor=matches,
        ordinal_comparisons_to_local_anchor=330 if anchor is not None else 0,
        distinct_engine_source_path_ids=len(engine),external_path_spelling_counts=dict(spell),
        external_type_shape_counts=dict(types),external_guid_shape_counts=dict(guids),
        distinct_external_raw_path_spellings=len(raw_paths),distinct_owner_external_slots=len(slots),
        distinct_external_metadata_tuples=metadata_distinct,
        distinct_external_slots_per_document=hist(ext_slot_hist),
        distinct_external_slots_per_owner=hist(Counter(len(v) for v in owner_slots.values())),
        external_candidate_provider_identity_proven=False,shader_program_parity_proven=False,
        same_instance_export_sequence_comparison_performed=False,export_discrepancy_cause_proven=False)

def run(source,q):
    import UnityPy
    counts,rows,catalog=retained()
    d.r.authenticate_manifest(source);root=d.scene.safe(source/"Raft/Raft_Data",True)
    need({p.name for p in root.iterdir()}==set(rows))
    with tempfile.TemporaryDirectory(prefix="gt-preload-sequence-") as td,open(os.devnull,"w") as quiet:
        dest=Path(td)
        for name,pin in rows.items():d.r.verify_payload(source,{"provider":name,"pin":pin})
        stage=d.stage(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
        need(stage["verified_bytes"]==233248736 and len(stage["owners"])==32 and stage["lfs_used"] is False)
        try:
            docs={};headers={}
            q["phase"]="source_sequence"
            with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                for name,pin in rows.items():
                    path=dest/"Raft_Data"/name;d.safe(path)
                    need(d.fingerprint(path)==(pin["bytes"],pin["sha256"]))
                    env=UnityPy.load(str(path));observed=observe(env,name,catalog,counts[name])
                    need(not set(docs)&set(observed));docs.update(observed);del env
                q["phase"]="target_header"
                keys={r[1] for arr in docs.values() for r in arr[1:]}
                need(len(keys)==10 and all(k is not None and k[0]==PROVIDER for k in keys))
                env=UnityPy.load(str(dest/"Raft_Data"/PROVIDER))
                need(env.file.unity_version==d.shapes.EXPECTED_VERSION and type(env.file.objects) is dict
                     and len(env.file.objects)<=d.scene.MAX_OBJECTS)
                for key in keys:headers[key]=a.header_state(env.file.objects.get(key[1]),key[1])=="typed_shader48_header"
                del env
            q["phase"]="sequence_partition"
            q.update(summarize(docs,headers))
        finally:
            for name,pin in rows.items():
                need(d.fingerprint(dest/"Raft_Data"/name)==(pin["bytes"],pin["sha256"]))
                d.r.verify_payload(source,{"provider":name,"pin":pin})
            q.update(source_unchanged=True,verified_source_owners=32,verified_source_bytes=233248736)
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",required=True,type=Path);p.add_argument("--output",required=True,type=Path);x=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_SEQUENCE_AND_SLOTS",phase="retained",diagnostic_complete=False,
        actual_export=False,strict_acceptance_changed=False,original_terrain_links_loaded=False,
        production_integration=False,device=False,unity=False,XAPK=False)
    try:run(x.source,q)
    except Exception:q["failure_category"]="preload_sequence_or_slot_contract_unproven"
    x.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_SEQUENCE "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
