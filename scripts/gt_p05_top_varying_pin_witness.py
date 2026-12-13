#!/usr/bin/env python3
"""Source-authenticated varying pin A/B witness, host SPIR-V only.

Replay prior complete stage-interface result. Compare original translated,
raw roundtrip, Unity-shaped unpinned HLSL, and a host-only pinned candidate
with exactly the same source bodies. Never publish private locations or names.
"""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_stage_interface as prior
need=prior.need
native=prior.contract.native
frag=prior.frag
PROOF=prior.contract.BASE/"p05-top-stage-interface-actual-49180302208.json"
ARMS=("original_translated","raw_roundtrip","unity_shaped_unpinned","host_pinned")

def previous():
    prior.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49180302208 and r["head"]=="e7fb5503b7a590448a5bc0ee6e411658cd4d6dab" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["status"]=="OBSERVED_P05_TOP_STAGE_INTERFACE" and q["exact_output_contract_replay"] and len(q["rows"])==q["source_routes"]==16,"prior_scope")
    affected=[]
    for r in q["rows"]:
        x=r["host_pairs"]["named_combined_host"]
        need(x==r["host_pairs"]["discard_bypass_host"] and x["complete_scalar_vector_contract"] and x["missing_vertex_locations"]==0 and r["host_vertex_interfaces_equal"] and r["named_bypass_fragment_interfaces_equal"],"prior_interface")
        if x["shape_mismatches"]:
            need(x["shape_mismatches"]==x["interpolation_decoration_differences"]==1,"prior_mismatch")
            affected.append((r["route_ordinal"],r["projected"]))
        else:need(x["interpolation_decoration_differences"]==0,"prior_mismatch")
    need(affected==[(2,False),(5,True)],"prior_mismatch")
    return q

def read(path,model,storage):
    need(path.is_file() and 0<path.stat().st_size<=16*1024*1024,"module_extent")
    frag.run(["spirv-val","--target-env","vulkan1.1",str(path)])
    return prior.interface(frag.run(["spirv-dis","--raw-id",str(path)]).decode("utf-8"),model,storage)

def summarize(v,f):
    q=prior.comparison(v,f)
    a,b=v[0],f[0]
    q["anonymous_shape_mismatches"]=[dict(vertex=list(a[k][0]),fragment=list(b[k][0]),interpolation_differs=a[k][1]!=b[k][1]) for k in sorted(set(a)&set(b)) if a[k][0]!=b[k][0]]
    return q

def compile_pair(code,keywords,root):
    src=root/"route.hlsl";out=root/"route.spv"
    src.write_text(code)
    pair=[]
    for suffix,macro,entry,model,storage in (("vert","VERTEX","gt_vs_main","Vertex","Output"),("frag","FRAGMENT","gt_fs_main","Fragment","Input")):
        out.unlink(missing_ok=True)
        frag.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entry,f"-DSHADER_STAGE_{macro}=1",*[f"-D{k}=1" for k in keywords],"-o",str(out),str(src)])
        pair.append(read(out,model,storage))
    return pair

def actual(a):
    expected=previous();saved=[];compose=native.compose;strip=native.sl.unity_varying_semantics
    def capture(private):
        shaders,req=compose(private)
        m=json.loads((private/"original-private-variant-manifest.json").read_text())
        names=m["original_shader_ParsedForm_full_private"]["m_KeywordNames"];pairs=m["paired"];orphans=m["unpaired"]
        records=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(pairs)==21 and len(orphans)==8 and len(records)==50,"population")
        mapping={}
        def add(v,f,vi,fi,projected):
            k=tuple(sorted(native.orphan.keywords(v,names)))
            need(k not in mapping and records[vi]["pass"]==records[fi]["pass"]==0,"route_identity")
            mapping[k]=(v,f,vi,fi,projected)
        for i,p in enumerate(pairs):
            if p["pass"]==0:add(p["vs"],p["fs"],2*i,2*i+1,False)
        for i,o in enumerate(orphans):
            z=native.orphan.projection(o,pairs,names);p=z["candidate"]
            need(z["kind"]=="unique_one_bit_subset" and p is not None and p["pass"]==o["pass"]==0,"projection")
            j=next(j for j,x in enumerate(pairs) if x is p)
            add(o["variant"],p["fs"],42+i,2*j+1,True)
        routes=req["passes"][0]["routes"]
        need(len(mapping)==len(routes)==16 and set(mapping)=={tuple(r["keywords"]) for r in routes},"route_population")
        blocks=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",shaders[1].decode("utf-8"))
        need(len(blocks)==3,"layout")
        full=re.sub(r"(?m)^#pragma [^\n]*\n","",blocks[0]);rows=[];cache={}
        with tempfile.TemporaryDirectory(prefix="gt-varying-pin-",dir=private) as td:
            root=Path(td)
            for i,r in enumerate(routes):
                v,f,vi,fi,projected=mapping[tuple(r["keywords"])]
                need(projected==r["projected"],"route_identity")
                refs=[v["program_ref"],f["program_ref"]]
                need(all(re.fullmatch(r"program-\d{3}",x) for x in refs),"program_identity")
                arms={}
                for label,name in (("original_translated","original.spv"),("raw_roundtrip","roundtrip.spv")):
                    items=[]
                    for ref,model,storage in zip(refs,("Vertex","Fragment"),("Output","Input"),strict=True):
                        key=(ref,name,model,storage)
                        if key not in cache:cache[key]=read(private/ref/name,model,storage)
                        items.append(cache[key])
                    arms[label]=items
                unpinned=native.route_body(private,records,v,f,vi,fi)
                with patch.object(native.sl,"unity_varying_semantics",side_effect=lambda text:text):
                    pinned=native.route_body(private,records,v,f,vi,fi)
                need(pinned!=unpinned and strip(pinned)==unpinned and "[[vk::location" in pinned and "[[vk::location" not in unpinned and unpinned in full,"attribute_only")
                arms["unity_shaped_unpinned"]=compile_pair(full,r["keywords"],root)
                arms["host_pinned"]=compile_pair(pinned,r["keywords"],root)
                comparisons={k:summarize(*arms[k]) for k in ARMS}
                check=dict(comparisons["unity_shaped_unpinned"]);check.pop("anonymous_shape_mismatches")
                need(check==expected["rows"][i]["host_pairs"]["named_combined_host"],"exact_unpinned_replay")
                rows.append(dict(route_ordinal=i,projected=projected,attribute_only_source_delta=True,comparisons=comparisons,original_to_pinned_vertex_signature_equal=arms["original_translated"][0]==arms["host_pinned"][0],original_to_pinned_fragment_signature_equal=arms["original_translated"][1]==arms["host_pinned"][1],host_pin_type_match_restored=not check["all_decoded_fragment_locations_type_match"] and comparisons["host_pinned"]["all_decoded_fragment_locations_type_match"] and comparisons["host_pinned"]["complete_scalar_vector_contract"]))
        saved.append(rows)
        return shaders,req
    with patch.object(native,"compose",side_effect=capture):q=prior.actual(a)
    need(q==expected and len(saved)==1 and len(saved[0])==16,"exact_prior_interface_replay")
    rows=saved[0]
    return dict(status="OBSERVED_P05_TOP_VARYING_PIN_WITNESS",prior_interface_run=49180302208,exact_prior_interface_replay=True,source_routes=16,rows=rows,prior_mismatch_routes=2,host_pin_type_match_restored_routes=sum(r["host_pin_type_match_restored"] for r in rows),attribute_only_source_delta_all=True,host_only=True,unity_attribute_compatibility_verified=False,unity_runtime_varying_mapping_verified=False,original_runtime_cause_verified=False,selected_runtime_route_verified=False,rgb_value_equivalence_verified=False,actual_visibility_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prior.selftest()
    a='\n'.join(['OpEntryPoint Vertex %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output'])
    v=prior.interface(a,"Vertex","Output")
    f=prior.interface(a.replace("Vertex","Fragment").replace("Output","Input").replace("Vector %2 4","Vector %2 3"),"Fragment","Input")
    q=summarize(v,f);need(q["shape_mismatches"]==1 and q["anonymous_shape_mismatches"]==[dict(vertex=["float",32,4],fragment=["float",32,3],interpolation_differs=False)],"fixture")
    good=prior.interface(a.replace("Vertex","Fragment").replace("Output","Input"),"Fragment","Input")
    need(summarize(v,good)["anonymous_shape_mismatches"]==[],"fixture")
    sample="    [[vk::location(2)]] float4 v2 : TEXCOORD2;"
    need(native.sl.unity_varying_semantics(sample)=="    float4 v2 : TEXCOORD2;","strip_fixture")
    try:native.sl.unity_varying_semantics(sample.replace("location(2)","location(3)"))
    except ValueError:pass
    else:raise AssertionError("wrong location admitted")
    print("GT_P05_TOP_VARYING_PIN_WITNESS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-varying-pin-witness-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_VARYING_PIN_WITNESS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","prior_interface","prior_mismatch","module_extent","population","route_identity","projection","route_population","layout","program_identity","attribute_only","exact_unpinned_replay","exact_prior_interface_replay","tool_exit","paths"}
        print("GT_P05_TOP_VARYING_PIN_WITNESS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
