"""Private original pass2/3 vs current Android Vulkan hybrid boundary audit.

The managed shared resource evidence identifies these exact original ordinals.
Do not treat the unchanged vendor first12 as recovered original code. This
census compares structure, common serialized names and state, not numeric draws.
"""
import argparse,contextlib,io,json,sys,tempfile
from pathlib import Path
from collections import Counter
from scripts.gt_original_postfx_vendor_topology import SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,manifest,fingerprint,safe
from scripts.gt_original_volumetric_extra_pass import routes,select
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import stage_variants,variant_key
from tools.gt_volumetric_unity.audit import need,read,route_indices,module_records
from tools.gt_volumetric_unity import compiled_reflection as refl
from tools.gt_volumetric_unity import compiled_pass_render_state as state
from tools.gt_volumetric_unity.authored_name_canary import name_table
from tools.gt_volumetric_unity.compiled_serialized_binding_join import serialized_members

MANAGED=Path("clients/GT/sessions/20261212-volumetric-managed-shared-texture-producer-pass-actual-48989869405.json")
HALF=Path("clients/GT/sessions/20261212-volumetric-compiled-linked-half-input-actual-48988981267.json")
BASE=Path("clients/GT/sessions/20261212-volumetric-compiled-linked-raster-ab-actual-48974551101.json")
ORDINALS=(2,3)
STAGES=((1,"progVertex",0),(0,"progFragment",4))
FAMILIES=("ubos","separate_images","separate_samplers","textures","images","ssbos")
FLAGS=dict(private_names_or_payload_exported=False,original_runtime_variant_selected=False,cross_platform_variant_identity_verified=False,
    original_fixed_state_executed=False,numeric_or_visual_equivalence_verified=False,runtime_texture_binding_verified=False,
    resource_contents_verified=False,production=False,game=False,device=False,XAPK=False)

def prior():
    r=json.loads(read(MANAGED,256*1024));h=json.loads(read(HALF,256*1024));b=json.loads(read(BASE,256*1024))
    for a,n in ((r,48989869405),(h,48988981267),(b,48974551101)):
        need(a["run"]==n and a["conclusion"]=="success" and a["artifact_digest_locally_verified"] and a["independent_aggregate_pass"] and a["private_cleanup_pass"],"pass23_prior")
    q=r["observed"]
    need(q["destination_ordinal_counts"]==[int(i==7) for i in range(17)] and q["source_ordinal_counts"]==[int(i in (6,16)) for i in range(17)] and q["destination_order_counts"]==[0,0,0,1] and q["filter_counts"]==[0,0,0,0,1,0],"pass23_managed")
    need(h["observed"]["reference_candidate_exact_total"]==122892 and not h["observed"]["runtime_binding_verified"],"pass23_half")
    return b["observed"]

def texture_map(p,n):
    c=p["m_CommonParameters"];rows=c["m_TextureParams"]
    need(type(rows) is list and len(rows)<=4096,"pass23_texture_rows")
    out={}
    for r in rows:
        key=r["m_NameIndex"];need(type(key) is int and key in n,"pass23_texture_index")
        # A common name/dimension is only serialized metadata, not descriptor identity.
        d=r["m_Dim"];need(type(d) is int,"pass23_texture_dim")
        out.setdefault(n[key],[]).append(d)
    return out

def member_map(p,n):
    q=serialized_members(p,n)
    return {k:[{f:v[f] for f in ("offset","type","dim","array_size","matrix")} for v in rows] for k,rows in q.items()}

def metadata(p,combined=False):
    n=name_table(p["m_NameIndices"])
    v=p["progVertex"];f=p["progFragment"]
    if combined and not stage_variants(f):f=v
    return [dict(textures=texture_map(x,n),members=member_map(x,n)) for x in (v,f)]

def name_join(a,b):
    # All exact unique name joins separated from duplicate or missing rows.
    need(type(a) is type(b) is dict,"pass23_names")
    left=set(a);right=set(b);both=left&right
    unique={n for n in both if len(a[n])==len(b[n])==1}
    return dict(original_names=len(left),candidate_names=len(right),unique_name_matches=len(unique),
      original_only=len(left-right),candidate_only=len(right-left),ambiguous_common_names=len(both-unique),
      unique_shape_equal=sum(a[n][0]==b[n][0] for n in unique),
      original_ambiguous_names=sum(len(v)!=1 for v in a.values()),candidate_ambiguous_names=sum(len(v)!=1 for v in b.values()))

def unique_reflection(q,ref):
    # Structural counts only; SPIRV debug names are not a binding join.
    return dict(inputs=refl.interface_join(q,ref,"inputs"),outputs=refl.interface_join(q,ref,"outputs"),
      resource_family_columns=list(FAMILIES),original_resource_counts=[len(q.get(k,[])) for k in FAMILIES],
      candidate_resource_counts=[len(ref.get(k,[])) for k in FAMILIES],
      resource_family_counts_equal=[len(q.get(k,[]))==len(ref.get(k,[])) for k in FAMILIES])

def source_pass(p,entries,d):
    route,programs,keys,r=routes(p,entries)
    need(len(programs)<=32,"pass23_program_budget")
    translated={};reflections={};counts=[[0]*5 for _ in range(2)]
    for idx,(key,raw) in enumerate(programs.items()):
        stage=key[0];j=0 if stage==1 else 1;t=d/str(idx);t.mkdir(mode=0o700)
        x=translate(raw,stage,t)
        counts[j][0]+=1
        counts[j][1]+=int(x["vulkan11_valid"] is True)
        counts[j][2]+=int(x["hlsl_recovered"] is True)
        counts[j][3]+=int(x["roundtrip_vulkan11_valid"] is True)
        if x["vulkan11_valid"] is True:
            reflections[key]=refl.reflect(t/"original.spv",0 if stage==1 else 4);counts[j][4]+=1
        translated[key]=x["vulkan11_valid"] is True
    paired=0;matched=0
    for key in keys:
        v,f=route[1][key],route[0][key]
        if v in reflections and f in reflections:
            paired+=1;matched+=int(refl.paired(reflections[v],reflections[f])["matched"])
    unique=[]
    for stage in (1,0):
        pkeys=[k for k in programs if k[0]==stage]
        unique.append(reflections.get(pkeys[0]) if len(pkeys)==1 else None)
    return dict(public=dict(**r,translation_columns=["attempted","original_vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid","original_reflection_admitted"],
      translation_counts=counts,paired_routes_both_reflected=paired,reflected_interface_matches=matched),
      private_reflection=unique,metadata=metadata(p),state=state.norm(p["m_State"]))

def source(a):
    prior()
    import UnityPy
    m=manifest(a.zip2);pins={};matches=[];n=0
    for owner,pin in SHADER_OWNERS.items():
        f=a.source/owner;safe(f);need(m.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(f)==pin,"pass23_source_pin")
        pins[f]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(f))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"pass23_population")
                tree=obj.read_typetree(check_read=True)
                if tree["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur":matches.append(tree)
            del env
        need(fingerprint(f)==pin,"pass23_rehash")
    need(n==165 and len(matches)==1 and len(pins)==14,"pass23_identity")
    tree=matches[0];p12=select(tree);passes=tree["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"]
    need(len(passes)==13 and len(metadata(p12)[1]["textures"])==2,"pass23_source_prior")
    tables=[records(s) for p,s in decoded_platforms(tree) if p==4];need(len(tables)==1,"pass23_table")
    a.packet.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="source-pass23-",dir=a.packet) as temp:
        d=Path(temp);out=[]
        for i in ORDINALS:
            p=d/str(i);p.mkdir(mode=0o700)
            out.append(dict(ordinal=i,**source_pass(passes[i],tables[0],p)))
    need(all(fingerprint(f)==pin for f,pin in pins.items()),"pass23_final_rehash")
    with (a.packet/"source-private.json").open("x") as f:
        json.dump(dict(run=a.run,original_shader_objects=n,original_owners_rehashed=len(pins),original_owner_bytes=sum(x[0] for x in pins.values()),passes=out),f,sort_keys=True)
    print("GT_SHARED_PASS23_ORIGINAL_PRIVATE_CAPTURED",flush=True)

def candidate_pass(p,entries,decoder,d):
    need(type(p["m_Type"]) is int and p["m_Type"]==0,"pass23_normal")
    v=p["progVertex"];f=p["progFragment"];combined=not bool(stage_variants(f))
    if combined:f=v
    by_stage=[];cache={};reflects=[]
    for j,(prog,model) in enumerate(((v,0),(f,4))):
        rows=route_indices(prog,entries);variants=stage_variants(prog)
        need(0<len(rows)==len(variants)<=96,"pass23_candidate_route_scope")
        modules={};route={};zero=0;duplicate=0
        for (idx,empty),(bucket,_,meta) in zip(rows,variants,strict=True):
            if idx not in cache:cache[idx]=module_records(entries[idx][1],decoder)
            hits=[raw for models,raw in cache[idx] if model in models]
            need(len(hits)==1,"pass23_candidate_stage_module")
            raw=hits[0];key=(bucket,variant_key(meta))
            if key in route:duplicate+=1
            else:route[key]=raw
            zero+=int(empty)
            if raw not in modules:
                need(len(modules)<16,"pass23_candidate_module_budget")
                path=d/f"{j}-{len(modules)}.spv";path.write_bytes(raw);modules[raw]=refl.reflect(path,model)
        by_stage.append(dict(routes=len(rows),empty_keyword_routes=zero,unique_route_keys=len(route),duplicate_route_keys=duplicate,
                             distinct_modules=len(modules),validated_modules=len(modules),route=route,modules=modules))
        reflects.append(next(iter(modules.values())) if len(modules)==1 else None)
    v,f=by_stage
    keys=set(v["route"])&set(f["route"]);matched=0
    # Duplicate route keys make this representative pairing unadmitted.
    if not v["duplicate_route_keys"] and not f["duplicate_route_keys"]:
        for k in keys:matched+=int(refl.paired(v["modules"][v["route"][k]],f["modules"][f["route"][k]])["matched"])
        admitted=len(keys)
    else:admitted=0
    return dict(public=dict(stage_rows=[{k:x for k,x in r.items() if k not in ("route","modules")} for r in by_stage],
                fragment_combined_serialized_program=combined,common_route_keys=len(keys),admitted_paired_routes=admitted,reflected_interface_matches=matched),
                private_reflection=reflects,metadata=metadata(p,True),state=state.norm(p["m_State"]))

def compare(a,b):
    rows=[]
    for j in range(2):
        x,y=a["private_reflection"][j],b["private_reflection"][j]
        meta=a["metadata"][j];target=b["metadata"][j]
        rows.append(dict(stage=("vertex","fragment")[j],serialized_texture_names=name_join(meta["textures"],target["textures"]),
                         serialized_member_names=name_join(meta["members"],target["members"]),
                         unique_module_comparison_admitted=x is not None and y is not None,
                         unique_module_structural_comparison=unique_reflection(x,y) if x is not None and y is not None else None))
    return dict(original=a["public"],candidate=b["public"],stages=rows,serialized_state=state.compare(a["state"],b["state"]))

def actual(a):
    baseline=prior()
    actual=json.loads(read(a.baseline,256*1024))
    need(actual==baseline,"pass23_exact_pass12_baseline")
    r=json.loads(read(a.packet/"source-private.json",8*1024**2))
    need(r["run"]==a.run and r["original_shader_objects"]==165 and r["original_owners_rehashed"]==14 and [x["ordinal"] for x in r["passes"]]==list(ORDINALS),"pass23_packet")
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(a.bundle)).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    need(list(t["platforms"])==[18],"pass23_platform")
    sub,=t["m_ParsedForm"]["m_SubShaders"];passes=sub["m_Passes"];need(len(passes)==13,"pass23_passes")
    table,=list(decoded_platforms(t));need(table[0]==18,"pass23_table");entries=records(table[1])
    rows=[]
    with tempfile.TemporaryDirectory(prefix="candidate-pass23-",dir=a.packet) as temp:
        for original in r["passes"]:
            i=original["ordinal"];d=Path(temp)/str(i);d.mkdir(mode=0o700)
            b=candidate_pass(passes[i],entries,a.decoder,d)
            rows.append(dict(ordinal=i,**compare(original,b)))
    q=dict(status="OBSERVED_ORIGINAL_VS_ANDROID_COMPILED_SHARED_PASS23_BOUNDARY",prior_managed_run=48989869405,prior_half_run=48988981267,prior_raster_run=48974551101,
           original_owners_rehashed=r["original_owners_rehashed"],original_shader_objects=r["original_shader_objects"],original_owner_bytes=r["original_owner_bytes"],
           original_pass_count=13,candidate_pass_count=13,ordinal12_exact_prior_raster_replayed=True,
           first12_candidate_vendor_derived=True,actual_unity_android_vulkan_candidate=True,rows=rows,**FLAGS)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True,indent=2)
    print("GT_SHARED_PASS23_COMPILED_BOUNDARY_OBSERVED",flush=True)

def calibrate():
    a={"A":[2],"B":[3],"C":[1,2],"D":[4]};b={"A":[2],"B":[4],"C":[1],"E":[5]}
    q=name_join(a,b)
    need(q==dict(original_names=4,candidate_names=4,unique_name_matches=2,original_only=1,candidate_only=1,ambiguous_common_names=1,unique_shape_equal=1,original_ambiguous_names=1,candidate_ambiguous_names=0),"pass23_fixture_join")
    need(name_join({"a":[2]},{"A":[2]})["unique_name_matches"]==0,"pass23_fixture_case")
    need(name_join({"A":[1]},{"A":[1,2]})["ambiguous_common_names"]==1,"pass23_fixture_duplicate")
    r=dict(inputs=[dict(location=0,type="vec2")],outputs=[dict(location=1,type="vec4")],ubos=[{}],separate_images=[{}])
    c=dict(inputs=[dict(location=0,type="vec2")],outputs=[dict(location=1,type="vec3")],ubos=[{}])
    q=unique_reflection(r,c)
    need(q["inputs"]["exact"] and not q["outputs"]["exact"],"pass23_fixture_interface")
    need(q["resource_family_counts_equal"]==[True,False,True,True,True,True],"pass23_fixture_resources")
    p={"m_CommonParameters":{"m_TextureParams":[dict(m_NameIndex=1,m_Dim=2),dict(m_NameIndex=1,m_Dim=2)]}}
    need(texture_map(p,{1:"Fixture"})=={"Fixture":[2,2]},"pass23_fixture_texture")
    rejected=False
    try:texture_map(p,{2:"Fixture"})
    except ValueError:rejected=True
    need(rejected,"pass23_fixture_missing")
    print("GT_SHARED_PASS23_CONTROLS_PASS=7",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--capture-original",action="store_true")
    for k in ("source","zip2","packet","bundle","decoder","baseline","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.selftest:calibrate()
        elif a.capture_original:source(a)
        else:actual(a)
    except Exception as e:
        if a.selftest:raise
        print("GT_SHARED_PASS23_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
