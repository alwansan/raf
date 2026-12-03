"""Source-only TerrainData preload Shader48 target selection.

The previous exported Internal references are not admitted. This audit
reads the exact-version public list field, authenticates the existing 32
owners and partitions all 363 source rows. Outside provider selection is
limited to the pinned 42-entry manifest catalog; no guessed payload read.
No names, shader bodies, PathIDs, raw external strings or GUIDs are emitted.
"""
import argparse,contextlib,json,os,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_terrain_data_dependencies import audit as d
ROOT=Path("clients/GT/sessions/20261202-terrain-source")
PREV=ROOT/"terrain-alpha-internal-pointer-join-actual-47031145778.json"
PREV_SHA="7c6e02d88ee831c6b825cfc1ad07a665b16279fd"
FIELD="m_PreloadShaders"
TARGET=("Shader",48)
EXPECTED={"engine_builtin_extra":33,"local_shader_header":20,"other_external":310}
def need(ok):
    if not ok:raise ValueError("preload_shader_source_contract")
def retained():
    counts,rows,catalog=d.selected_plan()
    r=d.c.pinned_json(PREV,PREV_SHA);q=r["observed"]
    need(r["run"]==47031145778 and r["job"]==143996023935 and r["conclusion"]=="success"
         and r["new_controls_passed"]==11 and q["terrain_files"]==33 and q["strict_unproven_rows"]==363
         and q["original_same_path_states"]==EXPECTED
         and q["original_export_relation_states"]=={"engine_name_and_path_id_equal_candidate":33,"path_id_different":330}
         and q["export_internal_guid_states"]=={"engine_builtin_extra":363}
         and q["per_document_internal_row_counts"]=={"11":33}
         and q["distinct_structural_path_count"]==q["distinct_root_field_count"]==1
         and q["source_unchanged"] is q["protected_export_rehash"] is True
         and q["source_provider_identity_proven"] is q["strict_acceptance_changed"] is False)
    public=d.c.pinned_json(d.PUBLIC_RECEIPT,d.PUBLIC_BLOB)["observed"]
    need(public["public_release_fields"][FIELD]==public["public_editor_fields"][FIELD]=="list")
    return counts,rows,catalog
def external_name(raw):
    if type(raw) is not str or not 0<len(raw)<=4096 or any(ord(x)<32 or ord(x)==127 for x in raw):
        return None,None
    # Public exporter SpecialFileNames normalization for engine names only.
    n=raw.lower()
    if n.startswith("library/"):n=n[8:]
    elif n.startswith("resources/"):n=n[10:]
    if n.startswith("archive:/"):n=n.rsplit("/",1)[-1]
    if n in ("unity builtin extra","unity_builtin_extra"):return "engine_builtin_extra",None
    if n in ("unity default resources","unity_default_resources"):return "engine_default",None
    if n=="unity editor resources":return "engine_editor_resource",None
    # Existing provider adapter's basename is a candidate, not exact identity.
    return "other_external",raw.replace(chr(92),"/").rsplit("/",1)[-1]
def classify(env,owner,raw,catalog):
    need(type(raw) is dict and set(raw)=={"m_FileID","m_PathID"})
    f,p=raw["m_FileID"],raw["m_PathID"]
    need(type(f) is int and 0<=f<2**31 and type(p) is int and -(2**63)<=p<2**63 and p!=0)
    if f==0:
        obj=env.file.objects.get(p)
        need(obj is not None and d.prior.native_id(obj,p,TARGET))
        return "local_shader_header",(owner,p),"local"
    refs=env.file.externals
    need(isinstance(refs,(list,tuple)) and f<=len(refs))
    st,name=external_name(getattr(refs[f-1],"path",None))
    need(st is not None)
    if st!="other_external":
        return st,None,"engine"
    if name in catalog:return st,(name,p),"catalog_candidate"
    return st,None,"outside_catalog"
def inspect(env,owner,catalog,n):
    need(env.file.unity_version==d.shapes.EXPECTED_VERSION and type(env.file.objects) is dict
         and len(env.file.objects)<=d.scene.MAX_OBJECTS)
    rows=[]
    for ident,obj in env.file.objects.items():
        kind=d.scene.kind(obj)
        if kind[0]!=d.TARGET[0] and kind[1]!=d.TARGET[1]:continue
        need(d.prior.native_id(obj,ident,d.TARGET))
        t=obj.read_typetree(check_read=True);need(type(t) is dict)
        a=t.get(FIELD);need(type(a) in (list,tuple) and len(a)==11)
        rows.append([classify(env,owner,v,catalog) for v in a])
    need(len(rows)==n)
    return rows
def header_state(obj,p):
    if obj is None:return "target_missing"
    if not d.prior.native_id(obj,p,TARGET):
        return "target_class_or_identity_unproven"
    return "typed_shader48_header"
def payload_state(obj):
    try:
        t=obj.read_typetree(check_read=True)
        if type(t) is not dict:return "typed_read_unproven"
        parsed=t.get("m_ParsedForm")
        if type(parsed) is not dict:return "parsed_form_absent_or_unproven"
        subs=parsed.get("m_SubShaders")
        if type(subs) not in (list,tuple) or not 0<len(subs)<=4096:return "subshader_list_absent_or_unproven"
        return "parsed_form_nonempty_subshader_list"
    except Exception:return "typed_read_unproven"
def summarize(docs,rows,catalog,headers,payloads):
    source=Counter();slots=[Counter() for _ in range(11)]
    local=Counter();external=Counter();target_weights=Counter();candidate_weights=Counter();uncataloged=0
    per_doc=Counter()
    for doc in docs:
        need(len(doc)==11)
        per_doc[sum(k=="engine_builtin_extra" for k,_,_ in doc)]+=1
        for i,(state,key,route) in enumerate(doc):
            source[state]+=1;slots[i][state]+=1
            if route=="local":
                need(key is not None and key[0] in rows);local[key]+=1;target_weights[key]+=1
            elif route=="catalog_candidate":
                need(key is not None and key[0] in catalog);external[key]+=1
                target_weights[key]+=1;candidate_weights[key[0]]+=1
            elif route=="outside_catalog":uncataloged+=1
            else:need(route=="engine" and key is None)
    need(len(docs)==33 and source==EXPECTED and all(sum(x.values())==33 for x in slots))
    need(sum(external.values())+uncataloged==310 and sum(local.values())==20)
    distinct_by_provider=Counter(k[0] for k in external)
    in_scope={k for k in target_weights if k[0] in rows}
    need(set(headers)==in_scope and set(payloads)=={k for k,v in headers.items() if v=="typed_shader48_header"})
    need(all(headers[k]=="typed_shader48_header" for k in local))
    distinct=Counter();weighted=Counter();pdistinct=Counter();pweighted=Counter()
    for k,w in target_weights.items():
        v=headers[k] if k in headers else "catalog_provider_outside_admitted_scope"
        distinct[v]+=1;weighted[v]+=w
        if k in payloads:
            pdistinct[payloads[k]]+=1;pweighted[payloads[k]]+=w
    extra={k for k in candidate_weights if k not in rows}
    need(sum(weighted.values())==330-uncataloged and sum(distinct.values())==len(target_weights))
    need(sum(candidate_weights.values())==sum(external.values()))
    return dict(terrain_documents=33,ordered_source_preload_rows=363,source_state_counts=dict(source),
        public_field_schema_rejoined=True,prior_source_state_partition_reproduced=True,
        ordinal_state_counts=[dict(x) for x in slots],engine_builtin_rows_per_document=dict(per_doc),
        distinct_local_shader_targets=len(local),distinct_catalog_external_targets=len(external),
        distinct_catalog_target_union=len(target_weights),external_outside_catalog_rows=uncataloged,
        catalog_candidate_provider_link_counts=dict(candidate_weights),
        catalog_candidate_provider_distinct_target_counts=dict(distinct_by_provider),
        additional_catalog_candidate_providers=sorted(extra),
        additional_catalog_candidate_bytes=sum(catalog[k]["bytes"] for k in extra),
        additional_catalog_candidate_chunks=sum(len(catalog[k].get("parts",[])) for k in extra),
        distinct_target_header_states=dict(distinct),weighted_target_header_states=dict(weighted),
        distinct_typed_shader_payload_shape_states=dict(pdistinct),weighted_typed_shader_payload_shape_states=dict(pweighted),
        external_candidate_provider_identity_proven=False,shader_program_parity_proven=False)
def run(source,q):
    import UnityPy
    counts,rows,catalog=retained()
    d.r.authenticate_manifest(source);root=d.scene.safe(source/"Raft/Raft_Data",True)
    need({p.name for p in root.iterdir()}==set(rows))
    docs=[];headers={};payloads={}
    with tempfile.TemporaryDirectory(prefix="gt-preload-shaders-") as tmp,open(os.devnull,"w") as quiet:
        dest=Path(tmp)
        for name,pin in rows.items():d.r.verify_payload(source,{"provider":name,"pin":pin})
        result=d.stage(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
        need(result["verified_bytes"]==233248736 and len(result["owners"])==32 and result["lfs_used"] is False)
        try:
            q["phase"]="source_ordered_field"
            with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                for name,pin in rows.items():
                    path=dest/"Raft_Data"/name;d.safe(path)
                    need(d.fingerprint(path)==(pin["bytes"],pin["sha256"]))
                    env=UnityPy.load(str(path));docs.extend(inspect(env,name,catalog,counts[name]));del env
                wanted=defaultdict(set)
                for doc in docs:
                    for _,key,_ in doc:
                        if key is not None and key[0] in rows:wanted[key[0]].add(key[1])
                q["phase"]="selected_shader_headers"
                for name,ids in sorted(wanted.items()):
                    env=UnityPy.load(str(dest/"Raft_Data"/name))
                    need(env.file.unity_version==d.shapes.EXPECTED_VERSION and type(env.file.objects) is dict
                         and len(env.file.objects)<=d.scene.MAX_OBJECTS)
                    for p in ids:
                        o=env.file.objects.get(p);key=(name,p)
                        headers[key]=header_state(o,p)
                        if headers[key]=="typed_shader48_header":payloads[key]=payload_state(o)
                    del env
            q.update(summarize(docs,rows,catalog,headers,payloads))
        finally:
            for name,pin in rows.items():
                need(d.fingerprint(dest/"Raft_Data"/name)==(pin["bytes"],pin["sha256"]))
                d.r.verify_payload(source,{"provider":name,"pin":pin})
            q.update(source_unchanged=True,verified_source_owners=32,verified_source_bytes=233248736)
    q.update(status="OBSERVED_TERRAIN_PRELOAD_SHADER_SOURCE_TARGETS",phase="complete",diagnostic_complete=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",required=True,type=Path);p.add_argument("--output",required=True,type=Path);x=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_SOURCE_TARGETS",phase="retained",diagnostic_complete=False,
        actual_export=False,strict_acceptance_changed=False,original_terrain_links_loaded=False,
        production_integration=False,device=False,unity=False,XAPK=False)
    try:run(x.source,q)
    except Exception:q["failure_category"]="preload_shader_source_contract_unproven"
    x.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_SOURCE "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
