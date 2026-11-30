"""G6 source-backed extended native Light settings, separate from earlier
hierarchy proof. Never invent defaults or change original properties.
Private source IDs, pointers, raw values, exported YAML and editor logs stay local."""
import argparse
from collections import Counter
from contextlib import redirect_stdout,redirect_stderr
import json
import math
import os
from pathlib import Path
from tools.gt_light_level30_editor import audit as level
from tools.gt_light_same_export import audit as same
from tools.gt_original_light_hierarchy.audit import kind,flag
from tools.gt_remaining_scene_lighting.audit import hash_file,tree
require=same.require
sha=level.sha
write=level.write
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261128-original-light-hierarchy/actual-46402643968.json")
STATUS="PASS_LEVEL30_EXTENDED_LIGHT_SETTINGS"
# source/export property paths are independent of editor public getter names.
# The integer schema is never coerced from strings/floats.
FIELDS=(
 ("shadow_type","m_Shadows.m_Type","enum_shadow",True),
 ("shadow_resolution","m_Shadows.m_Resolution","enum_resolution",True),
 ("shadow_custom_resolution","m_Shadows.m_CustomResolution","int",False),
 ("shadow_strength","m_Shadows.m_Strength","float",True),
 ("shadow_bias","m_Shadows.m_Bias","float",True),
 ("shadow_normal_bias","m_Shadows.m_NormalBias","float",True),
 ("shadow_near_plane","m_Shadows.m_NearPlane","float",True),
 ("culling_mask","m_CullingMask.m_Bits","mask",True),
 ("render_mode","m_RenderMode","enum_render",True),
 ("spot_angle","m_SpotAngle","float",True),
 ("bounce_intensity","m_BounceIntensity","float",True),
 ("cookie_size","m_CookieSize","float",False),
 ("inner_spot_angle","m_InnerSpotAngle","float",False),
 ("color_temperature","m_ColorTemperature","float",False),
 ("use_color_temperature","m_UseColorTemperature","bool",False),
 ("lightmap_bake_type","m_Lightmapping","enum_bake",False))
BY_NAME={name:(path,typ,needed) for name,path,typ,needed in FIELDS}
TYPES={"enum_shadow":{0,1,2},"enum_resolution":{-1,0,1,2,3},"enum_render":{0,1,2},"enum_bake":{1,2,4}}

def history():
    h=json.loads(HISTORY.read_text())
    require(h["run"]==46402643968 and h["head"]=="ee6860523d5b6e476a094ac2381a946cc5490f16"
         and h["status"]==level.STATUS and h["selected_lights"]==107 and h["matched_objects"]==4933
         and h["exact_editor_checks"]==17585 and h["world_checks"]==1164 and h["light_checks"]==749
         and h["effective_active"]==106 and h["nonuniform_light_chains"]==10
         and h["current_scene_and_meta_unchanged"] is True,"previous_level30_actual")

def field_value(d,path,typ):
    for part in path.split("."):
        if not isinstance(d,dict) or part not in d:return None,"missing"
        d=d[part]
    if typ=="bool":
        x,_=flag(d)
        return (int(x),"known") if type(x) is bool else (None,"schema")
    if typ=="float":
        return (float(d),"known") if type(d) in (int,float) and math.isfinite(d) and abs(d)<=1e20 else (None,"schema")
    if type(d) is not int:return None,"schema"
    if typ=="mask":
        return (d&0xffffffff,"known") if -(1<<31)<=d<1<<32 else (None,"schema")
    if typ in TYPES:return (d,"known") if d in TYPES[typ] else (None,"schema")
    return (d,"known") if -(1<<31)<=d<1<<31 else (None,"schema")

def equal(x,y,typ):
    return math.isclose(x,y,rel_tol=2e-6,abs_tol=2e-5) if typ=="float" else x==y

def null_pointer(d,source):
    if not isinstance(d,dict):return "unknown"
    k="m_PathID" if source else "fileID"
    if type(d.get(k)) is not int:return "unknown"
    if d[k]!=0:return "nonnull_unresolved"
    if source:return "null" if type(d.get("m_FileID")) is int and d["m_FileID"]==0 else "unknown"
    return "null" if set(d)=={"fileID"} else "unknown"

def compare_row(src,actual):
    rows=[]
    for name,path,typ,needed in FIELDS:
        sv,ss=field_value(src,path,typ);av,ats=field_value(actual,path,typ)
        st=("equal" if equal(sv,av,typ) else "drift") if ss==ats=="known" else "unknown"
        rows.append(dict(name=name,kind=typ,required=needed,source_state=ss,export_state=ats,
                         source_value=sv,export_value=av,comparison=st))
    cookie_s=null_pointer(src.get("m_Cookie"),True);cookie_e=null_pointer(actual.get("m_Cookie"),False)
    # Non-null references need a separate typed identity join, not pointer-presence equivalence.
    cookie_state="equal_null" if cookie_s==cookie_e=="null" else "null_drift" if cookie_s=="null" and cookie_e=="nonnull_unresolved" else "unresolved"
    return rows,dict(source=cookie_s,export=cookie_e,comparison=cookie_state)

def aggregate(cases):
    counts={name:Counter() for name in BY_NAME};cookies=Counter();active_shadow_types=Counter();all_shadow_types=Counter()
    for c in cases:
        require(len(c["fields"])==len(FIELDS) and [x["name"] for x in c["fields"]]==list(BY_NAME),"field_population")
        for row in c["fields"]:
            name=row["name"];path,typ,required=BY_NAME[name]
            require(row["kind"]==typ and row["required"] is required and row["comparison"] in ("equal","drift","unknown"),"field_schema")
            counts[name][row["comparison"]]+=1
            if row["source_state"]!="known":counts[name]["source_"+row["source_state"]]+=1
            if row["export_state"]!="known":counts[name]["export_"+row["export_state"]]+=1
        cookies[c["cookie"]["comparison"]]+=1
        st=c["fields"][0];label=str(st["source_value"]) if st["source_state"]=="known" else "unknown"
        require(label in {"0","1","2","unknown"},"shadow_type_schema")
        all_shadow_types[label]+=1
        if c["effective_active"]:active_shadow_types[label]+=1
    return dict(fields={k:dict(v) for k,v in counts.items()},cookie_pointer_observations=dict(cookies),
                source_shadow_type_population=dict(all_shadow_types),active_source_shadow_type_population=dict(active_shadow_types),
                required_source_export_equal=sum(counts[k]["equal"] for k,(_,_,need) in BY_NAME.items() if need),
                required_source_export_expected=len(cases)*sum(need for _,_,need in BY_NAME.values()),
                optional_source_export_equal=sum(counts[k]["equal"] for k,(_,_,need) in BY_NAME.items() if not need),
                optional_source_export_unknown=sum(counts[k]["unknown"] for k,(_,_,need) in BY_NAME.items() if not need),
                all_source_export_drift=sum(v["drift"] for v in counts.values())+cookies["null_drift"])

def stage(x):
    history()
    # Retain the proven structural gate, but add a new independent extended
    # property packet joined by exact source object ID / same export pointer.
    original_report=x.report
    x.report=original_report.with_name("hierarchy-stage.json")
    rc=level.stage(x)
    x.report=original_report
    result=dict(status="INCONCLUSIVE",phase="hierarchy",Unity_import_verified=False,player_built=False,XAPK=False)
    try:
        require(rc==0,"hierarchy_stage_failed")
        st=json.loads(original_report.with_name("hierarchy-stage.json").read_text())
        require(st["selected_objects"]==4933 and st["expected_editor_checks"]==17585
             and st["same_export_checks"]==12254 and st["expected_world_rows"]==291,"prior_hierarchy_shape")
        result["phase"]="source_export_extended_fields"
        import UnityPy
        path=x.source/"Raft_Data"/level.SCENE
        require(hash_file(path,level.PINS[level.SCENE][0])==level.SOURCE_SHA,"source_scene_sha")
        with open(os.devnull,"w") as q,redirect_stdout(q),redirect_stderr(q):
            env=UnityPy.load(str(path));objects=list(env.file.objects.values());model=level.source_model(objects)
        with level.scope():mapping=same.trace_map(model,*[same.read_trace(p) for p in (x.trace,x.w1,x.b02)])
        light_ids={i for i,row in model.items() if row["class"]==108}
        require(len(light_ids)==107,"light_population")
        target_ids={mapping[i][1] for i in light_ids};require(len(target_ids)==107,"light_mapping_alias")
        docs=level.selected_docs(x.private/"PrivateScene.unity",target_ids)
        world=json.loads((x.private/"expected-world.json").read_text())
        index={n["id"]:n for n in world["lights"]}
        require(set(index)=={str(k) for k in target_ids},"world_light_mapping")
        cases=[]
        for i in sorted(light_ids):
            fid=str(mapping[i][1]);src=tree(env.file.objects[i]);cid,doc=docs[int(fid)]
            require(cid==108 and isinstance(src,dict),"light_document_schema")
            fields,cookie=compare_row(src,doc)
            cases.append(dict(id=fid,effective_active=index[fid]["effective_active"],fields=fields,cookie=cookie))
        require(sum(c["effective_active"] for c in cases)==106,"active_light_population")
        stats=aggregate(cases)
        write(x.private/"expected-extended-light.json",dict(run_id=x.run_id,cases=cases))
        # Extend the existing private commitment; never repin source or scene bytes.
        p=x.private/"commitment.json";commit=json.loads(p.read_text())
        commit["extended"]=sha(x.private/"expected-extended-light.json")
        p.write_text(json.dumps(commit,sort_keys=True,allow_nan=False))
        st["current_same_instance_commitment_sha256"]=sha(p)
        st["extended_field_contract_count"]=len(FIELDS);st["extended_required_field_count"]=sum(need for _,_,need in BY_NAME.values())
        st["extended_source_export_observations"]=stats
        editor=x.dest/"Assets/Editor/Level30LightImport.cs"
        text=editor.read_text()
        def replace(a,b):
            nonlocal text
            require(text.count(a)==1,"editor_source_anchor");text=text.replace(a,b)
        replace("world,same_export,raw_stage;}","world,same_export,raw_stage,extended;}")
        replace('FreshSha(Path.Combine(FreshPrivate,"expected-world.json"))==FreshExpected.world);',
                'FreshSha(Path.Combine(FreshPrivate,"expected-world.json"))==FreshExpected.world&&FreshSha(Path.Combine(FreshPrivate,"expected-extended-light.json"))==FreshExpected.extended);')
        # Observe the actual imported Light components, not recreated lights.
        replace("            r.status=r.world_rows==expected.rows.Length", "            ObserveExtendedLights(guid,found);\n            r.status=r.world_rows==expected.rows.Length")
        editor.write_text(text)
        (editor.parent/"ExtendedLightImport.cs").write_text((HERE/"ExtendedLightImport.cs").read_text())
        result=st
        result["phase"]="complete"
    except same.Rejected as e:result["reason"]=str(e)
    except Exception as e:result["reason"]=type(e).__name__
    write(x.report,result)
    print("GT_LIGHT_SHADOW_SETTINGS_STAGE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]==level.STAGE else 2

def verify(x):
    result=dict(status="INCONCLUSIVE",phase="prior_hierarchy",Unity_import_verified=False,player_built=False,XAPK=False,
                original_game_runtime_verified=False,production=False,device_pixels_proven=False,
                actual_shadow_pixels_verified=False,original_identifiers_or_values_exported=False)
    try:
        history()
        report=x.report;x.report=report.with_name("hierarchy-import.json")
        rc=level.verify(x);x.report=report
        h=json.loads(report.with_name("hierarchy-import.json").read_text());result["hierarchy_status"]=h["status"]
        require(rc==0 and h["status"]==level.STATUS and h["matched_objects"]==4933 and h["exact_editor_checks"]==17585
                and h["world_checks"]==1164 and h["light_checks"]==749,"hierarchy_editor_gate")
        result["Unity_import_verified"]=True
        result["phase"]="extended_private_receipt"
        p=x.private;st=json.loads(x.stage_report.read_text());commit=json.loads((p/"commitment.json").read_text())
        packet=json.loads((p/"expected-extended-light.json").read_text())
        require(sha(p/"expected-extended-light.json")==commit["extended"] and packet["run_id"]==x.run_id and len(packet["cases"])==107,"extended_packet_identity")
        expected=packet["cases"];stats=aggregate(expected)
        require(stats==st["extended_source_export_observations"],"extended_source_export_drift")
        result["source_export"]=stats
        rr=json.loads((p/"extended-light-receipt.json").read_text())
        require(rr["run_id"]==x.run_id and rr["commitment_sha256"]==sha(p/"commitment.json") and rr["private_guard"] is True
             and rr["status"]=="OBSERVED" and len(rr["cases"])==107,"extended_receipt_identity")
        fields={name:Counter() for name in BY_NAME};cookies=Counter()
        for c,row in zip(expected,rr["cases"],strict=True):
            require(c["id"]==row["id"] and row["identity_exact"] is True and row["effective_active"] is c["effective_active"]
                    and len(row["fields"])==len(FIELDS),"extended_case_identity")
            for exp,got in zip(c["fields"],row["fields"],strict=True):
                name=exp["name"];typ=exp["kind"];require(got["name"]==name and type(got["observed"]) is bool,"extended_field_order")
                if not got["observed"]:fields[name]["editor_unknown"]+=1;continue
                v=got["value"]
                require(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e20,"editor_field_schema")
                if typ!="float":require(v==int(v),"editor_integer_schema");v=int(v)
                for key in ("source","export"):
                    if exp[key+"_state"]!="known":fields[name][key+"_unknown"]+=1
                    else:fields[name][key+"_equal" if equal(exp[key+"_value"],v,typ) else key+"_drift"]+=1
            require(type(row["cookie_null"]) is bool,"editor_cookie_schema")
            cs=c["cookie"]["source"];ce=c["cookie"]["export"]
            if cs=="null" and ce=="null":cookies["source_export_editor_null_equal" if row["cookie_null"] else "null_drift"]+=1
            else:cookies["nonnull_or_unknown_not_admitted"]+=1
        result.update(editor_fields={k:dict(v) for k,v in fields.items()},editor_cookie_pointer_observations=dict(cookies),
                      actual_source_backed_light_components=107,actual_extended_field_observations=sum(sum(v[k] for k in ("source_equal","source_drift","source_unknown","editor_unknown")) for v in fields.values()),
                      actual_required_editor_equal=sum(fields[k]["source_equal"] for k,(_,_,needed) in BY_NAME.items() if needed),
                      actual_required_editor_expected=107*sum(needed for _,_,needed in BY_NAME.values()),
                      optional_editor_unknown=sum(v["editor_unknown"] for k,v in fields.items() if not BY_NAME[k][2]),
                      actual_editor_drift=sum(v["source_drift"]+v["export_drift"] for v in fields.values())+cookies["null_drift"],
                      same_scene_meta_unchanged=h["current_scene_and_meta_unchanged"],
                      actual_original_shadow_pixels_verified=False,nonnull_cookie_identity_verified=False,
                      source_shadow_population_is_serialized_only=True)
        require(stats["required_source_export_equal"]==stats["required_source_export_expected"]
              and stats["all_source_export_drift"]==0 and result["actual_editor_drift"]==0
              and result["actual_required_editor_equal"]==result["actual_required_editor_expected"]
              and all(fields[k]["export_equal"]==107 for k,(_,_,needed) in BY_NAME.items() if needed),"extended_property_drift_or_unknown")
        result.update(status=STATUS,phase="complete",extended_required_light_settings_verified=True,
                      optional_missing_fields_not_admitted=True,rendered_shadow_effect_verified=False)
    except same.Rejected as e:result["reason"]=str(e)
    except Exception as e:result["reason"]=type(e).__name__
    write(x.report,result);print("GT_LIGHT_SHADOW_SETTINGS "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]==STATUS else 2

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    s=sub.add_parser("stage")
    for k in ("source","project","trace","w1","b02","dest","private","same-export","raw-stage","report"):s.add_argument("--"+k,type=Path,required=True)
    s.add_argument("--run-id",required=True)
    v=sub.add_parser("verify")
    for k in ("dest","private","same-export","stage-report","raw-stage","raw-import","report"):v.add_argument("--"+k,type=Path,required=True)
    for k in ("run-id","outcome","handoff-outcome"):v.add_argument("--"+k,required=True)
    x=p.parse_args();return {"stage":stage,"verify":verify}[x.action](x)
if __name__=="__main__":raise SystemExit(main())
