"""Private live Vulkan draw observer for the proved Fire34 UV nonresponse.

Capture exact shader-module bytes and static vertex input descriptions from
actual direct draw recording, correlated with guarded same-export readback.
A standalone authored Vulkan canary must prove the observer before any
original source checkout. No original module, layout number, buffer offset,
entry name, pixel, or compiler diagnostic is exported.
"""
import argparse,hashlib,json,os,re
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_stream_response import audit as stream
from tools.gt_fire34_sample_inputs import audit as sample
from tools.gt_fire34_live_input_replay import audit as live
from tools.gt_fire34_reemit_unity import audit as prior
from tools.gt_fire34_compiled_bundle import numeric_compare as compiled,interface_link
from tools.gt_fire34_interstage_repair import semantic
from tools.gt_fire34_vertex_abi.audit import fields
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_dynamic_numeric import audit as dyn
from tools.gt_fire34_fragment_inputs import audit as inputs
from tools.gt_fire34_sample_cause import audit as cause
from tools.gt_fire34_raster_split import audit as split
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same

need=n.need
STATUS="OBSERVED_FIRE34_LIVE_VULKAN_DRAW_PIPELINE"
PREFLIGHT="OBSERVED_AUTHORED_VULKAN_DRAW_OBSERVER_PREFLIGHT"
STAGED="FIRE34_PRIVATE_LIVE_PIPELINE_STAGED"
TRANSFERRED="FIRE34_PRIVATE_LIVE_PIPELINE_TRANSFERRED"
FALSE=dict(stream.FALSE,original_editor_bound_pipeline_binary_verified=False,
           original_vertex_runtime_binding_verified=False,
           original_pipeline_capture_equivalence_verified=False,
           actual_descriptor_binding_verified=False,
           live_draw_capture_cause_verified=False)
NAMES=stream.NAMES
MODES=stream.MODES
STIM=("base","uv_x","uv_y","restore")
PROPS=stream.PROPS
LIMIT=stream.LIMIT
MAX_MODULE=2*1024*1024
RECORD_KEYS={"schema","marker","kind","count","instances","complete","dynamic_vertex",
             "vertex_entry","fragment_entry","bindings","attributes","bound"}
LAYER="VK_LAYER_GT_fire34_draw_observer"

def sha(data):return hashlib.sha256(data).hexdigest()

def check_layout(row):
    need(type(row) is dict and set(row)==RECORD_KEYS and row["schema"]==1
         and type(row["marker"]) is str and re.fullmatch(r"[a-z0-9_-]{1,80}",row["marker"])
         and row["complete"] is True and row["dynamic_vertex"] is False,"capture_record")
    need(row["kind"] in ("draw","draw_indexed") and type(row["count"]) is int
         and row["count"]>0 and type(row["instances"]) is int and row["instances"]==1,"capture_direct_draw")
    for key in ("vertex_entry","fragment_entry"):
        need(type(row[key]) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",row[key]),"capture_entry")
    groups={}
    for name,width in (("bindings",3),("attributes",4),("bound",2)):
        rows=row[name]
        need(type(rows) is list and 0<len(rows)<=32
             and all(type(v) is list and len(v)==width
                     and all(type(x) is int and 0<=x<1<<63 for x in v) for v in rows),"capture_layout")
        need(len({v[0] for v in rows})==len(rows),"capture_duplicate_layout")
        groups[name]={v[0]:tuple(v[1:]) for v in rows}
    bindings=groups["bindings"];attrs=groups["attributes"];bound=groups["bound"]
    need(all(k<32 and 0<v[0]<=4096 and v[1] in (0,1) for k,v in bindings.items()),"capture_layout")
    need(all(loc<64 and binding in bindings and binding in bound and fmt>0 and offset<bindings[binding][0]
             for loc,(binding,fmt,offset) in attrs.items()),"capture_unbound_attribute")
    return groups

def read_module(path,model,entry,cache,root):
    raw=same.bounded(path,MAX_MODULE)
    need(len(raw)>=20 and len(raw)%4==0 and raw[:4]==b"\x03\x02\x23\x07","capture_spirv")
    digest=sha(raw)
    if digest not in cache:
        n.command(["spirv-val","--target-env","vulkan1.1",path],"capture_spirv_validate")
        asm=n.command(["spirv-dis","--raw-id",path],"capture_spirv_disassemble").decode("utf8")
        _,rows,_,_,_,_=n.parse(asm)
        entries=[a for _,o,a in rows if o=="OpEntryPoint"]
        need(len(entries)==1,"capture_entry")
        with TemporaryDirectory(prefix="gt-live-canonical-",dir=root) as temp:
            dst=Path(temp)/"canonical.spv"
            n.command(["spirv-opt","--strip-debug","--compact-ids",path,"-o",dst],"capture_spirv_canonical")
            n.command(["spirv-val","--target-env","vulkan1.1",dst],"capture_spirv_validate")
            canon=sha(same.bounded(dst,MAX_MODULE))
        cache[digest]=dict(raw=digest,canonical=canon,asm=asm,model=entries[0][0],entry=entries[0][2])
    row=cache[digest]
    need(row["model"]==model and row["entry"]==entry,"capture_entry")
    return row

def read_captures(root,expected,*,preflight=False):
    need(root.is_dir() and not root.is_symlink() and not (root/"marker").exists()
         and not (root/"capture-error").exists(),"capture_directory")
    expected_files=set();found={};cache={};serials=set()
    files=sorted(root.glob("*.json"))
    need(0<len(files)<=256,"capture_population")
    for path in files:
        name=path.name
        match=re.fullmatch(r"([a-z0-9_-]{1,80})-([0-9]{1,3})\.json",name)
        need(match is not None,"capture_filename")
        mark=match[1];ordinal=int(match[2])
        need(ordinal not in serials and ordinal<256,"capture_duplicate_serial")
        serials.add(ordinal)
        row=imported.read(path,65536);layout=check_layout(row)
        need(mark in expected and row["marker"]==mark,"capture_marker")
        if preflight:need(row["kind"]=="draw" and row["count"]==3,"capture_direct_draw")
        else:need(row["kind"]=="draw_indexed" and row["count"]==6,"capture_direct_draw")
        stem=path.stem;v=root/(stem+".vert.spv");f=root/(stem+".frag.spv")
        expected_files.update((path.name,v.name,f.name))
        item=dict(serial=ordinal,layout=layout,
                  vertex=read_module(v,"Vertex",row["vertex_entry"],cache,root),
                  fragment=read_module(f,"Fragment",row["fragment_entry"],cache,root))
        found.setdefault(mark,[]).append(item)
    need(set(found)==set(expected) and all(len(found[k])==expected[k] for k in expected)
         and serials==set(range(len(files))),"capture_population")
    need({p.name for p in root.iterdir()}==expected_files,"capture_extra_files")
    return {k:sorted(v,key=lambda x:x["serial"]) for k,v in found.items()}

def layout_signature(row):
    q=row["layout"]
    # Do not equate allocation offsets between independently created meshes.
    return (tuple(sorted(q["bindings"].items())),tuple(sorted(q["attributes"].items())),
            tuple(sorted(q["bound"])))

def preflight(a,out):
    # Same real Vulkan runner and two known, intentionally distinct fragments.
    with TemporaryDirectory(prefix="gt-live-api-preflight-",dir=a.out.parent) as temp:
        root=Path(temp);cap=root/"capture";cap.mkdir(mode=0o700)
        vs=n.compile_glsl(n.VS,"vert",root,"authored-vs")
        fs=n.compile_glsl(live.const_shader((.2,.4,.6,.8)),"frag",root,"authored-fragment-a")
        other=n.compile_glsl(live.const_shader((.8,.6,.4,.2)),"frag",root,"authored-fragment-b")
        data=dyn.data_file(root/"uniform.bin",dyn.profile((.5,.75,.25,.5),.5))
        need(LAYER in os.environ.get("VK_INSTANCE_LAYERS","").split(":"),"capture_layer_not_enabled")
        previous=os.environ.get("GT_LIVE_CAPTURE_DIR")
        try:
            os.environ["GT_LIVE_CAPTURE_DIR"]=str(cap)
            (cap/"marker").write_text("preflight\n")
            try:q=dyn.raster(a.runner,vs,fs,other,data)
            finally:(cap/"marker").unlink()
        finally:
            if previous is None:os.environ.pop("GT_LIVE_CAPTURE_DIR",None)
            else:os.environ["GT_LIVE_CAPTURE_DIR"]=previous
        x,y=read_captures(cap,{"preflight":2},preflight=True)["preflight"]
        need(q["coverage"]>0 and not q["rgba_within_tolerance"] and q["alpha_different_pixels"]==q["coverage"],"capture_preflight_pixels")
        need(x["vertex"]["raw"]==y["vertex"]["raw"]==sha(vs.read_bytes())
             and x["fragment"]["raw"]==sha(fs.read_bytes())
             and y["fragment"]["raw"]==sha(other.read_bytes()),"capture_preflight_module_identity")
        need(layout_signature(x)==layout_signature(y)
             and x["layout"]["bindings"]=={0:(24,0)}
             and x["layout"]["attributes"]=={0:(0,109,0),1:(0,103,16)}
             and set(x["layout"]["bound"])=={0},"capture_preflight_layout")
        out.update(status=PREFLIGHT,phase="complete",sourcefree=True,actual_direct_draw_records=2,
                   exact_vertex_module_matches=2,exact_fragment_module_matches=2,
                   authored_layout_verified=True,distinct_fragment_and_pixel_negative_verified=True,
                   coverage=q["coverage"])

def prepare(a):
    out=stream.prepare(a)
    need(out["status"]==stream.STAGED,"capture_source_stage")
    p=a.source_private;packet=imported.read(p/"live-probe.json",65536)
    ref=imported.read(p/"live-reference.json",LIMIT)
    shader,slot=n.select_shader(a.original,a.manifest)
    neutral=same.bounded(p/"live-neutral_original.shader",LIMIT).decode("utf8")
    links,_=interface_link.source_reference(a,shader,ref,neutral)
    vertex=fields(semantic.vertex_bodies(neutral)[ref["active"]])
    need(len(vertex)==3 and {x[1:] for x in vertex.values()}=={("POSITION",0),("COLOR",0),("TEXCOORD",0)},"capture_source_vertex_identity")
    vrows=[dict(field=field,semantic=sem,index=i,width=int(typ[-1]) if typ[-1].isdigit() else 1)
           for field,(typ,sem,i) in vertex.items()]
    need(all(1<=x["width"]<=4 for x in vrows),"capture_source_vertex_identity")
    private=dict(runId=a.run_id,baselineSha=packet["baselineSha"],active=ref["active"],
                 armHashes={x["name"]:x["sha"] for x in packet["arms"]},
                 vertexInputs=vrows,interstageLinks=links[str(int(ref["active"]))])
    raw=(json.dumps(private,sort_keys=True)+"\n").encode()
    live.write(p/"capture-reference.json",raw)
    packet["captureReferenceSha"]=sha(raw)
    temp=p/"live-probe-capture.tmp";live.write(temp,json.dumps(packet,sort_keys=True).encode());os.replace(temp,p/"live-probe.json")
    return dict(out,status=STAGED,planned_capture_stimuli=len(STIM),planned_direct_records=100,
                source_vertex_inputs=3,source_interstage_links=len(private["interstageLinks"]))

def transfer(a):
    out=stream.transfer(a);need(out["status"]==stream.TRANSFERRED,"capture_source_stage")
    m=imported.read(a.private/"probe.json",65536)
    raw=same.bounded(a.source_private/"capture-reference.json",65536)
    need(sha(raw)==m.get("captureReferenceSha"),"capture_reference")
    live.write(a.private/"capture-reference.json",raw)
    return dict(out,status=TRANSFERRED)

def vertex_variables(asm):
    defs,rows,names,locations,components,builtins=n.parse(asm)
    entries=[a for _,op,a in rows if op=="OpEntryPoint"]
    need(len(entries)==1 and entries[0][0]=="Vertex","capture_entry")
    out=[]
    for ident,(op,a) in defs.items():
        if op!="OpVariable" or len(a)<2 or a[1]!="Input" or ident in builtins:continue
        if ident not in locations:continue
        need(ident in entries[0][3:],"capture_vertex_interface")
        ptr,pa=defs[a[0]]
        need(ptr=="OpTypePointer" and pa[0]=="Input","capture_vertex_interface")
        _,width,kind=n.type_info(defs,pa[1])
        sem=[x[2] for _,o,x in rows if o in ("OpDecorateString","OpDecorateStringGOOGLE")
             and len(x)==3 and x[0]==ident and x[1] in ("UserSemantic","HlslSemanticGOOGLE")]
        need(len(sem)<=1,"capture_vertex_interface")
        out.append(dict(name=names.get(ident),semantic=sem[0] if sem else None,
                        location=locations[ident],component=components.get(ident,0),width=width,kind=kind))
    return out

def source_layout(item,expected):
    rows=vertex_variables(item["vertex"]["asm"])
    result={}
    for e in expected:
        sem=e["semantic"]+str(e["index"]);aliases=interface_link.symbols(e["field"],sem,"Input")
        if e["index"]==0:aliases|=interface_link.symbols(e["field"],e["semantic"],"Input")
        semantic_tokens={sem,e["semantic"]} if e["index"]==0 else {sem}
        match=[x for x in rows if x["name"] in aliases or x["semantic"] in semantic_tokens]
        if len(match)!=1:continue
        row=match[0]
        if row["semantic"] is not None and row["semantic"] not in semantic_tokens:continue
        if row["kind"]!="float" or row["component"]!=0:continue
        if "width" in e and row["width"]!=e["width"]:continue
        loc=row["location"];attrs=item["layout"]["attributes"]
        if loc not in attrs:continue
        binding,fmt,offset=attrs[loc];stride,rate=item["layout"]["bindings"][binding]
        result[e["semantic"]]=dict(location=loc,binding=binding,width=row["width"],
                                  physical=(fmt,offset,stride,rate))
    return result

def interface_observation(item,expected):
    try:
        q,_=interface_link.examine(item["vertex"]["asm"],item["fragment"]["asm"],expected)
        return dict(joined=q["both_joined"],coordinate_equal=q["coordinate_equal"],width_equal=q["width_equal"],
                    interpolation_equal=q["interpolation_equal"],expected=len(expected),unsupported=False)
    except (ValueError,KeyError,TypeError,IndexError):
        return dict(joined=0,coordinate_equal=0,width_equal=0,interpolation_equal=0,
                    expected=len(expected),unsupported=True)

def compare_programs(a,b):
    return dict(vertex_raw_equal=a["vertex"]["raw"]==b["vertex"]["raw"],
                vertex_canonical_equal=a["vertex"]["canonical"]==b["vertex"]["canonical"],
                fragment_raw_equal=a["fragment"]["raw"]==b["fragment"]["raw"],
                fragment_canonical_equal=a["fragment"]["canonical"]==b["fragment"]["canonical"],
                vertex_layout_equal=layout_signature(a)==layout_signature(b))

def evaluate(a,m,ref,arms,out):
    expected={"baseline","rollback"}|{name+"-"+s for name in NAMES for s in STIM}
    need(set(arms)==expected,"probe_population")
    split.frames(arms["baseline"]);split.frames(arms["rollback"])
    for k in arms["baseline"]:
        need(all(split.close(x,y) for x,y in zip(arms["baseline"][k],arms["rollback"][k])),"rollback_drift")
    for f in arms.values():
        need(all(split.close(x,y) for x,y in zip(arms["baseline"]["control"],f["control"])),"canary_drift")
    records=read_captures(a.private/"live-api",{k:1 for k in expected|{k+"-canary" for k in expected}})
    captured={k:v[0] for k,v in records.items()}
    measured_arms={"dynamic":{},"literal":{}}
    for stim in STIM:
        route=inputs.pixels(arms["route-"+stim])
        need(len(route)==484 and all(cause.same_color(v,inputs.MARKERS[m["active"]]) for v in route.values()),"saved_route_marker_mismatch")
        raw=inputs.pixels(arms["neutral_original-"+stim]);literal=inputs.pixels(arms["neutral_source-"+stim])
        restored=inputs.pixels(arms["neutral_restored-"+stim])
        need(raw.keys()==literal.keys()==restored.keys()==route.keys(),"stimulus_coverage_drift")
        need(inputs.delta(raw,restored,15)==0,"live_aba_pixel")
        for key,prefix,original in (("dynamic","",raw),("literal","literal_",literal)):
            taps={mode:inputs.pixels(arms[prefix+mode+"-"+stim]) for mode in MODES}
            measured_arms[key][stim]=stream.measured(original,taps)
    response={}
    for key,rows in measured_arms.items():
        stream.require_restore(rows["base"],rows["restore"])
        response[key]={stim:stream.stimulus_response(rows["base"],rows[stim]) for stim in ("uv_x","uv_y")}
    # Compare the actually recorded pipelines, not serialized bundle substitutes.
    pairs={"unmodified_neutral":("neutral_original","neutral_source"),
           "coordinate_tap":("coord","literal_coord"),"sample_tap":("sample1","literal_sample1"),
           "color0_tap":("color0","literal_color0"),"color1_tap":("color1","literal_color1")}
    comparisons={}
    for key,(left,right) in pairs.items():
        comparisons[key]=[compare_programs(captured[left+"-"+stim],captured[right+"-"+stim]) for stim in STIM]
    aba=[compare_programs(captured["neutral_original-"+s],captured["neutral_restored-"+s]) for s in STIM]
    stable={name:all(all(compare_programs(captured[name+"-base"],captured[name+"-"+stim]).values()) for stim in STIM[1:])
            for name in NAMES}
    canary_expected=[dict(field="vertex",semantic="POSITION",index=0),
                     dict(field="uv",semantic="TEXCOORD",index=0),dict(field="color",semantic="COLOR",index=0)]
    join_summary={}
    for name in ("neutral_original","neutral_source","coord","literal_coord","neutral_restored"):
        rows=[]
        for stim in STIM:
            k=name+"-"+stim;target=captured[k];canary=captured[k+"-canary"]
            try:tl=source_layout(target,ref["vertexInputs"])
            except (ValueError,KeyError,TypeError,IndexError):tl={}
            try:cl=source_layout(canary,canary_expected)
            except (ValueError,KeyError,TypeError,IndexError):cl={}
            common=set(tl)&set(cl)
            rows.append(dict(source_vertex_joined=len(tl),canary_vertex_joined=len(cl),
                             physical_layout_matches=sum(tl[x]["physical"]==cl[x]["physical"] for x in common),
                             common_joined=len(common),texcoord_joined="TEXCOORD" in common,
                             texcoord_physical_equal="TEXCOORD" in common and tl["TEXCOORD"]["physical"]==cl["TEXCOORD"]["physical"],
                             interstage=interface_observation(target,ref["interstageLinks"])))
        join_summary[name]=rows
    out.update(status=STATUS,phase="complete",direct_record_count=len(captured),target_records=len(expected),
               authored_canary_records=len(expected),all_capture_modules_validated=True,
               exact_marker_population=True,actual_recorded_draw_modules_observed=True,
               actual_static_vertex_input_layout_observed=True,actual_capture_is_draw_recording_not_driver_internal_execution=True,
               response_by_source_arm=response,pipeline_pair_comparisons=comparisons,neutral_aba=aba,
               same_arm_pipeline_stable=stable,source_named_layout_and_interstage_observations=join_summary,
               authored_mesh_stream_gpu_readback_verified=True,independent_sample_alpha_bit_parity=True,
               mesh_stimulus_aba_bit_parity=True,rollback_pixel_parity=True,
               restored_neutral_pixel_parity=True,exact_same_export_material_retained=True)

def verify(a,out):
    q=imported.checked_receipt(a.private,a.run_id,a.exit_code);need(q["status"]==imported.STATUS,"baseline_import")
    p=a.private;packet=imported.read(p/"packet.json",65536);m=imported.read(p/"probe.json",65536)
    validate(m,a.run_id,packet["items"][0]["sha"]);hashes={x["name"]:x["sha"] for x in m["arms"]}
    refbytes=same.bounded(p/"live-reference.json",LIMIT);need(digest(refbytes)==m["referenceSha"],"probe_digest")
    ref=json.loads(refbytes);need(ref["runId"]==a.run_id and ref["active"]==m["active"],"probe_identity")
    private=same.bounded(p/"capture-reference.json",65536)
    need(sha(private)==m.get("captureReferenceSha"),"capture_reference")
    ref=json.loads(private)
    need(ref["runId"]==a.run_id and ref["active"]==m["active"] and ref["baselineSha"]==m["baselineSha"]
         and ref["armHashes"]==hashes and len(ref["vertexInputs"])==3 and len(ref["interstageLinks"])==2,"capture_reference")
    for k,h in hashes.items():need(digest(same.bounded(p/("probe-"+k+".shader"),LIMIT))==h,"probe_digest")
    ar={"baseline":m["baselineSha"],"rollback":m["baselineSha"]}
    for name in NAMES:
        for stim in STIM:ar[name+"-"+stim]=hashes[name]
    arms={}
    for name,h in ar.items():
        row=imported.read(p/("arm-"+name+".json"),2*1024*1024)
        need(row.get("runId")==a.run_id and row.get("arm")==name and row.get("shaderSha")==h and row.get("referencesAndFilesVerified") is True,"arm_identity")
        need(row.get("authoredInputReadbackVerified") is True and row.get("authoredInputPixels")==484,"authored_stream_canary")
        arms[name]=row["frames"]
    props=[]
    for name in PROPS:
        r=imported.read(p/("props-"+name+".json"),65536)
        need(r.get("runId")==a.run_id and r.get("arm")==name and r.get("shaderSha")==hashes.get(name,m["baselineSha"]),"uniform_property_receipt")
        props.append(r["lanes"])
    need(all(r==props[0] for r in props) and len(props[0])==4,"uniform_property_readback_drift")
    end=imported.read(p/"probe-complete.json",65536)
    need(end==dict(runId=a.run_id,baselineRestored=True,allArmsVerified=True),"rollback_receipt")
    out.update(gpu_alpha_texels=q["gpu_alpha_texels"],gpu_alpha_mismatches=q["gpu_alpha_mismatches"],
               original_material_binding_verified=True,material_getter_readback_stable=True)
    evaluate(a,m,ref,arms,out)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("preflight","prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","runner","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1);a=p.parse_args()
    need(a.out and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase=a.mode,**FALSE)
    try:
        if a.mode=="verify":verify(a,out)
        elif a.mode=="preflight":preflight(a,out)
        else:out.update({"prepare":prepare,"transfer":transfer}[a.mode](a))
    except Exception as e:
        safe={"capture_record","capture_direct_draw","capture_entry","capture_layout","capture_duplicate_layout","capture_unbound_attribute",
              "capture_spirv","capture_spirv_validate","capture_spirv_disassemble","capture_spirv_canonical","capture_directory","capture_population",
              "capture_filename","capture_duplicate_serial","capture_marker","capture_extra_files","capture_layer_not_enabled","capture_preflight_pixels",
              "capture_preflight_module_identity","capture_preflight_layout","capture_source_stage","capture_source_vertex_identity","capture_reference","capture_vertex_interface","fragment_arms","fragment_entry_shape","fragment_return_shape","fragment_color_output_shape",
              "authored_stream_canary","stream_probe_shape","stream_stimulus_rollback","sample_argument_shape","sample_method_drift","sample_capture_shape","sample_tap_execution","sample_tap_output_alpha_drift","sample_tap_sample_alpha_drift","sample_passthrough_drift","live_tap_call_drift","live_tap_shape","live_tap_input_join","uniform_named_access","uniform_register_shape","literal_source_identity","literal_effective_register",
              "live_prior_admission","probe_digest","live_aba_source","probe_vertex_binary_drift","variant_size","probe_identity",
              "uniform_source_lanes","stimulus_coverage_drift","live_tap_execution","live_tap_alpha_perturbed","live_uniform_bit_drift",
              "live_replay_population","probe_population","rollback_drift","canary_drift","saved_route_marker_mismatch","live_aba_pixel",
              "live_replay_control","baseline_import","arm_identity","uniform_property_receipt","uniform_property_readback_drift","rollback_receipt",
              "frame_shape","frame_schema","repeat_drift","neutral_background_dependency","probe_no_coverage","candidate_stage_compile","candidate_stage_validate",
              "sample_declarations","sample_call_population","sample_sampler_call","authored_shader_compile","software_vulkan_execution",
              "raster_receipt","specialization_assemble","specialization_validate","specialization_optimize","residual_runtime_load_population"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe|compiled.SAFE else "private_failure_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,STAGED,TRANSFERRED,PREFLIGHT) else 2
if __name__=="__main__":raise SystemExit(main())
