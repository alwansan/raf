"""Classify original array shader resource/name and ShaderLab layout blockers.

Reproduce the prior strict mapping, without redoing passed CB/interface tests.
Use only independently authenticated source and privately regenerated HLSL.
No ambiguous sampler choice, shader name, property name, register index, or
raw diagnostic escapes the runner. Existing layout opt-ins are evaluated as
private counterfactuals only; they do not authorize installing a candidate.
"""
import argparse,contextlib,hashlib,json,re,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.gt_resource_register_contract import registered_resources,texture_sampler_bindings,IDENT
from scripts.gt_original_921_keyword_routes import shaderlab_layout
from scripts.t3_particle108_source_propstate import PrivateContractError,CATEGORIES
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
need=gate.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/direct-source-array-abi-actual-47362160078.json")
PASS="OBSERVED_DIRECT_ARRAY_RESOURCE_LAYOUT_BLOCKERS"
ERRORS=frozenset(("resource_source_not_text","duplicate_translated_resource_symbol",
    "unsupported_texture_sampler_declaration_or_register_space","resource_register_class_mismatch",
    "duplicate_translated_resource_symbol_or_slot","invalid_or_duplicate_original_texture_slot",
    "original_texture_name_index_missing","original_texture_or_sampler_slot_missing",
    "original_texture_or_sampler_binding_ambiguous","original_resource_symbol_collision"))
LAYOUT_ERRORS=frozenset(("Invalid serialized ShaderLab string","Invalid original ShaderLab number",
    "Invalid original render-state value record","Invalid original render-state property identifier",
    "Dynamic original render state requires explicit property recovery","Unsupported original render-state enum",
    "Unsupported original Unity 2021 ColorWriteMask","Unexpected pass-local LOD needs explicit recovery",
    "Conservative raster state requires targeted support proof","Unknown original fog mode",
    "Disabled/property-driven stencil comparison unresolved","original_921_property_count_drift"))
LAYOUT_PROFILES=(
    ("strict",{}),
    ("range_only",{"allow_out_of_range_defaults":True}),
    ("source_drawer_only",{"allow_original_per_renderer_and_drawer":True}),
    ("source_drawer_and_range",{"allow_original_per_renderer_and_drawer":True,"allow_out_of_range_defaults":True}),
    ("source_drawer_range_and_exact_flag_families",{"allow_original_per_renderer_and_drawer":True,"allow_out_of_range_defaults":True,"allow_next23b_texture_hdr_flags":True}),
)

def error_category(exc,allowed):
    if type(exc) is ValueError and len(exc.args)==1 and type(exc.args[0]) is str and exc.args[0] in allowed:
        return exc.args[0]
    return "other_private_rejection"

def metadata_lanes(common,names,resources):
    """Use exact override rule from the existing strict mapper, not a new binding."""
    base={};override={};counts=Counter()
    for row in common["m_TextureParams"]:
        slot=row["m_Index"];idx=row["m_NameIndex"];sampler=row["m_SamplerIndex"]
        need(type(slot) is int and slot>=0 and type(idx) is int and idx in names and type(sampler) is int
             and type(names[idx]) is str and IDENT.fullmatch(names[idx]) and slot not in base,"common_metadata_shape")
        base[slot]=(names[idx],sampler)
    for row in resources:
        if row["kind"]!=0:continue
        slot=row["index"];name=row["name"];sampler=row["extra_value"]
        need(type(slot) is int and slot>=0 and type(name) is str and IDENT.fullmatch(name) and type(sampler) is int and slot not in override,"variant_metadata_shape")
        override[slot]=(name,sampler)
    counts["common_texture_records"]=len(base)
    counts["variant_texture_records"]=len(override)
    counts["variant_texture_override_records"]=len(set(base)&set(override))
    explicit=common.get("m_Samplers",[])
    need(type(explicit) is list,"explicit_sampler_table_shape")
    counts["common_explicit_sampler_records"]=len(explicit)
    counts["variant_explicit_sampler_records"]=sum(x["kind"]==4 for x in resources)
    base.update(override)
    return base,counts

def declaration_census(hlsl,textures):
    counts=Counter();samplers=defaultdict(list)
    for name,sampler in textures.values():samplers[sampler].append(name)
    for match in registered_resources(hlsl):
        kind,symbol=match[3],match[2]
        strict=re.fullmatch(kind+r"(\d+)",symbol)
        suffix=re.search(r"(?:^|_)"+kind+r"(\d+)$",symbol)
        counts["texture_declarations" if kind=="t" else "sampler_declarations"]+=1
        counts["original_symbol_strict" if strict else "original_symbol_suffix_only" if suffix else "original_symbol_unresolved"]+=1
        if not suffix:continue
        slot=int(suffix[1]);counts["translated_register_renumbered"]+=int(slot!=int(match[4]))
        if kind=="t":
            counts["texture_slot_exact_metadata" if slot in textures else "texture_slot_missing_metadata"]+=1
        else:
            candidates=samplers[slot]
            n=len(candidates)
            counts["sampler_no_texture_reference" if n==0 else "sampler_unique_texture_reference" if n==1 else "sampler_shared_texture_references"]+=1
            if n>1:counts["sampler_shared_distinct_texture_names" if len(set(candidates))>1 else "sampler_shared_same_texture_name"]+=1
    return counts

def examine(hlsl,common,names,resources):
    try:
        texture_sampler_bindings(hlsl,common,names,resources);strict="strict_mapping_accepted"
    except Exception as exc:strict=error_category(exc,ERRORS)
    try:
        textures,counts=metadata_lanes(common,names,resources)
    except Exception:return strict,"metadata_lane_unproven",Counter()
    try:
        counts.update(declaration_census(hlsl,textures))
    except Exception:return strict,"declaration_scan_unproven",counts
    return strict,"declarations_and_metadata_classified",counts

def layout_profile(parsed,passes):
    result={}
    for label,opts in LAYOUT_PROFILES:
        try:
            text,counts=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),**opts)
            need("HLSLPROGRAM" not in text and counts["original_render_states_serialized"]==len(passes),"layout_fragment_scope")
            result[label]="layout_fragment_serialized"
        except PrivateContractError as exc:result[label]="property_"+exc.category if exc.category in CATEGORIES else "other_private_rejection"
        except Exception as exc:result[label]=error_category(exc,LAYOUT_ERRORS)
    return result

def actual(a,out):
    prior=json.loads(RECEIPT.read_text());q=prior["observed"]
    need(prior["actual_run"]==47362160078 and prior["conclusion"]=="success"
         and q["stage_terminal_states"]=={"complete":298,"texture_sampler_names_unproven":576}
         and q["source_layout_states"]=={"strict_shaderlab_layout_serializable":1,"strict_shaderlab_layout_unproven":4}
         and q["source_unchanged"] is True,"prior_abi_receipt")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="stage_original_serialized_owners"
    with tempfile.TemporaryDirectory(prefix="gt-direct-array-resource-private-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source"
        acq=zip2.stage(a.zip2,source,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="exact_source_cohort"
        cohort,codes=abi.load_cohort(source,known)
        out["phase"]="regenerate_private_hlsl_prerequisites"
        dirs=abi.regenerate(codes,root/"programs")
        out["private_program_prerequisites_regenerated"]=450
        out["phase"]="classify_exact_resource_mapping_and_layout_blockers"
        strict_counts=Counter();diagnostic_counts=Counter();by_failure=defaultdict(Counter);shader_states=Counter();weighted=Counter()
        layout_counts=defaultdict(Counter);layout_weighted=defaultdict(Counter);flags=Counter();dimensions=Counter();range_counts=Counter()
        for _,(parsed,table,rows,pairs,consumers,_,_) in sorted(cohort.items()):
            _,_,passes=abi.layout_records(parsed,rows,pairs)
            for profile,state in layout_profile(parsed,passes).items():
                layout_counts[profile][state]+=1;layout_weighted[profile][state]+=consumers
            for prop in parsed["m_PropInfo"]["m_Props"]:
                flag=prop["m_Flags"];typ=prop["m_Type"]
                need(type(flag) is int and 0<=flag<=65535 and type(typ) is int and 0<=typ<=255,"property_enum_bounds")
                flags[str(flag)]+=1
                if typ==4:
                    dim=prop["m_DefTexture"]["m_TexDim"]
                    need(type(dim) is int and 0<=dim<=255,"property_dimension")
                    dimensions[str(dim)]+=1
                if typ==3:
                    val,lo,hi=(prop["m_DefValue[%d]"%i] for i in range(3))
                    range_counts["default_inside_range" if lo<=val<=hi else "default_outside_range"]+=1
            cache={};local=Counter()
            for key,(_,_,ident) in rows.items():
                si,pi,stage,bucket,ordinal=key
                p=parsed["m_SubShaders"][si]["m_Passes"][pi]
                program=p["progVertex" if stage==1 else "progFragment"]
                idx=abi.parameter_index(program,bucket,ordinal,table)
                if idx not in cache:
                    raw=table[idx][1];layout={};r=parse_parameter_blob(raw,private_layout=layout)
                    need(r["complete_original_parameter_schema"] is True and r["record_sha256"]==hashlib.sha256(raw).hexdigest(),"parameter_blob_integrity")
                    cache[idx]=layout
                names=original_name_registry(p["m_NameIndices"])
                hlsl=(dirs[ident]/"private.hlsl").read_text(encoding="utf8")
                reason,diag,stats=examine(hlsl,program["m_CommonParameters"],names,cache[idx]["resources"])
                strict_counts[reason]+=1;local[reason]+=1;diagnostic_counts[diag]+=1
                by_failure[reason].update(stats)
            label="all_strict_mappings_accepted" if local["strict_mapping_accepted"]==len(rows) else "strict_mapping_unproven"
            shader_states[label]+=1;weighted[label]+=consumers
        need(sum(strict_counts.values())==sum(diagnostic_counts.values())==874 and strict_counts["strict_mapping_accepted"]==298,"prior_strict_mapping_partition")
        need(sum(shader_states.values())==5 and sum(weighted.values())==28 and layout_counts["strict"]["layout_fragment_serialized"]==1
             and all(sum(v.values())==5 for v in layout_counts.values()),"layout_population")
        out.update(strict_mapping_states=dict(strict_counts),resource_diagnostic_states=dict(diagnostic_counts),
            resource_metadata_and_declaration_counts_by_strict_state={k:dict(v) for k,v in by_failure.items()},
            shader_mapping_states=dict(shader_states),weighted_array_slot_mapping_states=dict(weighted),
            layout_profiles={k:dict(v) for k,v in layout_counts.items()},weighted_layout_profiles={k:dict(v) for k,v in layout_weighted.items()},
            source_property_flag_counts=dict(flags),source_texture_dimension_counts=dict(dimensions),source_range_default_counts=dict(range_counts))
        out["phase"]="source_rehash"
        need(direct.verify_staged(source,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def source(self,slots):
        return {"m_TextureParams":[{"m_Index":i,"m_NameIndex":i,"m_SamplerIndex":s} for i,s in enumerate(slots)],"m_Samplers":[]}
    def test_unique(self):
        r,d,c=examine("Texture2D<float4> t0 : register(t3); SamplerState s0 : register(s5);",self.source([0]),{0:"A"},[])
        self.assertEqual(r,"strict_mapping_accepted");self.assertEqual(c["translated_register_renumbered"],2)
        self.assertEqual(c["sampler_unique_texture_reference"],1)
    def test_shared(self):
        r,d,c=examine("Texture2D<float4> t0 : register(t0); SamplerState s0 : register(s0);",self.source([0,0]),{0:"A",1:"B"},[])
        self.assertEqual(r,"original_texture_or_sampler_binding_ambiguous");self.assertEqual(c["sampler_shared_distinct_texture_names"],1)
    def test_explicit(self):
        src=self.source([0]);src["m_Samplers"]=[{"authored":True}]
        r,d,c=examine("SamplerState s1 : register(s1);",src,{0:"A"},[{"kind":4,"index":1,"extra_value":0,"name":"S"}])
        self.assertEqual(r,"original_texture_or_sampler_binding_ambiguous");self.assertEqual(c["sampler_no_texture_reference"],1)
        self.assertEqual(c["common_explicit_sampler_records"],1);self.assertEqual(c["variant_explicit_sampler_records"],1)
    def test_original_suffix(self):
        r,d,c=examine("Texture2D<float4> original_t0 : register(t0);",self.source([0]),{0:"A"},[])
        self.assertEqual(r,"original_texture_or_sampler_slot_missing");self.assertEqual(c["original_symbol_suffix_only"],1)
    def test_override(self):
        r,d,c=examine("SamplerState s1 : register(s1);",self.source([0]),{0:"A"},[{"kind":0,"index":0,"extra_value":1,"name":"B"}])
        self.assertEqual(r,"strict_mapping_accepted");self.assertEqual(c["variant_texture_override_records"],1)
    def test_unsupported_space(self):
        r,d,c=examine("Texture2D<float4> t0 : register(t0, space1);",self.source([0]),{0:"A"},[])
        self.assertEqual(r,"unsupported_texture_sampler_declaration_or_register_space");self.assertEqual(d,"declaration_scan_unproven")
    def test_unknown_error_redacted(self):
        self.assertEqual(error_category(ValueError("private name or path"),ERRORS),"other_private_rejection")
    def test_no_metadata(self):
        r,d,c=examine("Texture2D<float4> t0 : register(t0);",self.source([]),{},[])
        self.assertEqual(r,"original_texture_or_sampler_binding_ambiguous");self.assertEqual(c["texture_slot_missing_metadata"],1)
    def test_duplicate_lane(self):
        src=self.source([0]);src["m_TextureParams"]+=src["m_TextureParams"]
        r,d,c=examine("",src,{0:"A"},[])
        self.assertEqual(r,"invalid_or_duplicate_original_texture_slot");self.assertEqual(d,"metadata_lane_unproven")

def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_DIRECT_ARRAY_RESOURCE_LAYOUT_BLOCKERS",phase="start",assetripper_used=False,nuget_used=False,
        same_export_rejoin=False,resource_mapping_relaxed=False,layout_counterfactuals_only=True,shaderlab_installed=False,
        unity=False,production=False,device=False,XAPK=False,original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-direct-array-resource-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_RESOURCE_LAYOUT_BLOCKERS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2

if __name__=="__main__":raise SystemExit(main())
