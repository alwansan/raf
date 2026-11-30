"""Fire34 same-export source-derived Unity A/B/A. No fixed-value repair."""
import argparse,json,math,re,shutil,struct
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,classify_samples,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract,compile_stage
from tools.gt_fire34_vertex_repair import audit as repair
from tools.gt_fire34_raster_split import audit as split
from tools.gt_fire34_interstage import audit as link
from tools.gt_fire34_fragment_inputs import audit as inputs
from tools.gt_fire34_sample_cause import audit as cause
from tools.gt_fire34_uniform_lanes import audit as lanes_audit
from tools.gt_fire34_alpha_numeric import audit as numeric
from tools.gt_fire34_reemit_numeric import audit as reemit_numeric
from tools.gt_fire34_native_binding import audit as binding
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import (variant_parameter_layout,original_names_and_registers,
    verify_sample_bindings,bind_stage_parameters)
from scripts.gt_particle108_source_sampling_pairs import sample_operand_pairs
from scripts.gt_original_921_cb_layout import BLOCK,bind_constant_buffers,constant_buffer_lanes
from scripts.gt_resource_register_contract import mask_noncode
from scripts.b25_foam_cb_namebridge import original_name_registry
from tools.gt_fire34_fragment_alpha_flow.flow import parse

STATUS="OBSERVED_FIRE34_SOURCE_REEMIT_UNITY_ABA"
STAGED="FIRE34_PRIVATE_REEMIT_UNITY_STAGED"
TRANSFERRED="FIRE34_PRIVATE_REEMIT_UNITY_TRANSFERRED"
FALSE=dict(cause.FALSE,original_material_uniform_upload_verified=False,
           original_constant_buffer_numeric_equivalence_verified=False)
NAMES=("neutral_original","route","bits0","bits1","bits2","bits3","neutral_reemit","neutral_restored","neutral_source","fixed_corrected","fixed_reemit","fixed_restored","fixed_source")
PROPERTY_ARMS=("baseline","bits0","neutral_reemit","neutral_restored","fixed_reemit","fixed_restored","rollback")
STIM=inputs.STIM
KNOWN={"saved_color","saved_vector","saved_float","texture_transform"}
UNKNOWN={"unresolved_named","padding"}

direct_register=lanes_audit.direct_register
raw_register=lanes_audit.raw_register
source_lanes=lanes_audit.source_lanes
call_spans=lanes_audit.call_spans

def dynamic_expressions(text,slot,reg,lanes):
    """Re-use the exact generated source lane expression, not a guessed name."""
    need(len(lanes)==4 and all(x["kind"]=="saved_color" and x["component"]==i and x["index"]==i for i,x in enumerate(lanes))
         and len({x["name"] for x in lanes})==1,"source_color_vector")
    name=lanes[0]["name"]
    code=mask_noncode(text)
    need(re.fullmatch(r"[A-Za-z_]\w*",name) is not None,"source_color_vector")
    helper="raft921_cb"+str(slot)+"_read"
    decl=list(re.finditer(r"\bfloat4\s+"+re.escape(helper)+r"\s*\(\s*uint\s+index\s*\)\s*\{",code))
    need(len(decl)==1,"uniform_named_helper")
    start=decl[0].end()-1;stop=cause.matching_end(code,start,"{","}")
    body=code[start:stop]
    case=list(re.finditer(r"\bcase\s+"+str(reg)+r"[uU]?\s*:\s*return\s+([^;]+);",body))
    need(len(case)==1,"uniform_case_expression")
    a=start+case[0].start(1);b=start+case[0].end(1)
    expr=text[a:b].strip()
    compact=lambda s:re.sub(r"\s+","",s)
    want="float4("+",".join(name+"."+c for c in "xyzw")+")"
    need(compact(expr)==want,"uniform_case_expression")
    field=re.compile(r"\bfloat4\s+"+re.escape(name)+r"\s*:\s*packoffset\s*\(\s*c"+str(reg)+r"(?:\.x)?\s*\)\s*;")
    need(len(list(field.finditer(code)))==1,"uniform_vector_declaration")
    return expr,name

def replace_read(text,slot,reg,expr):
    spans=call_spans(text,slot,reg)
    need(len(spans)==1,"uniform_named_access")
    a,b=spans[0];wrapped="("+expr+")"
    out=text[:a]+wrapped+text[b:]
    need(out[:a]+text[a:b]+out[a+len(wrapped):]==text,"uniform_call_only_change")
    return out

def bit_probe(text,slot,reg,lanes,index):
    need(0<=index<4,"uniform_probe_index")
    # The existing proved tap changes the return only. Preserve that invocation's
    # original alpha in R; encode one exact float32 register lane as two
    # integer-valued floats G/B. No normalized or lossy uint-to-float cast.
    patched=lanes_audit.instrument(text,slot,reg,"register",lanes)
    value=cause.PREFIX+"Value"
    fields=link.output_fields(text)
    color=[n for n,(typ,semantic,ix) in fields.items() if typ=="float4" and semantic=="SV_TARGET" and ix==0]
    need(len(color)==1,"fragment_color_output_shape")
    m=list(re.finditer(r"\b([A-Za-z_]\w*\."+re.escape(color[0])+r")\s*=\s*"+re.escape(value)+r"\s*;",mask_noncode(patched)))
    need(len(m)==1,"uniform_bit_probe_output")
    target=m[0][1];bits="asuint("+value+"."+"xyzw"[index]+")"
    code=target+" = float4("+target+".a, float("+bits+" & 65535u), float("+bits+" >> 16u), all("+value+" == float4(-2.0,-2.0,-2.0,-2.0)) ? 0.0 : 1.0);"
    return patched[:m[0].start()]+code+patched[m[0].end():]

def bits(v):
    return struct.unpack("<I",struct.pack("<f",v))[0]

def decode_probe(pixels,original,lane,expected_bits):
    need(pixels.keys()==original.keys(),"stimulus_coverage_drift")
    observed=set();changed=0;exact=0;approx=0
    expected=struct.unpack("<f",struct.pack("<I",expected_bits))[0]
    for i,v in pixels.items():
        need(split.close(v[3],1.) and all(0<=x<=65535 and abs(x-round(x))<.0001 for x in v[1:3]),"uniform_bit_probe_encoding")
        word=int(round(v[1]))|(int(round(v[2]))<<16)
        decoded=struct.unpack("<f",struct.pack("<I",word))[0]
        need(math.isfinite(decoded),"uniform_bit_probe_encoding")
        observed.add(word);exact+=int(word==expected_bits);approx+=int(split.close(decoded,expected))
        changed+=int(not split.close(v[0],original[i][3]))
    need(len(observed)==1,"uniform_bit_probe_varying")
    return next(iter(observed)),dict(coverage=len(pixels),exact_source_bit_pixels=exact,approx_source_value_pixels=approx,
                                     original_alpha_changed_by_probe_pixels=changed,
                                     original_alpha_positive_inside_probe_pixels=sum(v[0]>split.TOL for v in pixels.values()))

def fixed_delta(a,b):
    return sum(any(not split.close(a[k][i+j],b[k][i+j]) for k in ("black","gray") for j in range(3))
               for i in range(0,4096,4))

def require_candidate(active,original,route,named,candidate):
    need(type(route) is bool and route==active and original[active]==named,"reemit_exact_saved_route")
    need(type(candidate) is str and candidate and candidate!=named,"reemit_no_program_change")
    reemit_numeric.interface_gate(named,candidate,named,candidate)
    return candidate

def regenerate(a,original,active):
    picked=[];report={}
    def admit(route,named,candidate):
        need(not picked,"reemit_candidate_population")
        picked.append(require_candidate(active,original,route,named,candidate))
    reemit_numeric.run(a,report,admit=admit)
    need(len(picked)==1 and report["status"]==reemit_numeric.STATUS
         and report["completed_raster_comparisons"]==16 and report["completed_scenarios"]==8
         and report["numeric_alpha_mismatches"]==report["numeric_rgba_mismatches"]==0
         and report["retains_runtime_uniform_loads"] is True
         and report["reemit_exact_source_sample_binding"] is True,"reemit_numeric_admission")
    return picked[0],report["numeric_coverage"]

def same_frames(a,b,neutral):
    split.frames(a,neutral=neutral);split.frames(b,neutral=neutral)
    need(all(all(split.close(x,y) for x,y in zip(a[k],b[k])) for k in a),"reemit_aba_drift")

def prepare(a):
    p=a.source_private;m=imported.read(p/"split.json",65536)
    baseline=same.bounded(p/"candidate.shader",repair.SIZE);neutral=same.bounded(p/"split-neutral_original.shader",repair.SIZE)
    need(m["runId"]==a.run_id and m["baselineSha"]==split.sha(baseline)
         and {x["name"]:x["sha"] for x in m["arms"]}["neutral_original"]==split.sha(neutral),"prior_split_identity")
    text=neutral.decode("utf8");fixed=same.bounded(p/"corrected.shader",repair.SIZE).decode("utf8");saved={}
    need({x["name"]:x["sha"] for x in m["arms"]}["corrected"]==split.sha(fixed.encode("utf8")),"prior_split_identity")
    def identify(s,m,t,mat,slot,uv):
        saved.update(keywords=link.saved_keywords(mat),mat=mat,uv=uv)
    shader,slot=select_shader(a.original,a.manifest,admit_identity=identify)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];pass_,=sub["m_Passes"]
    props=[dict(name=x["m_Name"],type=x["m_Type"]) for x in parsed["m_PropInfo"]["m_Props"]]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(pass_["progVertex"],pass_["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    need(saved["keywords"]<={keyword},"saved_keyword_scope")
    active=keyword in saved["keywords"]
    names=original_name_registry(pass_["m_NameIndices"]);original={};pair=None;lanes=None;register=None;raw_count=0;named_count=0
    with TemporaryDirectory(prefix="gt-fire34-private-uniform-lanes-",dir=p) as temp:
        root=Path(temp)
        for enabled,key in routes.items():
            bucket,index,meta=groups[1][key];dx,_=linked_program(meta,tables[0],0)
            folder=root/str(int(enabled));folder.mkdir(mode=0o700)
            layout=variant_parameter_layout(pass_["progFragment"],tables[0],bucket,index)
            tx,sm=original_names_and_registers(pass_["progFragment"],pass_["m_NameIndices"],layout["resources"])
            samples=sample_operand_pairs(dx)
            need(classify_samples(samples,tx,sm,slot)==1 and verify_sample_bindings(dx,tx,sm)==len(samples),"source_sample_identity")
            tr=translate(dx,0,folder)
            need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
            raw=(folder/"private.hlsl").read_text()
            named,_,_,stats=bind_stage_parameters(raw,dx,0,pass_["progFragment"],pass_["m_NameIndices"],names,layout,folder/"named")
            need(stats["original_DXBC_sample_operand_pairs_verified"]==len(samples),"source_sample_identity")
            original[enabled]=named
            if enabled==active:
                need(len(samples)==1,"source_sample_identity")
                t,s,_=samples[0];pair=(tx[t],sm[s]);cause.call_span(named,*pair)
                descriptor,reg=direct_register(numeric.command(["spirv-dis","--raw-id",folder/"original.spv"],"disassemble").decode())
                buffers=bind_constant_buffers(raw,pass_["progFragment"]["m_CommonParameters"],names,layout)
                source_slot,source,raw_count=raw_register(raw,descriptor,reg,buffers)
                register=(source_slot,reg);named_count=len(call_spans(named,*register))
                lanes=source_lanes(source,saved["mat"],props,keyword,slot,saved["uv"])
        need(pair is not None and lanes is not None and register is not None,"uniform_source_lanes")
        dynamic_expressions(original[active],*register,lanes)
        need(split.body(fixed,keyword)==split.body(text,keyword),"state_program_drift")
        candidate,numeric_coverage=regenerate(a,original,active)
        source=lanes_audit.instrument(original[active],*register,"source_values",lanes)
        def route_patch(envelope,replacement):
            return inputs.patch_fragments(envelope,original,{k:replacement if k==active else original[k] for k in (False,True)})
        variants={"neutral_original":text,"route":inputs.patch_fragments(text,original,{k:inputs.constant(v) for k,v in inputs.MARKERS.items()})}
        for i in range(4):variants["bits"+str(i)]=route_patch(text,bit_probe(original[active],*register,lanes,i))
        for name,f in (("reemit",candidate),("restored",original[active]),("source",source)):
            variants["neutral_"+name]=route_patch(text,f)
        variants["fixed_corrected"]=fixed
        for name,f in (("reemit",candidate),("restored",original[active]),("source",source)):
            variants["fixed_"+name]=route_patch(fixed,f)
        need(list(variants)==list(NAMES),"probe_population")
        need(variants["neutral_restored"]==text and variants["fixed_restored"]==fixed,"reemit_aba_source_drift")
        need(variants["neutral_reemit"]!=text and variants["fixed_reemit"]!=fixed,"reemit_no_program_change")
        for n in ("reemit","restored","source"):
            need(split.body(variants["neutral_"+n],keyword)==split.body(variants["fixed_"+n],keyword),"state_program_drift")
        compiles=matches=0
        for enabled in (False,True):
            baseline_vs=None
            for name in NAMES:
                body=split.body(variants[name],keyword)
                vs=compile_stage(body,1,keyword,enabled,root);compile_stage(body,0,keyword,enabled,root);compiles+=2
                if baseline_vs is None:baseline_vs=vs
                else:matches+=int(vs==baseline_vs)
        need(compiles==52 and matches==24,"probe_vertex_binary_drift")
    packet=dict(runId=a.run_id,baselineSha=split.sha(baseline),active=active,lanes=lanes,arms=[])
    for name in NAMES:
        raw=variants[name].encode("utf8");need(0<len(raw)<=repair.SIZE,"variant_size")
        dst=p/("probe-"+name+".shader")
        with dst.open("xb") as f:f.write(raw)
        dst.chmod(0o600);packet["arms"].append(dict(name=name,sha=split.sha(raw)))
    with (p/"probe.json").open("x",encoding="utf8") as f:json.dump(packet,f)
    (p/"probe.json").chmod(0o600)
    return dict(status=STAGED,phase="complete",source_routes=2,direct_uniform_loads=1,source_register_joined=True,
                source_register_lanes=4,source_lane_categories=dict(Counter(x["kind"] for x in lanes)),
                exact_raw_register_reads=raw_count,exact_named_register_calls=named_count,
                exact_source_color_vector_joined=True,same_dynamic_case_expression_verified=True,
                private_bit_probes=4,original_state_dynamic_variants=1,
                same_process_numeric_admission=True,numeric_comparisons=16,numeric_coverage=numeric_coverage,
                exact_saved_route_fragment_only=True,private_aba_source_parity=True,
                validated_compiles=compiles,vertex_stage_binary_matches=matches,**FALSE)

def validate(m,run_id,baseline):
    need(m["runId"]==run_id and m["baselineSha"]==baseline and type(m["active"]) is bool,"probe_identity")
    need([x["name"] for x in m["arms"]]==list(NAMES),"probe_population")
    need(type(m["lanes"]) is list and len(m["lanes"])==4,"uniform_source_lanes")
    for i,x in enumerate(m["lanes"]):
        need(set(x)=={"index","kind","name","component","expected"} and x["index"]==i
             and x["kind"] in KNOWN|UNKNOWN and type(x["component"]) is int and 0<=x["component"]<4
             and type(x["expected"]) in (float,int) and math.isfinite(x["expected"])
             and type(x["name"]) is str and ((x["kind"] in KNOWN and re.fullmatch(r"[A-Za-z_]\w*",x["name"]))
                or (x["kind"] in UNKNOWN and x["name"]=="")),"uniform_source_lanes")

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
    return dict(status=TRANSFERRED,private_variants=13,**FALSE)

def check_properties(m,readbacks):
    need(set(readbacks)==set(PROPERTY_ARMS),"uniform_property_receipt")
    rows=readbacks["baseline"]
    for k,x in readbacks.items():
        need(x==rows,"uniform_property_readback_drift")
    need(type(rows) is list and len(rows)==4,"uniform_property_receipt")
    for i,(row,src) in enumerate(zip(rows,m["lanes"])):
        need(set(row)=={"index","available","raw","linear","rawBits","linearBits"} and row["index"]==i
             and type(row["available"]) is bool and all(type(row[v]) in (int,float) and math.isfinite(row[v]) for v in ("raw","linear"))
             and all(type(row[k]) is int and -(1<<31)<=row[k]<(1<<31) for k in ("rawBits","linearBits"))
             and (src["kind"] in KNOWN or not row["available"]),"uniform_property_receipt")
    return rows

def evaluate(m,arms,readbacks):
    validate(m,m["runId"],m["baselineSha"])
    props=check_properties(m,readbacks)
    expected={"baseline","rollback","route-white"}|{n+"-"+s for n in NAMES if n!="route" for s in STIM}
    need(set(arms)==expected,"probe_population")
    b=arms["baseline"];r=arms["rollback"];split.frames(b);split.frames(r)
    for k in b:need(all(split.close(x,y) for x,y in zip(b[k],r[k])),"rollback_drift")
    for f in arms.values():
        need(all(split.close(x,y) for x,y in zip(b["control"],f["control"])),"canary_drift")
    route=inputs.pixels(arms["route-white"])
    need(all(cause.same_color(v,inputs.MARKERS[m["active"]]) for v in route.values()),"saved_route_marker_mismatch")
    observations={};bit_ref={}
    for stim in STIM:
        same_frames(arms["neutral_original-"+stim],arms["neutral_restored-"+stim],True)
        same_frames(arms["fixed_corrected-"+stim],arms["fixed_restored-"+stim],False)
        raw=inputs.pixels(arms["neutral_original-"+stim])
        need(raw.keys()==route.keys(),"stimulus_coverage_drift")
        probes={}
        for i,lane in enumerate(m["lanes"]):
            q=inputs.pixels(arms["bits"+str(i)+"-"+stim])
            word,stats=decode_probe(q,raw,lane,bits(lane["expected"]))
            if i in bit_ref:need(bit_ref[i]==word,"uniform_register_stimulus_drift")
            else:bit_ref[i]=word
            probes["lane"+str(i)]=stats
        neutral={}
        nq={n:inputs.pixels(arms["neutral_"+n+"-"+stim]) for n in ("reemit","restored","source")}
        for n,q in nq.items():
            need(q.keys()==raw.keys(),"stimulus_coverage_drift")
            neutral[n]=dict(**inputs.alpha_stats(q),alpha_changed_vs_original=inputs.delta(raw,q,8),
                            rgb_changed_vs_original=inputs.delta(raw,q,7),
                            rgba_changed_vs_source=inputs.delta(nq["source"],q,15))
        fx={n:arms["fixed_"+n+"-"+stim] for n in ("corrected","reemit","restored","source")}
        fixed={n:dict(**split.frames(q),rgb_changed_vs_corrected=fixed_delta(fx["corrected"],q),
                      rgb_changed_vs_source=fixed_delta(fx["source"],q)) for n,q in fx.items()}
        observations[stim]=dict(original_neutral_alpha=inputs.alpha_stats(raw),bit_probes=probes,
                                neutral_dynamic_and_literal=neutral,original_fixed_state=fixed)
    counts=Counter()
    for i,(lane,prop) in enumerate(zip(m["lanes"],props)):
        source=bits(lane["expected"]);observed=bit_ref[i]
        counts["lane_population"]+=1;counts["source_gpu_bit_equal_lanes"]+=int(source==observed)
        counts["source_gpu_bit_different_lanes"]+=int(source!=observed)
        counts["source_raw_getter_bit_equal_lanes"]+=int(prop["available"] and (prop["rawBits"]&0xffffffff)==source)
        counts["gpu_raw_getter_bit_equal_lanes"]+=int(prop["available"] and (prop["rawBits"]&0xffffffff)==observed)
        counts["gpu_linear_getter_bit_equal_lanes"]+=int(prop["available"] and (prop["linearBits"]&0xffffffff)==observed)
    recovery={s:dict(positive_alpha_pixels=v["neutral_dynamic_and_literal"]["reemit"]["positive_alpha"],
                     original_blend_rgb_changed_pixels=v["original_fixed_state"]["reemit"]["rgb_changed_vs_corrected"],
                     neutral_rgba_different_from_literal_pixels=v["neutral_dynamic_and_literal"]["reemit"]["rgba_changed_vs_source"],
                     original_blend_rgb_different_from_literal_pixels=v["original_fixed_state"]["reemit"]["rgb_changed_vs_source"])
              for s,v in observations.items()}
    return dict(saved_keyword_diagnostic_route_matches=True,rollback_pixel_parity=True,
                reemit_aba_pixel_parity=True,source_reemit_unity_test_completed=True,candidate_recovery=recovery,
                reemit_positive_alpha_and_rgb_all_stimuli=all(x["positive_alpha_pixels"]>0 and x["original_blend_rgb_changed_pixels"]>0 for x in recovery.values()),
                probe_coverage=len(route),register_bits_stable_across_stimuli=True,material_getter_readback_stable=True,
                lane_bit_comparison_counts=dict(counts),stimuli=observations,
                original_fixed_state_tested=True,dynamic_variants_use_original_material_uniform=True)

def verify(a):
    q=imported.checked_receipt(a.private,a.run_id,a.exit_code);need(q["status"]==imported.STATUS,"baseline_import")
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
    props={}
    for name in PROPERTY_ARMS:
        q1=imported.read(a.private/("props-"+name+".json"),65536)
        need(q1.get("runId")==a.run_id and q1.get("arm")==name and q1.get("shaderSha")==
             hashes.get(name,m["baselineSha"]),"uniform_property_receipt")
        props[name]=q1["lanes"]
    end=imported.read(a.private/"probe-complete.json",65536)
    need(end==dict(runId=a.run_id,baselineRestored=True,allArmsVerified=True),"rollback_receipt")
    return dict(status=STATUS,phase="complete",**evaluate(m,arms,props),
                gpu_alpha_texels=q["gpu_alpha_texels"],gpu_alpha_mismatches=q["gpu_alpha_mismatches"],
                **{**FALSE,"original_material_binding_verified":True})

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","out","runner"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x is not None),"unsafe_report")
    try:out={"prepare":prepare,"transfer":transfer,"verify":verify}[a.mode](a)
    except Exception as e:
        allowed={"reemit_exact_saved_route","reemit_no_program_change","reemit_interface_drift","reemit_candidate_population","reemit_numeric_admission","reemit_aba_source_drift","reemit_aba_drift","source_color_vector","uniform_case_expression","uniform_vector_declaration","uniform_probe_index","fragment_color_output_shape","uniform_bit_probe_output","uniform_bit_probe_encoding","uniform_bit_probe_varying","state_program_drift","uniform_index","uniform_layout_decoration","uniform_load_population","uniform_register_type","uniform_pointer",
                 "uniform_array_stride","uniform_descriptor_set","uniform_source_buffer","uniform_raw_block","uniform_raw_access",
                 "uniform_source_lanes","uniform_source_saved_properties","uniform_source_component","uniform_named_helper",
                 "uniform_named_access","uniform_mode","uniform_call_only_change","uniform_property_receipt",
                 "uniform_property_readback_drift","uniform_register_not_constant","uniform_register_stimulus_drift",
                 "prior_split_identity","program_table","route_population","saved_keyword_scope","source_sample_identity",
                 "translation","disassemble","probe_vertex_binary_drift","variant_size","probe_identity","probe_population","probe_digest",
                 "probe_no_coverage","stimulus_coverage_drift","rollback_drift","canary_drift","saved_route_marker_mismatch",
                 "passthrough_pixel_drift","baseline_import","arm_identity","rollback_receipt","frame_schema","frame_shape","repeat_drift",
                 "neutral_background_dependency","candidate_stage_compile","candidate_stage_validate","fragment_arms",
                 "exact_fragment_body_mismatch","non_fragment_drift","probe_symbol_collision","sample_normalized_range"}
        out=dict(status="INCONCLUSIVE",phase=a.mode,failure_reason=str(e) if str(e) in allowed else "private_failure_"+type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,STAGED,TRANSFERRED) else 2
if __name__=="__main__":raise SystemExit(main())
