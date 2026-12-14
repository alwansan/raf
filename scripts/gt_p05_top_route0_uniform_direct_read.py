#!/usr/bin/env python3
"""Exact route0 source uniform direct-read diagnostic preflight.
All private source names, generated HLSL and module bytes remain on the runner.
A direct-read fragment is an authored diagnostic, not original execution.
"""
import argparse,contextlib,copy,json,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_color_input_closure as color

need,BASE=color.need,color.BASE
disc=color.old.disc
PROOF=BASE/"p05-top-route0-color-input-closure-actual-49398175458.json"
GPU=BASE/"p05-top-route0-color-binding-actual-49420134797.json"
ENTRY="gt_diag_uniform_read_fs"
SELECTOR="gt_diag_uniform_read_selector"
SELECTOR_BUFFER="GTDiagnosticUniformReadSelector"

def previous():
    color.previous()
    r=json.loads(PROOF.read_text());g=json.loads(GPU.read_text());q=r["observed"];v=g["observed"]
    need(r["run"]==49398175458 and r["head"]=="89e3b0f83fa8e20f1f8f4b3a2387f4514a58fc20" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"color_receipt")
    need(g["run"]==49420134797 and g["head"]=="d87f91fcc161da3422c2c5cf98e84c63f396989f" and g["conclusion"]=="failure" and g["actual_observed"] and g["independent_aggregate_pass"] and g["cleanup_pass"] and g["artifact_api_and_upload_log_digest_agree"] and g["storage_gate_pass"] and g["authored_gpu_witness_pass"] and not g["raw_getcolor_gate_pass"] and not g["strict_binding_gate_pass"],"gpu_receipt")
    need(v["all_source_color_storage_exact"] and v["all_source_gpu_witnesses_pass"] and not v["all_source_binding_witnesses_pass"] and not v["all_source_color_api_raw_exact"] and v["exact_float_targets_created"]==24 and v["source_rgba_component_comparisons"]==786432 and all(x["source_color_gpu"]["matched"] and x["rgba"]["direct_within_tolerance"] for x in v["rows"]),"gpu_scope")
    need(q["exact_prior_source_replay"] and q["exact_color_graph_replay"] and q["uniform_loads"]==105 and len(q["fields"])==21 and not q["unresolved_uniform_load_counts"],"source_scope")
    return q

def role(rows,i):
    rs=[m["uniform_fields"][i] for m in rows]
    need(all(f["field_ordinal"]==i for f in rs),"field_ordinal")
    if all(f["declared_family"]=="color" and f["saved_numeric_class"]=="saved_numeric_nonzero" for f in rs):
        return "saved_color_control"
    if all(f["saved_numeric_class"]=="not_saved" and f["texture_name_relation"]=="sampled_texture_scale_offset" for f in rs):
        return "source_texture_st_control"
    need(all(f["saved_numeric_class"]=="not_saved" and f["texture_name_relation"]=="no_saved_texture_name_relation" for f in rs),"unadmitted_field_role")
    return "unsaved_source_field"

def cases(trace,record,prior):
    fields=trace["fields"];members={}
    for b in record["source_constant_buffer_layouts"]:
        for m in b["members"]:members.setdefault(m["name"],[]).append(m)
    out=[]
    for f in fields:
        n=f["name"];i=f["ordinal"];shape=f["shape"]
        need(isinstance(n,str) and re.fullmatch(r"[A-Za-z_]\w*",n) and len(members.get(n,[]))==1,"field_name")
        m=members[n][0];t=m["type"]
        need(type(t) is int and t in (0,1) and shape["array_size"]==0,"field_type")
        cls=role(prior["materials"],i)
        if shape["matrix"]:
            need(t==0 and (shape["rows"],shape["columns"])==(4,4),"matrix_shape")
            slices=[(r,4,"float4("+",".join(n+"[%d][%d]"%(r,k) for k in range(4))+")") for r in range(4)]
            declaration="column_major float4x4"
        else:
            w=shape["columns"];need(shape["rows"]==1 and w in (3,4),"vector_shape")
            declaration=("float" if t==0 else "uint")+str(w)
            value=n if t==0 else "asfloat("+n+")"
            slices=[(0,w,value if w==4 else "float4("+value+",0.0)")]
        for row,width,expr in slices:
            out.append(dict(ordinal=len(out),field_ordinal=i,row=row,width=width,role=cls,source_type="float" if t==0 else "uint_raw_bits",name=n,declaration=declaration,expression=expr))
    need(len(fields)==21 and len(out)==24 and len({x["name"] for x in out})==21,"case_population")
    need(sum(x["role"]=="saved_color_control" for x in out)==1 and sum(x["role"]=="source_texture_st_control" for x in out)==1 and sum(x["role"]=="unsaved_source_field" for x in out)==22,"case_roles")
    return out

def wrapper(raw,rows,combined=False):
    text=raw.decode("utf-8");block=disc.mesh.block0(text);body=block.group()
    need(body.count("#pragma fragment gt_fs_main")==1 and body.endswith("\nENDHLSL") and ENTRY not in text and SELECTOR not in text and SELECTOR_BUFFER not in text,"wrapper_source")
    for x in rows:
        n,d=x["name"],x["declaration"]
        pat=r"(?m)^\s*"+re.escape(d)+r"\s+"+re.escape(n)+r"\s*(?::\s*packoffset\([^;\n]+\))?\s*;"
        need(len(re.findall(pat,body))==1,"exact_source_declaration")
    sig="float4 "+ENTRY+"(gt_fs_SPIRV_Cross_Input gt_diag_input) : SV_Target0 {\n"
    if combined:
        need(len(rows)==24,"combined_population")
        addition="cbuffer "+SELECTOR_BUFFER+" { uint "+SELECTOR+"; };\n"+sig+"    float4 gt_diag_value;\n    switch ("+SELECTOR+") {\n"
        addition+="".join("    case %du: gt_diag_value = %s; break;\n"%(x["ordinal"],x["expression"]) for x in rows)
        addition+="    default: gt_diag_value = float4(-9.0,-9.0,-9.0,-9.0); break;\n    }\n    return gt_diag_value;\n}\n"
    else:
        need(len(rows)==1,"single_population")
        addition=sig+"    return "+rows[0]["expression"]+";\n}\n"
    changed=body.replace("#pragma fragment gt_fs_main","#pragma fragment "+ENTRY,1)
    changed=changed[:-len("ENDHLSL")]+addition+"ENDHLSL"
    need(changed.replace(addition,"",1).replace("#pragma fragment "+ENTRY,"#pragma fragment gt_fs_main",1)==body,"wrapper_reverse")
    return disc.replace_block(text,block,changed,"Hidden/GT/P05Route0UniformRead"+("All" if combined else "%02d"%rows[0]["ordinal"]))

def uniform_load_names(dis):
    """Independent load-root/member lookup; includes selector control loads."""
    defs={};variables={};members={};constants={};loads=[]
    for line in dis.splitlines():
        line=line.strip()
        if not line or line.startswith(";"):continue
        m=color.prov.LINE.fullmatch(line);need(m is not None,"uniform_instruction")
        ident,op,raw=m.groups();raw=raw or "";args=color.prov.ID.findall(raw)
        if ident:defs[ident]=(op,args)
        if op=="OpVariable":variables[ident]=raw.split()[1]
        elif op=="OpMemberName":
            p=re.fullmatch(r'(%\d+)\s+(\d+)\s+"([^"\\]*)"',raw)
            if p:members[p[1],int(p[2])]=p[3]
        elif op=="OpConstant":
            p=re.fullmatch(r'%\d+\s+(\d+)',raw)
            if p:constants[ident]=int(p[1])
        elif op=="OpLoad":loads.append(args[1])
    names=[]
    for ptr in loads:
        chain=[];seen=set()
        while ptr not in variables:
            need(ptr in defs and ptr not in seen,"uniform_pointer_root");seen.add(ptr)
            op,a=defs[ptr]
            need(op in ("OpAccessChain","OpInBoundsAccessChain","OpCopyObject") and len(a)>=2,"uniform_pointer_alias")
            if op!="OpCopyObject":chain[0:0]=a[2:]
            ptr=a[1]
        if variables[ptr]!="Uniform":continue
        p=defs[defs[ptr][1][0]]
        need(p[0]=="OpTypePointer" and len(p[1])==1 and chain and chain[0] in constants,"uniform_member_path")
        n=members.get((p[1][0],constants[chain[0]]));need(n is not None,"uniform_member_name")
        names.append(n)
    return names

def combined_observation(vertex_equal,fragment_distinct,names,original_names,census):
    # A combined selector is optional convenience, not a prerequisite for the
    # independently compiled, single-member diagnostic variants.
    observed=set(names);expected=set(original_names)|{SELECTOR}
    q=dict(combined_original_vertex_equal=vertex_equal,combined_fragment_distinct=fragment_distinct,
           combined_exact_original_member_load_count=len(observed&set(original_names)),
           combined_missing_original_member_count=len(set(original_names)-observed),
           combined_unexpected_member_count=len(observed-expected),
           combined_selector_load_count=names.count(SELECTOR),combined_total_uniform_loads=len(names),
           combined_kill_count=census["kill"],combined_termination_count=census["termination"],
           combined_image_sample_count=census["image_samples"],combined_vulkan11_valid=True)
    q["combined_host_guard_pass"]=bool(vertex_equal and fragment_distinct and observed==expected and
        census["kill"]==census["termination"]==census["image_samples"]==0)
    return q

def actual(a):
    expected=previous();traces=[];fixed=[];original_trace=color.trace;original_route=disc.route_zero
    h=color.old.kill.previous()["rows"][0]
    def capture_trace(dis,record):
        q=original_trace(dis,record);need(not traces,"trace_capture")
        traces.append((copy.deepcopy(q),copy.deepcopy(record)));return q
    def capture_route(state,request):
        q=original_route(state,request)
        if disc.mesh.sha(q)==h["shader_sha256"]:
            need(not fixed or fixed[0]==q,"route_capture")
            if not fixed:fixed.append(q)
        return q
    with patch.object(color,"trace",side_effect=capture_trace),patch.object(disc,"route_zero",side_effect=capture_route):
        q=color.actual(a)
    need(q==expected and len(traces)==len(fixed)==1,"exact_prior_replay")
    trace,record=traces[0];rows=cases(trace,record,expected);raw=fixed[0];results=[]
    with tempfile.TemporaryDirectory(prefix="gt-uniform-direct-",dir=a.out.parent) as td:
        root=Path(td)
        v0,_=disc.compile_shader(raw,root,"vert","gt_vs_main")
        f0,_=disc.compile_shader(raw,root,"frag","gt_fs_main")
        need(disc.mesh.sha(f0)==h["fragment_sha256"],"original_module")
        for x in rows:
            variant=wrapper(raw,[x]);v,_=disc.compile_shader(variant,root,"vert","gt_vs_main")
            f,d=disc.compile_shader(variant,root,"frag",ENTRY)
            t=original_trace(d,record);names=uniform_load_names(d)
            need(v==v0 and f!=f0 and set(names)=={x["name"]} and names and {y["name"] for y in t["fields"]}=={x["name"]} and not t["resources"] and not t["sample_rows"] and not t["unresolved_uniform_load_counts"],"direct_read_host")
            c=disc.frag.census(d)
            need(c["kill"]==c["termination"]==c["image_samples"]==0,"direct_read_fragment")
            results.append({k:x[k] for k in ("ordinal","field_ordinal","row","width","role","source_type")}|dict(original_vertex_equal=True,exact_single_source_member_load=True,uniform_loads=len(names),vulkan11_valid=True))
        combined=wrapper(raw,rows,True)
        v,_=disc.compile_shader(combined,root,"vert","gt_vs_main");f,d=disc.compile_shader(combined,root,"frag",ENTRY)
        names=uniform_load_names(d);original_names={x["name"] for x in rows}
        c=disc.frag.census(d)
        combined_result=combined_observation(v==v0,f!=f0,names,original_names,c)
    return dict(status="OBSERVED_P05_ROUTE0_UNIFORM_DIRECT_READ_PREFLIGHT",prior_color_input_run=49398175458,prior_gpu_witness_run=49420134797,
                prior_gpu_witness_pass_raw_api_gate_fail=True,exact_prior_source_replay=True,source_fields=21,unsaved_source_fields=19,
                source_color_st_control_fields=2,source_field_read_slices=24,unsaved_field_read_slices=22,rows=results,
                all_single_direct_reads_exact=True,all_original_vertex_modules_equal=True,single_read_preflight_pass=True,
                **combined_result,combined_read_admitted=combined_result["combined_host_guard_pass"],
                planned_unity_strategy="single_wrapper_per_slice",combined_required_for_single_read_admission=False,original_fragment_replaced_for_diagnostic=True,
                actual_engine_values_observed=False,actual_original_runtime_binding_verified=False,source_identifiers_published=False,
                source_payloads_published=False,numeric_values_published=False,source_only=True,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();color.selftest()
    # Synthetic member identities and row slicing. No source symbols in fixtures.
    shape=dict(rows=1,columns=4,array_size=0,matrix=False)
    m=dict(ordinal=0,name="FIXTURE",shape=shape)
    need(role([dict(uniform_fields=[dict(field_ordinal=0,declared_family="color",saved_numeric_class="saved_numeric_nonzero",texture_name_relation="no_saved_texture_name_relation")])],0)=="saved_color_control","role_fixture")
    d="""OpMemberName %2 0 "FIXTURE"
%1 = OpTypeFloat 32
%2 = OpTypeStruct %1
%3 = OpTypePointer Uniform %2
%4 = OpVariable %3 Uniform
%5 = OpTypeInt 32 0
%6 = OpConstant %5 0
%7 = OpTypePointer Uniform %1
%8 = OpAccessChain %7 %4 %6
%9 = OpLoad %1 %8
"""
    need(uniform_load_names(d)==["FIXTURE"],"load_fixture")
    try:uniform_load_names(d.replace('OpMemberName %2 0 "FIXTURE"',''))
    except ValueError:pass
    else:raise AssertionError("missing uniform member admitted")
    c=dict(kill=0,termination=0,image_samples=0)
    good=combined_observation(True,True,["A","B",SELECTOR],{"A","B"},c)
    need(good["combined_host_guard_pass"] and good["combined_exact_original_member_load_count"]==2,"combined_positive")
    bad=combined_observation(True,True,["A","PRIVATE_UNEXPECTED",SELECTOR],{"A","B"},c)
    need(not bad["combined_host_guard_pass"] and bad["combined_missing_original_member_count"]==1 and bad["combined_unexpected_member_count"]==1 and "PRIVATE_UNEXPECTED" not in json.dumps(bad),"combined_negative")
    need(not combined_observation(False,True,["A","B",SELECTOR],{"A","B"},c)["combined_host_guard_pass"],"combined_vertex_negative")
    need(not combined_observation(True,True,["A","B"],{"A","B"},c)["combined_host_guard_pass"],"combined_selector_negative")
    need(not combined_observation(True,True,["A","B",SELECTOR],{"A","B"},dict(c,kill=1))["combined_host_guard_pass"],"combined_kill_negative")
    print("GT_P05_ROUTE0_UNIFORM_DIRECT_READ_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-route0-uniform-direct-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ROUTE0_UNIFORM_DIRECT_READ_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"color_receipt","gpu_receipt","gpu_scope","source_scope","field_ordinal","unadmitted_field_role","field_name","field_type","matrix_shape","vector_shape","case_population","case_roles","wrapper_source","exact_source_declaration","combined_population","single_population","wrapper_reverse","uniform_instruction","uniform_pointer_root","uniform_pointer_alias","uniform_member_path","uniform_member_name","trace_capture","route_capture","exact_prior_replay","original_module","direct_read_host","direct_read_fragment","combined_host_guard","paths","tool_exit"}
        print("GT_P05_ROUTE0_UNIFORM_DIRECT_READ_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
