#!/usr/bin/env python3
"""Exact source-only color-output input census after the bound survival witness.

Name joins, conservative same-root store union and authenticated original payload
ranges are not actual GPU descriptor bindings or numerical causal evidence.
"""
import argparse,contextlib,json,re
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_discard_texture_source as src
from scripts import gt_p05_top_route0_predicate_components as predicate
old=src.old
prov=old.prov
need=src.need
BASE=src.BASE
DRAW=BASE/"p05-top-route0-bound-survival-actual-49390403334.json"
SOURCE=BASE/"p05-top-route0-discard-texture-source-actual-49377814903.json"
PREDICATE=BASE/"p05-top-route0-predicate-components-actual-49387966121.json"
def previous():
    predicate.previous()
    d=json.loads(DRAW.read_text());v=d["observed"];s=d["source_stage"]
    need(d["run"]==49390403334 and d["head"]=="19257e13e8457a1f6647a5a7d66fd7a0415e40be" and d["conclusion"]=="success" and d["actual_observed"] and d["independent_aggregate_pass"] and d["cleanup_pass"] and d["strict_survival_gate_pass"] and d["artifact_api_and_upload_log_digest_agree"] and v["valid_survival_observation"] and v["draw_count"]==32 and v["alpha_only_control_survival_masks_differ"] and v["source_payloads_and_control_replay_exact"] and v["original_mesh_material_object_identity_verified"] and s["source_binding_stage_exact"] and not v["actual_game_visual_repair_verified"],"survival_receipt")
    need([x["survival_pixels"] for x in v["rows"]]==[0,0,0,0,181] and all(x["marker_pixels"]==181 and x["marker_valid"] and x["survival_mask_valid"] and x["original_rgb_union_matches_survival"] and x["original_background_independent_nonzero_rgb_survivors"]==0 for x in v["rows"]) and v["rows"][4]["original_background_independent_rgb_survivors"]==181,"survival_scope")
    p=json.loads(PREDICATE.read_text());q=p["observed"]
    need(p["run"]==49387966121 and p["conclusion"]=="success" and p["actual_observed"] and p["independent_aggregate_pass"] and p["cleanup_pass"] and q["sampled_value_lane_slice_complete"] and q["sampled_value_component_class"]=="a","predicate_receipt")
    h=old.kill.previous()["rows"][0]
    need(h["color_data"]["sample_results"]==7 and h["color_data"]["resource_variables"]==7 and h["color_data"]["uniform_variables"]==5 and not h["unsupported_categories"],"color_prior")
    r=json.loads(SOURCE.read_text());return r["observed"],{k:v for k,v in h.items() if k not in ("kind","shader_sha256","fragment_sha256")}

def trace(dis,record):
    defs={};variables={};names={};members={};constants={};instructions=[];locations={}
    for line in dis.splitlines():
        line=line.strip()
        if not line or line.startswith(";"):continue
        m=prov.LINE.fullmatch(line);need(m is not None,"instruction_parse")
        ident,op,raw=m.groups();raw=raw or "";args=prov.ID.findall(raw)
        if ident:need(ident not in defs,"duplicate_id");defs[ident]=(op,args)
        if op=="OpVariable":variables[ident]=raw.split()[1]
        elif op=="OpName":
            n=re.fullmatch(r'(%\d+)\s+"([^"\\]*)"',raw)
            if n:names[n[1]]=n[2]
        elif op=="OpMemberName":
            n=re.fullmatch(r'(%\d+)\s+(\d+)\s+"([^"\\]*)"',raw)
            if n:members[n[1],int(n[2])]=n[3]
        elif op=="OpConstant":
            n=re.fullmatch(r'%\d+\s+(\d+)',raw)
            if n:constants[ident]=int(n[1])
        elif op=="OpDecorate":
            t=raw.split()
            if len(t)==3 and t[1]=="Location":locations[t[0]]=int(t[2])
        instructions.append((ident,op,args))
    def pointer(ptr):
        chain=[];seen=set()
        while ptr not in variables:
            need(ptr in defs and ptr not in seen,"pointer_root")
            seen.add(ptr);op,a=defs[ptr];need(op in prov.ACCESS and len(a)>=2,"pointer_alias")
            # PtrAccessChain has an additional element operand, not a plain
            # struct index. Preserve uncertainty rather than reinterpret it.
            if op in ("OpPtrAccessChain","OpInBoundsPtrAccessChain"):chain[0:0]=[None]
            elif op!="OpCopyObject":chain[0:0]=a[2:]
            ptr=a[1]
        return ptr,chain
    stores={};color=[]
    for _,op,a in instructions:
        if op=="OpStore":
            root,_=pointer(a[0]);stores.setdefault(root,[]).append(a[1])
            if variables[root]=="Output" and locations.get(root)==0:color.append(a[1])
    need(len(color)==1,"color_store")
    def edges(x):
        need(x in defs,"unknown_operand")
        op,a=defs[x]
        return a+stores.get(pointer(a[1])[0],[]) if op=="OpLoad" else a
    data=old.kill.closure(color,edges)
    roots=[x for x,k in variables.items() if x in data and k=="UniformConstant"]
    buffers=[x for x,k in variables.items() if x in data and k=="Uniform"]
    allsamples=[x for x,op,_ in instructions if x is not None and op.startswith(prov.SAMPLES)]
    samples=[x for x in allsamples if x in data]
    source={}
    for b in record["source_texture_sampler_bindings"]:
        k,n=b["kind"],b["source_texture_name"];need(k in ("t","s") and isinstance(n,str),"resource_record")
        source.setdefault(n if k=="t" else "sampler"+n,[]).append((k,n))
    resources=[]
    for x in roots:
        p=defs[defs[x][1][0]];need(p[0]=="OpTypePointer" and len(p[1])==1,"resource_pointer")
        typ=defs[p[1][0]][0];kind={"OpTypeImage":"t","OpTypeSampler":"s"}.get(typ,"unknown")
        options=source.get(names.get(x),[])
        name=options[0][1] if len(options)==1 and options[0][0]==kind else None
        resources.append(dict(ordinal=len(resources),kind=kind,name=name,source_symbol_join=name is not None))
    rr={x:i for i,x in enumerate(roots)}
    sample_rows=[]
    for x in samples:
        op,a=defs[x];need(len(a)>=2,"sample_operand")
        path=old.kill.closure([a[1]],edges)
        used=[rr[y] for y in roots if y in path]
        sample_rows.append(dict(ordinal=allsamples.index(x),opcode=op,resource_ordinals=used,
                                exact_image_sampler_operand_roots=sorted(resources[i]["kind"] for i in used)==["s","t"]))
    source_members={}
    for b in record["source_constant_buffer_layouts"]:
        for m in b["members"]:source_members.setdefault(m["name"],[]).append((b,m))
    fields=[];field_index={};unresolved=Counter();loads=0
    for x,op,a in instructions:
        if x not in data or op!="OpLoad":continue
        root,path=pointer(a[1])
        if root not in buffers:continue
        loads+=1;p=defs[defs[root][1][0]]
        idx=constants.get(path[0]) if path else None
        name=members.get((p[1][0],idx)) if p[0]=="OpTypePointer" and len(p[1])==1 else None
        options=source_members.get(name,[])
        if len(options)!=1:
            unresolved["ambiguous_source_member_name" if len(options)>1 else "unresolved_source_member"]+=1;continue
        b,m=options[0];key=(root,idx)
        if key not in field_index:
            field_index[key]=len(fields)
            fields.append(dict(ordinal=len(fields),buffer_ordinal=buffers.index(root),name=name,
                buffer_class="globals" if b["name"]=="$Globals" else "unity_per_material" if b["name"]=="UnityPerMaterial" else "other_source_buffer",
                shape=dict(rows=m["rows"],columns=m["columns"],array_size=m["array_size"],matrix=bool(m["matrix"])),loads=0))
        fields[field_index[key]]["loads"]+=1
    need(loads==sum(f["loads"] for f in fields)+sum(unresolved.values()),"uniform_partition")
    return dict(resources=resources,sample_rows=sample_rows,fields=fields,uniform_buffer_count=len(buffers),uniform_loads=loads,unresolved_uniform_load_counts=dict(unresolved),input_varying_variables=sum(variables.get(x)=="Input" for x in data))

def material_closure(a,cap,declared,trace_result,discard_image):
    import UnityPy
    dep=old.prop.top.dep;pins=dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    envs={};checked={};cache={};staged=set();spent=[0];rows=[]
    resources=trace_result["resources"];fields=trace_result["fields"]
    def owner(name):
        rel="Raft_Data/"+name;path=root/name
        if rel not in pins or not path.is_file():return None
        if name not in envs:
            pin=pins[rel][1:];need(dep.zip2.fingerprint(path)==pin,"owner_pin")
            checked[name]=pin;envs[name]=UnityPy.load(str(path))
        return envs[name]
    def target(t):
        if t in cache:return cache[t]
        e=owner(t[0]);o=e.file.objects.get(t[1]) if e is not None else None
        if o is None or o.type.name not in src.KINDS:return None
        kind=o.type.name
        if kind=="RenderTexture":q=dict(payload_state="render_target_no_static_payload_claim",payload_bytes=0,content=dict(state="unsupported_or_unverified_bc_decode"))
        else:
            try:tree=o.read_typetree(check_read=False)
            except Exception:q=dict(payload_state="typetree_unreadable",payload_bytes=0,content=dict(state="unsupported_or_unverified_bc_decode"))
            else:q=src.payload(tree,a,pins,staged,spent)
        content=q["content"];m=content.get("mip_observation",{})
        cache[t]=dict(ordinal=len(cache),texture_class=kind,payload_state=q["payload_state"],payload_bytes=q["payload_bytes"],bc_decode_state=content["state"],
                      bc_format=m.get("format"),width=m.get("width"),height=m.get("height"),mips=m.get("mips"),decoded_mips=m.get("decoded_mips"))
        return cache[t]
    for key,w in sorted(cap["selected"].items(),key=lambda x:x[1][0]):
        e=owner(key[0]);need(e is not None,"material_owner");o=e.file.objects.get(key[1]);need(o is not None and o.type.name=="Material","material_class")
        tree=o.read_typetree(check_read=False);props=tree["m_SavedProperties"]
        owned,_,_=old.prop.families.normalize_private_saved_properties(props);slots=old.prop.normalize_texenvs(props["m_TexEnvs"])
        need(len(slots)==3 and sum(p[1]!=0 for p,u in slots.values())==2 and set(slots)=={n for n,k in declared.items() if k=="texture"},"material_slots")
        rr=[]
        for resource in resources:
            n=resource["name"];k=resource["kind"]
            row=dict(resource_ordinal=resource["ordinal"],declared_family=declared.get(n,"not_declared") if n is not None else "unresolved",
                     saved_state="not_saved" if n is not None else "unresolved",target_ordinal=None,pointer_state="not_applicable")
            if n in slots:
                p,uv=slots[n];row["saved_state"]="saved_null" if p[1]==0 else "saved_bound"
                if k=="t":
                    t,how=dep.resolve(key[0],p,cap["tables"]);row["pointer_state"]=how
                    if t is not None:
                        q=target(t);row["pointer_state"]="provider_or_class_unproved" if q is None else "verified_"+how
                        if q is not None:row["target_ordinal"]=q["ordinal"]
                    elif p[1]==0:need(how=="null","null_pointer")
            rr.append(row)
        ff=[]
        for f in fields:
            n=f["name"];ff.append(dict(field_ordinal=f["ordinal"],declared_family=declared.get(n,"not_declared"),
                       saved_numeric_class=old.numeric_class(props,owned,n),texture_name_relation=src.relation(n,discard_image,slots)))
        rows.append(dict(scene_slots=w[0],all_owner_slots=w[1],resources=rr,uniform_fields=ff))
    for name,pin in checked.items():need(dep.zip2.fingerprint(root/name)==pin,"owner_changed")
    need(len(rows)==3 and sum(x["scene_slots"] for x in rows)==10721 and sum(x["all_owner_slots"] for x in rows)==10724,"material_weights")
    unique=list(cache.values())
    return dict(materials=rows,distinct_texture_targets=unique,distinct_verified_payloads=sum(q["payload_state"] in src.VERIFIED for q in unique),
                distinct_verified_payload_bytes=sum(q["payload_bytes"] for q in unique if q["payload_state"] in src.VERIFIED),
                source_stream_files=len(staged),source_stream_provider_bytes_verified=spent[0],one_payload_proof_per_distinct_color_target=True)

def actual(a):
    expected,graph=previous();captures=[];reports=[];focus=old.focus;materials=old.material_rows
    def capture_focus(dis,record):
        q,image,sampler,fields=focus(dis,record)
        need(not captures and prov.graph(dis)==graph,"exact_color_graph")
        t=trace(dis,record)
        need(len(t["resources"])==7 and Counter(r["kind"] for r in t["resources"])=={"t":4,"s":3} and len(t["sample_rows"])==7 and all(r["exact_image_sampler_operand_roots"] for r in t["sample_rows"]) and t["uniform_buffer_count"]==5 and t["input_varying_variables"]==4,"color_population")
        need(t["resources"][t["sample_rows"][0]["resource_ordinals"][0]]["name"]==image or t["resources"][t["sample_rows"][0]["resource_ordinals"][1]]["name"]==image,"discard_sample_join")
        captures.append(t);return q,image,sampler,fields
    def capture_materials(args,cap,declared,image,sampler,fields):
        q=materials(args,cap,declared,image,sampler,fields)
        need(len(captures)==1 and not reports,"capture_population")
        reports.append(material_closure(args,cap,declared,captures[0],image));return q
    with patch.object(old,"focus",side_effect=capture_focus),patch.object(old,"material_rows",side_effect=capture_materials):
        q=src.actual(a)
    need(q==expected and len(reports)==len(captures)==1,"exact_source_replay")
    t=captures[0]
    # Strip every private symbol before publishing. Only ordinals, classes and
    # structural counts remain. Unresolved member names are never emitted.
    for r in t["resources"]+t["fields"]:r.pop("name")
    return dict(status="OBSERVED_P05_ROUTE0_COLOR_INPUT_CLOSURE",prior_survival_run=49390403334,prior_source_run=49377814903,prior_color_graph_run=49369637849,
                exact_prior_source_replay=True,exact_color_graph_replay=True,**t,**reports[0],conservative_same_root_store_union=True,
                source_only=True,source_identifiers_published=False,source_payloads_published=False,numeric_values_published=False,actual_gpu_color_binding_verified=False,
                actual_runtime_numeric_color_cause_verified=False,game=False,device=False,production=False,XAPK=False)

def selftest():
    previous();predicate.selftest()
    fixture="""OpName %6 "A"
OpName %12 "samplerA"
OpMemberName %21 0 "B"
OpDecorate %33 Location 0
%1 = OpTypeFloat 32
%4 = OpTypeImage %1 2D 0 0 0 1 Unknown
%5 = OpTypePointer UniformConstant %4
%6 = OpVariable %5 UniformConstant
%7 = OpTypeSampler
%8 = OpTypePointer UniformConstant %7
%12 = OpVariable %8 UniformConstant
%13 = OpTypeSampledImage %4
%21 = OpTypeStruct %1
%22 = OpTypePointer Uniform %21
%23 = OpVariable %22 Uniform
%24 = OpTypeInt 32 0
%25 = OpConstant %24 0
%26 = OpTypePointer Uniform %1
%27 = OpAccessChain %26 %23 %25
%28 = OpLoad %1 %27
%31 = OpTypePointer Output %1
%33 = OpVariable %31 Output
%17 = OpLoad %4 %6
%18 = OpLoad %7 %12
%19 = OpSampledImage %13 %17 %18
%20 = OpImageSampleImplicitLod %1 %19 %28
OpStore %33 %20
"""
    rec=dict(source_texture_sampler_bindings=[dict(kind="t",source_texture_name="A"),dict(kind="s",source_texture_name="A")],
             source_constant_buffer_layouts=[dict(name="$Globals",members=[dict(name="B",rows=1,columns=1,array_size=0,matrix=False)])])
    q=trace(fixture,rec)
    need(len(q["sample_rows"])==1 and q["sample_rows"][0]["exact_image_sampler_operand_roots"] and all(x["source_symbol_join"] for x in q["resources"]) and q["uniform_loads"]==1 and len(q["fields"])==1 and not q["unresolved_uniform_load_counts"],"fixture_join")
    q=trace(fixture.replace('OpName %6 "A"','OpName %6 "other"').replace('OpMemberName %21 0 "B"','OpMemberName %21 0 "other"'),rec)
    need(sum(x["source_symbol_join"] for x in q["resources"])==1 and not q["fields"] and q["unresolved_uniform_load_counts"]=={"unresolved_source_member":1},"fixture_missing")
    print("GT_P05_ROUTE0_COLOR_INPUT_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-route0-color-input-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ROUTE0_COLOR_INPUT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"survival_receipt","survival_scope","predicate_receipt","color_prior","instruction_parse","duplicate_id","pointer_root","pointer_alias","color_store","unknown_operand","resource_record","resource_pointer","sample_operand","uniform_partition","owner_pin","material_owner","material_class","material_slots","null_pointer","owner_changed","material_weights","exact_color_graph","color_population","discard_sample_join","capture_population","exact_source_replay","paths"}
        print("GT_P05_ROUTE0_COLOR_INPUT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
