#!/usr/bin/env python3
"""Restore declared source numeric values without writing serialized keyword lanes
on two disposable Materials linked to the exact source-derived shader candidate.
Undeclared saved properties, serialized keywords, original GUIDs and executed variants remain open.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_candidate_texenv_binding as candidate

shell=candidate.shell
rank=shell.rank
prop=rank.prop
native=shell.native
BASE=shell.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank17CandidateMaterialProperties.cs")
PROOF=BASE/"p05-rank17-candidate-texenv-binding-actual-49391969191.json"
need=shell.need
sha=shell.sha
dump=shell.dump
bits=shell.bits

def previous():
    candidate.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49391969191 and r["head"]=="ac4164a6259c2e7b34857a35c165f8ed42b8d3ad" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["strict_candidate_texenv_gate_pass"] and r["cleanup_pass"] and q["all_source_texenv_candidate_bindings_exact"] and q["exact_source_derived_candidate_bytes"] and q["source_candidate_supported_in_editor"] and q["materials"]==2 and q["source_properties"]==11 and q["source_passes"]==4 and q["source_uv_components"]==48 and not q["source_saved_numeric_properties_restored"] and not q["source_serialized_keywords_restored"],"candidate_texenv_receipt")
    return r

def signed(v):
    need(type(v) is int and 0<=v<2**32,"source_scalar_bits")
    return v if v<2**31 else v-2**32

def numeric(saved,declared,ordinal):
    colors=prop.families.normalize_colors(saved["m_Colors"])
    scalars=prop.families.normalize_scalars(saved)
    floats=scalars["m_Floats"]
    fnames={k for k,v in declared.items() if v=="float"}
    need(len(colors)==2 and len(floats)==(34,21)[ordinal] and not scalars["m_Ints"] and len(fnames)==5 and fnames<=set(floats) and not any(v=="color" for v in declared.values()),"source_numeric_population")
    return dict(floats=[dict(name=n,bits=[signed(floats[n])]) for n in sorted(fnames)])

def stage(a):
    import UnityPy
    r=previous();src=rank.src;cap={};weight=src.source_weights;select=src.select_target;aggregate=prop.aggregate
    wanted=src.previous()["anonymous_priority"][16]
    def weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def target(*args):
        k=select(*args)
        if args[0]==wanted:
            if "target" in cap:need(k==cap["target"],"source_target_replay")
            cap["target"]=k
        return k
    def declaration(*args,**kwargs):
        q=aggregate(*args,**kwargs);need("declared" not in cap,"source_declared_replay");cap["declared"]=q[0]
        return q
    with patch.object(src,"source_weights",side_effect=weights),patch.object(src,"select_target",side_effect=target),patch.object(prop,"aggregate",side_effect=declaration),patch.object(candidate,"EDITOR",EDITOR):
        q=candidate.stage(a)
    need(q==r["source_stage"],"candidate_stage_replay")
    selected={k:0 for k,v in cap["shader_of"].items() if v==cap["target"]}
    for k,(_,slots,_) in cap["renderers"].items():
        if slots is None:continue
        for ptr in slots:
            m,state=src.fan.material_target(k[0],ptr,cap["tables"],cap["materials"],cap["extra"])
            if state=="original_material" and m in selected:selected[m]+=1
    need(sorted(selected.values())==[3,15],"source_material_weights")
    p=a.project/"GTPrivate";tx=json.loads((p/"texenv-input.json").read_text());need(tx["runId"]==a.run_id,"source_run_identity")
    names,targets=shell.populations(tx["materials"])
    declared=cap["declared"];need(len(declared)==11 and set(names)=={n for n,k in declared.items() if k=="texture"},"source_declared_texture_rejoin")
    pins=rank.dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    private=[];target_ord={}
    for i,(k,w) in enumerate(sorted(selected.items(),key=lambda row:row[1])):
        path=root/k[0];pin=pins["Raft_Data/"+k[0]][1:]
        need(rank.dep.zip2.fingerprint(path)==pin,"source_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(k[1])
        need(obj is not None and obj.type.name=="Material","source_material_type")
        m=obj.read_typetree(check_read=False);saved=m["m_SavedProperties"]
        t,how=rank.dep.resolve(k[0],rank.dep.typed_pointer(m["m_Shader"]),cap["tables"])
        need(t==cap["target"],"source_shader_rejoin")
        slots=prop.normalize_texenvs(saved["m_TexEnvs"]);observed=[]
        for name,(ptr,uv) in slots.items():
            t,how=rank.dep.resolve(k[0],ptr,cap["tables"])
            if t is None:need(ptr[1]==0 and how=="null","source_null");j=-1
            else:
                if t not in target_ord:target_ord[t]=len(target_ord)
                j=target_ord[t]
            observed.append(dict(name=name,target=j,bits=[bits(v) for v in uv],resolution=how))
        need(tx["materials"][i]==dict(ordinal=i,slots=observed),"same_source_material_rejoin")
        nums=numeric(saved,declared,i)
        lanes=prop.keywords.normalize(m)
        need(tuple(map(len,lanes))==(0,2,0),"source_keyword_lanes")
        private.append(dict(ordinal=i,**nums))
        need(rank.dep.zip2.fingerprint(path)==pin,"source_owner_unchanged")
    need(len(target_ord)==5 and len(private)==2,"source_population")
    dump(p/"numeric-input.json",dict(runId=a.run_id,materials=private))
    dump(p/"numeric-input-state.json",{"GTPrivate/numeric-input.json":sha((p/"numeric-input.json").read_bytes())})
    q.update(status="STAGED_P05_RANK17_CANDIDATE_MATERIAL_PROPERTIES",prior_candidate_texenv_run=49391969191,declared_numeric_properties=10,declared_float_entries=10,declared_color_entries=0,declared_numeric_binary32_lanes=10,source_undeclared_numeric_entries_not_restored=49,source_invalid_keywords_not_restored=4)
    return q

def entries(value):
    if type(value) is dict:return value
    need(type(value) is list,"numeric_yaml_container")
    out={}
    for x in value:
        need(type(x) is dict and len(x)==1,"numeric_yaml_container")
        k,v=next(iter(x.items()));need(k not in out,"numeric_yaml_duplicate");out[k]=v
    return out

def verify_numeric(d,m):
    saved=d["m_SavedProperties"]
    f=entries(saved["m_Floats"]);c=entries(saved["m_Colors"])
    need(set(f)=={s["name"] for s in m["floats"]} and not c,"numeric_yaml_population")
    need(not entries(saved["m_Ints"]),"numeric_yaml_ints")
    for s in m["floats"]:need([bits(float(f[s["name"]]))]==s["bits"],"numeric_yaml_float")

def verify(a):
    r=previous()
    with patch.object(candidate,"EDITOR",EDITOR):q=candidate.verify(a)
    need(q==r["observed"],"candidate_result_replay")
    p=a.project/"GTPrivate";state=json.loads((p/"numeric-input-state.json").read_text())
    need(set(state)=={"GTPrivate/numeric-input.json"} and sha((p/"numeric-input.json").read_bytes())==state["GTPrivate/numeric-input.json"],"numeric_input_drift")
    cfg=json.loads((p/"numeric-input.json").read_text());v=json.loads((p/"result.json").read_text())
    need(cfg["runId"]==v["runId"]==a.run_id and [m["ordinal"] for m in cfg["materials"]]==[0,1] and v["numericComplete"] is True,"numeric_receipt")
    for m,o,row in zip(cfg["materials"],v["materials"],q["rows"],strict=True):
        need(o["numericBeforeSave"] is True and o["numericAfterReload"] is True and o["numericFloatCount"]==5,"numeric_editor_api")
        _,d=shell.yaml_material((a.project/"Assets/GTNative"/("m%d.mat"%m["ordinal"])).read_bytes())
        verify_numeric(d,m)
        row.update(declared_float_entries=5,declared_color_entries=0,declared_numeric_binary32_lanes=5,declared_numeric_api_exact=True,declared_numeric_yaml_exact=True,source_undeclared_numeric_entries_not_restored=(31,18)[m["ordinal"]],source_invalid_keywords_not_restored=2)
    q.update(status="OBSERVED_P05_RANK17_CANDIDATE_MATERIAL_PROPERTIES",prior_candidate_texenv_run=49391969191,declared_numeric_properties=10,declared_float_entries=10,declared_color_entries=0,declared_numeric_binary32_lanes=10,source_undeclared_numeric_entries_not_restored=49,source_invalid_keywords_not_restored=4,source_declared_numeric_properties_restored=True,source_serialized_keywords_restored=False,source_saved_numeric_properties_restored=False)
    return q

def selftest():
    previous();candidate.selftest()
    m=dict(floats=[dict(name="F",bits=[bits(-1.25)])])
    d=dict(m_SavedProperties=dict(m_Floats=[{"F":"-1.25"}],m_Colors=[],m_Ints=[]))
    verify_numeric(d,m)
    for bad in (dict(d,m_SavedProperties=dict(d["m_SavedProperties"],m_Floats=[{"F":"-1.5"}])),dict(d,m_SavedProperties=dict(d["m_SavedProperties"],m_Colors=[{"C":dict(r="0",g=".5",b="2",a="1")}]))):
        try:verify_numeric(bad,m)
        except ValueError:pass
        else:raise AssertionError("numeric mutation accepted")
    print("GT_P05_RANK17_CANDIDATE_MATERIAL_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK17_CANDIDATE_MATERIAL_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as ex:
        known={"candidate_texenv_receipt","source_scalar_bits","source_numeric_population","source_target_replay","source_declared_replay","candidate_stage_replay","source_material_weights","source_run_identity","source_declared_texture_rejoin","source_owner_pin","source_material_type","source_shader_rejoin","source_null","same_source_material_rejoin","source_keyword_lanes","source_owner_unchanged","source_population","numeric_yaml_container","numeric_yaml_duplicate","numeric_yaml_population","numeric_yaml_ints","numeric_yaml_float","numeric_yaml_rgba","numeric_yaml_color","numeric_yaml_keywords","candidate_result_replay","numeric_input_drift","numeric_receipt","numeric_editor_api","paths"}
        print("GT_P05_RANK17_CANDIDATE_MATERIAL_BLOCKED type="+type(ex).__name__+" code="+(str(ex) if str(ex) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
