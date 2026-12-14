#!/usr/bin/env python3
"""Restore all saved numeric and explicit empty serialized keyword lanes on
the two exact rank18/rank20 candidates. Undeclared saved data is not a runtime
shader input claim. Preserve exact source TexEnv and native texture witnesses.
"""
import argparse,contextlib,json
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_candidate_texenv_binding as tx

BASE,need,bits,sha,dump=tx.BASE,tx.need,tx.bits,tx.sha,tx.dump
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20CompleteSavedMaterial.cs")
PROOF=BASE/"p05-rank18-rank20-candidate-texenv-binding-actual-49306259528.json"
RANKS=(18,20)
# saved float, saved color, declared float, declared color, undeclared entries
COUNTS={18:(18,3,2,2,17),20:(23,3,7,1,18)}
PROPERTY_PROOFS={
 18:("p05-eighteenth-weighted-residual-property-join-actual-49220098803.json",49220098803,"0583090d98a9d1c2ca1c24d2bb0e81f69355a84f"),
 20:("p05-twentieth-weighted-residual-property-join-actual-49223785165.json",49223785165,"b57acb509f7ad0e4f90da31502b9d238bc8add43")}
EMPTY=(frozenset(),frozenset(),frozenset())

def previous():
    tx.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49306259528 and r["head"]=="670c52669821063250d10c17a94e0178b4da68cd"
         and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"]
         and r["independent_aggregate_pass"] and r["strict_texenv_gate_pass"] and r["cleanup_pass"],"texenv_receipt")
    need(q["all_source_texenv_candidate_bindings_exact"] and q["exact_source_derived_candidate_bytes"]
         and q["textures_unchanged_during_binding"] and q["source_uv_components"]==20
         and q["materials"]==2 and q["texture_slots"]==5 and q["bound_slots"]==4
         and q["mips"]==46 and q["bytes"]==11534416 and not q["source_saved_numeric_properties_restored"]
         and not q["source_serialized_keywords_restored"],"texenv_scope")
    prior={}
    for rank,(path,run,head) in PROPERTY_PROOFS.items():
        p=json.loads((BASE/path).read_text());v=p["observed"];m=v["anonymous_material_observations"]
        f,c,df,dc,u=COUNTS[rank];n,b,z=tx.COUNTS[rank]
        need(p["run"]==run and p["head"]==head and p["conclusion"]=="success"
             and p["independent_aggregate_pass"] and p["cleanup_pass"],"property_receipt")
        need(v["exact_prior_candidate_replay"] and v["exact_repaired_candidate_replay"]
             and v["selected_source_materials"]==1 and len(m)==1
             and v["declared_families"]==dict(color=dc,float=df,texture=n)
             and m[0]["saved_family_counts"]==dict(color=c,float=f,int=0,texture=n,texture_bound=b)
             and m[0]["declared_partition"]==dict(absent=0,cross_family_names=0,matched=df+dc+n,
                   undeclared_saved_entries=u,wrong_family_entries=0,wrong_family_only=0),"property_scope")
        k=m[0]["serialized_keyword_scope"]
        need(k["state"]=="decoded_serialized_only" and k["valid_count"]==k["invalid_count"]==k["disabled_pass_count"]==0,"keyword_scope")
        prior[rank]=v
    return r,prior

def signed(v):
    need(type(v) is int and 0<=v<2**32,"source_scalar_bits")
    return v if v<2**31 else v-2**32

def numeric(rank,tree,declared,p):
    saved=tree["m_SavedProperties"]
    f,c,df,dc,u=COUNTS[rank]
    colors=p.families.normalize_colors(saved["m_Colors"])
    scalars=p.families.normalize_scalars(saved)
    floats=scalars["m_Floats"]
    tex=p.families.normalize_texenvs(saved["m_TexEnvs"])
    need(len(floats)==f and len(colors)==c and not scalars["m_Ints"]
         and len(set(floats)|set(colors)|set(tex))==f+c+len(tex),"saved_population")
    need(set(tex)=={k for k,v in declared.items() if v=="texture"}
         and {k for k,v in declared.items() if v=="float"}<=set(floats)
         and {k for k,v in declared.items() if v=="color"}<=set(colors),"declared_rejoin")
    allv=dict(floats=[dict(name=n,bits=[signed(v)]) for n,v in sorted(floats.items())],
              colors=[dict(name=n,bits=[bits(v) for v in values]) for n,values in sorted(colors.items())])
    subset={k:[x for x in allv[k] if declared.get(x["name"])==family] for k,family in (("floats","float"),("colors","color"))}
    need(len(subset["floats"])==df and len(subset["colors"])==dc and
         all(x["name"] not in declared for k in allv for x in allv[k] if x not in subset[k])
         and f+c-df-dc==u and p.keywords.normalize(tree)==EMPTY,"declared_or_keyword_scope")
    common=dict(ordinal=RANKS.index(rank),rank=rank,validKeywords=[],invalidKeywords=[],disabledPasses=[])
    return dict(common,**subset),dict(common,**allv),tex

def stage(a):
    r,expected=previous()
    captured={};closed={18:0,20:0}
    def property_wrapper(p,rank,fn):
        def run(sub):
            cap={}
            aggregate=p.aggregate;normalize=p.families.normalize_private_saved_properties;keyword=p.keywords.normalize
            def ag(*args,**kwargs):
                q=aggregate(*args,**kwargs);need("declared" not in cap,"duplicate_declaration")
                cap["declared"]=q[0];return q
            def saved(s):
                q=normalize(s)
                if "declared" in cap:
                    need("saved" not in cap,"duplicate_saved")
                    cap["saved"]=s
                return q
            def kw(t):
                q=keyword(t)
                if "saved" in cap and t.get("m_SavedProperties") is cap["saved"]:
                    need("tree" not in cap and q==EMPTY,"keyword_capture")
                    cap["tree"]=t
                return q
            with patch.object(p,"aggregate",side_effect=ag),patch.object(p.families,"normalize_private_saved_properties",side_effect=saved),patch.object(p.keywords,"normalize",side_effect=kw):
                q=fn(sub)
            need(q==expected[rank] and rank not in captured and {"tree","declared","saved"}<=set(cap),"property_exact_replay")
            captured[rank]=numeric(rank,cap["tree"],cap["declared"],p)
            return q
        return run
    def slots_wrapper(rank,fn):
        def run(*args,**kwargs):
            q=fn(*args,**kwargs)
            if rank in captured:
                need(q==captured[rank][2] and closed[rank]==0,"same_source_texenv_rejoin")
                closed[rank]+=1
            return q
        return run
    with ExitStack() as stack:
        for rank,p in ((18,tx.p18),(20,tx.p20)):
            stack.enter_context(patch.object(p,"actual",side_effect=property_wrapper(p,rank,p.actual)))
            stack.enter_context(patch.object(p,"normalize_texenvs",side_effect=slots_wrapper(rank,p.normalize_texenvs)))
        stack.enter_context(patch.object(tx,"EDITOR",EDITOR))
        q=tx.stage(a)
    need(q==r["source_stage"] and set(captured)==set(RANKS) and closed=={18:1,20:1},"texenv_stage_replay")
    p=a.project/"GTPrivate"
    cfg=json.loads((p/"texenv-input.json").read_text());need(cfg["runId"]==a.run_id,"run_identity")
    for m in cfg["materials"]:
        source=captured[m["rank"]][2]
        need([(s["name"],s["bits"],s["target"]==-1) for s in m["slots"]]==
             [(n,[bits(v) for v in uv],ptr==(0,0)) for n,(ptr,uv) in source.items()],"same_material_slots")
    for filename,i in (("numeric-input.json",0),("all-numeric-input.json",1)):
        dump(p/filename,dict(runId=a.run_id,materials=[captured[rank][i] for rank in RANKS]))
    dump(p/"numeric-input-state.json",{name:sha((p/name).read_bytes()) for name in ("numeric-input.json","all-numeric-input.json")})
    return augment(q,False)

def augment(q,observed):
    q.update(status=("OBSERVED" if observed else "STAGED")+"_P05_RANK18_RANK20_COMPLETE_SAVED_MATERIAL",
             prior_candidate_texenv_run=49306259528,prior_property_runs=[49220098803,49223785165],
             saved_float_entries=41,saved_color_entries=6,saved_numeric_entries=47,saved_numeric_binary32_lanes=65,
             declared_float_entries=9,declared_color_entries=3,declared_numeric_properties=12,declared_numeric_binary32_lanes=21,
             undeclared_saved_numeric_entries=35,undeclared_saved_binary32_lanes=44,source_explicit_empty_keyword_lanes=6,
             same_source_material_numeric_texenv_join=True)
    return q

def verify_numeric(d,m):
    saved=d["m_SavedProperties"];f=tx.entries(saved["m_Floats"]);c=tx.entries(saved["m_Colors"])
    need(set(f)=={s["name"] for s in m["floats"]} and set(c)=={s["name"] for s in m["colors"]}
         and not tx.entries(saved["m_Ints"]),"numeric_yaml_population")
    for s in m["floats"]:need([bits(float(f[s["name"]]))]==s["bits"],"numeric_yaml_float")
    for s in m["colors"]:
        v=c[s["name"]];need(type(v) is dict and set(v)=={"r","g","b","a"},"numeric_yaml_color")
        need([bits(float(v[k])) for k in ("r","g","b","a")]==s["bits"],"numeric_yaml_color")
    need(tx.p18.keywords.normalize(d)==EMPTY,"numeric_yaml_keywords")

def verify(a):
    r,_=previous()
    with patch.object(tx,"EDITOR",EDITOR):q=tx.verify(a)
    need(q==r["observed"],"texenv_result_replay")
    p=a.project/"GTPrivate";state=json.loads((p/"numeric-input-state.json").read_text())
    need(set(state)=={"numeric-input.json","all-numeric-input.json"} and all(sha((p/n).read_bytes())==h for n,h in state.items()),"numeric_input_drift")
    cfg,full=(json.loads((p/n).read_text()) for n in ("numeric-input.json","all-numeric-input.json"))
    v=json.loads((p/"result.json").read_text())
    need(cfg["runId"]==full["runId"]==v["runId"]==a.run_id and v["numericComplete"] and v["allSavedComplete"],"numeric_receipt")
    for n,m,o,row in zip(cfg["materials"],full["materials"],v["materials"],q["rows"],strict=True):
        i=row["ordinal"];rank=row["rank"];f,c,df,dc,u=COUNTS[rank]
        need(n["ordinal"]==m["ordinal"]==i and n["rank"]==m["rank"]==rank
             and (len(m["floats"]),len(m["colors"]),len(n["floats"]),len(n["colors"]))==(f,c,df,dc),"numeric_order")
        need(all(o[k] is True for k in ("numericBeforeSave","numericAfterReload","emptyKeywordApiBefore","emptyKeywordApiAfter","allSavedBefore","allSavedAfter"))
             and (o["allSavedFloatCount"],o["allSavedColorCount"],o["numericFloatCount"],o["numericColorCount"])==(f,c,df,dc),"numeric_editor")
        _,d=tx.yaml_material((a.project/"Assets/GTNative"/("m%d.mat"%i)).read_bytes())
        verify_numeric(d,m)
        saved=d["m_SavedProperties"];fs=tx.entries(saved["m_Floats"]);cs=tx.entries(saved["m_Colors"])
        verify_numeric(dict(d,m_SavedProperties=dict(saved,m_Floats={x["name"]:fs[x["name"]] for x in n["floats"]},
                       m_Colors={x["name"]:cs[x["name"]] for x in n["colors"]})),n)
        row.update(saved_float_entries=f,saved_color_entries=c,saved_numeric_binary32_lanes=f+4*c,
                   declared_float_entries=df,declared_color_entries=dc,declared_numeric_binary32_lanes=df+4*dc,
                   undeclared_saved_numeric_entries=u,undeclared_saved_binary32_lanes=f+4*c-df-4*dc,
                   declared_numeric_api_exact=True,all_saved_numeric_serialized_exact=True,all_saved_numeric_yaml_exact=True,
                   source_empty_serialized_keyword_lanes_exact=True)
    augment(q,True)
    q.update(source_saved_numeric_properties_restored=True,source_declared_numeric_properties_restored=True,
             source_serialized_keywords_restored=True,all_source_saved_property_families_restored=True,
             undeclared_properties_runtime_effect_verified=False)
    return q

def selftest():
    previous();tx.selftest()
    m=dict(floats=[dict(name="F",bits=[bits(1)]),dict(name="Legacy",bits=[bits(-2)])],
           colors=[dict(name="C",bits=[bits(v) for v in (0,1,2,3)])])
    d=dict(m_SavedProperties=dict(m_Floats=[{"F":"1"},{"Legacy":"-2"}],m_Colors=[{"C":dict(r="0",g="1",b="2",a="3")}],
                                  m_Ints=[]),m_ValidKeywords=[],m_InvalidKeywords=[],disabledShaderPasses=[])
    verify_numeric(d,m)
    for bad in (dict(d,m_ValidKeywords=["FIXTURE"]),
                dict(d,m_SavedProperties=dict(d["m_SavedProperties"],m_Floats=[{"F":"1"}])),
                dict(d,m_SavedProperties=dict(d["m_SavedProperties"],m_Floats=[{"F":"1"},{"Legacy":"-3"}]))):
        try:verify_numeric(bad,m)
        except ValueError:pass
        else:raise AssertionError("numeric mutation accepted")
    print("GT_P05_RANK18_RANK20_COMPLETE_SAVED_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_COMPLETE_SAVED_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"texenv_receipt","texenv_scope","property_receipt","property_scope","keyword_scope","source_scalar_bits",
               "saved_population","declared_rejoin","declared_or_keyword_scope","duplicate_declaration","duplicate_saved",
               "keyword_capture","property_exact_replay","same_source_texenv_rejoin","texenv_stage_replay","run_identity",
               "same_material_slots","numeric_yaml_population","numeric_yaml_float","numeric_yaml_color","numeric_yaml_keywords",
               "texenv_result_replay","numeric_input_drift","numeric_receipt","numeric_order","numeric_editor","paths"}
        print("GT_P05_RANK18_RANK20_COMPLETE_SAVED_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
