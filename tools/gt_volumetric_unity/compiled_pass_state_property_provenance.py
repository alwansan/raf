"""Bounded source provenance of dynamic selected-pass state references.
Private identifiers/defaults remain private; no runtime values inferred.
"""
import argparse
import contextlib
import copy
import io
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_volumetric_extra_pass_integration as integration
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.w1_recover_depth_passes import stage_variants
from tools.gt_volumetric_unity import compiled_pass_render_state as state
from tools.gt_volumetric_unity import compiled_reflection as reflection
from tools.gt_volumetric_unity import compiled_serialized_binding_join as binding
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-pass-render-state-actual-48975495935.json")
IDENT=re.compile(r"[A-Za-z_]\w{0,255}")
FAMILIES={"m_Floats":"float","m_Ints":"int","m_Colors":"color","m_TexEnvs":"texture"}
TYPES={0:"color",1:"vector",2:"float",3:"range",4:"texture"}

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48975495935 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"stateprop_prior")
    d=q["observed"]
    need(d["equal_groups"]==d["group_count"]==12 and d["equal_active_groups"]==11 and not d["literal_fixed_state_admitted"] and all(d[k]["property_driven_record_count"]==4 and d[k]["unknown_state_field_count"]==0 for k in ("reference","candidate")),"stateprop_prior_scope")
    return d

def refs(n):
    out={}
    def walk(x,path):
        if isinstance(x,dict):
            for k,v in x.items():walk(v,path+(k,))
        elif isinstance(x,list):
            if len(x)==2 and (x[0] is None or isinstance(x[0],str)) and type(x[1]) is float:
                if x[0] is not None:out[path]=(x[0],x[1])
            else:
                for i,v in enumerate(x):walk(v,path+(str(i),))
    for k,x in n["groups"].items():
        if k!="inactive_blend":walk(x,(k,))
    fog=n["groups"]["fog_color"]["property"]
    if fog is not None:out[("fog_color","property")]=(fog,None)
    need(all(IDENT.fullmatch(n) for n,_ in out.values()),"stateprop_identifier")
    return out

def props(parsed):
    rows=parsed["m_PropInfo"]["m_Props"];out={}
    need(type(rows) is list and len(rows)<=4096,"stateprop_table")
    for r in rows:
        n=r["m_Name"];t=r["m_Type"]
        need(type(n) is str and IDENT.fullmatch(n) and n not in out and type(t) is int,"stateprop_property")
        values=[r["m_DefValue[%d]"%i] for i in range(4)]
        need(all(type(x) in (int,float) and math.isfinite(x) for x in values),"stateprop_defaults")
        # Raw defaults and texture/flag/attribute metadata must compare exactly.
        tex=r["m_DefTexture"]
        need(type(tex) is dict and type(r["m_Flags"]) is int and type(r["m_Attributes"]) is list,"stateprop_metadata")
        out[n]={"type":t,"values":values,"texture":tex,"flags":r["m_Flags"],"attributes":r["m_Attributes"],"description":r["m_Description"]}
    return out

def join(a,b):
    names=set(a)|set(b);common=set(a)&set(b)
    return dict(reference_count=len(a),candidate_count=len(b),unique_names=len(names),common_names=len(common),
        reference_only=len(set(a)-set(b)),candidate_only=len(set(b)-set(a)),
        type_equal=sum(a[k]["type"]==b[k]["type"] for k in common),
        defaults_equal=sum(a[k]["values"]==b[k]["values"] and a[k]["texture"]==b[k]["texture"] for k in common),
        complete_record_equal=sum(a[k]==b[k] for k in common))

def stage_reference(folder):
    out=[]
    for stage,model in ((1,0),(0,4)):
        q=reflection.reflect(folder/str(stage)/"named.spv",model)
        members,_=reflection.members(q,True)
        resources=set().union(*(set(reflection.resources(q,k)) for k in ("separate_images","separate_samplers")))
        out.append({"members":sorted(members),"resources":sorted(resources)})
    return out

def stage_candidate(p):
    names=name_table(p["m_NameIndices"]);out=[]
    vp=p["progVertex"];fp=p["progFragment"]
    for prog in (vp,fp if stage_variants(fp) else vp):
        m=binding.serialized_members(prog,names);_,t=common_rows(prog,names)
        out.append({"members":sorted(m),"resources":sorted(t)})
    return out

def saved_names(tree,wanted):
    s=tree.get("m_SavedProperties")
    if not isinstance(s,dict):return None
    hit={};unknown=set(s)-set(FAMILIES)
    if unknown:return None
    for k,family in FAMILIES.items():
        rows=s.get(k,[])
        if type(rows) is not list:return None
        for pair in rows:
            if not isinstance(pair,(tuple,list)) or len(pair)!=2 or type(pair[0]) is not str:return None
            if pair[0] in wanted:
                hit.setdefault(pair[0],[]).append(family)
    return hit

def summarize_materials(materials,target,wanted):
    matched=[saved for ptr,saved in materials if ptr==target]
    good=[x for x in matched if x is not None]
    return dict(materials_matching_exact_shader_pointer=len(matched),matched_saved_tables_admitted=len(good),
        matched_saved_tables_unadmitted=len(matched)-len(good),
        distinct_dynamic_names_present_in_saved_tables=len(set().union(*(set(x) for x in good)) if good else set()),
        material_property_name_hits=sum(len(x) for x in good),
        material_property_ambiguous_hits=sum(sum(len(v)!=1 for v in x.values()) for x in good),
        materials_with_any_dynamic_saved_name=sum(bool(x) for x in good),
        materials_with_all_dynamic_saved_names=sum(set(x)==wanted for x in good))

def material_scope(a,wanted,original):
    import UnityPy
    manifest=integration.manifest(a.zip2)
    basenames=Counter(Path(n).name for n in manifest)
    seen=[];material=[];unreadable=0;shader_count=0;material_count=0
    for owner,pin in integration.SHADER_OWNERS.items():
        path=a.source/owner;integration.safe(path)
        need(basenames[owner]==1 and manifest["Raft_Data/"+owner][1:]==pin and integration.fingerprint(path)==pin,"stateprop_owner")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(path));f=env.file
            ext=[x.path for x in f.externals]
            for obj in f.objects.values():
                if obj.type.name=="Shader":
                    shader_count+=1;tree=obj.read_typetree(check_read=True)
                    if tree.get("m_ParsedForm",{}).get("m_Name")==integration.TARGET:
                        p=integration.select(tree)
                        need(props(tree["m_ParsedForm"])==original["properties"] and state.norm(p["m_State"])==original["state"],"stateprop_original_identity")
                        seen.append((owner,obj.path_id))
                elif obj.type.name=="Material":
                    material_count+=1;need(material_count<=200000,"stateprop_material_bound")
                    try:
                        tree=obj.read_typetree(check_read=True)
                        ptr=resolve_pointer(owner,ext,tree["m_Shader"])
                        material.append((ptr,saved_names(tree,wanted)))
                    except (ValueError,KeyError,TypeError,IndexError,RuntimeError):
                        unreadable+=1
            del env
        need(integration.fingerprint(path)==pin,"stateprop_rehash")
    need(shader_count==integration.ORIGINAL_SHADER_OBJECTS and len(seen)==1 and len(material)+unreadable==material_count,"stateprop_population")
    return dict(owners_rehashed=len(integration.SHADER_OWNERS),shader_objects=shader_count,material_objects=material_count,
        material_pointer_rows_admitted=len(material),material_pointer_rows_unadmitted=unreadable,
        scoped_material_census_complete=unreadable==0,whole_game_material_census=False,
        **summarize_materials(material,seen[0],wanted))

def compare(a,b,sa,sb):
    ar=refs(a["state"]);br=refs(b["state"])
    need(ar==br and ar,"stateprop_exact_ref_replay")
    names={n for n,_ in ar.values()}
    ap=a["properties"];bp=b["properties"];common=names&set(ap)&set(bp)
    av=set().union(*(set(x["members"]) for x in sa));bv=set().union(*(set(x["members"]) for x in sb))
    at=set().union(*(set(x["resources"]) for x in sa));bt=set().union(*(set(x["resources"]) for x in sb))
    return dict(dynamic_reference_occurrences=len(ar),distinct_dynamic_names=len(names),exact_reference_occurrences=len(ar),
        occurrence_groups=dict(Counter(k[0] for k in ar)),
        declared_in_original_properties=len(names&set(ap)),declared_in_candidate_properties=len(names&set(bp)),
        declared_in_both_properties=len(common),equal_declaration_types=sum(ap[n]["type"]==bp[n]["type"] for n in common),
        equal_declaration_defaults=sum(ap[n]["values"]==bp[n]["values"] and ap[n]["texture"]==bp[n]["texture"] for n in common),
        original_named_program_member_hits=len(names&av),candidate_serialized_member_hits=len(names&bv),
        common_program_member_names=len(names&av&bv),original_named_program_resource_hits=len(names&at),
        candidate_serialized_texture_hits=len(names&bt),
        names_without_original_declaration_or_program_match=len(names-set(ap)-av-at),
        names_without_candidate_declaration_or_program_match=len(names-set(bp)-bv-bt),
        full_shader_property_table=join(ap,bp),engine_global_sources_verified=False,material_runtime_values_verified=False)

def calibrate(out):
    raw=state.fixture();raw["fogColor"]["name"]="_AuthoredFog";raw["fogDensity"]["name"]="_AuthoredDensity"
    raw["fogStart"]["name"]="_AuthoredDensity";raw["fogEnd"]["name"]="_AuthoredEnd"
    s=state.norm(raw);r=refs(s)
    need(len(r)==4 and len({v[0] for v in r.values()})==3,"stateprop_cal_occurrences")
    def prop(t):
        return {"type":t,"values":[0,0,0,0],"texture":{},"flags":0,"attributes":[],"description":""}
    a={"state":s,"properties":{"_AuthoredFog":prop(0),"_AuthoredDensity":prop(2)}}
    b=copy.deepcopy(a);b["properties"]["_AuthoredDensity"]["values"][0]=1;b["properties"]["_AuthoredFog"]["type"]=1
    sa=[{"members":["_AuthoredEnd"],"resources":[]},{"members":[],"resources":[]}]
    sb=[{"members":[],"resources":[]},{"members":["_AuthoredEnd"],"resources":[]}]
    q=compare(a,b,sa,sb)
    need(q["declared_in_both_properties"]==2 and q["equal_declaration_types"]==q["equal_declaration_defaults"]==1 and q["common_program_member_names"]==1 and q["names_without_original_declaration_or_program_match"]==0,"stateprop_cal_join")
    bad=copy.deepcopy(b);bad["state"]["groups"]["fog_ranges"]["fogEnd"][0]="_Wrong"
    rejected=False
    try:compare(a,bad,sa,sb)
    except ValueError:rejected=True
    need(rejected,"stateprop_cal_wrong_reference")
    target=("fixture.assets",17);wanted={v[0] for v in r.values()}
    ptr=resolve_pointer("other.assets",["fixture.assets"],{"m_FileID":1,"m_PathID":17})
    need(ptr==target and resolve_pointer("other.assets",[],{"m_FileID":0,"m_PathID":17})!=target,"stateprop_cal_pointer")
    material={"m_SavedProperties":{"m_Floats":[["_AuthoredDensity",2],["_AuthoredDensity",3]],"m_Colors":[["_AuthoredFog",{}]]}}
    saved=saved_names(material,wanted)
    m=summarize_materials([(target,saved),(("other.assets",17),saved),(target,None)],target,wanted)
    need(m["materials_matching_exact_shader_pointer"]==2 and m["matched_saved_tables_admitted"]==1 and m["matched_saved_tables_unadmitted"]==1 and m["distinct_dynamic_names_present_in_saved_tables"]==2 and m["material_property_ambiguous_hits"]==1,"stateprop_cal_material")
    need(saved_names({"m_SavedProperties":{"unknown":1}},wanted) is None,"stateprop_cal_unknown")
    out.write_text(json.dumps(dict(status="AUTHORED_PASS_STATE_PROPERTY_PROVENANCE_PASS",controls=7,original_read=False,reference_mutation_rejected=True,unknown_saved_table_rejected=True,property_join=q,material_join=m),sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PASS_STATE_PROPERTY_PROVENANCE_PASS",flush=True)

def capture(a):
    prior();state.prior();old=json.loads(read(state.INTEGRATION,256*1024));seen=[]
    need(old["run"]==48289326016 and old["conclusion"]=="success" and old["private_cleanup_pass"],"stateprop_original_receipt")
    def observe(tree,p,folder,derived):
        q=integration.private_integration(tree,p,folder,derived)
        need(q["status"]=="private_integration_constructed","stateprop_integration")
        seen.append({"state":state.norm(p["m_State"]),"properties":props(tree["m_ParsedForm"])})
        return q
    result=clone(integration.observe,{"private_integration":observe})(a)
    need(result==old["observed"] and len(seen)==1,"stateprop_exact_original_integration")
    original=seen[0];r=refs(original["state"]);need(len(r)==4,"stateprop_original_ref_count")
    original["stages"]=stage_reference(a.private)
    original["materials"]=material_scope(a,{n for n,_ in r.values()},original)
    a.output.write_text(json.dumps(result,sort_keys=True)+"\n")
    (a.private/"pass-state-private.json").write_text(json.dumps({"run":a.run,"state":original["state"]},sort_keys=True)+"\n")
    (a.private/"pass-state-property-private.json").write_text(json.dumps({"run":a.run,"original":original},sort_keys=True)+"\n")
    print("GT_ORIGINAL_PASS_STATE_PROPERTY_PRIVATE_CAPTURED",flush=True)

def actual(a):
    import UnityPy
    old=prior()
    cal=json.loads(read(a.calibration,256*1024))
    need(cal["status"]=="AUTHORED_PASS_STATE_PROPERTY_PROVENANCE_PASS" and cal["controls"]==7 and not cal["original_read"] and cal["reference_mutation_rejected"] and cal["unknown_saved_table_rejected"],"stateprop_calibration")
    snapshot=json.loads(read(a.private/"pass-state-property-private.json",256*1024))
    need(snapshot["run"]==a.run,"stateprop_run")
    # Reuse the accepted state census exactly before extending it.
    tmp=a.output.parent/"pass-render-state-replay.json"
    state.actual(SimpleNamespace(private=a.private,run=a.run,calibration=a.state_calibration,output=tmp))
    need(json.loads(read(tmp,256*1024))==old,"stateprop_exact_state_replay")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(a.private/"bundle/gtprobe")).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    sub,=t["m_ParsedForm"]["m_SubShaders"];need(list(t["platforms"])==[18] and len(sub["m_Passes"])==13,"stateprop_candidate")
    p=sub["m_Passes"][12];original=snapshot["original"]
    candidate={"state":state.norm(p["m_State"]),"properties":props(t["m_ParsedForm"])}
    q=compare(original,candidate,original["stages"],stage_candidate(p))
    q.update(status="OBSERVED_COMPILED_PASS_STATE_PROPERTY_PROVENANCE",prior_pass_state_run=48975495935,selected_ordinal=12,
        exact_prior_state_replay=True,original_scoped_materials=original["materials"],actual_unity_compiled_candidate=True,
        private_names_defaults_values_or_payload_exported=False,actual_runtime_value_source_verified=False,
        original_fixed_state_draw_executed=False,runtime_binding_verified=False,final_output_verified=False,production=False,game=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_COMPILED_PASS_STATE_PROPERTY_PROVENANCE_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    for k in ("calibrate","capture","actual"):g.add_argument("--"+k,action="store_true")
    for k in ("source","zip2","prior","layout","bindings","vendor","private","output","calibration","state-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        elif a.capture:capture(a)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            import traceback
            traceback.print_exc()
        else:print("GT_COMPILED_PASS_STATE_PROPERTY_PROVENANCE_FAILED "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
