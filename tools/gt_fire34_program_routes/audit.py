"""Private exact Fire34 original DXBC stage/Material texture binding and route translation.
No original bytecode, HLSL, identifiers, register numbers, pixels or asset files are published.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_source_contract.audit import (source, EXPECTED_RANKS, verify_source, resolve_pointer,
    local_gameobject_name, hint_categories, normalize_texenvs, SHADER_OWNERS, fingerprint, select, need, pass_contract)
from tools.gt_fire34_texture_payload.audit import stream_request
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_zip2_payloads as zip2
from scripts.w1_recover_graphics_programs import decoded_platforms, records, translate, command
from scripts.w1_recover_depth_passes import stage_variants, variant_key, linked_program
from scripts.gt_particle108_unity_bindings import (variant_parameter_layout, original_names_and_registers,
    verify_sample_bindings, bind_stage_parameters)
from scripts.gt_particle108_source_sampling_pairs import sample_operand_pairs
from scripts.b25_foam_cb_namebridge import original_name_registry

STATUS="OBSERVED_FIRE34_ORIGINAL_PROGRAM_ROUTES"
MAX_STAGE_VARIANTS=16

def select_shader(root,manifest,*,admit_material=None,admit_identity=None):
    import UnityPy
    ranks={};mats={}
    q=source.load_original(root,manifest,private_particle_slot_counts=ranks,private_particle_materials=mats)
    need(q["status"]==source.STATUS and q["six_original_scenes_sha_verified"] is True
         and q["original_particle_Shader48_ranked_material_slot_use_no_identity"]==EXPECTED_RANKS
         and set(ranks)==set(mats),"source_auth")
    inverse={}
    for shader,keys in mats.items():
        for m in keys:
            need(m not in inverse,"material_shader_alias");inverse[m]=shader
    rows=[]
    for scene,pin in source.SCENE_PINS.items():
        p=root/"Raft_Data"/scene;verify_source(p,pin)
        f=UnityPy.load(str(p)).file;byid={o.path_id:o for o in f.objects.values()};ext=[x.path for x in f.externals]
        for o in byid.values():
            if o.type.name!="ParticleSystemRenderer":continue
            d=o.read_typetree(check_read=False);slots=Counter()
            for ptr in d["m_Materials"]:
                m=resolve_pointer(scene,ext,ptr);s=inverse.get(m)
                if s is not None and ranks[s]==34:slots[s]+=1
            if slots:
                tags=hint_categories(local_gameobject_name(d,byid))
                rows.extend((s,(scene,o.path_id),n,tags) for s,n in slots.items())
    key=select(ranks,rows)
    files={}
    def file(owner):
        if owner not in files:
            need(owner in source.SHADER_OWNERS_SELECTED,"owner_not_pinned")
            p=root/"Raft_Data"/owner
            need(not p.is_symlink() and fingerprint(p)==SHADER_OWNERS[owner],"owner_sha")
            raw=pixels.verified_range(p,SHADER_OWNERS[owner],0,SHADER_OWNERS[owner][0])
            files[owner]=UnityPy.load(raw).file
        return files[owner]
    def obj(key,cls):
        o=file(key[0]).objects.get(key[1])
        need(o is not None and o.type.name==cls,"typed_source_identity")
        return o
    shader=obj(key,"Shader").read_typetree()
    q=pass_contract(shader["m_ParsedForm"])
    need(q["pass_count"]==1 and q["classified_states"]==1 and
         q["classified_state_rows"][0]["original_pass_color_mask_shaderlab_channels"]=="RGB","source_pass_identity")
    need(len(mats[key])==1,"material_population")
    m=next(iter(mats[key]));d=obj(m,"Material").read_typetree()
    ext=[x.path for x in file(m[0]).externals]
    need(resolve_pointer(m[0],ext,d["m_Shader"])==key,"material_shader_identity")
    slots=normalize_texenvs(d["m_SavedProperties"]["m_TexEnvs"])
    need(len(slots)==1,"texture_slot_population")
    name,(ptr,uv)=next(iter(slots.items()))
    need(ptr[1]!=0 and uv is not None,"source_texture_link")
    target=resolve_pointer(m[0],ext,dict(m_FileID=ptr[0],m_PathID=ptr[1]))
    need(target is not None and target[0] in source.MATERIAL_OWNERS,"texture_owner")
    o=obj(target,"Texture2D")
    tree,tex=o.read_typetree(),o.read()
    rel,(kind,n,digest),off,size=stream_request(tree,tex,zip2.manifest(manifest.parent))
    need(pixels.authenticated_provider_pins(manifest).get(rel.split("/")[-1])==(n,digest),"manifest_pin_identity")
    need(kind=="split" and n==1779131136 and size==1392 and
         tree.get("m_TextureFormat")==12 and tree.get("m_MipCount")==6 and
         tree.get("m_CompleteImageSize")==1392,"prior_payload_shape_drift")
    if admit_material is not None:
        admit_material(d,name,uv,tree,tex)
    if admit_identity is not None:
        admit_identity(key,m,target,d,name,uv)
    return shader,name


def pair_stage_routes(vertex,fragment):
    """Exact serialized permutations only; no index pairing."""
    groups=[]
    for program in (vertex,fragment):
        rows=stage_variants(program)
        need(0<len(rows)<=MAX_STAGE_VARIANTS,"stage_variant_budget")
        mapping={}
        for bucket,ordinal,meta in rows:
            k=variant_key(meta)
            need(k not in mapping,"duplicate_stage_permutation")
            mapping[k]=(bucket,ordinal,meta)
        groups.append(mapping)
    vs,fs=groups
    common=sorted(vs.keys() & fs.keys())
    return groups,common,len(vs.keys()-fs.keys()),len(fs.keys()-vs.keys())

def classify_samples(samples,textures,samplers,material_slot):
    """Compare actual DXBC sample operands to exact original serialized property."""
    need(type(material_slot) is str and bool(material_slot),"texture_slot_name")
    count=0
    for t,s,_ in samples:
        need(t in textures and samplers.get(s)=="sampler"+textures[t],"sample_binding_mismatch")
        count+=textures[t]==material_slot
    return count

def run(a,out):
    shader,material_slot=select_shader(a.original,a.manifest)
    parsed=shader["m_ParsedForm"]
    sub=parsed["m_SubShaders"]
    need(len(sub)==1 and len(sub[0]["m_Passes"])==1,"source_pass_identity")
    p=sub[0]["m_Passes"][0]
    need(p.get("m_Type")==0,"source_pass_identity")
    out.update(phase="program_table",source_material_links=1,source_texture_links=1,prior_payload_shape_rejoined=True)
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1,"original_d3d11_platform_missing_or_ambiguous")
    table=tables[0]
    groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    out.update(phase="stage_link",d3d11_table_records=len(table),vertex_variants=len(groups[0]),
               fragment_variants=len(groups[1]),paired_permutations=len(common),
               unmatched_vertex_permutations=uv,unmatched_fragment_permutations=uf)
    names=original_name_registry(p["m_NameIndices"])
    totals=Counter();unique=set();material_fragment_routes=0
    with TemporaryDirectory(prefix="gt-fire34-private-routes-",dir=a.out.parent) as scratch:
        root=Path(scratch)
        for stage,field,rows in ((1,"progVertex",groups[0]),(0,"progFragment",groups[1])):
            for i,(permutation,(bucket,ordinal,meta)) in enumerate(rows.items()):
                out.update(phase="source_program_link",stage=stage,stage_ordinal=i)
                code,_=linked_program(meta,table,stage)
                unique.add(sha256(code).digest())
                totals["linked_stages"]+=1
                prog=p[field]
                layout=variant_parameter_layout(prog,table,bucket,ordinal)
                textures,samplers=original_names_and_registers(prog,p["m_NameIndices"],layout["resources"])
                samples=sample_operand_pairs(code)
                matched=classify_samples(samples,textures,samplers,material_slot)
                need(verify_sample_bindings(code,textures,samplers)==len(samples),"sample_binding_mismatch")
                totals["original_sample_instructions"]+=len(samples)
                totals["original_material_texture_sample_instructions"]+=matched
                if stage==0 and matched:
                    material_fragment_routes+=1
                out.update(phase="translate",counts=dict(totals),fragment_routes_sampling_original_material_texture=material_fragment_routes)
                folder=root/f"stage-{stage}-{i}"
                folder.mkdir(mode=0o700)
                tr=translate(code,stage,folder)
                need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),
                     "original_translation_incomplete")
                totals["translated_validated_stages"]+=1
                out.update(phase="named_binding",counts=dict(totals))
                hlsl,offsets,buffers,stats=bind_stage_parameters((folder/"private.hlsl").read_text(encoding="utf-8"),
                    code,stage,prog,p["m_NameIndices"],names,layout,folder/"named")
                need(stats["original_DXBC_sample_operand_pairs_verified"]==len(samples),"sample_binding_mismatch")
                named=folder/"bound-private.hlsl";named.write_text(hlsl,encoding="utf-8")
                spv=folder/"bound-private.spv";suffix="vert" if stage==1 else "frag"
                need(command(["glslangValidator","-V","-D","-S",suffix,"-e","main","-o",str(spv),str(named)])
                     and command(["spirv-val","--target-env","vulkan1.1",str(spv)]),"named_stage_validation_failed")
                totals["named_validated_stages"]+=1
                totals["original_cb_offsets_verified"]+=offsets
                totals["original_named_buffers"]+=buffers
                out.update(counts=dict(totals))
    out.update(phase="complete",distinct_original_stage_programs=len(unique),
               fragment_routes_sampling_original_material_texture=material_fragment_routes,
               counts=dict(totals))
    need(bool(common) and uv==0 and uf==0,"unmatched_original_permutations")
    need(totals["linked_stages"]==totals["named_validated_stages"]==2*len(common),"stage_accounting")
    out.update(status=STATUS)

def main():
    parser=argparse.ArgumentParser()
    for k in ("original","manifest","out"):parser.add_argument("--"+k,type=Path,required=True)
    a=parser.parse_args()
    need(not a.out.exists() and not a.out.is_symlink() and not a.out.resolve().is_relative_to(a.original.resolve()),
         "unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source_join",source_shader_identity_private=True,
             original_identifiers_exported=False,original_payload_exported=False,
             original_fragment_alpha_dependency_verified=False,original_runtime_keyword_selection_verified=False,
             same_export_verified=False,unity_gpu_verified=False,original_game_runtime_verified=False,
             black_fire_restored=False,production=False,android_device=False,XAPK=False)
    try:run(a,out)
    except Exception as exc:
        safe={"stage_variant_budget","duplicate_stage_permutation","texture_slot_name","sample_binding_mismatch",
              "source_pass_identity","prior_payload_shape_drift","manifest_pin_identity",
              "original_d3d11_platform_missing_or_ambiguous","original_translation_incomplete",
              "named_stage_validation_failed","unmatched_original_permutations","stage_accounting"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in safe else "unclassified_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
