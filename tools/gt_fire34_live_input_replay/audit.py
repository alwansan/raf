"""Private measured-input replay of Fire34 direct source arithmetic.
The two-lane taps retain the original alpha in the same invocation, reject
missing/repeated register and sample evaluation, and never publish pixels.
Different tap arms are diagnostic observations, not an uninstrumented GPU trace.
"""
import argparse,json,math,re,hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_reemit_unity import audit as prior
from tools.gt_fire34_compiled_bundle import numeric_compare as compiled
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_dynamic_numeric import audit as dyn
from tools.gt_fire34_fragment_inputs import audit as inputs
from tools.gt_fire34_sample_cause import audit as cause
from tools.gt_fire34_raster_split import audit as split
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from tools.gt_fire34_uniform_lanes import audit as lanes
from scripts.gt_resource_register_contract import mask_noncode
need=n.need
STATUS="OBSERVED_FIRE34_PAIRED_MEASURED_INPUT_COUNTERFACTUAL"
STAGED="FIRE34_PRIVATE_LIVE_INPUT_REPLAY_STAGED"
TRANSFERRED="FIRE34_PRIVATE_LIVE_INPUT_REPLAY_TRANSFERRED"
FALSE=dict(prior.FALSE,original_editor_bound_pipeline_binary_verified=False,
           original_measured_inputs_runtime_equivalence_verified=False)
ROLES=("uniform","sample","color","texcoord")
TAPS=tuple(r+str(i) for r in ROLES for i in (0,1))
LITERAL_TAPS=tuple("literal_"+name for name in TAPS)
NAMES=("neutral_original","route",*TAPS,"neutral_source",*LITERAL_TAPS,"neutral_restored")
PROPS=("baseline","uniform0","neutral_source","neutral_restored","rollback")
PREFIX="GT_Fire34_LiveReplay_"
LIMIT=16*1024*1024
def digest(raw):return hashlib.sha256(raw).hexdigest()
def write(path,raw):
    with path.open("xb") as f:f.write(raw)
    path.chmod(0o600)
def bodies(text):
    starts=[m.end() for m in re.finditer(re.escape(inputs.FM),text)]
    need(len(starts)==2,"fragment_arms")
    return {enabled:text[start:text.index(inputs.END,start)] for enabled,start in zip((True,False),starts)}
def entry(text):
    code=mask_noncode(text)
    m=list(re.finditer(r"\bSPIRV_Cross_Output\s+main\s*\(\s*SPIRV_Cross_Input\s+([A-Za-z_]\w*)\s*\)\s*\{",code))
    need(len(m)==1,"fragment_entry_shape")
    start=m[0].end();stop=cause.matching_end(code,start-1,"{","}")-1
    returns=list(re.finditer(r"\breturn\s+([A-Za-z_]\w*)\s*;",code[start:stop]))
    need(len(returns)==1,"fragment_return_shape")
    at=start+returns[0].start();var=returns[0][1]
    color=[f for f,(t,s,i) in prior.link.output_fields(text).items() if (t,s,i)==("float4","SV_TARGET",0)]
    need(len(color)==1 and re.search(r"\bSPIRV_Cross_Output\s+"+re.escape(var)+r"\b",code[start:at]),"fragment_color_output_shape")
    return start,at,m[0][1],var+"."+color[0]
def wrap(text,span):
    a,b=span;call=text[a:b];wrapper=PREFIX+"Tap";value=PREFIX+"Value";counter=PREFIX+"Count"
    patch=text[:a]+wrapper+"("+call+")"+text[b:]
    need(patch.replace(wrapper+"("+call+")",call,1)==text,"live_tap_call_drift")
    return ("static float4 "+value+";\nstatic uint "+counter+";\nfloat4 "+wrapper+
            "(float4 x){"+value+"=x;"+counter+"++;return x;}\n")+patch
def instrument(text,role,pair,ref,register,*,literal=False):
    need(PREFIX not in text and role in ROLES and pair in (0,1),"live_tap_shape")
    initialization="";marker="1.0"
    if role in ("uniform","sample"):
        if role=="uniform":
            spans=lanes.call_spans(text,*register);need(len(spans)==1,"uniform_named_access");span=spans[0]
            if literal:
                # Measure the effective returned literal vector, not the original
                # inner register value that the diagnostic overwrites.
                begin,end=span;outer=cause.PREFIX+"Uniform("
                need(begin>=len(outer) and text[begin-len(outer):begin]==outer and text[end:end+1]==")","literal_effective_register")
                span=(begin-len(outer),end+1)
        else:span=cause.call_span(text,ref["texture"],ref["sampler"])
        text=wrap(text,span);value=PREFIX+"Value";counter=PREFIX+"Count"
        initialization=value+"=float4(0,0,0,0);"+counter+"=0u;"
        marker="("+counter+"==1u ? 1.0 : 0.0)"
    else:
        j=[x for x in ref["interfaces"] if x["category"].lower()==role]
        need(len(j)==1,"live_tap_input_join");j=j[0]
        fields=n.fields(text);field=j["field"];width=j["width"]
        need(field in fields and 1<=width<=4 and fields[field][0]==("float" if width==1 else "float"+str(width)),"live_tap_input_join")
        need(fields[field][1]+str(fields[field][2])==j["generated_semantic"],"live_tap_input_join")
        _,_,arg,_=entry(text);field=arg+"."+field
        value=field if width==4 else "float4("+field+","+",".join("0.0" for _ in range(4-width))+")"
    start,at,_,target=entry(text);swizzle=("xy","zw")[pair]
    expression="float4("+target+".a,("+value+")."+swizzle+","+marker+")"
    return text[:start]+"\n"+initialization+"\n"+text[start:at]+target+"="+expression+";\n"+text[at:]
def exact_register(text,ref,source_lanes):
    reg=ref["offset"]//16;need(ref["offset"]%16==0,"uniform_register_shape")
    slots={int(x) for x in re.findall(r"\bfloat4\s+raft921_cb(\d+)_read\s*\(",mask_noncode(text))}
    found=[]
    for slot in slots:
        try:
            _,name=prior.dynamic_expressions(text,slot,reg,source_lanes)
            if name==ref["uniform"] and len(lanes.call_spans(text,slot,reg))==1:found.append((slot,reg))
        except ValueError:continue
    need(len(found)==1,"uniform_named_access")
    return found[0]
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
    for role in ROLES:
        for pair in (0,1):
            replacement=instrument(original[active],role,pair,ref,register)
            variants[role+str(pair)]=inputs.patch_fragments(neutral,original,{k:replacement if k==active else original[k] for k in (False,True)})
    variants["neutral_source"]=arm("neutral_source")
    literal_body=lanes.instrument(original[active],*register,"source_values",m["lanes"])
    need(bodies(variants["neutral_source"])[active]==literal_body
         and bodies(variants["neutral_source"])[not active]==original[not active],"literal_source_identity")
    literal_original=bodies(variants["neutral_source"])
    for role in ROLES:
        for pair in (0,1):
            replacement=instrument(literal_body,role,pair,ref,register,literal=True)
            variants["literal_"+role+str(pair)]=inputs.patch_fragments(variants["neutral_source"],literal_original,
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
        need(compiles==80 and matches==38,"probe_vertex_binary_drift")
    reference=json.dumps(ref,sort_keys=True).encode();write(p/"live-reference.json",reference)
    packet=dict(runId=a.run_id,baselineSha=m["baselineSha"],active=active,lanes=m["lanes"],referenceSha=digest(reference),arms=[])
    for name,text in variants.items():
        raw=text.encode();need(0<len(raw)<=LIMIT,"variant_size")
        write(p/("live-"+name+".shader"),raw);packet["arms"].append(dict(name=name,sha=digest(raw)))
    write(p/"live-probe.json",json.dumps(packet,sort_keys=True).encode())
    return dict(status=STAGED,source_numeric_admission=True,source_numeric_comparisons=16,
                private_taps=len(TAPS)+len(LITERAL_TAPS),private_variants=len(NAMES),validated_compiles=compiles,vertex_stage_binary_matches=matches,**FALSE)
def validate(m,run_id,baseline):
    need(m["runId"]==run_id and m["baselineSha"]==baseline and type(m["active"]) is bool
         and [x["name"] for x in m["arms"]]==list(NAMES),"probe_identity")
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
def measured(raw,taps,lanes_spec):
    need(set(taps)==set(TAPS) and all(x.keys()==raw.keys() for x in taps.values()),"stimulus_coverage_drift")
    values={};stats={"tap_alpha_mismatches":0,"tap_marker_mismatches":0,"uniform_bit_mismatches":0}
    expected=tuple(prior.bits(r["expected"]) for r in lanes_spec)
    for pixel in sorted(raw):
        roles=[]
        for role in ROLES:
            parts=[]
            for i in (0,1):
                r,g,b,a=taps[role+str(i)][pixel]
                stats["tap_alpha_mismatches"]+=int(not split.close(r,raw[pixel][3]))
                stats["tap_marker_mismatches"]+=int(not split.close(a,1.))
                parts.extend((g,b))
            need(len(parts)==4 and all(math.isfinite(x) for x in parts),"live_tap_shape")
            roles.append(tuple(parts))
        stats["uniform_bit_mismatches"]+=sum(prior.bits(v)!=b for v,b in zip(roles[0],expected))
        values[pixel]=tuple(roles)
    need(stats["tap_marker_mismatches"]==0,"live_tap_execution")
    need(stats["tap_alpha_mismatches"]==0,"live_tap_alpha_perturbed")
    need(stats["uniform_bit_mismatches"]==0,"live_uniform_bit_drift")
    return values,dict(coverage=len(values),**stats)
def choose(values):
    ordered=sorted(values,key=lambda i:(values[i][1][3],i))
    need(len(ordered)>=3,"live_replay_population")
    return (ordered[0],ordered[len(ordered)//2],ordered[-1])
def const_shader(rgba):
    need(len(rgba)==4 and all(math.isfinite(x) for x in rgba),"live_tap_shape")
    return "#version 450\nlayout(location=0) out vec4 color;\nvoid main(){color=vec4("+",".join(repr(float(x)) for x in rgba)+");}\n"
def role_census(dynamic,literal):
    need(dynamic.keys()==literal.keys() and bool(dynamic),"stimulus_coverage_drift")
    result={}
    for i,role in enumerate(ROLES):
        pairs=[(dynamic[k][i],literal[k][i]) for k in dynamic]
        result[role]=dict(bit_changed_pixels=sum(any(prior.bits(a)!=prior.bits(b) for a,b in zip(x,y)) for x,y in pairs),
                          tolerance_changed_pixels=sum(any(not split.close(a,b) for a,b in zip(x,y)) for x,y in pairs),
                          fourth_lane_bit_changed_pixels=sum(prior.bits(x[3])!=prior.bits(y[3]) for x,y in pairs),
                          dynamic_positive_fourth_lane_pixels=sum(x[3]>split.TOL for x,y in pairs),
                          literal_positive_fourth_lane_pixels=sum(y[3]>split.TOL for x,y in pairs))
    return result

def swap_role(base,donor,i):
    need(len(base)==len(donor)==4 and type(i) is int and 0<=i<4,"live_tap_shape")
    return tuple(donor[j] if j==i else base[j] for j in range(4))

def equal(q):
    return q["alpha_different_pixels"]==0 and q["rgba_within_tolerance"] is True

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
    out.update(phase="paired_measured_same_invocation",rollback_pixel_parity=True,saved_keyword_diagnostic_route_matches=True,stimuli={})
    with TemporaryDirectory(prefix="gt-fire34-paired-replay-",dir=a.private) as td:
        root=Path(td);vs=n.compile_glsl(n.VS,"vert",root,"live-replay-vs");expected_input=compiled.expected_inputs(ref)
        for stim in inputs.STIM:
            raw=inputs.pixels(arms["neutral_original-"+stim]);restored=inputs.pixels(arms["neutral_restored-"+stim])
            literal=inputs.pixels(arms["neutral_source-"+stim])
            need(raw.keys()==restored.keys()==literal.keys()==route.keys(),"stimulus_coverage_drift")
            need(inputs.delta(raw,restored,15)==0,"live_aba_pixel")
            result=dict(original_positive_alpha_pixels=inputs.alpha_stats(raw)["positive_alpha"],
                        literal_positive_alpha_pixels=inputs.alpha_stats(literal)["positive_alpha"],replay=[])
            out["stimuli"][stim]=result
            values,stats=measured(raw,{name:inputs.pixels(arms[name+"-"+stim]) for name in TAPS},m["lanes"])
            result["dynamic_tap_stats"]=stats
            fixed,stats2=measured(literal,{name:inputs.pixels(arms["literal_"+name+"-"+stim]) for name in TAPS},m["lanes"])
            result["literal_tap_stats"]=stats2
            result["paired_role_census"]=role_census(values,fixed)
            out["phase"]="paired_measured_numeric_replay"
            # Choose three pixels by the literal arm's measured sample alpha,
            # not by the output alpha or the expected counterfactual result.
            for ordinal,i in enumerate(choose(fixed)):
                with TemporaryDirectory(prefix="case-",dir=root) as folder:
                    d=Path(folder);v=values[i];w=fixed[i]
                    dd=dyn.data_file(d/"dynamic.bin",v);ld=dyn.data_file(d/"literal.bin",w)
                    dr,_,rd=dyn.binary(ref["asm"],expected_input,ref["offset"],v,True,d,"direct-dynamic-runtime")
                    dl,_,_=dyn.binary(ref["asm"],expected_input,ref["offset"],v,False,d,"direct-dynamic-literal")
                    lr,_,rl=dyn.binary(ref["asm"],expected_input,ref["offset"],w,True,d,"direct-literal-runtime")
                    ll,_,_=dyn.binary(ref["asm"],expected_input,ref["offset"],w,False,d,"direct-literal-literal")
                    observed=n.compile_glsl(const_shader(raw[i]),"frag",d,"observed-dynamic")
                    observed_literal=n.compile_glsl(const_shader(literal[i]),"frag",d,"observed-literal")
                    dc=dyn.raster(a.runner,vs,dr,dl,dd);lc=dyn.raster(a.runner,vs,lr,ll,ld)
                    need(equal(dc) and equal(lc),"live_replay_control")
                    q=dict(ordinal=ordinal,dynamic_runtime_vs_literal=dc,literal_runtime_vs_literal=lc,
                           direct_vs_observed_dynamic=dyn.raster(a.runner,vs,dr,observed,dd),
                           direct_vs_observed_literal=dyn.raster(a.runner,vs,lr,observed_literal,ld),
                           residual_runtime_roles=dict(dynamic=rd,literal=rl),role_counterfactuals={})
                    for j,role in enumerate(ROLES):
                        # Replace exactly one measured external role in each
                        # direction. No mutation to the production ShaderLab.
                        forward=swap_role(v,w,j);reverse=swap_role(w,v,j)
                        f,_,_=dyn.binary(ref["asm"],expected_input,ref["offset"],forward,False,d,"forward-"+role)
                        r,_,_=dyn.binary(ref["asm"],expected_input,ref["offset"],reverse,False,d,"reverse-"+role)
                        q["role_counterfactuals"][role]=dict(
                            forward_vs_observed_literal=dyn.raster(a.runner,vs,f,observed_literal,dd),
                            reverse_vs_observed_dynamic=dyn.raster(a.runner,vs,r,observed,ld))
                    result["replay"].append(q)
    rows=[q for s in out["stimuli"].values() for q in s["replay"]]
    need(len(rows)==9 and all(q["dynamic_runtime_vs_literal"]["coverage"]>0 and len(q["role_counterfactuals"])==4 for q in rows),"live_replay_population")
    out.update(status=STATUS,phase="complete",completed_replay_scenarios=9,completed_replay_comparisons=108,
               direct_vs_observed_dynamic_alpha_mismatch_scenarios=sum(q["direct_vs_observed_dynamic"]["alpha_different_pixels"]>0 for q in rows),
               direct_vs_observed_literal_alpha_mismatch_scenarios=sum(q["direct_vs_observed_literal"]["alpha_different_pixels"]>0 for q in rows),
               direct_vs_observed_dynamic_rgba_mismatch_scenarios=sum(not equal(q["direct_vs_observed_dynamic"]) for q in rows),
               direct_vs_observed_literal_rgba_mismatch_scenarios=sum(not equal(q["direct_vs_observed_literal"]) for q in rows),
               role_counterfactual_rgba_matches={role:dict(
                   forward=sum(equal(q["role_counterfactuals"][role]["forward_vs_observed_literal"]) for q in rows),
                   reverse=sum(equal(q["role_counterfactuals"][role]["reverse_vs_observed_dynamic"]) for q in rows)) for role in ROLES},
               measured_sample_and_interpolants=True,all_taps_preserve_observed_alpha=True,
               exact_same_export_material_retained=True,restored_neutral_pixel_parity=True,
               measured_inputs_are_instrumented_diagnostic_observations=True,
               actual_editor_pipeline_not_verified=True)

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
              "live_tap_call_drift","live_tap_shape","live_tap_input_join","uniform_named_access","uniform_register_shape","literal_source_identity","literal_effective_register",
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
