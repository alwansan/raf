"""Private original serialized slot vs managed setter role join.

The documented Unity Graphics.Blit source key is public _MainTex, not a
claim that the native implementation was inspected or executed. Slots here
are the lexically sorted original serialized fragment names; the separate
compiled/reflected edge join still needs to be authenticated for these slots.
All original names, provider tokens and per-name private IL stay local.
"""
import argparse,json,sys
from pathlib import Path
from collections import Counter
from types import FunctionType
from tools.gt_volumetric_managed_texture_resource_contract import join as base

ROOT=Path("clients/GT/sessions")
PRODUCER=ROOT/"20261212-volumetric-managed-shared-texture-producer-pass-actual-48989869405.json"
CHAIN=ROOT/"20261212-volumetric-compiled-shared-pass3-pass12-host-chain-actual-49002112712.json"
MAIN="_MainTex"
DOC="https://docs.unity3d.com/ja/2022.3/ScriptReference/Graphics.Blit.html"
FLAGS=dict(native_maintex_binding_verified=False,compiled_edge_slot_verified=False,
           actual_runtime_binding_verified=False,actual_resource_contents_verified=False,
           interprocedural_order_verified=False,raw_private_names_or_values_exported=False,
           production=False,game=False,device=False,XAPK=False)
need=base.need

def clone(fn,updates):
    g=dict(fn.__globals__);g.update(updates)
    return FunctionType(fn.__code__,g,fn.__name__,fn.__defaults__,fn.__closure__)

def classify_slots(managed,fragment,props):
    need(type(fragment) is Counter and len(fragment)==2 and all(v==1 for v in fragment.values()),"slot_fragment_unique")
    need(type(managed) is list and len(managed)>0,"slot_managed_rows")
    by={}
    for r in managed:
        n=r["name"];need(type(n) is str and 0<len(n)<=1024 and n not in by,"slot_managed_unique")
        need(type(r["same_method"]) is bool and type(r["normal_cfg_dominates_pass12"]) is bool and
             (not r["normal_cfg_dominates_pass12"] or r["same_method"]),"slot_order")
        d=r["lifecycle"];rel=d["conditional_field_relation"]
        need(type(rel) is int and rel in (0,1,2),"slot_relation")
        need(rel!=2 or r["value_kind"]==3 and r["draw_source_kind"]==3,"slot_shared_field_kind")
        by[n]=r
    rows=[]
    for i,n in enumerate(sorted(fragment)):
        r=by.get(n);declared=0 if n not in props else 1 if props[n]==4 else 2
        rows.append(dict(slot=i,documented_blit_source_name=n==MAIN,property_category=declared,
                         explicit_managed_setter=r is not None,
                         setter_value_kind=r["value_kind"] if r else None,
                         setter_same_method=r["same_method"] if r else None,
                         setter_dominates_pass12=r["normal_cfg_dominates_pass12"] if r else None,
                         setter_conditional_shared_field=r["lifecycle"]["conditional_field_relation"]==2 if r else None,
                         setter_source_relation=r["source_relation"] if r else None))
    implicit=[r["slot"] for r in rows if r["documented_blit_source_name"]]
    explicit=[r["slot"] for r in rows if r["setter_conditional_shared_field"]]
    return dict(slot_order="lexicographic_original_serialized_fragment_name",rows=rows,
                documented_source_key_sampled_slots=implicit,
                conditional_shared_field_setter_slots=explicit,
                same_key_slots=sorted(set(implicit)&set(explicit)),
                distinct_key_pair=len(implicit)==len(explicit)==1 and implicit!=explicit,
                documented_source_key_declared_property=MAIN in props,
                documented_source_key_has_managed_setter=MAIN in by,
                documented_source_key_explicit_setter_dominates_pass12=bool(MAIN in by and by[MAIN]["normal_cfg_dominates_pass12"]),
                distinct_sampled_names=len(fragment),managed_setter_keys=len(by),
                docs_contract_only=True,public_documentation=DOC,**FLAGS)

def calibrate():
    def row(n,shared=False,same=False,dominates=False):
        return dict(name=n,value_kind=3 if shared else 2,draw_source_kind=3,
                    same_method=same,normal_cfg_dominates_pass12=dominates,
                    lifecycle={"conditional_field_relation":2 if shared else 0},source_relation=0)
    # ASCII uppercase letters precede underscore; lowercase letters follow it.
    f=Counter({MAIN:1,"z":1})
    q=classify_slots([row(MAIN,False,True,True),row("z",True)],f,{MAIN:4})
    need(q["documented_source_key_sampled_slots"]==[0] and q["conditional_shared_field_setter_slots"]==[1] and q["distinct_key_pair"],"slot_fixture_distinct")
    need(q["documented_source_key_declared_property"] and q["documented_source_key_explicit_setter_dominates_pass12"],"slot_fixture_dominates")
    q=classify_slots([row(MAIN,False,True,True),row("Z",True)],Counter({MAIN:1,"Z":1}),{MAIN:4})
    need(q["documented_source_key_sampled_slots"]==[1] and q["conditional_shared_field_setter_slots"]==[0] and q["distinct_key_pair"],"slot_fixture_reverse_lexical_order")
    q=classify_slots([row(MAIN,True)],f,{})
    need(q["same_key_slots"]==[0] and not q["distinct_key_pair"] and not q["documented_source_key_declared_property"],"slot_fixture_same")
    q=classify_slots([row("A",True)],Counter({"A":1,"B":1}),{})
    need(q["documented_source_key_sampled_slots"]==[] and q["conditional_shared_field_setter_slots"]==[0],"slot_fixture_missing_main")
    q=classify_slots([row("A",True)],Counter({"A":1,"_maintex":1}),{})
    need(q["documented_source_key_sampled_slots"]==[],"slot_fixture_case")
    for rs,fr in (([row("Z"),row("Z")],f),([row("Z")],Counter({MAIN:2,"Z":1})),
                  ([row("Z",False,False,True)],f),([dict(row("Z",True),value_kind=2)],f)):
        try:classify_slots(rs,fr,{})
        except ValueError:pass
        else:raise ValueError("slot_fixture_negative")
    print("GT_SHARED_TEXTURE_SLOT_JOIN_CONTROLS_PASS=10",flush=True)

def run(a):
    prior=json.loads(PRODUCER.read_text());chain=json.loads(CHAIN.read_text())
    need(prior["run"]==48989869405 and prior["conclusion"]=="success" and prior["artifact_digest_locally_verified"]
         and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"],"slot_producer_prior")
    need(chain["run"]==49002112712 and chain["conclusion"]=="success" and chain["artifact_digest_locally_verified"]
         and chain["independent_aggregate_pass"] and chain["observed"]["cross_exact_total"]==89376
         and not chain["observed"]["original_slot_mapping_verified"],"slot_chain_prior")
    provider=json.loads(a.provider.read_text())
    need(provider["shared_texture_producer_pass"]==prior["observed"],"slot_exact_producer_replay")
    sig=provider["shared_blit_signature_join"]
    need(sig["status"]=="OBSERVED_MANAGED_BLIT_SIGNATURE_DEFINITION_JOIN" and sig["owner_methods"]==sig["solved_methods"]==22
         and sig["shared_sites_by_ordinal"]==[0,0,1,1,0,0,0,0,0,0,0,0,1],"slot_signature_scope")
    captured=[]
    def classify(rows,v,f,p):
        captured.append((Counter(f),dict(p)))
        return base.classify(rows,v,f,p)
    clone(base.run,{"classify":classify})(a)
    need(len(captured)==1,"slot_source_capture")
    f,props=captured[0]
    managed=json.loads(a.private_keys.read_text())
    q=classify_slots(managed,f,props)
    need(q["managed_setter_keys"]==5 and sum(r["explicit_managed_setter"] for r in q["rows"])==2
         and len(q["conditional_shared_field_setter_slots"])==1,"slot_actual_population")
    q.update(status="OBSERVED_ORIGINAL_SERIALIZED_SHARED_TEXTURE_SLOT_ROLES",
             original_read=True,exact_prior_producer_replay=True,exact_prior_name_value_writer_replay=True,
             prior_producer_run=48989869405,prior_host_chain_run=49002112712,
             managed_overload_definition_resolution_verified=sig["exact_definition_resolution_verified"],
             original_shader_objects=165,original_owners_rehashed=14,original_pass_ordinal=12,
             authored_controls=10)
    with a.slot_output.open("x") as fp:json.dump(q,fp,sort_keys=True,indent=2)
    print("GT_SHARED_TEXTURE_SLOT_JOIN_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","private-keys","output","value-output","writer-output","provider","slot-output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.selftest:calibrate()
        else:run(a)
    except Exception as e:
        # Source-free fixture failures can expose assertion labels. Actual
        # source scans never export arbitrary exception strings or names.
        if a.selftest:raise
        label=str(e)
        safe=label if isinstance(e,ValueError) and label.startswith("slot_") and label.isascii() and label.replace("_","").isalnum() and len(label)<=100 else type(e).__name__
        print("GT_SHARED_TEXTURE_SLOT_JOIN_INCONCLUSIVE "+safe,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
