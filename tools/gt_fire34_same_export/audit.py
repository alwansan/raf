"""Classify exact original Fire34 identities in one bounded, unmodified export.

Large stream provider is intentionally absent. Never infer lost texture from
this bounded export, never patch source or export, and never publish identities.
"""
import argparse,json,struct
from pathlib import Path
from tools.gt_fire34_program_routes.audit import select_shader,need
from scripts import b05_verify_material_texenv_bindings as b05
from scripts import b44_verify_material_colors as colors
from scripts import b22_verify_material_scalars as scalars
from scripts.t3_particle108_sameexport_values import normalize_selected_exported_scalar_fields
from scripts.t3_same_export_material_texenv import combine_same_export
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.w1_audit_export_material_shaders import ENGINE

STATUS="OBSERVED_FIRE34_BOUNDED_SAME_EXPORT_GRAPH"
MAX_FILES=150000
MAX_TRACE=48*1024*1024
ZERO="0"*32
FALSE=dict(original_shader_program_same_export_equivalence_proven=False,
    original_material_binding_verified=False,original_fragment_alpha_dependency_verified=False,
    original_runtime_keyword_selection_verified=False,original_game_runtime_verified=False,
    original_shader_draw_verified=False,same_export_verified=False,full_provider_present_in_export=False,
    full_source_texture_export_verified=False,original_identifiers_exported=False,
    original_payload_exported=False,black_fire_restored=False,production=False,android_device=False,XAPK=False)
def bounded(p,size):
    need(p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)) and
         0<p.stat().st_size<=size,"unsafe_private_input")
    return p.read_bytes()
def trace_observation(trace,cls,key):
    """Read-only observation: do not confuse shared destination with identity."""
    rows=[r for r in trace["objects"] if r.get("class_id")==cls]
    hits=[r for r in rows if b05._trace_source(r)==key]
    need(len(hits)<=1,"duplicate_selected_trace")
    info=dict(trace_count=len(hits),pointer_source_count=0,exact_pointer_row_count=0,
              unique_destination=False,destination_category="ABSENT")
    if not hits:return None,None,info
    selected=hits[0];ptr=b05._trace_export(selected)
    # A13's BUILTIN set contains all-zero GUID as a structural category;
    # that is NOT proof of a globally resolvable engine resource. A positive
    # fileID with zero GUID can be local to a containing document. The trace
    # has no such destination context here. Do not count global aliases or
    # admit uniqueness, and do not mistake a null pointer for a real target.
    if ptr[1]==ZERO:
        need(ptr[2]==0,"zero_guid_pointer_kind")
        info["destination_category"]="NULL_REFERENCE" if ptr[0]==0 else "UNRESOLVED_ZERO_GUID"
        return ptr,selected,info
    need(ptr[0]>0,"selected_trace_pointer")
    same=[r for r in rows if b05._trace_export(r)[:2]==ptr[:2]]
    keys=[b05._trace_source(r) for r in same]
    need(len(keys)==len(set(keys)),"duplicate_alias_source_trace")
    exact=sum(b05._trace_export(r)==ptr for r in same)
    engine=ptr[1] in ENGINE
    if engine:
        need(ptr[2]==0,"builtin_pointer_kind")
        category="SHARED_BUILTIN" if len(same)>1 else "UNIQUE_BUILTIN"
    else:
        need(ptr[2] in (2,3),"custom_pointer_kind")
        category="SHARED_CUSTOM" if len(same)>1 else "UNIQUE_CUSTOM"
    info.update(pointer_source_count=len(same),exact_pointer_row_count=exact,
                unique_destination=len(same)==1,destination_category=category)
    return ptr,selected,info

def trace_pointer(trace,cls,key):
    ptr,_,info=trace_observation(trace,cls,key)
    if ptr is not None:
        need(info["unique_destination"],"selected_trace_alias")
        need(info["destination_category"]=="UNIQUE_CUSTOM","selected_trace_not_unique_custom")
    return ptr

def comparable_pointer(ptr):
    return ptr is not None and ptr[0]>0 and ptr[1]!=ZERO

def trace_material_edge(row,shader_key,shader_ptr):
    if row is None:return False,False
    source=row.get("shader_source")
    if source is None:return False,False
    source_match=b05._trace_source({"source":source})==shader_key
    target=row.get("shader_export")
    ptr_match=target is not None and comparable_pointer(shader_ptr) and b05._trace_export({"export":target})==shader_ptr
    return source_match,ptr_match
def nonexportable_pointer(row):
    recorded=row.get("container_export_pointer_captured")
    val=row.get("container_export")
    need(type(recorded) is bool and ((recorded and type(val) is dict) or (not recorded and val is None)),
         "nonexportable_pointer_schema")
    return b05._trace_export({"export":val}) if recorded else None
def selected_meta(entries,guid):
    found=[]
    for p in entries:
        if not p.is_file() or p.suffix!=".meta":continue
        if p.stat().st_size>256000:continue
        ids=b05.GUID.findall(bounded(p,256000).decode("utf-8-sig"))
        if len(ids)==1 and ids[0].lower()==guid:found.append(p)
        elif any(x.lower()==guid for x in ids):raise ValueError("selected_meta_ambiguous")
    need(len(found)<=1,"selected_meta_alias")
    return found[0] if found else None
def selected_document(meta,ptr):
    import yaml
    class Strict(yaml.SafeLoader):
        def construct_mapping(self,node,deep=False):
            result={}
            for k,v in node.value:
                key=self.construct_object(k,deep=deep)
                need(key not in result,"duplicate_selected_yaml_key")
                result[key]=self.construct_object(v,deep=deep)
            return result
    p=meta.with_suffix("")
    need(p.suffix in (".mat",".asset",".unity",".prefab"),"material_container")
    text=bounded(p,256*1024*1024).decode("utf-8-sig")
    headers=list(b05.ALL_HEADER.finditer(text));matches=[]
    for i,h in enumerate(headers):
        m=b05.MATERIAL_HEADER.fullmatch(h.group())
        if m and int(m.group(1))==ptr[0]:
            doc=yaml.load(text[h.end():headers[i+1].start() if i+1<len(headers) else len(text)],Loader=Strict)
            need(type(doc) is dict and set(doc)=={"Material"} and type(doc["Material"]) is dict,
                 "material_document")
            matches.append(doc["Material"])
    need(len(matches)==1,"selected_material_document")
    return matches[0]
def floatbits(v):
    return struct.pack("<f",v)
def scalar_map(saved,exported):
    # Legacy originals can omit an empty int table. Do not synthesize values.
    copy=dict(saved)
    if "m_Ints" not in copy:copy["m_Ints"]=[]
    if exported:s,_=normalize_selected_exported_scalar_fields(copy)
    else:s=scalars.normalize(copy)
    c=colors.normalize_colors(saved["m_Colors"],exported=exported)
    out={("color",k):tuple(floatbits(x) for x in v) for k,v in c.items()}
    out.update({(f,k):v for f,values in s.items() for k,v in values.items()})
    return out
def compare_values(src,dst):
    a,b=scalar_map(src,False),scalar_map(dst,True)
    common=set(a)&set(b)
    return dict(source_saved_value_count=len(a),export_saved_value_count=len(b),
                saved_values_matched=sum(a[k]==b[k] for k in common),
                saved_values_changed=sum(a[k]!=b[k] for k in common),
                saved_values_missing=len(set(a)-set(b)),saved_values_extra=len(set(b)-set(a)))
def keywords(mat):
    if "m_ShaderKeywords" in mat:
        need(type(mat["m_ShaderKeywords"]) is str,"keyword_schema")
        words=mat["m_ShaderKeywords"].split()
    else:
        a=mat.get("m_ValidKeywords");b=mat.get("m_InvalidKeywords",[])
        need(type(a) is list and type(b) is list,"keyword_schema");words=a+b
    need(all(type(x) is str and bool(x) for x in words) and len(set(words))==len(words),"keyword_schema")
    return set(words)
def shader_quality(entries,ptr):
    if ptr is None:return "TRACE_ABSENT",False
    if ptr[1]==ZERO:
        need(ptr[2]==0,"zero_guid_pointer_kind")
        return ("NULL_REFERENCE" if ptr[0]==0 else "UNRESOLVED_ZERO_GUID"),False
    if ptr[1] in ENGINE:
        need(ptr[2]==0,"builtin_pointer_kind");return "BUILTIN_REFERENCE",False
    meta=selected_meta(entries,ptr[1])
    if meta is None:return "CUSTOM_META_ABSENT",False
    need(meta.name.endswith(".shader.meta") and ptr[2] in (2,3),"shader_meta_kind")
    path=meta.with_suffix("")
    if not path.is_file():return "CUSTOM_TEXT_ABSENT",False
    text=bounded(path,8_000_000).decode("utf-8-sig")
    if "//DummyShaderTextExporter" in text:return "DUMMY_EXPORTER",True
    if "// No subprograms found" in text:return "NO_SUBPROGRAMS",True
    q=pass_coverage(text)
    if not q["pass_braces_balanced"] or q["pass_count"]<1 or q["passes_with_complete_program"]<1:
        return "INCOMPLETE_PROGRAM",True
    return "PROGRAMMED_STRUCTURAL_ONLY",True
def classify(keys,src,slot,uv,project,w1,b02,out):
    combine_same_export(w1,b02)
    out.update(phase="trace",same_instance_w1_b02_verified=True)
    assets=project/"Assets"
    need(assets.is_dir() and not any(p.is_symlink() for p in (assets,*assets.parents)),"unsafe_export_assets")
    entries=list(assets.rglob("*"))
    need(len(entries)<=MAX_FILES and not any(p.is_symlink() for p in entries),"unsafe_export_assets")
    observations={}
    private={}
    for label,t,c,k in (("shader",w1,48,keys[0]),("material",w1,21,keys[1]),("texture",b02,28,keys[2])):
        ptr,row,info=trace_observation(t,c,k)
        observations[label]=info;private[label]=(ptr,row)
        out["selected_"+label+"_trace_count"]=info["trace_count"]
        out["selected_"+label+"_destination"]=info
    shader,shader_row=private["shader"];material,material_row=private["material"];texture,texture_row=private["texture"]
    shader_unique=observations["shader"]["destination_category"]=="UNIQUE_CUSTOM"
    material_unique=observations["material"]["destination_category"]=="UNIQUE_CUSTOM"
    texture_unique=observations["texture"]["destination_category"]=="UNIQUE_CUSTOM"
    source_edge,target_edge=trace_material_edge(material_row,keys[0],shader)
    out.update(phase="shader",trace_material_shader_source_identity_matches=source_edge,
               trace_material_shader_export_pointer_equals_selected_shader=target_edge,
               all_three_destination_identities_unique=shader_unique and material_unique and texture_unique)
    status,text_present=shader_quality(entries,shader)
    out.update(export_shader_status=status,selected_shader_text_present=text_present,
               shader_text_exclusively_attributed_to_source=shader_unique and text_present,
               selected_shader_shared_destination=observations["shader"]["destination_category"] in ("SHARED_CUSTOM","SHARED_BUILTIN"))
    # Nonexportable records are optional; absence means unknown, not loss.
    skipped=b02.get("nonexportable_texture_sources",[])
    need(type(skipped) is list and all(type(row) is dict for row in skipped),"nonexportable_schema")
    hits=[row for row in skipped if b05._trace_source(row)==keys[2]]
    need(len(hits)<=1,"duplicate_nonexportable_trace")
    out["selected_texture_nonexportable_trace_count"]=len(hits)
    need(not (hits and texture is not None),"texture_trace_exportability_conflict")
    skipped_ptr=nonexportable_pointer(hits[0]) if hits else None
    out["selected_nonexportable_texture_container_pointer_captured"]=skipped_ptr is not None
    if material is None or not material_unique or observations["material"]["destination_category"]!="UNIQUE_CUSTOM":
        out.update(status=STATUS,phase="complete",selected_material_document_observed=False,
                   material_document_identity_unresolved=True);return
    meta=selected_meta(entries,material[1])
    if meta is None:
        out.update(status=STATUS,phase="complete",selected_material_document_observed=False);return
    need(material[2] in (2,3),"material_pointer_kind")
    out["phase"]="material_document";doc=selected_document(meta,material)
    shader_ptr=b05._export_pointer(doc["m_Shader"])
    slots=b05.normalize_texenvs(doc["m_SavedProperties"]["m_TexEnvs"],exported=True)
    out.update(selected_material_document_observed=True,material_document_identity_unresolved=False,
               observed_material_shader_pointer_equals_selected_trace=comparable_pointer(shader) and shader_ptr==shader,
               source_shader_pptr_matches_same_export_trace=shader_unique and shader is not None and shader_ptr==shader and source_edge and target_edge,
               exported_texture_slot_count=len(slots),exact_source_texture_slot_present=slot in slots,
               source_saved_keyword_set_matches=keywords(src)==keywords(doc))
    out.update(compare_values(src["m_SavedProperties"],doc["m_SavedProperties"]))
    need(out["source_saved_value_count"]==20,"prior_saved_property_count_drift")
    if slot in slots:
        ptr,actual_uv=slots[slot]
        out.update(source_texture_uv_matches=actual_uv is not None and tuple(floatbits(x) for x in uv)==tuple(floatbits(x) for x in actual_uv),
                   exported_selected_texture_slot_nonnull=ptr[0]>0,
                   observed_material_texture_pointer_equals_selected_trace=comparable_pointer(texture) and ptr==texture,
                   source_texture_pptr_matches_same_export_trace=texture_unique and texture is not None and ptr==texture,
                   observed_material_texture_pointer_equals_nonexportable_container=comparable_pointer(skipped_ptr) and ptr==skipped_ptr)
    out.update(status=STATUS,phase="complete")
def run(a,out):
    data={}
    def admit(s,m,t,doc,slot,uv):
        need(not data,"duplicate_source_admission")
        data.update(keys=(s,m,t),src=doc,slot=slot,uv=uv)
    select_shader(a.original,a.manifest,admit_identity=admit)
    need(bool(data),"source_admission")
    out.update(phase="same_export",original_source_shader_links=1,original_source_material_links=1,
               original_source_texture_links=1,original_fire_renderers=17,original_fire_slots=34)
    w1=json.loads(bounded(a.w1,MAX_TRACE));b02=json.loads(bounded(a.b02,MAX_TRACE))
    classify(data["keys"],data["src"],data["slot"],data["uv"],a.project,w1,b02,out)
def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(p.is_symlink() for p in (a.out,*a.out.parents)) and
         not any(a.out.resolve().is_relative_to(p.resolve()) for p in (a.project,a.original)),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source_join",bounded_export_without_large_stream=True,**FALSE)
    try:run(a,out)
    except Exception as exc:
        safe={"unsafe_private_input","duplicate_selected_trace","selected_trace_pointer","selected_trace_alias",
              "selected_meta_ambiguous","selected_meta_alias","duplicate_selected_yaml_key","material_container",
              "material_document","selected_material_document","keyword_schema","builtin_pointer_kind","shader_meta_kind",
              "unsafe_export_assets","nonexportable_schema","duplicate_nonexportable_trace","material_pointer_kind",
              "prior_saved_property_count_drift","duplicate_source_admission","source_admission",
              "duplicate_alias_source_trace","custom_pointer_kind","nonexportable_pointer_schema","texture_trace_exportability_conflict",
              "zero_guid_pointer_kind","selected_trace_not_unique_custom"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in safe else "unclassified_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
