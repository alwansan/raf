#!/usr/bin/env python3
"""Static host vertex/fragment linkage after alpha-order audit.

Same exact prior source contract replay. Compare only numeric location and
type signatures; no claim about Unity runtime varying assignment or pixels.
"""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from scripts import gt_p05_top_fragment_alpha_order as prior
from scripts import gt_p05_top_fragment_output_contract as contract
need=contract.need
frag=contract.frag
FIELDS=prior.FIELDS
PROOF=contract.BASE/"p05-top-fragment-alpha-order-actual-49179224894.json"

def previous():
    p=prior.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49179224894 and r["head"]=="dd46109324aae9b9626f824a4bdbe7193c68536c" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"order_receipt")
    need(q["exact_alpha_source_replay"] and q["source_routes"]==len(q["rows"])==16 and q["conditional_proof_counts"]=={k:16 for k in prior.CANDIDATES},"order_scope")
    return q

def interface(text,model,storage):
    defs={};dec={};members={};ep=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$',line)
        if not m:continue
        x,op,tail=m.groups();a=(tail or "").split()
        if x:
            need(x not in defs,"duplicate_result");defs[x]=(op,a)
        if op=="OpEntryPoint":
            m=re.match(r'^(\w+)\s+(%\d+)\s+"[^"]*"(?:\s+(.*))?$',tail or "")
            need(m is not None and m[1]==model,"entry_model");ep.append((m[3] or "").split())
        elif op=="OpDecorate" and len(a)>=2:
            if a[1] in ("Location","Component","Index","BuiltIn","Flat","NoPerspective","Centroid","Sample","Patch"):
                d=dec.setdefault(a[0],{});need(a[1] not in d,"duplicate_decoration");d[a[1]]=a[2:]
        elif op=="OpMemberDecorate" and len(a)>=3:
            members.setdefault(a[0],set()).add(a[2])
    need(len(ep)==1 and len(ep[0])==len(set(ep[0])),"entry_model")
    def scalar(t):
        op,a=defs.get(t,("",[]))
        if op=="OpTypeFloat" and len(a)==1 and a[0].isdigit():return ("float",int(a[0]),1)
        if op=="OpTypeInt" and len(a)==2 and a[0].isdigit() and a[1] in ("0","1"):return ("signed" if a[1]=="1" else "unsigned",int(a[0]),1)
        if op=="OpTypeBool" and not a:return ("bool",1,1)
        return None
    def shape(t):
        op,a=defs.get(t,("",[]));s=scalar(t)
        if s:return s
        if op=="OpTypeVector" and len(a)==2 and a[1].isdigit():
            s=scalar(a[0])
            if s and 2<=int(a[1])<=4:return (s[0],s[1],int(a[1]))
        return None
    def number(d,key,default):
        a=d.get(key,[str(default)])
        return int(a[0]) if len(a)==1 and a[0].isdigit() and 0<=int(a[0])<65536 else None
    rows={};builtin=0;unresolved=0;duplicates=0;population=0;builtin_kinds=Counter()
    for x in ep[0]:
        op,a=defs.get(x,("",[]))
        if op!="OpVariable" or len(a)<2 or a[1]!=storage:continue
        population+=1
        po,pa=defs.get(a[0],("",[]));d=dec.get(x,{})
        if po!="OpTypePointer" or len(pa)!=2 or pa[0]!=storage:unresolved+=1;continue
        t=pa[1]
        if "BuiltIn" in d:
            builtin+=1
            k=d["BuiltIn"][0] if len(d["BuiltIn"])==1 and d["BuiltIn"][0] in ("Position","FragCoord","FrontFacing","PointSize","PointCoord","PrimitiveId","SampleId","SamplePosition","SampleMask","ClipDistance","CullDistance","Layer","ViewportIndex","VertexIndex","InstanceIndex","ViewIndex","HelperInvocation") else "other"
            builtin_kinds[k]+=1
            continue
        # Do not silently resolve aggregate/member-decorated blocks.
        if t in members or "Location" not in d:unresolved+=1;continue
        l=number(d,"Location",0);c=number(d,"Component",0);i=number(d,"Index",0);s=shape(t)
        if None in (l,c,i) or s is None or c>=4 or s[1]!=32 or c+s[2]>4:
            unresolved+=1;continue
        key=(l,c,i)
        if key in rows:duplicates+=1;continue
        rows[key]=(s,tuple(sorted(k for k in ("Flat","NoPerspective","Centroid","Sample","Patch") if k in d)))
    # Detect overlapping component spans even if starting locations differ.
    slots=set();overlap=0
    for (l,c,i),(s,_) in rows.items():
        for j in range(c,c+s[2]):
            k=(l,j,i)
            if k in slots:overlap+=1
            slots.add(k)
    return rows,dict(interface_variables=population,user_locations=len(rows),builtins=builtin,builtin_kinds=dict(builtin_kinds),unresolved=unresolved,duplicate_keys=duplicates,overlapping_components=overlap)

def comparison(v,f):
    a,va=v;b,fb=f
    common=set(a)&set(b)
    return dict(vertex=va,fragment=fb,common_locations=len(common),missing_vertex_locations=len(set(b)-set(a)),unused_vertex_locations=len(set(a)-set(b)),shape_mismatches=sum(a[k][0]!=b[k][0] for k in common),interpolation_decoration_differences=sum(a[k][1]!=b[k][1] for k in common),all_decoded_fragment_locations_type_match=not(set(b)-set(a)) and all(a[k][0]==b[k][0] for k in common),complete_scalar_vector_contract=all(z["unresolved"]==z["duplicate_keys"]==z["overlapping_components"]==0 for z in (va,fb)))

def actual(a):
    previous();expected=prior.alpha.trace.previous();orig=contract.contract
    def audited(text):
        q=orig(text);r,summary=interface(text,"Fragment","Input")
        # Keys remain private in memory; only count reports are emitted.
        q["_input_rows"]=r;q["_input_summary"]=summary
        return q
    with patch.object(contract,"contract",side_effect=audited):q=contract.actual(a)
    inp=[]
    for r in q["rows"]:
        x={}
        for k in FIELDS:
            c=r[k];x[k]=(c["_input_rows"],c["_input_summary"]);r[k]={n:v for n,v in c.items() if n not in ("_input_rows","_input_summary")}
        inp.append(x)
    need(q==expected,"exact_output_contract_replay")
    native=contract.native
    raw=(a.project/"Assets/GTNative1.shader").read_bytes()
    req=json.loads((a.project/"GTNativeRequests.json").read_text());routes=req["passes"][0]["routes"]
    need(len(routes)==16 and sum(r["projected"] for r in routes)==8,"route_population")
    state=contract.discard.vis.state_clone(raw);bypass=contract.discard.bypass(state);marker=contract.discard.split.vertex_marker(state)
    rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-vertex-interface-",dir=a.work) as td:
        root=Path(td);src=root/"route.hlsl";out=root/"route.spv"
        for i,route in enumerate(routes):
            vr={}
            for k,shader in (("named_combined_host",raw),("discard_bypass_host",bypass),("visible_marker_host",marker)):
                blocks=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",shader.decode("utf-8"))
                need(len(blocks)==3,"candidate_blocks")
                src.write_text(re.sub(r"(?m)^#pragma [^\n]*\n","",blocks[0]));out.unlink(missing_ok=True)
                frag.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","vert","-e","gt_vs_main","-DSHADER_STAGE_VERTEX=1",*[f"-D{k}=1" for k in route["keywords"]],"-o",str(out),str(src)])
                frag.run(["spirv-val","--target-env","vulkan1.1",str(out)])
                vr[k]=interface(frag.run(["spirv-dis","--raw-id",str(out)]).decode("utf-8"),"Vertex","Output")
            x=inp[i];r=dict(route_ordinal=i,projected=route["projected"],fragment_input_populations={k:x[k][1] for k in FIELDS},host_pairs={k:comparison(vr[k],x[k]) for k in vr})
            r["host_vertex_interfaces_equal"]=all(vr[k]==vr["named_combined_host"] for k in vr)
            r["named_bypass_fragment_interfaces_equal"]=x["named_combined_host"]==x["discard_bypass_host"]
            r["original_roundtrip_fragment_interfaces_equal"]=x["original_translated"]==x["raw_hlsl_roundtrip"]
            rows.append(r)
    return dict(status="OBSERVED_P05_TOP_STAGE_INTERFACE",prior_alpha_order_run=49179224894,exact_output_contract_replay=True,source_routes=16,rows=rows,static_only=True,host_compiler_only=True,unity_runtime_varying_mapping_verified=False,rgb_value_equivalence_verified=False,actual_fragment_execution_verified=False,original_runtime_cause_verified=False,selected_runtime_route_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();contract.selftest()
    base='\n'.join(['OpEntryPoint Vertex %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output'])
    v=interface(base,"Vertex","Output")
    f=interface(base.replace("Vertex","Fragment").replace("Output","Input"),"Fragment","Input")
    q=comparison(v,f);need(q["all_decoded_fragment_locations_type_match"] and q["complete_scalar_vector_contract"] and q["common_locations"]==1,"positive_fixture")
    for bad in (base.replace("Vertex","Fragment").replace("Output","Input").replace("Location 0","Location 1"),base.replace("Vertex","Fragment").replace("Output","Input").replace("Vector %2 4","Vector %2 3")):
        need(not comparison(v,interface(bad,"Fragment","Input"))["all_decoded_fragment_locations_type_match"],"negative_fixture")
    unknown=interface(base.replace("OpDecorate %5 Location 0",""),"Vertex","Output")
    need(unknown[1]["unresolved"]==1 and not comparison(unknown,f)["complete_scalar_vector_contract"],"unknown_fixture")
    print("GT_P05_TOP_STAGE_INTERFACE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-stage-interface-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_STAGE_INTERFACE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"order_receipt","order_scope","duplicate_result","duplicate_decoration","entry_model","exact_output_contract_replay","route_population","candidate_blocks","paths","tool_exit"}
        print("GT_P05_TOP_STAGE_INTERFACE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
