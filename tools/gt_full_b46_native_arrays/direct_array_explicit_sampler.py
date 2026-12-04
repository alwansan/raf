"""Recover explicit sampler metadata by exact original register and state.

Public pinned reader: ShaderSubProgram.ReadParameters type4 creates
SamplerParameter((uint)extraValue,index). ResourceBindingChunk decodes
filter bits0..1, wrap U/V/W bits2..7 and comparison bit8. Unknown bits,
duplicate/overlapping slots, missing bindings and type drift are rejected.
Unity inline names follow documented Point/Linear/Trilinear, Repeat/Clamp/
Mirror/MirrorOnce per-axis, Compare. CPU rename equality is not runtime proof.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.gt_resource_register_contract import registered_resources,texture_sampler_bindings,IDENT
from scripts.w1_recover_graphics_programs import command
from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
from scripts.gt_original_921_cb_hlsl import verify_named_constant_buffers
from scripts.gt_original_921_semantics import verify_vertex_inputs,verify_vulkan_varying_pair
from scripts.gt_original_921_keyword_routes import shaderlab_layout
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_resource_diagnostic as diag
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate

need=gate.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/direct-array-resource-diagnostic-actual-47364009016.json")
PASS="OBSERVED_EXACT_EXPLICIT_ARRAY_SAMPLER_RECOVERY"
FILTER=("Point","Linear","Trilinear")
WRAP=("Repeat","Clamp","Mirror","MirrorOnce")

def state_name(word,slot,comparison):
    need(type(word) is int and 0<=word<=0x1ff and (word&3)<len(FILTER),"unknown_sampler_state_bits")
    f=word&3;u=(word>>2)&3;v=(word>>4)&3;w=(word>>6)&3;c=bool(word&0x100)
    need(type(comparison) is bool and c==comparison,"sampler_comparison_type")
    need((f|(u<<2)|(v<<4)|(w<<6)|(int(c)<<8))==word,"sampler_state_roundtrip")
    wrap=WRAP[u] if u==v==w else WRAP[u]+"U_"+WRAP[v]+"V_"+WRAP[w]+"W"
    return "gt_"+FILTER[f]+"_"+wrap+("_Compare" if c else "")+"_sampler"+str(slot)

def explicit_records(common,resources):
    base={};variant={}
    def insert(lane,slot,word):
        need(type(slot) is int and 0<=slot<65535 and type(word) is int and 0<=word<=0xffffffff and slot not in lane,"explicit_sampler_duplicate_or_shape")
        lane[slot]=word
    need(type(common.get("m_Samplers")) is list,"common_sampler_schema")
    for row in common["m_Samplers"]:
        need(type(row) is dict,"common_sampler_row")
        if set(row)=={"sampler","bindPoint"}:slot,word=row["bindPoint"],row["sampler"]
        elif set(row)=={"m_Sampler","m_BindPoint"}:slot,word=row["m_BindPoint"],row["m_Sampler"]
        else:raise ValueError("common_sampler_fields_unproven")
        insert(base,slot,word)
    for row in resources:
        if row["kind"]!=4:continue
        word=row["extra_value"]
        need(type(word) is int and -(1<<31)<=word<(1<<31),"variant_sampler_word")
        insert(variant,row["index"],word&0xffffffff)
    need(not (set(base)&set(variant)),"explicit_sampler_cross_lane_collision")
    return {**base,**variant},len(base),len(variant)

def map_resources(hlsl,common,names,resources):
    textures,_=diag.metadata_lanes(common,names,resources)
    explicit,ncommon,nvariant=explicit_records(common,resources)
    associated=defaultdict(list)
    for name,slot in textures.values():
        if 0<=slot<65535:associated[slot].append(name)
    need(not set(explicit)&set(associated),"explicit_texture_sampler_collision")
    by_symbol={};seen=set();targets=set();used_explicit=set();counts=Counter();state_hist=Counter()
    for match in registered_resources(hlsl):
        typ,symbol,kind=match[1],match[2],match[3]
        m=re.fullmatch(kind+r"(\d+)",symbol)
        need(m is not None,"original_register_symbol")
        slot=int(m[1]);key=(kind,slot)
        need(key not in seen,"duplicate_original_resource_register")
        seen.add(key)
        if kind=="t":
            need(slot in textures,"texture_slot_missing")
            target=textures[slot][0];counts["texture_bindings"]+=1
        elif slot in explicit:
            need(typ in ("SamplerState","SamplerComparisonState"),"explicit_sampler_type")
            word=explicit[slot]
            target=state_name(word,slot,typ=="SamplerComparisonState")
            used_explicit.add(slot);counts["explicit_sampler_bindings"]+=1
            state_hist[str(word)]+=1
        else:
            candidates=associated[slot]
            need(len(candidates)==1,"texture_sampler_binding_unproven")
            target="sampler"+candidates[0];counts["texture_associated_sampler_bindings"]+=1
        need(IDENT.fullmatch(target) and target not in targets,"resource_target_collision")
        targets.add(target);by_symbol[symbol]=target
    need(used_explicit==set(explicit),"explicit_sampler_not_consumed")
    counts["common_explicit_sampler_bindings"]=ncommon
    counts["variant_explicit_sampler_bindings"]=nvariant
    # Existing names cannot silently alias a different HLSL symbol.
    stripped=diag.registered_resources(hlsl)
    need(len(stripped)==len(by_symbol),"resource_population")
    return by_symbol,counts,state_hist

def rename(hlsl,mapping):
    if not mapping:return hlsl
    # Preserve register annotations verbatim, even if register names match
    # translated source symbol names. Non-debug SPIR-V equality is mandatory.
    tokens=re.compile(r"\bregister\s*\([^)]*\)|\b(?:"+"|".join(map(re.escape,mapping))+r")\b")
    return tokens.sub(lambda m:mapping.get(m[0],m[0]),hlsl)

def verify_resource_rename(program,stage,hlsl,mapping,folder):
    folder.mkdir(mode=0o700)
    path=folder/"resource-bound.hlsl";path.write_text(rename(hlsl,mapping),encoding="utf8")
    binary=path.with_suffix(".spv");suffix={0:"frag",1:"vert"}[stage]
    need(command(["glslangValidator","-V","-D","-S",suffix,"-e","main","-o",str(binary),str(path)]),"resource_compile")
    need(command(["spirv-val","--target-env","vulkan1.1",str(binary)]),"resource_validation")
    a=folder/"resource-normalized.spv";b=folder/"baseline-normalized.spv"
    for src,dst in ((binary,a),(program/"roundtrip.spv",b)):
        need(command(["spirv-opt","--strip-debug",str(src),"-o",str(dst)]),"resource_normalization")
    need(a.read_bytes()==b.read_bytes(),"resource_non_debug_spirv_drift")

def inputs(parsed,table,key,cache):
    si,pi,stage,bucket,ordinal=key
    p=parsed["m_SubShaders"][si]["m_Passes"][pi]
    prog=p["progVertex" if stage==1 else "progFragment"]
    idx=abi.parameter_index(prog,bucket,ordinal,table)
    if idx not in cache:
        raw=table[idx][1];layout={};rec=parse_parameter_blob(raw,private_layout=layout)
        need(rec["complete_original_parameter_schema"] is True and rec["bytes_consumed"]==len(raw)
             and rec["record_sha256"]==hashlib.sha256(raw).hexdigest(),"parameter_blob_identity")
        cache[idx]=layout
    return prog["m_CommonParameters"],original_name_registry(p["m_NameIndices"]),cache[idx]

def recover(program,stage,hlsl,common,names,layout,folder):
    counts=Counter();hist=Counter();phase="explicit_sampler_mapping"
    try:
        mapping,c,hist=map_resources(hlsl,common,names,layout["resources"]);counts.update(c)
        counts["explicit_sampler_mapping_passed"]+=1
        phase="resource_rename"
        verify_resource_rename(program,stage,hlsl,mapping,folder);counts["resource_spirv_equal"]+=1
        phase="constant_buffer_layout"
        buffers=bind_constant_buffers(hlsl,common,names,layout)
        for b in buffers:b["original_named_lanes"]=constant_buffer_lanes(b)
        counts["constant_buffer_layout_mapped"]+=1
        phase="constant_buffer_offsets"
        counts["reflected_cb_offsets"]+=verify_named_constant_buffers(folder,stage,buffers)
        counts["constant_buffer_offsets_verified"]+=1
        if stage==1:
            phase="mesh_input"
            counts["vertex_input_semantics"]+=verify_vertex_inputs(folder,program);counts["vertex_input_verified"]+=1
        return "complete",counts,hist
    except Exception as exc:
        # Only the authored allowlist is emitted; never arbitrary exceptions.
        allowed={"unknown_sampler_state_bits","sampler_comparison_type","common_sampler_fields_unproven",
                 "explicit_sampler_duplicate_or_shape","explicit_sampler_cross_lane_collision",
                 "explicit_texture_sampler_collision","explicit_sampler_not_consumed",
                 "resource_target_collision","texture_sampler_binding_unproven","original_register_symbol",
                 "resource_compile","resource_validation","resource_non_debug_spirv_drift"}
        detail=diag.error_category(exc,allowed)
        return phase+"_unproven:"+detail,counts,hist

def actual(a,out):
    q=json.loads(RECEIPT.read_text());p=q["observed"]
    need(q["actual_run"]==47364009016 and q["conclusion"]=="success"
         and p["strict_mapping_states"]=={"strict_mapping_accepted":298,"original_texture_or_sampler_binding_ambiguous":576}
         and p["source_property_flag_counts"]=={"0":63,"1":18,"4":12},"prior_diagnostic_receipt")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="stage_original_owners"
    with tempfile.TemporaryDirectory(prefix="gt-direct-explicit-sampler-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source"
        acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="rejoin_direct_source_cohort"
        cohort,codes=abi.load_cohort(source,known)
        out["phase"]="regenerate_private_hlsl_prerequisites"
        dirs=abi.regenerate(codes,root/"programs")
        out["private_program_prerequisites_regenerated"]=450
        out["phase"]="recover_affected_stages_and_pair_prerequisites"
        before=Counter();affected=Counter();steps=Counter();states=Counter();pairs_count=Counter();companion=Counter()
        layouts=Counter();weighted_layout=Counter();shader_complete=Counter();weighted=Counter()
        for i,(_,c) in enumerate(sorted(cohort.items())):
            parsed,table,rows,pairs,consumers,_,_=c
            _,_,passes=abi.layout_records(parsed,rows,pairs)
            try:
                props=parsed["m_PropInfo"]["m_Props"]
                need(all(x["m_Flags"] in (0,1,4) and (x["m_Flags"]!=4 or x["m_Type"]==4) for x in props),"source_flag_family")
                text,counts=shaderlab_layout(parsed,passes,expected_property_count=len(props),
                    allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
                need(counts["original_render_states_serialized"]==len(passes) and "HLSLPROGRAM" not in text,"layout_fragment_scope")
                flag4=sum(x["m_Flags"]==4 for x in props)
                need(text.count("[NoScaleOffset]")==flag4,"source_flag_emission")
                label="exact_source_layout_fragment_serialized"
            except Exception:label="source_layout_fragment_unproven"
            layouts[label]+=1;weighted_layout[label]+=consumers
            cache={};blockers=set();local={};locations={}
            shader_dir=root/("shader-%02d"%i);shader_dir.mkdir(mode=0o700)
            for j,key in enumerate(sorted(rows,key=lambda k:(k[0],k[1],k[2],-1 if k[3] is None else k[3],k[4]))):
                _,_,stage,_,_=key;program=dirs[rows[key][2]]
                hlsl=(program/"private.hlsl").read_text(encoding="utf8")
                common,names,layout=inputs(parsed,table,key,cache)
                try:
                    texture_sampler_bindings(hlsl,common,names,layout["resources"]);strict=True
                except Exception as exc:
                    need(diag.error_category(exc,diag.ERRORS)=="original_texture_or_sampler_binding_ambiguous","prior_blocker_drift")
                    strict=False
                before["strict_accepted" if strict else "strict_rejected"]+=1
                if strict:continue
                blockers.add(key);folder=shader_dir/("affected-%04d"%j);locations[key]=folder
                result,counts,hist=recover(program,stage,hlsl,common,names,layout,folder)
                affected[result]+=1;steps.update(counts);states.update(hist);local[key]=result
            for k,(v,f) in enumerate(sorted(pairs)):
                if not ({v,f}&blockers):
                    pairs_count["prior_strict_pair_retained_not_replayed"]+=1;continue
                if any(local.get(x,"complete")!="complete" for x in (v,f)):
                    pairs_count["affected_stage_unproven"]+=1;continue
                for x in (v,f):
                    if x in locations:continue
                    folder=shader_dir/("companion-%04d-%d"%(k,x[2]));locations[x]=folder
                    state,_=abi.occurrence(parsed,table,rows,x,dirs,folder,{})
                    companion[state]+=1;local[x]=state
                if any(local.get(x,"complete")!="complete" for x in (v,f)):
                    pairs_count["companion_stage_unproven"]+=1;continue
                try:
                    n=verify_vulkan_varying_pair(locations[v],locations[f]);steps["new_vulkan_varying_locations"]+=n
                    pairs_count["new_vulkan_pair_verified"]+=1
                except Exception:pairs_count["new_vulkan_pair_unproven"]+=1
            # Full closure is measured globally, not inferred from counts.
            label="affected_stages_complete" if all(local.get(k)=="complete" for k in blockers) else "affected_stages_unproven"
            shader_complete[label]+=1;weighted[label]+=consumers
        need(before=={"strict_accepted":298,"strict_rejected":576} and sum(affected.values())==576
             and sum(pairs_count.values())==401 and pairs_count["prior_strict_pair_retained_not_replayed"]==37
             and sum(layouts.values())==5 and sum(weighted_layout.values())==28,"source_scope_partition")
        out.update(prior_strict_stage_states=dict(before),affected_stage_states=dict(affected),
            affected_stage_progress=dict(steps),explicit_packed_sampler_state_word_counts=dict(states),
            affected_shader_states=dict(shader_complete),weighted_array_slot_stage_states=dict(weighted),
            pair_states=dict(pairs_count),companion_stage_states=dict(companion),
            shaderlab_layout_fragment_states=dict(layouts),weighted_shaderlab_layout_fragment_states=dict(weighted_layout),
            all_affected_stages_verified=affected["complete"]==576,
            all_pairs_verified=pairs_count["new_vulkan_pair_verified"]+pairs_count["prior_strict_pair_retained_not_replayed"]==401)
        out["phase"]="source_rehash"
        need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def common(self,explicit=(),tex=()):
        return {"m_Samplers":list(explicit),"m_TextureParams":[{"m_Index":i,"m_NameIndex":i,"m_SamplerIndex":s} for i,s in enumerate(tex)]}
    def test_common(self):
        c=self.common([{"sampler":85,"bindPoint":3}])
        m,stats,h=map_resources("SamplerState s3 : register(s5);",c,{},[])
        self.assertEqual(m,{"s3":"gt_Linear_Clamp_sampler3"});self.assertEqual(h,{"85":1})
    def test_variant(self):
        c=self.common(tex=[-1])
        m,stats,h=map_resources("Texture2DArray<float4> t0 : register(t2); SamplerState s1 : register(s3);",c,{0:"Tex"},[{"kind":4,"index":1,"extra_value":2,"name":""}])
        self.assertEqual(m,{"t0":"Tex","s1":"gt_Trilinear_Repeat_sampler1"})
    def test_axes(self):
        self.assertEqual(state_name(1|(1<<2)|(2<<4)|(3<<6),2,False),"gt_Linear_ClampU_MirrorV_MirrorOnceW_sampler2")
    def test_compare(self):
        self.assertEqual(state_name(256,0,True),"gt_Point_Repeat_Compare_sampler0")
        with self.assertRaisesRegex(ValueError,"sampler_comparison_type"):state_name(256,0,False)
    def test_unknown_bits(self):
        for w in (3,512,0xffffffff):
            with self.assertRaisesRegex(ValueError,"unknown_sampler_state_bits"):state_name(w,0,False)
    def test_duplicate(self):
        c=self.common([{"sampler":0,"bindPoint":1}])
        with self.assertRaisesRegex(ValueError,"explicit_sampler_cross_lane_collision"):explicit_records(c,[{"kind":4,"index":1,"extra_value":0}])
    def test_overlap(self):
        c=self.common([{"sampler":0,"bindPoint":1}],tex=[1])
        with self.assertRaisesRegex(ValueError,"explicit_texture_sampler_collision"):map_resources("SamplerState s1 : register(s1);",c,{0:"Tex"},[])
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"explicit_sampler_not_consumed"):map_resources("",self.common([{"sampler":0,"bindPoint":0}]),{},[])
    def test_register_preserved(self):
        h="SamplerState s0 : register(s0);\nfloat4 x = t0.Sample(s0, uv);"
        self.assertEqual(rename(h,{"s0":"gt_Point_Repeat_sampler0","t0":"Tex"}),"SamplerState gt_Point_Repeat_sampler0 : register(s0);\nfloat4 x = Tex.Sample(gt_Point_Repeat_sampler0, uv);")
    def test_no_guessed_alias(self):
        with self.assertRaisesRegex(ValueError,"texture_sampler_binding_unproven"):map_resources("SamplerState s0 : register(s0);",self.common(tex=[0,0]),{0:"A",1:"B"},[])

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_EXPLICIT_ARRAY_SAMPLER_RECOVERY",phase="start",assetripper_used=False,nuget_used=False,
        same_export_rejoin=False,unity=False,original_runtime_sampler_state_verified=False,shaderlab_installed=False,
        production=False,device=False,XAPK=False,original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-direct-explicit-sampler-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_EXPLICIT_ARRAY_SAMPLER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
