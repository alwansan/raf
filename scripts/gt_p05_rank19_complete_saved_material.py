#!/usr/bin/env python3
"""Preserve every saved numeric entry of the exact two rank19 source Materials.
Undeclared entries are serialized data, not asserted shader inputs.
No original exported GUID, runtime route or actual game proof.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank19_candidate_material_properties as declared
BASE=declared.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank19CompleteSavedMaterial.cs")
PROOF=BASE/"p05-rank19-candidate-material-properties-actual-49292470798.json"
need=declared.need
bits=declared.bits
sha=declared.sha
dump=declared.dump

def previous():
    declared.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49292470798 and r["head"]=="1c1a2c6bd67e3ea3ae5c51ed4dc989f04eb4e509" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["strict_material_gate_pass"] and r["cleanup_pass"] and q["source_declared_numeric_properties_restored"] and q["source_serialized_keywords_restored"] and q["all_source_texenv_candidate_bindings_exact"] and q["declared_numeric_binary32_lanes"]==42 and q["source_undeclared_numeric_entries_not_restored"]==34 and not q["source_saved_numeric_properties_restored"],"declared_receipt")
    return r

def full_numeric(saved,families,expected):
    c=declared.prop.families.normalize_colors(saved["m_Colors"])
    f=declared.prop.families.normalize_scalars(saved)
    need(len(c)==4 and len(f["m_Floats"])==25 and not f["m_Ints"] and not (set(c)&set(f["m_Floats"])),"all_saved_population")
    colors=[dict(name=n,bits=[bits(v) for v in c[n]]) for n in sorted(c)]
    floats=[dict(name=n,bits=[declared.signed(v)]) for n,v in sorted(f["m_Floats"].items())]
    allv=dict(colors=colors,floats=floats)
    for k,n,kind in (("colors",3,"color"),("floats",9,"float")):
        subset=[s for s in allv[k] if families.get(s["name"])==kind]
        need(subset==expected[k] and len(subset)==n and all(s["name"] not in families for s in allv[k] if s not in subset),"declared_subset")
    return allv

def stage(a):
    r=previous();original=declared.numeric;captured=[]
    def capture(saved,families):
        d=original(saved,families)
        v=full_numeric(saved,families,d)
        need(len(captured)<2,"capture_population")
        captured.append(dict(ordinal=len(captured),**v,validKeywords=[],invalidKeywords=[],disabledPasses=[]))
        return d
    with patch.object(declared,"EDITOR",EDITOR),patch.object(declared,"numeric",side_effect=capture):
        q=declared.stage(a)
    need(q==r["source_stage"] and len(captured)==2,"declared_stage_replay")
    p=a.project/"GTPrivate"
    dump(p/"all-numeric-input.json",dict(runId=a.run_id,materials=captured))
    dump(p/"all-numeric-input-state.json",{"GTPrivate/all-numeric-input.json":sha((p/"all-numeric-input.json").read_bytes())})
    q.pop("source_undeclared_numeric_entries_not_restored")
    q.update(status="STAGED_P05_RANK19_COMPLETE_SAVED_MATERIAL",prior_declared_material_run=49292470798,saved_numeric_entries=58,saved_float_entries=50,saved_color_entries=8,saved_numeric_binary32_lanes=82,undeclared_saved_numeric_entries=34,undeclared_saved_binary32_lanes=40)
    return q

def full_verify(d,m,expected):
    # First compare every source field with the independent prior YAML decoder.
    original_verify=declared.verify_numeric
    original_verify(d,m)
    # Then replay the precise prior declared subset without modifying actual YAML.
    saved=d["m_SavedProperties"]
    c=declared.entries(saved["m_Colors"]);f=declared.entries(saved["m_Floats"])
    copy=dict(d,m_SavedProperties=dict(saved,m_Colors={s["name"]:c[s["name"]] for s in expected["colors"]},m_Floats={s["name"]:f[s["name"]] for s in expected["floats"]}))
    original_verify(copy,expected)

def verify(a):
    r=previous();p=a.project/"GTPrivate";state=json.loads((p/"all-numeric-input-state.json").read_text())
    need(set(state)=={"GTPrivate/all-numeric-input.json"} and sha((p/"all-numeric-input.json").read_bytes())==state["GTPrivate/all-numeric-input.json"],"all_input_drift")
    cfg=json.loads((p/"all-numeric-input.json").read_text());need(cfg["runId"]==a.run_id and [m["ordinal"] for m in cfg["materials"]]==[0,1],"all_input_identity")
    # Use the original verifier explicitly: the mock must not recurse.
    old=declared.verify_numeric
    verified=[]
    def compare(d,expected):
        i=expected["ordinal"];m=cfg["materials"][i]
        need(i==len(verified) and m["ordinal"]==i,"all_numeric_order")
        old(d,m)
        saved=d["m_SavedProperties"];c=declared.entries(saved["m_Colors"]);f=declared.entries(saved["m_Floats"])
        selected=dict(d,m_SavedProperties=dict(saved,m_Colors={s["name"]:c[s["name"]] for s in expected["colors"]},m_Floats={s["name"]:f[s["name"]] for s in expected["floats"]}))
        old(selected,expected);verified.append(i)
    with patch.object(declared,"EDITOR",EDITOR),patch.object(declared,"verify_numeric",side_effect=compare):
        q=declared.verify(a)
    need(q==r["observed"] and verified==[0,1],"declared_result_replay")
    v=json.loads((p/"result.json").read_text())
    need(v["allSavedComplete"] is True,"all_saved_complete")
    for row,o in zip(q["rows"],v["materials"],strict=True):
        need(o["allSavedBefore"] is True and o["allSavedAfter"] is True and o["allSavedFloatCount"]==25 and o["allSavedColorCount"]==4,"all_saved_editor")
        row.pop("source_undeclared_numeric_entries_not_restored")
        row.update(saved_float_entries=25,saved_color_entries=4,saved_numeric_binary32_lanes=41,undeclared_saved_numeric_entries=17,undeclared_saved_binary32_lanes=20,all_saved_numeric_serialized_exact=True,all_saved_numeric_yaml_exact=True)
    q.pop("source_undeclared_numeric_entries_not_restored")
    q.update(status="OBSERVED_P05_RANK19_COMPLETE_SAVED_MATERIAL",prior_declared_material_run=49292470798,saved_numeric_entries=58,saved_float_entries=50,saved_color_entries=8,saved_numeric_binary32_lanes=82,undeclared_saved_numeric_entries=34,undeclared_saved_binary32_lanes=40,source_saved_numeric_properties_restored=True,all_source_saved_property_families_restored=True,undeclared_properties_runtime_effect_verified=False)
    return q

def selftest():
    previous();declared.selftest()
    # Prove that the full map and prior subset are both checked, including
    # an undeclared value absent from the old declared-only comparison.
    m=dict(floats=[dict(name="F",bits=[bits(1)]),dict(name="Legacy",bits=[bits(2)])],colors=[dict(name="C",bits=[bits(v) for v in (0,1,2,3)])])
    expected=dict(m,floats=m["floats"][:1])
    d=dict(m_SavedProperties=dict(m_Floats=[{"F":1},{"Legacy":2}],m_Colors=[{"C":dict(r=0,g=1,b=2,a=3)}],m_Ints=[]),m_ValidKeywords=[],m_InvalidKeywords=[],disabledShaderPasses=[])
    full_verify(d,m,expected)
    for bad in (dict(d,m_SavedProperties=dict(d["m_SavedProperties"],m_Floats=[{"F":1},{"Legacy":3}])),dict(d,m_SavedProperties=dict(d["m_SavedProperties"],m_Floats=[{"F":1}]))):
        try:full_verify(bad,m,expected)
        except ValueError:pass
        else:raise AssertionError("undeclared property mutation accepted")
    print("GT_P05_RANK19_COMPLETE_SAVED_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK19_COMPLETE_SAVED_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as ex:
        known={"declared_receipt","all_saved_population","declared_subset","capture_population","declared_stage_replay","all_input_drift","all_input_identity","all_numeric_order","declared_result_replay","all_saved_complete","all_saved_editor","numeric_yaml_population","numeric_yaml_float","numeric_yaml_color","numeric_yaml_keywords","paths"}
        print("GT_P05_RANK19_COMPLETE_SAVED_BLOCKED type="+type(ex).__name__+" code="+(str(ex) if str(ex) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
