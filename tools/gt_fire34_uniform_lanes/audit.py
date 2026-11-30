"""Fire34 exact original fragment constant-register read and bounded causal probes.

Private single-register join: direct DXBC-derived SPIR-V access-chain and
decorated byte layout -> exact raw HLSL array access -> source serialized CB
member lanes -> exact named bridge call. Compare serialized source values,
imported Material getters and actual GPU register tap separately. Never change
Material or Texture2D bytes. Counterfactual shader values are diagnostics only.
"""
import argparse,json,math,re,shutil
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
from tools.gt_fire34_alpha_numeric import audit as numeric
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

STATUS="OBSERVED_FIRE34_EXACT_UNIFORM_REGISTER_LANES"
STAGED="FIRE34_PRIVATE_UNIFORM_LANES_STAGED"
TRANSFERRED="FIRE34_PRIVATE_UNIFORM_LANES_TRANSFERRED"
FALSE=dict(cause.FALSE,original_material_uniform_upload_verified=False,
           original_constant_buffer_numeric_equivalence_verified=False)
NAMES=("neutral_original","route","passthrough","register","sample","source_values","all_zero","all_one",
       "lane0_one","lane1_one","lane2_one","lane3_one")
STIM=inputs.STIM
KNOWN={"saved_color","saved_vector","saved_float","texture_transform"}
UNKNOWN={"unresolved_named","padding"}

def integer_constant(defs,x):
    op,a=defs[x]
    need(op=="OpConstant" and len(a)==2 and numeric.type_info(defs,a[0])[2] in ("uint","int"),"uniform_index")
    value=int(a[1],0)
    need(0<=value<=65536,"uniform_index")
    return value

def decoration(rows,id,kind,member=None):
    op="OpDecorate" if member is None else "OpMemberDecorate"
    prefix=(id,kind) if member is None else (id,str(member),kind)
    values=[a[-1] for _,name,a in rows if name==op and a[:-1]==prefix]
    need(len(values)==1,"uniform_layout_decoration")
    return int(values[0],0)

def direct_register(text):
    defs,rows,_,_,_,_=parse(text)
    loads=[]
    for dst,op,a in rows:
        if op!="OpLoad":continue
        root,storage=numeric.ptr_root(defs,a[1])
        if storage=="Uniform":loads.append((a[0],a[1],root))
    need(len(loads)==1,"uniform_load_population")
    typ,ptr,root=loads[0]
    need(numeric.type_info(defs,typ)[1:]==(4,"float"),"uniform_register_type")
    # Flatten statically indexed access chains while preserving path order.
    path=[];current=ptr
    while current!=root:
        op,a=defs[current]
        need(op in ("OpAccessChain","OpInBoundsAccessChain") and len(a)>=3,"uniform_pointer")
        path=[integer_constant(defs,i) for i in a[2:]]+path;current=a[1]
        need(len(path)<=8,"uniform_pointer")
    op,a=defs[root]
    need(op=="OpVariable" and a[1]=="Uniform","uniform_pointer")
    p,pa=defs[a[0]]
    need(p=="OpTypePointer" and pa[0]=="Uniform","uniform_pointer")
    current=pa[1];offset=0
    for index in path:
        op,a=defs[current]
        if op=="OpTypeStruct":
            need(index<len(a),"uniform_index")
            offset+=decoration(rows,current,"Offset",index);current=a[index]
        elif op=="OpTypeArray":
            need(index<integer_constant(defs,a[1]),"uniform_index")
            stride=decoration(rows,current,"ArrayStride")
            need(stride==16,"uniform_array_stride")
            offset+=index*stride;current=a[0]
        else:raise ValueError("uniform_pointer")
    need(current==typ and offset%16==0,"uniform_register_type")
    need(decoration(rows,root,"DescriptorSet")==0,"uniform_descriptor_set")
    return decoration(rows,root,"Binding"),offset//16

def raw_register(raw,descriptor,reg,buffers):
    candidates=[b for b in buffers if b["translated_binding"]==descriptor]
    need(len(candidates)==1,"uniform_source_buffer")
    b=candidates[0];slot=b["source_slot"]
    matches=[m for m in BLOCK.finditer(raw) if int(m[1])==descriptor and int(m[2])==slot]
    need(len(matches)==1 and 0<=reg<int(matches[0][3]),"uniform_raw_block")
    m=matches[0]
    arr=re.search(r"\b(cb\d+_0(?:_\d+)?_m0)\[",m[0])[1]
    tail=mask_noncode(raw[m.end():])
    pattern=re.compile(r"\b"+re.escape(arr)+r"\s*\[\s*(\d+)[uU]?\s*\]")
    calls=list(pattern.finditer(tail))
    need(bool(calls) and all(int(x[1])==reg for x in calls)
         and re.search(r"\b"+re.escape(arr)+r"\b",pattern.sub("",tail)) is None,"uniform_raw_access")
    lanes=constant_buffer_lanes(b)
    need(4*reg+4<=len(lanes),"uniform_source_lanes")
    return slot,lanes[4*reg:4*reg+4],len(calls)

def source_lanes(lanes,material,props,keyword,slot,uv):
    saved=binding.saved(material,props,keyword)
    need(saved["sourceSavedNumeric"]==2 and saved["absentDeclaredNumeric"]==0,"uniform_source_saved_properties")
    table={p["name"]:p for p in saved["savedProperties"]};result=[]
    for i,lane in enumerate(lanes):
        row=dict(index=i,kind="padding",name="",component=0,expected=0.)
        if lane is not None:
            row["kind"]="unresolved_named"
            if lane["matrix"] is False and lane["type"]==0 and len(lane["path"])==1:
                name=lane["path"][0];comp=lane["row"]
                if name in table:
                    v=table[name];kind={0:"saved_color",1:"saved_vector",2:"saved_float",3:"saved_float"}[v["type"]]
                    need(0<=comp<len(v["values"]),"uniform_source_component")
                    row.update(kind=kind,name=name,component=comp,expected=binding.number(v["values"][comp]))
                elif name==slot+"_ST":
                    need(0<=comp<4 and len(uv)==4,"uniform_source_component")
                    row.update(kind="texture_transform",name=slot,component=comp,expected=binding.number(uv[comp]))
        result.append(row)
    return result

def call_spans(text,slot,reg):
    code=mask_noncode(text);helper="raft921_cb"+str(slot)+"_read"
    decl=list(re.finditer(r"\bfloat4\s+"+re.escape(helper)+r"\s*\(\s*uint\s+index\s*\)",code))
    need(len(decl)==1,"uniform_named_helper")
    tokens=list(re.finditer(r"\b"+re.escape(helper)+r"\b",code))
    call=re.compile(re.escape(helper)+r"\s*\(\s*(\d+)[uU]?\s*\)")
    spans=[]
    for t in tokens:
        if decl[0].start()<=t.start()<decl[0].end():continue
        m=call.match(code,t.start())
        need(m is not None and int(m[1])==reg,"uniform_named_access")
        spans.append((m.start(),m.end()))
    need(bool(spans),"uniform_named_access")
    return spans

def literal(v):
    need(type(v) in (int,float) and math.isfinite(v),"uniform_source_component")
    s=format(binding.number(v),".9g")
    return s if "." in s or "e" in s.lower() else s+".0"

def instrument(text,slot,reg,mode,lanes):
    need(mode in NAMES and mode not in ("route","neutral_original","sample"),"uniform_mode")
    need(cause.PREFIX not in text,"probe_symbol_collision")
    spans=call_spans(text,slot,reg);wrapper=cause.PREFIX+"Uniform";value=cause.PREFIX+"Value"
    if mode=="passthrough":body="return x;"
    elif mode=="register":body=value+" = x; return x;"
    elif mode=="all_zero":body="return float4(0.0,0.0,0.0,0.0);"
    elif mode=="all_one":body="return float4(1.0,1.0,1.0,1.0);"
    elif mode=="source_values":
        body=" ".join("x."+ "xyzw"[r["index"]]+" = "+literal(r["expected"])+";" for r in lanes if r["kind"] in KNOWN)+" return x;"
    else:
        index=int(mode[4]);need(mode=="lane"+str(index)+"_one" and 0<=index<4,"uniform_mode")
        body="x."+"xyzw"[index]+" = 1.0; return x;"
    header=("static float4 "+value+";\n" if mode=="register" else "")+"float4 "+wrapper+"(float4 x) { "+body+" }\n"
    result=text
    for a,b in reversed(spans):result=result[:a]+wrapper+"("+text[a:b]+")"+result[b:]
    # Reverse each exact original call wrapper, without touching other code.
    reversed_text=result
    for a,b in spans:
        original=text[a:b]
        reversed_text=reversed_text.replace(wrapper+"("+original+")",original,1)
    need(reversed_text==text,"uniform_call_only_change")
    if mode=="register":result=cause.tap_output(result)
    return header+result

def prepare(a):
    p=a.source_private;m=imported.read(p/"split.json",65536)
    baseline=same.bounded(p/"candidate.shader",repair.SIZE);neutral=same.bounded(p/"split-neutral_original.shader",repair.SIZE)
    need(m["runId"]==a.run_id and m["baselineSha"]==split.sha(baseline)
         and {x["name"]:x["sha"] for x in m["arms"]}["neutral_original"]==split.sha(neutral),"prior_split_identity")
    text=neutral.decode("utf8");saved={}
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
        variants={"neutral_original":text,"route":inputs.patch_fragments(text,original,{k:inputs.constant(v) for k,v in inputs.MARKERS.items()})}
        for mode in NAMES[2:]:
            f=cause.instrument(original[active],*pair,"tap") if mode=="sample" else instrument(original[active],*register,mode,lanes)
            variants[mode]=inputs.patch_fragments(text,original,{k:f if k==active else inputs.constant(cause.SENTINEL) for k in (False,True)})
        compiles=matches=0
        for enabled in (False,True):
            baseline_vs=None
            for name in NAMES:
                body=split.body(variants[name],keyword)
                vs=compile_stage(body,1,keyword,enabled,root);compile_stage(body,0,keyword,enabled,root);compiles+=2
                if baseline_vs is None:baseline_vs=vs
                else:matches+=int(vs==baseline_vs)
        need(compiles==48 and matches==22,"probe_vertex_binary_drift")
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
    return dict(status=TRANSFERRED,private_variants=12,**FALSE)

def check_properties(m,readbacks):
    need(set(readbacks)=={"baseline","register","rollback"},"uniform_property_receipt")
    rows=readbacks["baseline"]
    for k,x in readbacks.items():
        need(x==rows,"uniform_property_readback_drift")
    need(type(rows) is list and len(rows)==4,"uniform_property_receipt")
    for i,(row,src) in enumerate(zip(rows,m["lanes"])):
        need(set(row)=={"index","available","raw","linear"} and row["index"]==i
             and type(row["available"]) is bool and all(type(row[v]) in (int,float) and math.isfinite(row[v]) for v in ("raw","linear"))
             and (src["kind"] in KNOWN or not row["available"]),"uniform_property_receipt")
    return rows

def evaluate(m,arms,readbacks):
    validate(m,m["runId"],m["baselineSha"])
    props=check_properties(m,readbacks)
    expected={"baseline","rollback","route-white"}|{n+"-"+s for n in NAMES if n!="route" for s in STIM}
    need(set(arms)==expected,"probe_population")
    b=arms["baseline"];r=arms["rollback"];split.frames(b);split.frames(r)
    for k in b:need(all(split.close(x,y) for x,y in zip(b[k],r[k])),"rollback_drift")
    for f in arms.values():need(all(split.close(x,y) for x,y in zip(b["control"],f["control"])),"canary_drift")
    route=inputs.pixels(arms["route-white"])
    need(all(cause.same_color(v,inputs.MARKERS[m["active"]]) for v in route.values()),"saved_route_marker_mismatch")
    observations={};reg_ref=None
    for stim in STIM:
        q={name:inputs.pixels(arms[name+"-"+stim]) for name in NAMES if name!="route"}
        need(all(v.keys()==route.keys() for v in q.values()),"stimulus_coverage_drift")
        raw=q["neutral_original"];need(inputs.delta(raw,q["passthrough"],15)==0,"passthrough_pixel_drift")
        register=q["register"];ref=next(iter(register.values()))
        need(not cause.same_color(ref,cause.SENTINEL) and all(cause.same_color(v,ref) for v in register.values()),"uniform_register_not_constant")
        if reg_ref is None:reg_ref=ref
        else:need(cause.same_color(reg_ref,ref),"uniform_register_stimulus_drift")
        arms_summary={}
        for mode in NAMES[5:]:
            arms_summary[mode]=dict(**inputs.alpha_stats(q[mode]),alpha_changed_pixels=inputs.delta(raw,q[mode],8),
                                    rgb_changed_pixels=inputs.delta(raw,q[mode],7))
        observations[stim]=dict(original_alpha=inputs.alpha_stats(raw),sample=cause.sample_stats(q["sample"],raw),counterfactuals=arms_summary)
    counts=Counter()
    for src,prop,v in zip(m["lanes"],props,reg_ref):
        counts["lane_population"]+=1;counts["known_source_lanes"]+=int(src["kind"] in KNOWN)
        counts["gpu_near_zero_lanes"]+=int(abs(v)<=split.TOL)
        if src["kind"] not in KNOWN:continue
        counts["source_raw_gpu_matching_lanes"]+=int(split.close(src["expected"],v))
        counts["source_raw_gpu_different_lanes"]+=int(not split.close(src["expected"],v))
        counts["material_getter_available_lanes"]+=int(prop["available"])
        if prop["available"]:
            counts["source_raw_getter_matching_lanes"]+=int(split.close(src["expected"],prop["raw"]))
            counts["gpu_raw_getter_matching_lanes"]+=int(split.close(v,prop["raw"]))
            counts["gpu_linear_getter_matching_lanes"]+=int(split.close(v,prop["linear"]))
            counts["gpu_neither_getter_matching_lanes"]+=int(not split.close(v,prop["raw"]) and not split.close(v,prop["linear"]))
    return dict(saved_keyword_diagnostic_route_matches=True,rollback_pixel_parity=True,passthrough_pixel_parity=True,
                probe_coverage=len(route),register_constant_across_covered_pixels_and_stimuli=True,
                material_getter_readback_stable=True,source_lane_categories=dict(Counter(x["kind"] for x in m["lanes"])),
                lane_comparison_counts=dict(counts),stimuli=observations)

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
    for name in ("baseline","register","rollback"):
        q1=imported.read(a.private/("props-"+name+".json"),65536)
        need(q1.get("runId")==a.run_id and q1.get("arm")==name and q1.get("shaderSha")==
             (hashes["register"] if name=="register" else m["baselineSha"]),"uniform_property_receipt")
        props[name]=q1["lanes"]
    end=imported.read(a.private/"probe-complete.json",65536)
    need(end==dict(runId=a.run_id,baselineRestored=True,allArmsVerified=True),"rollback_receipt")
    return dict(status=STATUS,phase="complete",**evaluate(m,arms,props),
                gpu_alpha_texels=q["gpu_alpha_texels"],gpu_alpha_mismatches=q["gpu_alpha_mismatches"],
                **{**FALSE,"original_material_binding_verified":True})

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x is not None),"unsafe_report")
    try:out={"prepare":prepare,"transfer":transfer,"verify":verify}[a.mode](a)
    except Exception as e:
        allowed={"uniform_index","uniform_layout_decoration","uniform_load_population","uniform_register_type","uniform_pointer",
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
