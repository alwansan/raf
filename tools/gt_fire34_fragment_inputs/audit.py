"""Private Fire34 source-linked interpolant and original fragment stimulus draw.
Same imported material, native texture and metadata; probes are diagnostic only.
Only public-safe counts leave scratch. No original identifiers or frames.
"""
import argparse,json,re,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract,compile_stage
from tools.gt_fire34_vertex_abi.audit import fields,input_signature
from tools.gt_fire34_vertex_repair import audit as repair
from tools.gt_fire34_raster_split import audit as split
from tools.gt_fire34_interstage import audit as link
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import variant_parameter_layout,bind_stage_parameters
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.t3_spirv_interface_name_drift import read_reflection

STATUS="OBSERVED_FIRE34_FRAGMENT_INPUT_STIMULUS"
STAGED="FIRE34_PRIVATE_FRAGMENT_INPUT_PROBES_STAGED"
FALSE=dict(split.FALSE,original_fragment_input_runtime_equivalence_verified=False)
FM="\n#elif defined(SHADER_STAGE_FRAGMENT)\n"
END="\n#else\n#error Unsupported_stage\n#endif\n"
STIM=("white","alpha","uv")
NAMES=("neutral_original","route","color","texcoord")
MARKERS={False:(.25,.125,.75,.5),True:(.75,.125,.25,.5)}
WRONG=(-2.,-2.,-2.,-2.)

def constant(values):
    return "float4 main() : SV_Target { return float4("+",".join(str(v) for v in values)+"); }"

def patch_fragments(text,original,replacements):
    need(set(original)==set(replacements)=={False,True},"fragment_arms")
    starts=[m.end() for m in re.finditer(re.escape(FM),text)]
    need(len(starts)==2,"fragment_arms")
    edits=[]
    for enabled,start in zip((True,False),starts):
        stop=text.index(END,start)
        need(text[start:stop]==original[enabled],"exact_fragment_body_mismatch")
        edits.append((start,stop,replacements[enabled]))
    result=text
    for start,stop,value in reversed(edits):result=result[:start]+value+result[stop:]
    def envelope(s):
        return re.sub(re.escape(FM)+r".*?"+re.escape(END),lambda _:FM+"BODY"+END,s,flags=re.S)
    need(envelope(result)==envelope(text),"non_fragment_drift")
    return result

def prepare(a):
    p=a.source_private
    manifest=imported.read(p/"split.json",65536)
    baseline=same.bounded(p/"candidate.shader",repair.SIZE)
    neutral=same.bounded(p/"split-neutral_original.shader",repair.SIZE)
    need(manifest["runId"]==a.run_id and manifest["baselineSha"]==split.sha(baseline)
         and {x["name"]:x["sha"] for x in manifest["arms"]}["neutral_original"]==split.sha(neutral),"prior_split_identity")
    text=neutral.decode("utf8")
    saved={}
    def identify(s,m,t,mat,slot,uv):
        saved["keywords"]=link.saved_keywords(mat)
    shader,_=select_shader(a.original,a.manifest,admit_identity=identify)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];pass_,=sub["m_Passes"]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(pass_["progVertex"],pass_["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    need(saved["keywords"]<={keyword},"saved_keyword_scope")
    active=keyword in saved["keywords"]
    names=original_name_registry(pass_["m_NameIndices"]);original={};probes={}
    with TemporaryDirectory(prefix="gt-fire34-private-input-stimulus-",dir=p) as temp:
        root=Path(temp)
        for enabled,key in routes.items():
            data={}
            for stage,field,group in ((1,"progVertex",groups[0]),(0,"progFragment",groups[1])):
                bucket,index,meta=group[key];dx,_=linked_program(meta,tables[0],stage)
                folder=root/("r"+str(int(enabled))+"s"+str(stage));folder.mkdir(mode=0o700)
                tr=translate(dx,stage,folder)
                need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
                raw=(folder/"private.hlsl").read_text()
                layout=variant_parameter_layout(pass_[field],tables[0],bucket,index)
                named,_,_,_=bind_stage_parameters(raw,dx,stage,pass_[field],pass_["m_NameIndices"],names,layout,folder/"named")
                parser=link.output_fields if stage==1 else fields
                need(parser(raw)==parser(named),"named_interface_drift")
                data[stage]=dict(dx=dx,text=named,reflection=read_reflection(folder/"original.spv"),fields=parser(named))
            v,f=data[1],data[0]
            original[enabled]=f["text"]
            counts,rows=link.compare_link(link.output_signature(v["dx"]),input_signature(f["dx"]),
                                        v["reflection"],f["reflection"],v["fields"],f["fields"])
            expected=2 if enabled==active else 3
            need(counts["fragment_used_rows"]==counts["interstage_reflection_joined_rows"]==counts["generated_semantic_match_rows"]==len(rows)==expected,"prior_interstage_drift")
            if enabled==active:
                probes={x["category"].lower():x for x in rows}
                need(set(probes)=={"color","texcoord"},"saved_route_probe_population")
        variants={"neutral_original":text,"route":patch_fragments(text,original,{k:constant(v) for k,v in MARKERS.items()})}
        for name in ("color","texcoord"):
            variants[name]=patch_fragments(text,original,{k:link.make_probe(original[k],probes[name]) if k==active else constant(WRONG) for k in (False,True)})
        compiles=matches=0
        for enabled in (False,True):
            baseline_vs=None
            for name in NAMES:
                body=split.body(variants[name],keyword)
                vs=compile_stage(body,1,keyword,enabled,root)
                compile_stage(body,0,keyword,enabled,root);compiles+=2
                if baseline_vs is None:baseline_vs=vs
                else:matches+=int(vs==baseline_vs)
        need(compiles==16 and matches==6,"probe_vertex_binary_drift")
    packet=dict(runId=a.run_id,baselineSha=split.sha(baseline),active=active,
                inputs={name:dict(width=probes[name]["width"],usedMask=probes[name]["used"]) for name in ("color","texcoord")},arms=[])
    for name in NAMES:
        raw=variants[name].encode("utf8");need(0<len(raw)<=repair.SIZE,"variant_size")
        dst=p/("probe-"+name+".shader")
        with dst.open("xb") as f:f.write(raw)
        dst.chmod(0o600);packet["arms"].append(dict(name=name,sha=split.sha(raw)))
    with (p/"probe.json").open("x",encoding="utf8") as f:json.dump(packet,f)
    (p/"probe.json").chmod(0o600)
    return dict(status=STAGED,phase="complete",original_fragment_routes=2,saved_route_probes=2,
                validated_compiles=compiles,vertex_stage_binary_matches=matches,**FALSE)

def validate(m,run_id,baseline):
    need(m["runId"]==run_id and m["baselineSha"]==baseline and type(m["active"]) is bool,"probe_identity")
    need(set(m["inputs"])=={"color","texcoord"} and [x["name"] for x in m["arms"]]==list(NAMES),"probe_population")
    for q in m["inputs"].values():
        need(set(q)=={"width","usedMask"} and type(q["width"]) is int and 1<=q["width"]<=4
             and type(q["usedMask"]) is int and 0<q["usedMask"]<1<<q["width"],"probe_input_shape")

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
    return dict(status="FIRE34_FRAGMENT_INPUT_PROBES_TRANSFERRED",private_variants=4,**FALSE)

def pixels(f):
    metrics=split.frames(f,neutral=True);result={}
    for i in range(0,4096,4):
        x=f["black"][i:i+4];y=f["gray"][i:i+4]
        untouched=all(split.close(a,b) for a,b in zip(x,(0.,0.,0.,.375))) and all(split.close(a,b) for a,b in zip(y,(.5,.5,.5,.375)))
        if not untouched:result[i//4]=x
    need(len(result)==metrics["overwritten_rgba_pixels"] and result,"probe_no_coverage")
    return result

def alpha_stats(p):
    return dict(coverage=len(p),positive_alpha=sum(x[3]>split.TOL for x in p.values()),
                negative_alpha=sum(x[3]<-split.TOL for x in p.values()),
                near_zero_alpha=sum(abs(x[3])<=split.TOL for x in p.values()))

def delta(a,b,mask):
    need(a.keys()==b.keys(),"stimulus_coverage_drift")
    return sum(any(mask&(1<<j) and not split.close(a[i][j],b[i][j]) for j in range(4)) for i in a)

def evaluate(m,arms):
    validate(m,m["runId"],m["baselineSha"])
    expected={"baseline","rollback","route-white"}|{n+"-"+s for n in NAMES if n!="route" for s in STIM}
    need(set(arms)==expected,"probe_population")
    b=arms["baseline"];r=arms["rollback"]
    split.frames(b);split.frames(r)
    for k in b:need(all(split.close(x,y) for x,y in zip(b[k],r[k])),"rollback_drift")
    for f in arms.values():
        need(all(split.close(x,y) for x,y in zip(b["control"],f["control"])),"canary_drift")
    route=pixels(arms["route-white"])
    need(all(all(split.close(a,b) for a,b in zip(v,MARKERS[m["active"]])) for v in route.values()),"saved_route_marker_mismatch")
    raw={s:pixels(arms["neutral_original-"+s]) for s in STIM}
    need(all(x.keys()==route.keys() for x in raw.values()),"stimulus_coverage_drift")
    observations={}
    for name in ("color","texcoord"):
        row=m["inputs"][name]
        q={s:pixels(arms[name+"-"+s]) for s in STIM}
        need(all(x.keys()==route.keys() for x in q.values()),"stimulus_coverage_drift")
        need(all(abs(v[j])<=split.TOL for values in q.values() for v in values.values() for j in range(row["width"],4)),"probe_padding")
        mask=row["usedMask"]
        observations[name]=dict(used_lanes=mask.bit_count(),coverage=len(q["white"]),
             white_nonzero_used_pixels=sum(any(mask&(1<<j) and abs(v[j])>split.TOL for j in range(4)) for v in q["white"].values()),
             white_used_lane_nonzero_pixels=[sum(abs(v[j])>split.TOL for v in q["white"].values()) for j in range(row["width"]) if mask&(1<<j)],
             alpha_stimulus_changed_used_pixels=delta(q["white"],q["alpha"],mask),
             uv_stimulus_changed_used_pixels=delta(q["white"],q["uv"],mask))
    return dict(saved_keyword_diagnostic_route_matches=True,rollback_pixel_parity=True,
                probe_coverage=len(route),input_observations=observations,
                original_neutral_alpha={s:alpha_stats(q) for s,q in raw.items()},
                original_neutral_alpha_stimulus_changed=delta(raw["white"],raw["alpha"],8),
                original_neutral_uv_stimulus_alpha_changed=delta(raw["white"],raw["uv"],8))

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
        allowed={"fragment_arms","exact_fragment_body_mismatch","non_fragment_drift","prior_split_identity","program_table",
                 "route_population","saved_keyword_scope","translation","named_interface_drift","prior_interstage_drift",
                 "saved_route_probe_population","probe_vertex_binary_drift","variant_size","probe_identity","probe_population",
                 "probe_input_shape","probe_digest","probe_no_coverage","stimulus_coverage_drift","rollback_drift","canary_drift",
                 "saved_route_marker_mismatch","probe_padding","baseline_import","arm_identity","rollback_receipt",
                 "frame_schema","frame_shape","repeat_drift","neutral_background_dependency","candidate_stage_compile","candidate_stage_validate"}
        out=dict(status="INCONCLUSIVE",phase=a.mode,failure_reason=str(e) if str(e) in allowed else "private_failure_"+type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,STAGED,"FIRE34_FRAGMENT_INPUT_PROBES_TRANSFERRED") else 2
if __name__=="__main__":raise SystemExit(main())
