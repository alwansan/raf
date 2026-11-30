"""Exact Fire34 sample-coordinate/gradient argument observations, private only.

The source-joined original sample is evaluated once. Independent diagnostic
arms retain original output alpha and the sampled alpha in the same invocation
as the captured argument. This is not an uninstrumented pipeline capture.
No original coordinates, pixels, source identifiers or bits are exported.
"""
import argparse,json,math,re
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_live_input_replay import audit as live
from tools.gt_fire34_reemit_unity import audit as prior
from tools.gt_fire34_compiled_bundle import numeric_compare as compiled
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_fragment_inputs import audit as inputs
from tools.gt_fire34_sample_cause import audit as cause
from tools.gt_fire34_raster_split import audit as split
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from tools.gt_fire34_uniform_lanes import audit as lanes
from scripts.gt_resource_register_contract import mask_noncode

need=n.need
STATUS="OBSERVED_FIRE34_EXACT_SAMPLE_ARGUMENTS"
STAGED="FIRE34_PRIVATE_SAMPLE_INPUTS_STAGED"
TRANSFERRED="FIRE34_PRIVATE_SAMPLE_INPUTS_TRANSFERRED"
FALSE=dict(live.FALSE,actual_editor_pipeline_not_verified=True,
           actual_sampler_selected_lod_verified=False,
           actual_descriptor_binding_verified=False,
           coordinate_or_lod_cause_verified=False)
MODES=("coord","dx","dy","sample1","input0","input1","passthrough")
NAMES=("neutral_original","route",*MODES,"neutral_source",*("literal_"+x for x in MODES),"neutral_restored")
PROPS=("baseline","coord","neutral_source","literal_coord","neutral_restored","rollback")
PREFIX="GT_Fire34_SampleInputs_"
LIMIT=live.LIMIT
digest,write,bodies,entry,exact_register=live.digest,live.write,live.bodies,live.entry,live.exact_register
ARITY={"Sample":2,"SampleLevel":3,"SampleBias":3,"SampleGrad":4}

def argument_spans(text,ref):
    """Exact named sample with bounded, balanced top-level argument spans."""
    start,end=cause.call_span(text,ref["texture"],ref["sampler"])
    code=mask_noncode(text)
    match=re.match(r"[A-Za-z_]\w*\s*\.\s*([A-Za-z_]\w*)\s*\(",code[start:end])
    need(match is not None and match[1] in ARITY,"sample_argument_shape")
    method=match[1];begin=start+match.end();stack=[];parts=[]
    left=begin
    for i in range(begin,end-1):
        ch=code[i]
        if ch in "([{":stack.append(ch)
        elif ch in ")]}":
            need(bool(stack) and stack.pop()=="([{"[")]}".index(ch)],"sample_argument_shape")
        elif ch=="," and not stack:
            parts.append((left,i));left=i+1
    parts.append((left,end-1))
    need(not stack and len(parts)==ARITY[method] and all(code[a:b].strip() for a,b in parts),"sample_argument_shape")
    need(code[parts[0][0]:parts[0][1]].strip()==ref["sampler"],"sample_sampler_call")
    return start,end,method,parts

def instrument_argument(text,ref,mode):
    need(PREFIX not in text and mode in ("coord","dx","dy","passthrough"),"sample_argument_shape")
    start,end,method,parts=argument_spans(text,ref)
    # SampleGrad has explicit gradient operands. For other methods only the
    # coordinate derivative is observed, never the sampler-selected LOD.
    idx={"dx":2,"dy":3}.get(mode,1) if method=="SampleGrad" else 1
    a,b=parts[idx]
    value=PREFIX+"Value";count=PREFIX+"ArgumentCount";alpha=PREFIX+"Alpha";calls=PREFIX+"SampleCount"
    tap=PREFIX+"Argument";sample=PREFIX+"Sample"
    calc=("ddx(x)" if mode=="dx" else "ddy(x)") if method!="SampleGrad" and mode in ("dx","dy") else "x"
    wrapped=text[start:a]+tap+"("+text[a:b]+")"+text[b:end]
    patch=text[:start]+sample+"("+wrapped+")"+text[end:]
    declarations=("static float2 "+value+";\nstatic uint "+count+";\n"
                  "static float "+alpha+";\nstatic uint "+calls+";\n"
                  "float2 "+tap+"(float2 x){"+value+"="+calc+";"+count+"++;return x;}\n"
                  "float4 "+sample+"(float4 x){"+alpha+"=x.a;"+calls+"++;return x;}\n")
    patch=declarations+patch
    begin,at,_,target=entry(patch)
    init=value+"=float2(0,0);"+count+"=0u;"+alpha+"=-2.0;"+calls+"=0u;"
    if mode=="passthrough":
        return patch[:begin]+"\n"+init+"\n"+patch[begin:]
    # -2 is outside normalized source texture alpha. An invalid count produces
    # an unmistakable negative sentinel, not an invented input measurement.
    output=target+"=("+count+"==1u && "+calls+"==1u) ? float4("+target+".a,"+value+","+alpha+") : float4(-2,-2,-2,-2);\n"
    return patch[:begin]+"\n"+init+"\n"+patch[begin:at]+output+patch[at:]

def build_arm(text,ref,register,mode,*,literal=False):
    if mode in ("coord","dx","dy","passthrough"):
        return instrument_argument(text,ref,mode)
    if mode=="sample1":return live.instrument(text,"sample",1,ref,register,literal=literal)
    need(mode in ("input0","input1"),"sample_argument_shape")
    return live.instrument(text,"texcoord",int(mode[-1]),ref,register,literal=literal)

def prepare(a):
    p=a.source_private;old=prior.prepare(a)
    need(old["status"]==prior.STAGED and old["same_process_numeric_admission"],"live_prior_admission")
    m=imported.read(p/"probe.json",65536);base=same.bounded(p/"candidate.shader",LIMIT)
    prior.validate(m,a.run_id,digest(base));oldhash={x["name"]:x["sha"] for x in m["arms"]}
    def arm(name):
        raw=same.bounded(p/("probe-"+name+".shader"),LIMIT);need(digest(raw)==oldhash[name],"probe_digest")
        return raw.decode("utf8")
    neutral=arm("neutral_original");original=bodies(neutral);active=m["active"];saved={}
    def identify(s,m,t,material,slot,uv):saved.update(material=material)
    shader,slot=n.select_shader(a.original,a.manifest,admit_identity=identify)
    ref=compiled.prepare_reference(a,m,shader,slot,saved["material"])
    register=exact_register(original[active],ref,m["lanes"])
    variants={"neutral_original":neutral,"route":arm("route")}
    _,_,method,_=argument_spans(original[active],ref)
    for mode in MODES:
        replacement=build_arm(original[active],ref,register,mode)
        variants[mode]=inputs.patch_fragments(neutral,original,{k:replacement if k==active else original[k] for k in (False,True)})
    variants["neutral_source"]=arm("neutral_source")
    literal_body=lanes.instrument(original[active],*register,"source_values",m["lanes"])
    need(bodies(variants["neutral_source"])[active]==literal_body
         and bodies(variants["neutral_source"])[not active]==original[not active],"literal_source_identity")
    literal_original=bodies(variants["neutral_source"])
    need(argument_spans(literal_body,ref)[2]==method,"sample_method_drift")
    for mode in MODES:
        replacement=build_arm(literal_body,ref,register,mode,literal=True)
        variants["literal_"+mode]=inputs.patch_fragments(variants["neutral_source"],literal_original,
           {k:replacement if k==active else literal_original[k] for k in (False,True)})
    variants["neutral_restored"]=arm("neutral_restored")
    need(list(variants)==list(NAMES) and variants["neutral_restored"]==neutral,"live_aba_source")
    with TemporaryDirectory(prefix="gt-fire34-live-compile-",dir=p) as tmp:
        compiles=matches=0
        for enabled in (False,True):
            baseline=None
            for name in NAMES:
                body=split.body(variants[name],ref["keyword"])
                vs=n.compile_stage(body,1,ref["keyword"],enabled,Path(tmp));n.compile_stage(body,0,ref["keyword"],enabled,Path(tmp))
                compiles+=2
                if baseline is None:baseline=vs
                else:matches+=int(vs==baseline)
        need(compiles==72 and matches==34,"probe_vertex_binary_drift")
    reference=json.dumps(ref,sort_keys=True).encode();write(p/"live-reference.json",reference)
    packet=dict(runId=a.run_id,baselineSha=m["baselineSha"],active=active,lanes=m["lanes"],referenceSha=digest(reference),sample_method=method,arms=[])
    for name,text in variants.items():
        raw=text.encode();need(0<len(raw)<=LIMIT,"variant_size")
        write(p/("live-"+name+".shader"),raw);packet["arms"].append(dict(name=name,sha=digest(raw)))
    write(p/"live-probe.json",json.dumps(packet,sort_keys=True).encode())
    return dict(status=STAGED,source_numeric_admission=True,source_numeric_comparisons=16,
                sample_method=method,private_taps=12,private_passthroughs=2,private_variants=len(NAMES),validated_compiles=compiles,vertex_stage_binary_matches=matches,**FALSE)
def validate(m,run_id,baseline):
    need(m["runId"]==run_id and m["baselineSha"]==baseline and type(m["active"]) is bool
         and [x["name"] for x in m["arms"]]==list(NAMES) and m.get("sample_method") in ARITY,"probe_identity")
    need(len(m["lanes"])==4 and all(x["index"]==x["component"]==i and x["kind"]=="saved_color"
          and math.isfinite(x["expected"]) for i,x in enumerate(m["lanes"])),"uniform_source_lanes")
    need(type(m["referenceSha"]) is str and re.fullmatch("[0-9a-f]{64}",m["referenceSha"]),"probe_identity")
def transfer(a):
    p=a.source_private;q=a.private;packet=imported.read(q/"packet.json",65536);m=imported.read(p/"live-probe.json",65536)
    need(packet["runId"]==a.run_id,"probe_identity");validate(m,a.run_id,packet["items"][0]["sha"])
    for item in m["arms"]:
        raw=same.bounded(p/("live-"+item["name"]+".shader"),LIMIT)
        need(digest(raw)==item["sha"],"probe_digest");write(q/("probe-"+item["name"]+".shader"),raw)
    ref=same.bounded(p/"live-reference.json",LIMIT);need(digest(ref)==m["referenceSha"],"probe_digest")
    write(q/"live-reference.json",ref);write(q/"probe.json",json.dumps(m,sort_keys=True).encode())
    return dict(status=TRANSFERRED,private_variants=len(NAMES),**FALSE)

def compare_pairs(a,b):
    need(a.keys()==b.keys() and bool(a),"stimulus_coverage_drift")
    return dict(bit_changed_pixels=sum(any(prior.bits(x)!=prior.bits(y) for x,y in zip(a[i],b[i])) for i in a),
                tolerance_changed_pixels=sum(any(not split.close(x,y) for x,y in zip(a[i],b[i])) for i in a))

def measured(raw,taps):
    need(set(taps)==set(MODES)-{"passthrough"} and bool(raw)
         and all(x.keys()==raw.keys() for x in taps.values()),"stimulus_coverage_drift")
    coords={mode:{} for mode in ("coord","dx","dy","input0","input1")}
    sampled={};sample_bit_disagreements=0
    for i,rgba in raw.items():
        need(len(rgba)==4 and all(math.isfinite(x) for x in rgba),"sample_capture_shape")
        for mode in ("sample1","input0","input1"):
            p=taps[mode][i]
            need(len(p)==4 and all(math.isfinite(x) for x in p),"sample_capture_shape")
            need(split.close(p[0],rgba[3]),"sample_tap_output_alpha_drift")
            need(split.close(p[3],1.),"sample_tap_execution")
        sample_alpha=taps["sample1"][i][2]
        need(-split.TOL<=sample_alpha<=1+split.TOL,"sample_tap_execution")
        sampled[i]=(sample_alpha,)
        for mode in ("coord","dx","dy"):
            p=taps[mode][i]
            need(len(p)==4 and all(math.isfinite(x) for x in p),"sample_capture_shape")
            need(-split.TOL<=p[3]<=1+split.TOL,"sample_tap_execution")
            need(split.close(p[0],rgba[3]),"sample_tap_output_alpha_drift")
            need(split.close(p[3],sample_alpha),"sample_tap_sample_alpha_drift")
            sample_bit_disagreements+=int(prior.bits(p[3])!=prior.bits(sample_alpha))
            coords[mode][i]=tuple(p[1:3])
        for mode in ("input0","input1"):
            coords[mode][i]=tuple(taps[mode][i][1:3])
    return coords,sampled,dict(coverage=len(raw),sample_alpha_bit_disagreements=sample_bit_disagreements,
                               all_taps_preserved_observed_output_alpha=True,
                               all_sample_argument_taps_agree_with_independent_sample_alpha=True)

def evaluate(a,m,ref,arms,out):
    expected={"baseline","rollback","route-white"}|{name+"-"+s for name in NAMES if name!="route" for s in inputs.STIM}
    need(set(arms)==expected,"probe_population")
    split.frames(arms["baseline"]);split.frames(arms["rollback"])
    for k in arms["baseline"]:
        need(all(split.close(x,y) for x,y in zip(arms["baseline"][k],arms["rollback"][k])),"rollback_drift")
    for f in arms.values():
        need(all(split.close(x,y) for x,y in zip(arms["baseline"]["control"],f["control"])),"canary_drift")
    route=inputs.pixels(arms["route-white"])
    need(all(cause.same_color(v,inputs.MARKERS[m["active"]]) for v in route.values()),"saved_route_marker_mismatch")
    method=m["sample_method"]
    out.update(phase="sample_argument_draw_census",rollback_pixel_parity=True,saved_keyword_diagnostic_route_matches=True,
               sample_method=method,gradient_measurement_kind="explicit_gradient_operands" if method=="SampleGrad" else "coordinate_derivative_diagnostic",
               explicit_lod_or_bias_not_measured=method in ("SampleLevel","SampleBias"),stimuli={})
    for stim in inputs.STIM:
        raw=inputs.pixels(arms["neutral_original-"+stim]);restored=inputs.pixels(arms["neutral_restored-"+stim])
        literal=inputs.pixels(arms["neutral_source-"+stim])
        need(raw.keys()==restored.keys()==literal.keys()==route.keys(),"stimulus_coverage_drift")
        need(inputs.delta(raw,restored,15)==0,"live_aba_pixel")
        measured_arms=[]
        for prefix,original in (("",raw),("literal_",literal)):
            passed=inputs.pixels(arms[prefix+"passthrough-"+stim])
            need(inputs.delta(original,passed,15)==0,"sample_passthrough_drift")
            taps={name:inputs.pixels(arms[prefix+name+"-"+stim]) for name in MODES if name!="passthrough"}
            measured_arms.append(measured(original,taps))
        c,s,stats=measured_arms[0];d,t,stats2=measured_arms[1]
        pairs={mode:compare_pairs(c[mode],d[mode]) for mode in c}
        pairs["sample_alpha"]=compare_pairs(s,t)
        out["stimuli"][stim]=dict(dynamic_tap_stats=stats,literal_tap_stats=stats2,paired_argument_census=pairs,
            dynamic_coordinate_vs_input_xy=compare_pairs(c["coord"],c["input0"]),
            literal_coordinate_vs_input_xy=compare_pairs(d["coord"],d["input0"]),
            dynamic_sample_positive_pixels=sum(x[0]>split.TOL for x in s.values()),
            literal_sample_positive_pixels=sum(x[0]>split.TOL for x in t.values()),
            dynamic_output_positive_pixels=inputs.alpha_stats(raw)["positive_alpha"],
            literal_output_positive_pixels=inputs.alpha_stats(literal)["positive_alpha"])
    cases=list(out["stimuli"].values())
    need(len(cases)==3,"probe_population")
    out.update(status=STATUS,phase="complete",measured_stimuli=len(cases),
               measured_sample_arguments=True,all_taps_preserved_observed_output_alpha=True,
               both_pass_through_arms_match=True,restored_neutral_pixel_parity=True,
               exact_same_export_material_retained=True,measured_inputs_are_instrumented_diagnostic_observations=True,
               coordinate_difference_observed=any(x["paired_argument_census"]["coord"]["tolerance_changed_pixels"]>0 for x in cases),
               gradient_difference_observed=any(x["paired_argument_census"][mode]["tolerance_changed_pixels"]>0 for x in cases for mode in ("dx","dy")),
               sample_alpha_difference_observed=any(x["paired_argument_census"]["sample_alpha"]["tolerance_changed_pixels"]>0 for x in cases))

def verify(a,out):
    q=imported.checked_receipt(a.private,a.run_id,a.exit_code);need(q["status"]==imported.STATUS,"baseline_import")
    p=a.private;packet=imported.read(p/"packet.json",65536);m=imported.read(p/"probe.json",65536)
    validate(m,a.run_id,packet["items"][0]["sha"]);hashes={x["name"]:x["sha"] for x in m["arms"]}
    refbytes=same.bounded(p/"live-reference.json",LIMIT);need(digest(refbytes)==m["referenceSha"],"probe_digest")
    ref=json.loads(refbytes);need(ref["runId"]==a.run_id and ref["active"]==m["active"],"probe_identity")
    for k,h in hashes.items():need(digest(same.bounded(p/("probe-"+k+".shader"),LIMIT))==h,"probe_digest")
    ar={"baseline":m["baselineSha"],"rollback":m["baselineSha"],"route-white":hashes["route"]}
    for name in NAMES:
        if name!="route":
            for stim in inputs.STIM:ar[name+"-"+stim]=hashes[name]
    arms={}
    for name,h in ar.items():
        row=imported.read(p/("arm-"+name+".json"),2*1024*1024)
        need(row.get("runId")==a.run_id and row.get("arm")==name and row.get("shaderSha")==h and row.get("referencesAndFilesVerified") is True,"arm_identity")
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
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","runner","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1);a=p.parse_args()
    need(a.out and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase=a.mode,**FALSE)
    try:
        if a.mode=="verify":verify(a,out)
        else:out.update({"prepare":prepare,"transfer":transfer}[a.mode](a))
    except Exception as e:
        safe={"fragment_arms","fragment_entry_shape","fragment_return_shape","fragment_color_output_shape",
              "sample_argument_shape","sample_method_drift","sample_capture_shape","sample_tap_execution","sample_tap_output_alpha_drift","sample_tap_sample_alpha_drift","sample_passthrough_drift","live_tap_call_drift","live_tap_shape","live_tap_input_join","uniform_named_access","uniform_register_shape","literal_source_identity","literal_effective_register",
              "live_prior_admission","probe_digest","live_aba_source","probe_vertex_binary_drift","variant_size","probe_identity",
              "uniform_source_lanes","stimulus_coverage_drift","live_tap_execution","live_tap_alpha_perturbed","live_uniform_bit_drift",
              "live_replay_population","probe_population","rollback_drift","canary_drift","saved_route_marker_mismatch","live_aba_pixel",
              "live_replay_control","baseline_import","arm_identity","uniform_property_receipt","uniform_property_readback_drift","rollback_receipt",
              "frame_shape","frame_schema","repeat_drift","neutral_background_dependency","probe_no_coverage","candidate_stage_compile","candidate_stage_validate",
              "sample_declarations","sample_call_population","sample_sampler_call","authored_shader_compile","software_vulkan_execution",
              "raster_receipt","specialization_assemble","specialization_validate","specialization_optimize","residual_runtime_load_population"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe|compiled.SAFE else "private_failure_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,STAGED,TRANSFERRED) else 2
if __name__=="__main__":raise SystemExit(main())
