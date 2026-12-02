"""Distinct G6 extended Light source-to-export observation, thirteen single-Light scenes only."""
import argparse
from collections import Counter
from contextlib import redirect_stdout,redirect_stderr
import hashlib
import json
import os
from pathlib import Path
from tools.gt_light_thirteen_scene_export import audit as cohort
from tools.gt_light_same_export import audit as same
from tools.gt_remaining_scene_lighting.audit import tree
from tools.gt_light_extended_export import contract

require=same.require
HISTORY=Path("clients/GT/sessions/20261202-light-thirteen-scene-export/actual-46829206776.json")
HISTORY_BLOB="8188b16a607d13553e10fd17ea179a08cfd69262"
CONTRACT=Path("tools/gt_light_shadow_settings/audit.py")
CONTRACT_BLOB="51a8ebced89109039d92693bce4508677deb1be9"
SCOPE="levels8,9,10,12,25,26,27,28,31,32,33,37,39; 16 extended scalar fields and cookie null-state; no original values or IDs published"
PASS="PASS_THIRTEEN_SCENE_EXTENDED_LIGHT_REQUIRED_SOURCE_EXPORT"
OBSERVED="OBSERVED_THIRTEEN_SCENE_EXTENDED_LIGHT_REQUIRED_DRIFT_OR_UNKNOWN"

def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def history():
    raw=HISTORY.read_bytes()
    require(git_blob(raw)==HISTORY_BLOB,"prior_export_pin")
    h=json.loads(raw)
    require(h["run"]==46829206776 and h["job"]==143281768981 and
            h["status"]=="PASS_THIRTEEN_SCENE_LIGHT_SAME_EXPORT","prior_export_identity")
    a=h["official_same_export"]
    require(a["lights"]==13 and a["mapped_objects"]==676 and a["checks"]==1688 and
            a["source_unchanged"] is True and a["distinct_scene_guids"] is True and
            a["same_export_hierarchy_parity"] is True and set(a["levels"])==set(cohort.SPECS),
            "prior_export_population")
    return a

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

def load_source_scene(env,spec):
    model=cohort.source_model(list(env.file.objects.values()),spec)
    rows={i:tree(env.file.objects[i]) for i,r in model.items() if r["class"]==108}
    require(len(rows)==spec["lights"] and all(isinstance(d,dict) for d in rows.values()),"extended_source_rows")
    return model,rows

def run(a):
    import UnityPy
    result=dict(status="INCONCLUSIVE",scope=SCOPE,source_commit=cohort.ZIP2_SHA,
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
        cohort.verify_staged(a.source)
        phase="source_scene_model_and_rows"
        models={};source_rows={}
        with open(os.devnull,"w") as quiet,redirect_stdout(quiet),redirect_stderr(quiet):
            for scene,spec in cohort.SPECS.items():
                env=UnityPy.load(str(a.source/"Raft_Data"/scene))
                models[scene],source_rows[scene]=load_source_scene(env,spec)
        phase="same_instance_extended_fields"
        trace,w1,b02=[same.read_trace(p) for p in (a.trace,a.w1,a.b02)]
        groups=cohort.partition(trace)
        reports={};guids=set();all_cases=[]
        for scene,spec in cohort.SPECS.items():
            model=models[scene]
            with cohort.scope(scene):
                mapping=same.trace_map(model,groups[scene],w1,b02)
                guid=next(iter(mapping.values()))[0]
                require(guid not in guids,"cross_scene_guid_alias")
                guids.add(guid)
                docs=same.yaml_docs(a.project,guid,{p[1] for p in mapping.values()})
                # Re-establish identity in this NEW export; no reuse of earlier pointers.
                base=same.compare(model,mapping,docs)
                require(base==previous["levels"][scene],"prior_hierarchy_shape_or_parity")
                cases=compare_extended(model,mapping,docs,source_rows[scene],spec)
            reports[scene]=result_for(cases)
            all_cases.extend(cases)
        phase="source_recheck"
        cohort.verify_staged(a.source)
        require(len(all_cases)==13,"cohort_lights")
        stats=result_for(all_cases)
        result.update(status=status_for(stats),levels=reports,extended=stats,lights=13,
                      extended_field_observations=13*16,required_field_observations=13*10,
                      optional_field_observations=13*6,distinct_scene_guids=True,
                      source_export_mapping_proven=True,source_unchanged=True,
                      optional_unknown_not_admitted=True)
    except Exception as exc:
        result.update(phase=phase,reason=type(exc).__name__ if type(exc).__name__ in
                      {"Rejected","Unresolved","AuditError","ValueError","OSError","FileNotFoundError","KeyError","TypeError"} else "Other")
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_LIGHT_THIRTEEN_SCENE_EXTENDED_EXPORT "+json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0 if result["status"]==PASS else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","project","trace","w1","b02","output"):
        p.add_argument("--"+k,type=Path,required=True)
    raise SystemExit(run(p.parse_args()))
