"""Fire34 independent authored mesh channel response under same-export draw.

One channel per stimulus changes. A separate authored shader verifies UV0 and
COLOR0 on the exact same Mesh before each diagnostic draw. Captured source
sample UV/alpha, source COLOR input and output alpha are never published.
This is not an uninstrumented editor pipeline or original game geometry trace.
"""
import argparse,json,math,re
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_sample_inputs import audit as sample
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

need=n.need
STATUS="OBSERVED_FIRE34_MESH_STREAM_RESPONSE"
STAGED="FIRE34_PRIVATE_STREAM_RESPONSE_STAGED"
TRANSFERRED="FIRE34_PRIVATE_STREAM_RESPONSE_TRANSFERRED"
FALSE=dict(sample.FALSE,original_vertex_runtime_binding_verified=False,
           authored_mesh_stream_causal_observation_only=True)
MODES=("coord","sample1","color0","color1")
NAMES=("neutral_original","route",*MODES,"neutral_source",*("literal_"+x for x in MODES),"neutral_restored")
STIM=("base","uv_x","uv_y","color_r","color_g","color_b","color_a","restore")
PROPS=sample.PROPS
LIMIT=sample.LIMIT
digest,write,bodies,entry,exact_register=live.digest,live.write,live.bodies,live.entry,live.exact_register
argument_spans=sample.argument_spans
ARITY=sample.ARITY

def build_arm(text,ref,register,mode,*,literal=False):
    if mode=="coord":return sample.instrument_argument(text,ref,"coord")
    if mode=="sample1":return live.instrument(text,"sample",1,ref,register,literal=literal)
    need(mode in ("color0","color1"),"stream_probe_shape")
    return live.instrument(text,"color",int(mode[-1]),ref,register,literal=literal)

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
    need(method=="Sample","sample_method_drift")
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
        need(compiles==48 and matches==22,"probe_vertex_binary_drift")
    reference=json.dumps(ref,sort_keys=True).encode();write(p/"live-reference.json",reference)
    packet=dict(runId=a.run_id,baselineSha=m["baselineSha"],active=active,lanes=m["lanes"],referenceSha=digest(reference),sample_method=method,arms=[])
    for name,text in variants.items():
        raw=text.encode();need(0<len(raw)<=LIMIT,"variant_size")
        write(p/("live-"+name+".shader"),raw);packet["arms"].append(dict(name=name,sha=digest(raw)))
    write(p/"live-probe.json",json.dumps(packet,sort_keys=True).encode())
    return dict(status=STAGED,source_numeric_admission=True,source_numeric_comparisons=16,
                sample_method=method,private_taps=8,private_variants=len(NAMES),planned_mesh_stimuli=len(STIM),validated_compiles=compiles,vertex_stage_binary_matches=matches,**FALSE)
def validate(m,run_id,baseline):
    need(m["runId"]==run_id and m["baselineSha"]==baseline and type(m["active"]) is bool
         and [x["name"] for x in m["arms"]]==list(NAMES) and m.get("sample_method")=="Sample","probe_identity")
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


def lane_response(a,b):
    need(a.keys()==b.keys() and bool(a),"stimulus_coverage_drift")
    pairs=[(a[i],b[i]) for i in a];width=len(pairs[0][0])
    need(1<=width<=4 and all(len(x)==len(y)==width and all(math.isfinite(v) for v in x+y) for x,y in pairs),"stream_probe_shape")
    return dict(**sample.compare_pairs(a,b),
        lane_bit_changed_pixels=[sum(prior.bits(x[j])!=prior.bits(y[j]) for x,y in pairs) for j in range(width)],
        lane_tolerance_changed_pixels=[sum(not split.close(x[j],y[j]) for x,y in pairs) for j in range(width)])

def measured(raw,taps):
    need(set(taps)==set(MODES) and bool(raw) and all(v.keys()==raw.keys() for v in taps.values()),"stimulus_coverage_drift")
    values={r:{} for r in ("coord","color","sample_alpha","output_alpha")}
    for i,rgba in raw.items():
        need(len(rgba)==4 and all(math.isfinite(v) for v in rgba),"stream_probe_shape")
        for mode in MODES:
            p=taps[mode][i]
            need(len(p)==4 and all(math.isfinite(v) for v in p),"stream_probe_shape")
            need(split.close(p[0],rgba[3]),"sample_tap_output_alpha_drift")
            if mode!="coord":need(split.close(p[3],1.),"sample_tap_execution")
        uv=taps["coord"][i];sa=taps["sample1"][i][2]
        need(-split.TOL<=sa<=1+split.TOL and -split.TOL<=uv[3]<=1+split.TOL,"sample_tap_execution")
        need(prior.bits(uv[3])==prior.bits(sa),"sample_tap_sample_alpha_drift")
        values["coord"][i]=tuple(uv[1:3])
        values["color"][i]=tuple(taps["color0"][i][1:3])+tuple(taps["color1"][i][1:3])
        values["sample_alpha"][i]=(sa,)
        values["output_alpha"][i]=(rgba[3],)
    return values

def stimulus_response(base,other):
    need(set(base)==set(other)=={"coord","color","sample_alpha","output_alpha"},"stream_probe_shape")
    return {role:lane_response(base[role],other[role]) for role in base}

def require_restore(base,restored):
    census=stimulus_response(base,restored)
    need(all(row["bit_changed_pixels"]==0 for row in census.values()),"stream_stimulus_rollback")
    return census

def evaluate(a,m,ref,arms,out):
    expected={"baseline","rollback"}|{name+"-"+s for name in NAMES for s in STIM}
    need(set(arms)==expected,"probe_population")
    split.frames(arms["baseline"]);split.frames(arms["rollback"])
    for k in arms["baseline"]:
        need(all(split.close(x,y) for x,y in zip(arms["baseline"][k],arms["rollback"][k])),"rollback_drift")
    for f in arms.values():
        need(all(split.close(x,y) for x,y in zip(arms["baseline"]["control"],f["control"])),"canary_drift")
    measured_arms={"dynamic":{},"literal":{}}
    out.update(phase="independent_mesh_stream_response",rollback_pixel_parity=True,stimuli={})
    for stim in STIM:
        route=inputs.pixels(arms["route-"+stim])
        need(len(route)==484 and all(cause.same_color(v,inputs.MARKERS[m["active"]]) for v in route.values()),"saved_route_marker_mismatch")
        raw=inputs.pixels(arms["neutral_original-"+stim]);literal=inputs.pixels(arms["neutral_source-"+stim])
        restored=inputs.pixels(arms["neutral_restored-"+stim])
        need(raw.keys()==literal.keys()==restored.keys()==route.keys(),"stimulus_coverage_drift")
        need(inputs.delta(raw,restored,15)==0,"live_aba_pixel")
        for key,prefix,original in (("dynamic","",raw),("literal","literal_",literal)):
            taps={mode:inputs.pixels(arms[prefix+mode+"-"+stim]) for mode in MODES}
            measured_arms[key][stim]=measured(original,taps)
        out["stimuli"][stim]=dict(coverage=len(route),
            paired_arm_census=stimulus_response(measured_arms["dynamic"][stim],measured_arms["literal"][stim]),
            dynamic_sample_positive_pixels=sum(x[0]>split.TOL for x in measured_arms["dynamic"][stim]["sample_alpha"].values()),
            literal_sample_positive_pixels=sum(x[0]>split.TOL for x in measured_arms["literal"][stim]["sample_alpha"].values()))
    response={}
    for key,rows in measured_arms.items():
        require_restore(rows["base"],rows["restore"])
        response[key]={stim:stimulus_response(rows["base"],rows[stim]) for stim in STIM[1:-1]}
    need(all(len(x)==6 for x in response.values()),"stream_probe_shape")
    out.update(status=STATUS,phase="complete",sample_method=m["sample_method"],measured_stimuli=len(STIM),
               independent_mesh_channel_mutations=6,authored_mesh_stream_gpu_readback_verified=True,
               all_taps_preserved_observed_output_alpha=True,independent_sample_alpha_bit_parity=True,
               mesh_stimulus_aba_bit_parity=True,restored_neutral_pixel_parity=True,
               saved_keyword_diagnostic_route_matches=True,exact_same_export_material_retained=True,
               measured_inputs_are_instrumented_diagnostic_observations=True,
               response_by_source_arm=response)

def verify(a,out):
    q=imported.checked_receipt(a.private,a.run_id,a.exit_code);need(q["status"]==imported.STATUS,"baseline_import")
    p=a.private;packet=imported.read(p/"packet.json",65536);m=imported.read(p/"probe.json",65536)
    validate(m,a.run_id,packet["items"][0]["sha"]);hashes={x["name"]:x["sha"] for x in m["arms"]}
    refbytes=same.bounded(p/"live-reference.json",LIMIT);need(digest(refbytes)==m["referenceSha"],"probe_digest")
    ref=json.loads(refbytes);need(ref["runId"]==a.run_id and ref["active"]==m["active"],"probe_identity")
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
    return 0 if out["status"] in (STATUS,STAGED,TRANSFERRED) else 2
if __name__=="__main__":raise SystemExit(main())
