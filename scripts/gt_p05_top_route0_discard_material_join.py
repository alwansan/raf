#!/usr/bin/env python3
"""Source-only route0 direct discard predicate -> original named parameters -> Materials.
No guessed runtime bindings, default evaluation, original names or numeric values published.
"""
import argparse,contextlib,json,math,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_property_join as prop
from scripts import gt_p05_top_route0_kill_frontier as kill
from scripts import gt_p05_top_route0_output_provenance as prov
from scripts import gt_p05_top_route0_fragment_discriminator as disc
need=prop.need
BASE=disc.BASE
UNITY=BASE/"p05-top-route0-unity-fragment-descriptor-actual-49373647199.json"
PROPERTY=BASE/"p05-top-weighted-residual-property-join-actual-49093056883.json"
KILL=BASE/"p05-top-route0-kill-frontier-actual-49371626891.json"

def previous():
    u=json.loads(UNITY.read_text());q=u["observed"]
    need(u["run"]==49373647199 and u["head"]=="770aa2b5a38893f3ac6460c995b4cc3f1295b004" and u["conclusion"]=="success" and u["actual_observed"] and u["independent_aggregate_pass"] and u["cleanup_pass"] and u["artifact_api_and_upload_log_digest_agree"],"unity_receipt")
    need(q["route0_debug_stripped_module_sets_equal"] and len(q["arms"])==2 and all(a["descriptors"]["descriptor_declarations"]==a["descriptors"]["distinct_set_binding_pairs"]==12 and a["descriptors"]["collision_group_count"]==0 and a["kill_frontier"]["state"]=="analyzed" and a["kill_frontier"]["observation"]["direct_kill_target_conditionals"]==1 for a in q["arms"]),"unity_scope")
    k=json.loads(KILL.read_text());h=k["observed"]["rows"][0]
    need(k["run"]==49371626891 and k["conclusion"]=="success" and k["actual_observed"] and k["independent_aggregate_pass"] and k["cleanup_pass"] and h["direct_kill_target_conditionals"]==1 and h["frontier_data"]["sample_results"]==1,"kill_receipt")
    p=json.loads(PROPERTY.read_text());s=p["observed"]
    need(p["run"]==49093056883 and p["conclusion"]=="success" and p["actual_observed"] and p["independent_aggregate_pass"] and p["cleanup_pass"] and s["selected_source_materials"]==3 and s["source_scene_slots"]==10721 and s["source_all_owner_slots"]==10724 and s["material_declared_partition"]["matched"]==27 and s["stage_records"]==50,"property_receipt")
    return q,h,s

def focus(dis,record):
    defs={};variables={};names={};members={};constants={};instructions=[];kill_blocks=set();block=None;branches=[]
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
        elif op=="OpLabel":block=ident
        elif op=="OpKill":kill_blocks.add(block)
        elif op=="OpBranchConditional":branches.append((block,args))
        instructions.append((ident,op,args))
    direct=[args[0] for _,args in branches if set(args[1:])&kill_blocks]
    need(len(kill_blocks)==len(direct)==1,"direct_kill_population")
    def pointer(ptr):
        chain=[];seen=set()
        while ptr not in variables:
            need(ptr not in seen and ptr in defs,"pointer_root");seen.add(ptr);op,args=defs[ptr]
            need(op in prov.ACCESS and len(args)>=2,"pointer_alias")
            if op!="OpCopyObject":chain[0:0]=args[2:]
            ptr=args[1]
        return ptr,chain
    stores={}
    for _,op,args in instructions:
        if op=="OpStore":stores.setdefault(pointer(args[0])[0],[]).append(args[1])
    def edges(x):
        need(x in defs,"unknown_operand");op,args=defs[x]
        return args+stores.get(pointer(args[1])[0],[]) if op=="OpLoad" else args
    data=kill.closure(direct,edges)
    samples=[i for i,op,_ in instructions if i in data and op.startswith(prov.SAMPLES)]
    roots={x for x in data if variables.get(x)=="UniformConstant"}
    uniforms={x for x in data if variables.get(x)=="Uniform"}
    varyings={x for x in data if variables.get(x)=="Input"}
    need(len(samples)==1 and len(roots)==2 and len(uniforms)==1 and len(varyings)==1,"focus_population")
    source={}
    for b in record["source_texture_sampler_bindings"]:
        kind=b["kind"];name=b["source_texture_name"];need(kind in ("t","s") and isinstance(name,str),"resource_record")
        symbol=name if kind=="t" else "sampler"+name
        need(symbol not in source,"duplicate_resource_symbol");source[symbol]=(kind,name)
    resources=[];image_name=None;sampler_name=None
    for r in sorted(roots):
        _,a=defs[r];pt=defs[a[0]];need(pt[0]=="OpTypePointer" and len(pt[1])==1,"resource_pointer")
        kind={"OpTypeImage":"t","OpTypeSampler":"s"}.get(defs[pt[1][0]][0])
        mapped=source.get(names.get(r,""))
        exact=mapped is not None and kind==mapped[0]
        resources.append(dict(kind=kind or "unknown",exact_source_symbol_join=exact))
        if exact:
            if kind=="t":image_name=mapped[1]
            if kind=="s":sampler_name=mapped[1]
    need(sorted(x["kind"] for x in resources)==["s","t"],"sample_type")
    block=next(iter(uniforms));_,a=defs[block];pt=defs[a[0]]
    need(pt[0]=="OpTypePointer" and len(pt[1])==1,"uniform_pointer")
    typ=pt[1][0];source_members={}
    for b in record["source_constant_buffer_layouts"]:
        for m in b["members"]:source_members.setdefault(m["name"],[]).append(b["name"])
    fields=set();unresolved=0;uniform_loads=0
    for x in data:
        op,args=defs[x]
        if op!="OpLoad":continue
        r,path=pointer(args[1])
        if r!=block:continue
        uniform_loads+=1
        idx=constants.get(path[0]) if path else None
        name=members.get((typ,idx))
        if defs[typ][0]!="OpTypeStruct" or name is None or len(source_members.get(name,()))!=1:
            unresolved+=1;continue
        fields.add(name)
    need(uniform_loads>0 and len(fields)<=uniform_loads,"uniform_load_population")
    return dict(resources=sorted(resources,key=lambda x:x["kind"]),uniform_loads=uniform_loads,
                exact_source_uniform_members=len(fields),unresolved_uniform_loads=unresolved,
                texture_and_sampler_source_name_equal=(image_name==sampler_name) if image_name is not None and sampler_name is not None else None),image_name,sampler_name,sorted(fields)

def numeric_class(saved,owned,name):
    kinds=owned.get(name,())
    if not kinds:return "not_saved"
    if len(kinds)!=1:return "ambiguous_saved_family"
    k=next(iter(kinds))
    if k not in ("float","int","color"):return "saved_other_family"
    key={"float":"m_Floats","int":"m_Ints","color":"m_Colors"}[k]
    data=dict(saved[key]);value=data[name]
    if k=="color":
        if not isinstance(value,dict) or not set("rgba")<=set(value):return "unsupported_saved_value"
        values=[value[c] for c in "rgba"]
    else:values=[value]
    if any(type(v) not in (float,int) for v in values):return "unsupported_saved_value"
    if any(not math.isfinite(v) for v in values):return "saved_numeric_nonfinite"
    return "saved_numeric_all_zero" if all(v==0 for v in values) else "saved_numeric_nonzero"

def material_rows(a,cap,declared,image,sampler,fields):
    import UnityPy
    top=prop.top;root=a.work/"owners/Raft/Raft_Data";pins=top.dep.zip2.manifest(a.checkout)
    selected=cap["selected"];need(len(selected)==3,"material_population")
    rows=[]
    for key,weight in sorted(selected.items()):
        path=root/key[0];pin=pins["Raft_Data/"+key[0]][1:]
        need(top.dep.zip2.fingerprint(path)==pin,"material_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Material","material_class")
        tree=obj.read_typetree(check_read=False)
        resolved,_=top.dep.resolve(key[0],top.dep.typed_pointer(tree["m_Shader"]),{key[0]:[v.path for v in env.file.externals]})
        need(resolved==cap["target"],"material_shader")
        saved=tree["m_SavedProperties"];owned,_,_=prop.families.normalize_private_saved_properties(saved);tex=prop.normalize_texenvs(saved["m_TexEnvs"])
        def slot(name):
            if name is None:return dict(source_symbol_resolved=False,declared_family="unresolved",saved_state="unresolved")
            family=declared.get(name,"not_declared")
            if name not in tex:state="not_saved"
            else:state="saved_null" if tex[name][0][1]==0 else "saved_bound"
            return dict(source_symbol_resolved=True,declared_family=family,saved_state=state)
        counts={}
        for name in fields:
            k=declared.get(name,"not_declared")+":"+numeric_class(saved,owned,name)
            counts[k]=counts.get(k,0)+1
        rows.append(dict(scene_slots=weight[0],all_owner_slots=weight[1],sampled_texture=slot(image),sampler_source_texture=slot(sampler),uniform_member_class_counts=counts))
        need(top.dep.zip2.fingerprint(path)==pin,"material_changed")
    need(sum(r["scene_slots"] for r in rows)==10721 and sum(r["all_owner_slots"] for r in rows)==10724,"material_weights")
    return sorted(rows,key=lambda r:r["scene_slots"])

def actual(a):
    u,h,p=previous();cap={};reports=[];compose=prop.native.compose;audit=prop.audit
    def capture_compose(private):
        shaders,request=compose(private);cap["request"]=request
        return shaders,request
    def capture_audit(args,private,shaders,selected):
        q=audit(args,private,shaders,selected)
        request=cap["request"];route=request["passes"][0]["routes"][0]
        need(not route["projected"],"exact_route")
        manifest=json.loads((private/"original-private-variant-manifest.json").read_text())
        parsed=manifest["original_shader_ParsedForm_full_private"];names=parsed["m_KeywordNames"]
        pairs=[i for i,pair in enumerate(manifest["paired"]) if pair["pass"]==0 and sorted(prop.native.orphan.keywords(pair["fs"],names))==route["keywords"] and sorted(prop.native.orphan.keywords(pair["vs"],names))==route["keywords"]]
        need(len(pairs)==1,"exact_source_pair")
        records=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        record=records[2*pairs[0]+1];need(record["stage"]==0 and record["pass"]==0 and record["subshader"]==0,"source_record")
        state=disc.mesh.vis.state_clone(shaders[1]);fixed=disc.route_zero(state,request)
        need(disc.mesh.sha(fixed)==h["shader_sha256"],"fixed_shader_identity")
        with tempfile.TemporaryDirectory(prefix="gt-route0-source-join-",dir=private) as td:
            binary,dis=disc.compile_shader(fixed,Path(td),"frag","gt_fs_main")
            need(disc.mesh.sha(binary)==h["fragment_sha256"],"fragment_identity")
            g=prov.graph(dis);observed=kill.analyze(dis,g)
            need(observed=={k:v for k,v in h.items() if k not in ("kind","shader_sha256","fragment_sha256")},"exact_kill_replay")
            focus_report,image,sampler,fields=focus(dis,record)
        declared,_=prop.families.declared_property_families(parsed)
        rows=material_rows(args,selected,declared,image,sampler,fields)
        reports.append(dict(focus=focus_report,materials=rows,exact_source_pair=True))
        return q
    with patch.object(prop.native,"compose",side_effect=capture_compose),patch.object(prop,"audit",side_effect=capture_audit):
        q=prop.actual(a)
    need(q==p and len(reports)==1,"exact_property_replay")
    return dict(status="OBSERVED_P05_TOP_ROUTE0_DISCARD_MATERIAL_JOIN",prior_unity_run=49373647199,prior_kill_run=49371626891,prior_property_run=49093056883,route_ordinal=0,exact_prior_property_replay=True,exact_host_kill_replay=True,**reports[0],source_identifiers_published=False,source_payloads_published=False,numeric_values_published=False,source_only=True,actual_runtime_binding_verified=False,actual_discard_execution_verified=False,zero_output_cause_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prop.selftest()
    fixture="""OpName %6 "A"
OpName %12 "samplerA"
OpMemberName %21 0 "B"
%1 = OpTypeFloat 32
%2 = OpTypePointer Input %1
%3 = OpVariable %2 Input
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
%31 = OpLabel
%16 = OpLoad %1 %3
%17 = OpLoad %4 %6
%18 = OpLoad %7 %12
%19 = OpSampledImage %13 %17 %18
%20 = OpImageSampleImplicitLod %1 %19 %16
%29 = OpFOrdLessThan %24 %20 %28
OpBranchConditional %29 %32 %33
%32 = OpLabel
OpKill
%33 = OpLabel
OpReturn
"""
    record=dict(source_texture_sampler_bindings=[dict(kind="t",source_texture_name="A"),dict(kind="s",source_texture_name="A")],source_constant_buffer_layouts=[dict(name="buf",members=[dict(name="B")])])
    q,i,s,f=focus(fixture,record);need(i==s=="A" and f==["B"] and q["uniform_loads"]==q["exact_source_uniform_members"]==1 and q["unresolved_uniform_loads"]==0,"fixture_join")
    q,i,s,f=focus(fixture.replace('OpName %6 "A"','OpName %6 "wrong"'),record);need(i is None and s=="A" and q["texture_and_sampler_source_name_equal"] is None,"fixture_wrong_name")
    q,i,s,f=focus(fixture.replace('OpMemberName %21 0 "B"','OpMemberName %21 0 "wrong"'),record);need(f==[] and q["unresolved_uniform_loads"]==1,"fixture_wrong_member")
    need(numeric_class({"m_Floats":{"x":0}},{"x":{"float"}},"x")=="saved_numeric_all_zero" and numeric_class({"m_Floats":{"x":2}},{"x":{"float"}},"x")=="saved_numeric_nonzero" and numeric_class({},{},"x")=="not_saved","fixture_values")
    print("GT_P05_TOP_ROUTE0_DISCARD_MATERIAL_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-route0-discard-material-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ROUTE0_DISCARD_MATERIAL_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"unity_receipt","unity_scope","kill_receipt","property_receipt","instruction_parse","duplicate_id","direct_kill_population","pointer_root","pointer_alias","unknown_operand","focus_population","resource_record","duplicate_resource_symbol","resource_pointer","sample_type","uniform_pointer","uniform_load_population","material_population","material_pin","material_class","material_shader","material_changed","material_weights","exact_route","exact_source_pair","source_record","fixed_shader_identity","fragment_identity","exact_kill_replay","exact_property_replay","paths"}
        print("GT_P05_TOP_ROUTE0_DISCARD_MATERIAL_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
