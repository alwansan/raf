"""Distinct G6 extended Light source-to-export observation, level24 only."""
import argparse
from collections import Counter
from contextlib import redirect_stdout,redirect_stderr
import hashlib
import json
import os
from pathlib import Path
from tools.gt_light_level24_extended_export import cohort
from tools.gt_light_same_export import audit as same
from tools.gt_remaining_scene_lighting.audit import tree
from tools.gt_light_extended_export import contract

require=same.require
SPEC={"lights":9,"activation":{**cohort.EXPECTED,"enabled_active_hierarchy":0}}
HISTORY=Path("clients/GT/sessions/20261128-original-light-hierarchy/actual-46401186808.json")
HISTORY_BLOB="5c9f94d82d8d344e68aea09bf8868c078d6cfb68"
CONTRACT=Path("tools/gt_light_shadow_settings/audit.py")
CONTRACT_BLOB="51a8ebced89109039d92693bce4508677deb1be9"
SCOPE="level24; 16 extended scalar fields and cookie null-state; no original values or IDs published"
PASS="PASS_LEVEL24_EXTENDED_LIGHT_REQUIRED_SOURCE_EXPORT"
OBSERVED="OBSERVED_LEVEL24_EXTENDED_LIGHT_REQUIRED_DRIFT_OR_UNKNOWN"

def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def history():
    raw=HISTORY.read_bytes()
    require(git_blob(raw)==HISTORY_BLOB,"prior_export_pin")
    h=json.loads(raw)
    require(h["run"]==46401186808 and h["job"]==141787783612 and
            h["status"]=="PASS_LEVEL24_INACTIVE_LIGHT_SAME_INSTANCE_EDITOR","prior_export_identity")
    a=h["same_export"]
    require(a["status"]=="PASS_SAME_EXPORT" and a["selected_source_lights"]==9 and
            a["mapped_objects"]==268 and sum(a["checks"].values())==710 and
            h["effective_active"]==0 and h["disabled_active_hierarchy"]==6 and h["enabled_inactive_self"]==3 and
            a["scene_sha256"]==cohort.PINS[cohort.SCENE][1] and
            a["source_export_mapping_proven"] is True and a["private_trace_mapping_matched"] is True and
            a["same_export_hierarchy_parity"] is True and not a["mismatches"],
            "prior_export_population")
    return {k:a[k] for k in ("checks","mismatches","same_export_hierarchy_parity",
            "selected_source_objects","mapped_objects","selected_chain_transforms",
            "adjacent_child_transforms","selected_source_lights","selected_source_gameobjects")}

def contract_history():
    raw=CONTRACT.read_bytes()
    require(git_blob(raw)==CONTRACT_BLOB,"extended_contract_pin")
    text=raw.decode("utf8")
    local=Path(contract.__file__).read_text()
    a=text[text.index("FIELDS=("):text.index("\ndef history():")]
    b=text[text.index("def field_value("):text.index("\ndef stage(x):")]
    require(local.count(a)==1 and local.count(b)==1,"extended_contract_exact_copy")

def effective_active(model,row):
    go=model[row["owner"]]
    require(go["class"]==1 and type(go["active"]) is bool,"owner_activation")
    tr=go["components"][0]
    seen=set()
    active=row["fields"]["m_Enabled"]
    require(type(active) is bool,"enabled_schema")
    while tr is not None:
        require(tr not in seen,"activation_cycle")
        seen.add(tr)
        node=model[tr]
        require(node["class"] in same.T and "trs" in node,"activation_chain")
        owner=model[node["owner"]]
        require(owner["class"]==1 and type(owner["active"]) is bool,"ancestor_activation")
        active=active and owner["active"]
        tr=node["parent"]
    return active

def compare_extended(model,mapping,docs,source_rows,spec):
    lights={i for i,r in model.items() if r["class"]==108}
    require(len(lights)==spec["lights"] and set(source_rows)==lights,"extended_light_population")
    require(set(model)==set(mapping) and len({p[1] for p in mapping.values()})==len(mapping),"extended_mapping_population")
    cases=[]
    for i in sorted(lights):
        cid,doc=docs[mapping[i][1]]
        src=source_rows[i]
        require(cid==108 and isinstance(src,dict) and isinstance(doc,dict),"extended_document")
        fields,cookie=contract.compare_row(src,doc)
        cases.append(dict(fields=fields,cookie=cookie,effective_active=effective_active(model,model[i])))
    require(sum(c["effective_active"] for c in cases)==spec["activation"]["enabled_active_hierarchy"],"extended_activation_population")
    return cases

def result_for(cases):
    stats=contract.aggregate(cases)
    n=len(cases)
    require(n>0 and len(stats["fields"])==16,"extended_population")
    for row in stats["fields"].values():
        require(sum(row.get(k,0) for k in ("equal","drift","unknown"))==n,"extended_count_sum")
    require(sum(stats["cookie_pointer_observations"].values())==n,"cookie_count_sum")
    return stats

def status_for(stats):
    return PASS if stats["required_source_export_equal"]==stats["required_source_export_expected"] and stats["all_source_export_drift"]==0 else OBSERVED

def verify_staged(source):
    for name,(size,digest,blob) in cohort.PINS.items():
        require(cohort.hash_file(source/"Raft_Data"/name,size,blob)==digest,"staged_provider_pin")

def load_source_scene(env):
    model=cohort.source_model(list(env.file.objects.values()))
    rows={i:tree(env.file.objects[i]) for i,r in model.items() if r["class"]==108}
    require(len(rows)==SPEC["lights"] and all(isinstance(d,dict) for d in rows.values()),"extended_source_rows")
    return model,rows

def run(a):
    import UnityPy
    result=dict(status="INCONCLUSIVE",scope=SCOPE,source_commit=same.ZIP2_SHA,
                Unity_import_verified=False,Android_device=False,XAPK=False,
                source_shadow_population_is_serialized_only=True,
                nonnull_cookie_identity_verified=False,actual_shadow_pixels_verified=False,
                original_identifiers_or_values_exported=False,full_scene_provider_closure_proven=False)
    phase="source"
    try:
        previous=history()
        phase="extended_contract_history"
        contract_history()
        phase="source_population_history"
        cohort.history()
        phase="staged_source_verify"
        verify_staged(a.source)
        phase="source_scene_model_and_rows"
        with open(os.devnull,"w") as quiet,redirect_stdout(quiet),redirect_stderr(quiet):
            env=UnityPy.load(str(a.source/"Raft_Data"/cohort.SCENE))
            model,source_rows=load_source_scene(env)
        phase="same_instance_extended_fields"
        with cohort.scope():
            mapping=same.trace_map(model,*[same.read_trace(p) for p in (a.trace,a.w1,a.b02)])
            guid=next(iter(mapping.values()))[0]
            docs=same.yaml_docs(a.project,guid,{p[1] for p in mapping.values()})
            base=same.compare(model,mapping,docs)
            require(base==previous,"prior_hierarchy_shape_or_parity")
            cases=compare_extended(model,mapping,docs,source_rows,SPEC)
        phase="source_recheck"
        verify_staged(a.source)
        require(len(cases)==9,"cohort_lights")
        stats=result_for(cases)
        result.update(status=status_for(stats),levels={cohort.SCENE:stats},extended=stats,lights=9,
                      extended_field_observations=9*16,required_field_observations=9*10,
                      optional_field_observations=9*6,single_scene_guid=True,
                      source_export_mapping_proven=True,source_unchanged=True,
                      optional_unknown_not_admitted=True)
    except Exception as exc:
        result.update(phase=phase,reason=type(exc).__name__ if type(exc).__name__ in
                      {"Rejected","Unresolved","AuditError","ValueError","OSError","FileNotFoundError","KeyError","TypeError"} else "Other")
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_LIGHT_LEVEL24_EXTENDED_EXPORT "+json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0 if result["status"]==PASS else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","project","trace","w1","b02","output"):
        p.add_argument("--"+k,type=Path,required=True)
    raise SystemExit(run(p.parse_args()))
