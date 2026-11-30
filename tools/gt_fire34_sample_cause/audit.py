"""Fire34 exact material sample-site counterfactual (private diagnostic only).

Join the original compiled DXBC sample operand pair to the source texture
property/sampler and exact named HLSL call. Pass-through, last-sample tap,
alpha-zero and alpha-one variants replace only that source call, plus the
tap's diagnostic output. Never alter the original Material/Texture2D files.
No private source, identifiers, values or frame data leave the runner.
"""
import argparse,json,re,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,classify_samples,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract,compile_stage
from tools.gt_fire34_vertex_repair import audit as repair
from tools.gt_fire34_raster_split import audit as split
from tools.gt_fire34_interstage import audit as link
from tools.gt_fire34_fragment_inputs import audit as inputs
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import (variant_parameter_layout,original_names_and_registers,
    verify_sample_bindings,bind_stage_parameters)
from scripts.gt_particle108_source_sampling_pairs import sample_operand_pairs
from scripts.gt_resource_register_contract import mask_noncode,registered_resources
from scripts.b25_foam_cb_namebridge import original_name_registry

STATUS="OBSERVED_FIRE34_SAMPLE_SITE_ALPHA_COUNTERFACTUAL"
STAGED="FIRE34_PRIVATE_SAMPLE_CAUSE_STAGED"
FALSE=dict(inputs.FALSE,original_sample_runtime_equivalence_verified=False,
           original_fragment_numeric_equivalence_verified=False)
NAMES=("neutral_original","route","passthrough","tap","alpha_zero","alpha_one")
STIM=inputs.STIM
SENTINEL=(-2.,-2.,-2.,-2.)
PREFIX="GT_Fire34_Diag_"
METHODS=("Sample","SampleLevel","SampleBias","SampleGrad")

def matching_end(code,start,left,right):
    need(start<len(code) and code[start]==left,"balanced_scope")
    depth=0
    for i in range(start,len(code)):
        c=code[i]
        if c==left:depth+=1
        elif c==right:
            depth-=1
            if depth==0:return i+1
    raise ValueError("balanced_scope")

def call_span(text,texture,sampler):
    code=mask_noncode(text)
    need(re.fullmatch(r"[A-Za-z_]\w*",texture) is not None and re.fullmatch(r"[A-Za-z_]\w*",sampler) is not None,"sample_identity")
    # Require the exact named source sampler and a float4 texture declaration.
    resources=registered_resources(text)
    t=[m for m in resources if m[2]==texture and m[3]=="t"]
    s=[m for m in resources if m[2]==sampler and m[3]=="s"]
    need(len(t)==len(s)==1 and t[0][1].startswith("Texture2D") and s[0][1]=="SamplerState","sample_declarations")
    pattern=r"\b"+re.escape(texture)+r"\s*\.\s*([A-Za-z_]\w*)\s*\("
    matches=list(re.finditer(pattern,code))
    need(len(matches)==1 and matches[0][1] in METHODS,"sample_call_population")
    m=matches[0];end=matching_end(code,m.end()-1,"(",")")
    arg=code[m.end():end-1]
    need(re.match(r"\s*"+re.escape(sampler)+r"\s*,",arg) is not None,"sample_sampler_call")
    return m.start(),end

def tap_output(text):
    code=mask_noncode(text)
    matches=list(re.finditer(r"\bSPIRV_Cross_Output\s+main\s*\(\s*SPIRV_Cross_Input\s+[A-Za-z_]\w*\s*\)\s*\{",code))
    need(len(matches)==1,"fragment_entry_shape")
    entry=matches[0];start=entry.end();stop=matching_end(code,start-1,"{","}")-1
    returns=list(re.finditer(r"\breturn\s+([A-Za-z_]\w*)\s*;",code[start:stop]))
    need(len(returns)==1,"fragment_return_shape")
    ret=returns[0];var=ret[1];at=start+ret.start()
    fields=link.output_fields(text)
    color=[n for n,(typ,semantic,index) in fields.items() if typ=="float4" and semantic=="SV_TARGET" and index==0]
    need(len(color)==1,"fragment_color_output_shape")
    need(re.search(r"\bSPIRV_Cross_Output\s+"+re.escape(var)+r"\b",code[start:at]) is not None,"fragment_return_shape")
    # Explicit sentinel per invocation. The tap returns the last evaluation
    # at the authenticated call site (not an assertion of single execution).
    text=text[:at]+var+"."+color[0]+" = "+PREFIX+"Value;\n    "+text[at:]
    return text[:start]+"\n    "+PREFIX+"Value = float4(-2.0,-2.0,-2.0,-2.0);\n"+text[start:]

def instrument(text,texture,sampler,mode):
    need(mode in ("passthrough","tap","alpha_zero","alpha_one"),"sample_mode")
    need(PREFIX not in text,"probe_symbol_collision")
    start,stop=call_span(text,texture,sampler);call=text[start:stop]
    wrapper=PREFIX+"Sample"
    value=PREFIX+"Value"
    statement={"passthrough":"return x;","tap":value+" = x; return x;",
               "alpha_zero":"x.a = 0.0; return x;","alpha_one":"x.a = 1.0; return x;"}[mode]
    header=("static float4 "+value+";\n" if mode=="tap" else "")+"float4 "+wrapper+"(float4 x) { "+statement+" }\n"
    patched=text[:start]+wrapper+"("+call+")"+text[stop:]
    need(patched.replace(wrapper+"("+call+")",call,1)==text,"sample_call_only_change")
    if mode=="tap":patched=tap_output(patched)
    return header+patched

def prepare(a):
    p=a.source_private
    m=imported.read(p/"split.json",65536)
    baseline=same.bounded(p/"candidate.shader",repair.SIZE)
    neutral=same.bounded(p/"split-neutral_original.shader",repair.SIZE)
    need(m["runId"]==a.run_id and m["baselineSha"]==split.sha(baseline)
         and {x["name"]:x["sha"] for x in m["arms"]}["neutral_original"]==split.sha(neutral),"prior_split_identity")
    text=neutral.decode("utf8");saved={}
    def identify(s,m,t,mat,slot,uv):
        saved["keywords"]=link.saved_keywords(mat)
    shader,slot=select_shader(a.original,a.manifest,admit_identity=identify)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];pass_,=sub["m_Passes"]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(pass_["progVertex"],pass_["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    need(saved["keywords"]<={keyword},"saved_keyword_scope")
    active=keyword in saved["keywords"]
    names=original_name_registry(pass_["m_NameIndices"]);original={};pair={};total=0
    with TemporaryDirectory(prefix="gt-fire34-private-sample-site-",dir=p) as temp:
        root=Path(temp)
        for enabled,key in routes.items():
            bucket,index,meta=groups[1][key]
            dx,_=linked_program(meta,tables[0],0)
            folder=root/str(int(enabled));folder.mkdir(mode=0o700)
            layout=variant_parameter_layout(pass_["progFragment"],tables[0],bucket,index)
            tx,sm=original_names_and_registers(pass_["progFragment"],pass_["m_NameIndices"],layout["resources"])
            samples=sample_operand_pairs(dx)
            need(classify_samples(samples,tx,sm,slot)==1 and verify_sample_bindings(dx,tx,sm)==len(samples),"source_sample_identity")
            target,=[(t,s) for t,s,_ in samples if tx[t]==slot]
            tr=translate(dx,0,folder)
            need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
            named,_,_,stats=bind_stage_parameters((folder/"private.hlsl").read_text(),dx,0,pass_["progFragment"],pass_["m_NameIndices"],names,layout,folder/"named")
            need(stats["original_DXBC_sample_operand_pairs_verified"]==len(samples),"source_sample_identity")
            original[enabled]=named;pair[enabled]=(tx[target[0]],sm[target[1]])
            call_span(named,*pair[enabled]);total+=1
        variants={"neutral_original":text,"route":inputs.patch_fragments(text,original,{k:inputs.constant(v) for k,v in inputs.MARKERS.items()})}
        for mode in NAMES[2:]:
            variants[mode]=inputs.patch_fragments(text,original,{k:instrument(original[k],*pair[k],mode) if k==active else inputs.constant(SENTINEL) for k in (False,True)})
        compiles=matches=0
        for enabled in (False,True):
            baseline_vs=None
            for name in NAMES:
                body=split.body(variants[name],keyword)
                vs=compile_stage(body,1,keyword,enabled,root)
                compile_stage(body,0,keyword,enabled,root);compiles+=2
                if baseline_vs is None:baseline_vs=vs
                else:matches+=int(vs==baseline_vs)
        need(compiles==24 and matches==10,"probe_vertex_binary_drift")
    packet=dict(runId=a.run_id,baselineSha=split.sha(baseline),active=active,arms=[])
    for name in NAMES:
        raw=variants[name].encode("utf8");need(0<len(raw)<=repair.SIZE,"variant_size")
        dst=p/("probe-"+name+".shader")
        with dst.open("xb") as f:f.write(raw)
        dst.chmod(0o600);packet["arms"].append(dict(name=name,sha=split.sha(raw)))
    with (p/"probe.json").open("x",encoding="utf8") as f:json.dump(packet,f)
    (p/"probe.json").chmod(0o600)
    return dict(status=STAGED,phase="complete",source_routes=2,exact_material_sample_sites=total,
                validated_compiles=compiles,vertex_stage_binary_matches=matches,
                sample_alpha_only_counterfactual=True,**FALSE)

def validate(m,run_id,baseline):
    need(m["runId"]==run_id and m["baselineSha"]==baseline and type(m["active"]) is bool,"probe_identity")
    need([x["name"] for x in m["arms"]]==list(NAMES),"probe_population")

def transfer(a):
    p=a.source_private;q=a.private
    packet=imported.read(q/"packet.json",65536);m=imported.read(p/"probe.json",65536)
    need(packet["runId"]==a.run_id,"probe_identity")
    validate(m,a.run_id,packet["items"][0]["sha"])
    for item in m["arms"]:
        name="probe-"+item["name"]+".shader"
        need(split.sha(same.bounded(p/name,repair.SIZE))==item["sha"] and not (q/name).exists(),"probe_digest")
        shutil.copyfile(p/name,q/name);(q/name).chmod(0o600)
    need(not (q/"probe.json").exists(),"probe_identity")
    shutil.copyfile(p/"probe.json",q/"probe.json");(q/"probe.json").chmod(0o600)
    return dict(status="FIRE34_SAMPLE_CAUSE_TRANSFERRED",private_variants=6,**FALSE)

def same_color(a,b):return all(split.close(x,y) for x,y in zip(a,b))
def sample_stats(p,original):
    sampled={i:v for i,v in p.items() if not same_color(v,SENTINEL)}
    need(all(-split.TOL<=x<=1+split.TOL for v in sampled.values() for x in v),"sample_normalized_range")
    pos=sum(v[3]>split.TOL for v in sampled.values())
    return dict(coverage=len(p),sample_executed_pixels=len(sampled),sample_not_observed_pixels=len(p)-len(sampled),
                positive_sample_alpha=pos,near_zero_sample_alpha=len(sampled)-pos,
                positive_sample_but_no_positive_output_alpha=sum(v[3]>split.TOL and original[i][3]<=split.TOL for i,v in sampled.items()))

def evaluate(m,arms):
    validate(m,m["runId"],m["baselineSha"])
    expected={"baseline","rollback","route-white"}|{n+"-"+s for n in NAMES if n!="route" for s in STIM}
    need(set(arms)==expected,"probe_population")
    b=arms["baseline"];r=arms["rollback"]
    split.frames(b);split.frames(r)
    for k in b:need(all(split.close(x,y) for x,y in zip(b[k],r[k])),"rollback_drift")
    for f in arms.values():need(all(split.close(x,y) for x,y in zip(b["control"],f["control"])),"canary_drift")
    route=inputs.pixels(arms["route-white"])
    need(all(same_color(v,inputs.MARKERS[m["active"]]) for v in route.values()),"saved_route_marker_mismatch")
    all_q={};observations={}
    for stim in STIM:
        q={name:inputs.pixels(arms[name+"-"+stim]) for name in NAMES if name!="route"}
        need(all(v.keys()==route.keys() for v in q.values()),"stimulus_coverage_drift")
        raw=q["neutral_original"]
        need(inputs.delta(raw,q["passthrough"],15)==0,"passthrough_pixel_drift")
        observations[stim]=dict(original_alpha=inputs.alpha_stats(raw),sample=sample_stats(q["tap"],raw),
            alpha_zero=inputs.alpha_stats(q["alpha_zero"]),alpha_one=inputs.alpha_stats(q["alpha_one"]),
            zero_vs_original_alpha_changed_pixels=inputs.delta(raw,q["alpha_zero"],8),
            one_vs_original_alpha_changed_pixels=inputs.delta(raw,q["alpha_one"],8),
            one_vs_zero_alpha_changed_pixels=inputs.delta(q["alpha_zero"],q["alpha_one"],8),
            one_vs_zero_rgb_changed_pixels=inputs.delta(q["alpha_zero"],q["alpha_one"],7))
        all_q[stim]=q
    return dict(saved_keyword_diagnostic_route_matches=True,rollback_pixel_parity=True,
                passthrough_pixel_parity=True,probe_coverage=len(route),stimuli=observations,
                tap_uv_stimulus_rgba_changed_pixels=inputs.delta(all_q["white"]["tap"],all_q["uv"]["tap"],15),
                tap_vertex_alpha_stimulus_rgba_changed_pixels=inputs.delta(all_q["white"]["tap"],all_q["alpha"]["tap"],15))

def verify(a):
    q=imported.checked_receipt(a.private,a.run_id,a.exit_code)
    need(q["status"]==imported.STATUS,"baseline_import")
    packet=imported.read(a.private/"packet.json",65536);m=imported.read(a.private/"probe.json",65536)
    validate(m,a.run_id,packet["items"][0]["sha"])
    hashes={x["name"]:x["sha"] for x in m["arms"]}
    for k,v in hashes.items():need(split.sha(same.bounded(a.private/("probe-"+k+".shader"),repair.SIZE))==v,"probe_digest")
    arm_hash={"baseline":m["baselineSha"],"rollback":m["baselineSha"],"route-white":hashes["route"]}
    for name in NAMES:
        if name!="route":
            for stim in STIM:arm_hash[name+"-"+stim]=hashes[name]
    arms={}
    for name,digest in arm_hash.items():
        row=imported.read(a.private/("arm-"+name+".json"),2*1024*1024)
        need(row.get("runId")==a.run_id and row.get("arm")==name and row.get("shaderSha")==digest
             and row.get("referencesAndFilesVerified") is True,"arm_identity")
        arms[name]=row["frames"]
    end=imported.read(a.private/"probe-complete.json",65536)
    need(end==dict(runId=a.run_id,baselineRestored=True,allArmsVerified=True),"rollback_receipt")
    return dict(status=STATUS,phase="complete",**evaluate(m,arms),
                gpu_alpha_texels=q["gpu_alpha_texels"],gpu_alpha_mismatches=q["gpu_alpha_mismatches"],
                **{**FALSE,"original_material_binding_verified":True})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x is not None),"unsafe_report")
    try:out={"prepare":prepare,"transfer":transfer,"verify":verify}[a.mode](a)
    except Exception as e:
        allowed={"balanced_scope","sample_identity","sample_declarations","sample_call_population","sample_sampler_call",
                 "fragment_entry_shape","fragment_return_shape","fragment_color_output_shape","sample_mode","probe_symbol_collision",
                 "sample_call_only_change","prior_split_identity","program_table","route_population","saved_keyword_scope",
                 "source_sample_identity","translation","fragment_arms","exact_fragment_body_mismatch","non_fragment_drift",
                 "probe_vertex_binary_drift","variant_size","probe_identity","probe_population","probe_digest",
                 "sample_normalized_range","probe_no_coverage","stimulus_coverage_drift","rollback_drift","canary_drift",
                 "saved_route_marker_mismatch","passthrough_pixel_drift","baseline_import","arm_identity","rollback_receipt",
                 "frame_schema","frame_shape","repeat_drift","neutral_background_dependency","candidate_stage_compile","candidate_stage_validate"}
        out=dict(status="INCONCLUSIVE",phase=a.mode,failure_reason=str(e) if str(e) in allowed else "private_failure_"+type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,STAGED,"FIRE34_SAMPLE_CAUSE_TRANSFERRED") else 2
if __name__=="__main__":raise SystemExit(main())
