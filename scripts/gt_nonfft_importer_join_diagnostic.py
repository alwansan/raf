"""Source-only diagnosis of same-export importer join guard; never emit names or GUIDs."""
import argparse,json,re,hashlib
from collections import Counter
from pathlib import Path
import yaml
from scripts.gt_compute_same_export_identity import source_names,audit,CATEGORIES,trace_index,target,metas,raw_guid,text_file
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries
from scripts.gt_zip2_payloads import fingerprint,safe

META_ORDER=("decode_or_schema","root_fields","version","guid","importer_mapping","main_id_missing","main_id_other","external_objects","other_importer_fields","scalar_fields","exact")
# Categories use the exact previous admission conditions, not new admission rules.
def meta_category(data,guid):
    try:q=yaml.safe_load(data.decode("utf-8-sig"))
    except (ValueError,UnicodeError,yaml.YAMLError):return 0
    if type(q) is not dict:return 0
    if set(q)!={"fileFormatVersion","guid","NativeFormatImporter"}:return 1
    if q["fileFormatVersion"]!=2:return 2
    if q["guid"]!=guid:return 3
    n=q["NativeFormatImporter"]
    if type(n) is not dict:return 4
    if "mainObjectFileID" not in n:return 5
    if n["mainObjectFileID"]!=7200000:return 6
    if n.get("externalObjects",{})!={}:return 7
    if not set(n)<={"mainObjectFileID","externalObjects","userData","assetBundleName","assetBundleVariant"}:return 8
    vals={k:n.get(k) or "" for k in ("userData","assetBundleName","assetBundleVariant")}
    if not all(type(v) is str and len(v)<=4096 and not any(c in v for c in ("\0","\r","\n")) for v in vals.values()):return 9
    return 10

def meta_shape(data):
    # Independent lexical shape flags; no values, arbitrary keys or paths published.
    try:q=yaml.safe_load(data.decode("utf-8-sig"))
    except (ValueError,UnicodeError,yaml.YAMLError):return [0]*16
    if type(q) is not dict:return [0]*16
    n=q.get("NativeFormatImporter")
    d=n if type(n) is dict else {}
    return [1,int("fileFormatVersion" in q),int("guid" in q),int("NativeFormatImporter" in q),
        int(set(q)-{"fileFormatVersion","guid","NativeFormatImporter"}!=set()),int(type(n) is dict),
        int("mainObjectFileID" in d),int(d.get("mainObjectFileID")==7200000),
        int(d.get("mainObjectFileID")==0 and type(d.get("mainObjectFileID")) is int),
        int(type(d.get("mainObjectFileID")) is str),int("externalObjects" in d),
        int("externalObjects" in d and d["externalObjects"]=={}),
        int("externalObjects" in d and d["externalObjects"] is None),
        int(bool(set(d)-{"mainObjectFileID","externalObjects","userData","assetBundleName","assetBundleVariant"})),
        int("userData" in d),int("assetBundleName" in d or "assetBundleVariant" in d)]

def filename_ok(s):
    return s not in (".compute","..compute") and re.fullmatch(r"[A-Za-z0-9_ .()+-]{1,200}\.compute",s) is not None and s==s.strip()

def need(ok,code):
    if not ok:raise ValueError(code)
def source_targets(root):
    import UnityPy
    names=source_names(root);seen=set();admitted=[]
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin,"owner_rehash")
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in names and key not in seen,"object_population");seen.add(key)
            sha,n=PINS[key];need(hashlib.sha256(obj.get_raw_data()).hexdigest()==sha,"object_rehash")
            ks=entries(obj.read_typetree(),n);freq=Counter(x["name"] for x in ks)
            if key!=FFT and all(v==1 for v in freq.values()):admitted.append(key)
        del env
    need(seen==set(PINS) and len(admitted)==7,"target_population")
    return names,admitted

def analyze(assets,trace,names,admitted):
    ids,extra=audit(assets,trace,names,diagnostic=True)
    identity_counts=[sum(v==c for v in ids.values()) for c in CATEGORIES]
    ix,_,_=trace_index(trace,names,diagnostic=True)
    gs={k:target(ix[k][0]) for k in names if len(ix[k])==1 and target(ix[k][0]) is not None}
    full=Counter(g for r in trace["objects"] if (g:=raw_guid(r)) is not None)
    selected=set(gs.values())
    result=dict(identity_counts=identity_counts,identity_exact=identity_counts[10],trace_unadmitted_rows=extra["trace_unadmitted_rows"],
        trace_unadmitted_exportable_rows=extra["unadmitted_exportable_rows"],trace_unadmitted_shared_guid_rows=extra["unadmitted_rows_sharing_candidate_guid"],
        exact_trace_guids=len(gs),distinct_trace_guids=len(selected),all_class_guid_unique=sum(full[g]==1 for g in selected),
        target_population=7,targets_examined=0,asset_suffix_exact=0,filename_exact=0,meta_categories=[0]*11,meta_shape_counts=[0]*16,
        missing_or_ambiguous_target_meta=0,previous_static_join_conditions_pass=False)
    meta=metas(assets,selected)
    for k in admitted:
        g=gs.get(k)
        if g is None or len(meta[g])!=1:
            result["missing_or_ambiguous_target_meta"]+=1;continue
        m=meta[g][0];safe(m);need(0<m.stat().st_size<=1024*1024,"meta_bound")
        old=m.with_suffix("");new=old.with_suffix(".compute")
        data=m.read_bytes();c=meta_category(data,g)
        result["targets_examined"]+=1
        result["asset_suffix_exact"]+=old.suffix==".asset"
        result["filename_exact"]+=filename_ok(new.name)
        result["meta_categories"][c]+=1
        for i,x in enumerate(meta_shape(data)):result["meta_shape_counts"][i]+=x
    result["previous_static_join_conditions_pass"]=(result["identity_exact"]==9 and result["trace_unadmitted_rows"]==4 and result["trace_unadmitted_shared_guid_rows"]==0 and result["exact_trace_guids"]==result["distinct_trace_guids"]==result["all_class_guid_unique"]==9 and result["targets_examined"]==result["asset_suffix_exact"]==result["filename_exact"]==result["meta_categories"][10]==7)
    need(sum(identity_counts)==9 and sum(result["meta_categories"])==result["targets_examined"] and result["targets_examined"]+result["missing_or_ambiguous_target_meta"]==7,"partition")
    return result

def main():
    p=argparse.ArgumentParser()
    for n in ("root","project","trace","prior","output"):p.add_argument(n,type=Path)
    a=p.parse_args()
    try:
        r=json.loads(a.prior.read_text())
        need(r["actual_run"]==47225219235 and r["original_export_exit"]==0 and r["private_assembly_stage_passed"] is True and r["transaction_reached"] is False and r["private_cleanup_success"] is True,"prior")
        safe(a.output);need(not a.output.exists() and not a.output.is_relative_to(a.project) and not a.output.is_relative_to(a.root),"output_scope")
        names,admitted=source_targets(a.root)
        trace=json.loads(text_file(a.trace,128*1024*1024))
        out=analyze(a.project/"Assets",trace,names,admitted)
        need(all(fingerprint(a.root/n)==v for n,v in OWNERS.items()),"source_rehash")
        out.update(status="COMPLETE_NONFFT_IMPORTER_JOIN_DIAGNOSTIC",meta_category_order=META_ORDER,
            meta_shape_order=["mapping","version_present","guid_present","native_importer_present","extra_root_fields","native_mapping","main_id_present","main_id_7200000","main_id_zero","main_id_string","external_present","external_empty_map","external_null","extra_importer_fields","userdata_present","bundle_fields_present"],
            source_owners=3,source_rehash_verified=True,private_export_mutated=False,translation_replayed=False,unity=False,transaction_reached=False,
            original_runtime_indices_verified=False,full_dependency_closure=False,production=False,device=False,XAPK=False)
        s=json.dumps(out,sort_keys=True);a.output.write_text(s+"\n",encoding="utf-8")
        print("GT_NONFFT_IMPORTER_JOIN_DIAGNOSTIC "+s,flush=True)
    except Exception as e:
        codes={"owner_rehash","object_population","object_rehash","target_population","meta_bound","partition","prior","output_scope","source_rehash"}
        reason=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in codes else type(e).__name__
        print("GT_NONFFT_IMPORTER_JOIN_INCONCLUSIVE "+reason,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
