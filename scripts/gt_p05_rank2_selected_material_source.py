#!/usr/bin/env python3
"""Source closure for the selected Rank2 active static Mesh/Material pair.
Exact prior selection replay. No payload, names, paths or numeric values leave runner.
"""
import argparse,contextlib,json,math,struct
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_active_static_census as census
from scripts import gt_p05_rank17_material_metadata_source as meta
from scripts import gt_p05_rank17_texture_stack_source as stack
from scripts import gt_p05_rank18_rank20_source_mip_chains as chains
from scripts import gt_p05_eighteenth_texture_stream_payload_retry as stream
BASE,need,ref,dep=census.BASE,census.need,census.ref,census.dep
prop=ref.prop
PROOF=BASE/"p05-rank2-to17-active-static-census-actual-49428412384.json"
VERIFIED=("inline_original_bytes_verified","stream_original_bytes_verified")
KINDS=("Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","RenderTexture")

def previous():
    census.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];c=q["selected_candidate"]
    need(r["run"]==49428412384 and r["head"]=="ce6b5646b6461d30fa7058af058bf41f72cea76f" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"census_receipt")
    need(q["selected_inline_geometry_verified"] and q["eligible_static_pointer_slots"]==2947 and q["eligible_mesh_material_groups"]==93 and c["rank"]==2 and c["attempt_ordinal"]==2 and c["eligible_scene_slots_sharing_pair"]==284 and c["geometry"]["vertex_count"]==162 and c["geometry"]["index_count_buffer"]==792 and c["material_saved_families"]==dict(saved_float_entries=25,saved_color_entries=5,saved_int_entries=0,saved_texture_slots=9,saved_bound_texture_slots=6),"census_scope")
    return q

def descriptor(t):
    d={}
    for k,src in (("width","m_Width"),("height","m_Height"),("mips","m_MipCount"),("format","m_TextureFormat"),("dimension","m_TextureDimension"),("images","m_ImageCount")):
        x=t.get(src)
        d[k]=x if type(x) is int and 0<=x<=2**31-1 else None
    return d

def texture_payload(tree,a,pins,staged,spent):
    desc=descriptor(tree);decoded=[]
    supported=(desc["format"] in (10,12) and desc["width"] is not None and desc["height"] is not None and 0<desc["width"]<=4096 and 0<desc["height"]<=4096 and desc["mips"] is not None and 0<desc["mips"]<=max(desc["width"],desc["height"]).bit_length() and desc["dimension"]==2 and desc["images"]==1 and tree.get("m_MipsStripped",0) in (None,0))
    original=stream.authenticate
    def observe(first,second):
        try:q=chains.classify(tree,first,second)
        except ValueError:return None
        return q
    def authenticate(parts,total,digest,offset,length):
        if not supported or length>chains.MAX_CAPTURE:return original(parts,total,digest,offset,length)
        x,y=chains.capture(parts,total,digest,offset,length)
        decoded.append(observe(x,y))
        return length
    with patch.object(stream,"authenticate",side_effect=authenticate):
        p=stream.payload(tree,a,pins,staged,spent)
    if p["payload_state"]=="inline_original_bytes_verified" and supported and p["payload_bytes"]<=chains.MAX_CAPTURE:
        raw=bytes(next(tree[k] for k in ("image data","m_ImageData") if k in tree))
        decoded.append(observe(raw,raw))
    need(len(decoded)<=1,"decode_population")
    q=decoded[0] if decoded else None
    if q is not None:need(q["payload_bytes"]==p["payload_bytes"] and q["decoded_mips"]==desc["mips"],"decoded_payload")
    settings=tree.get("m_TextureSettings")
    sampler_keys=("m_FilterMode","m_Aniso","m_MipBias","m_WrapU","m_WrapV","m_WrapW")
    fields=0
    if type(settings) is dict:
        for k in sampler_keys:
            v=settings.get(k)
            fields+=int((type(v) is int and -2**31<=v<2**31) if k!="m_MipBias" else (type(v) in (int,float) and math.isfinite(v)))
    return dict(**p,descriptor=desc,bc_mip_chain=q,sampler_fields_typed=fields)

def actual(a):
    expected=previous();chosen=[];original=census.material_summary
    def capture(root,pins,mat,shader):
        q=original(root,pins,mat,shader)
        need(not chosen,"duplicate_selection")
        chosen.append((root,pins,mat,shader))
        return q
    with patch.object(census,"material_summary",side_effect=capture):
        observed=census.actual(a)
    need(observed==expected and len(chosen)==1,"exact_census_replay")
    root,pins,mat,shader=chosen[0]
    owners={};checked={}
    def owner(name):
        if name not in owners:
            if "Raft_Data/"+name not in pins or not (root/name).is_file():return None
            owners[name]=ref.checked_env(root,pins,name);checked[name]=pins["Raft_Data/"+name][1:]
        return owners[name]
    def obj(key):
        e=owner(key[0]);return e.file.objects.get(key[1]) if e is not None else None
    m=obj(mat);s=obj(shader)
    need(m is not None and m.type.name=="Material" and s is not None and s.type.name=="Shader","source_classes")
    t=m.read_typetree(check_read=False);parsed=s.read_typetree(check_read=False)["m_ParsedForm"]
    tables={mat[0]:[x.path for x in owner(mat[0]).file.externals]}
    target,_=dep.resolve(mat[0],dep.typed_pointer(t["m_Shader"]),tables)
    need(target==shader,"shader_rejoin")
    declared,dc=prop.families.declared_property_families(parsed)
    need(len(declared)==16,"rank2_property_count")
    saved=t["m_SavedProperties"];owned,counts,bound=prop.families.normalize_private_saved_properties(saved)
    need(counts==dict(float=25,color=5,int=0,texture=9,texture_bound=6),"saved_population")
    c=prop.families.normalize_colors(saved["m_Colors"]);f=prop.families.normalize_scalars(saved)
    slots=prop.normalize_texenvs(saved["m_TexEnvs"])
    need(len(c)==5 and len(f["m_Floats"])==25 and not f["m_Ints"] and len(slots)==9,"saved_family_replay")
    partition=prop.join.partition(declared,owned)
    md=meta.classify(t)
    try:v,i,d=prop.keywords.normalize(t)
    except prop.keywords.Unproven:kw=dict(state="unproved",valid_count=None,invalid_count=None,disabled_count=None)
    else:kw=dict(state="decoded_serialized_only",valid_count=len(v),invalid_count=len(i),disabled_count=len(d))
    rows=[];targets={};staged=set();spent=[0]
    for n,(ptr,uv) in sorted(slots.items()):
        need(type(uv) in (list,tuple) and len(uv)==4 and all(type(x) in (float,int) and math.isfinite(x) for x in uv),"source_uv")
        need(len(struct.pack("<4f",*uv))==16,"uv_binary32")
        key,how=dep.resolve(mat[0],ptr,tables);ordinal=None
        if key is not None:
            o=obj(key)
            if o is None or o.type.name not in KINDS:how="provider_or_class_unproved"
            else:
                how="verified_"+how
                if key not in targets:
                    kind=o.type.name
                    if kind=="RenderTexture":p=dict(payload_state="render_target_no_static_payload",payload_bytes=0,descriptor=None,bc_mip_chain=None,sampler_fields_typed=None)
                    else:
                        tree=o.read_typetree(check_read=False)
                        p=texture_payload(tree,a,pins,staged,spent)
                    targets[key]=dict(ordinal=len(targets),texture_class=kind,**p)
                ordinal=targets[key]["ordinal"]
        elif ptr[1]==0:need(how=="null","null_pointer")
        rows.append(dict(slot_ordinal=len(rows),declared_family=declared.get(n,"not_declared"),bound=ptr[1]!=0,pointer_state=how,target_ordinal=ordinal,uv_lanes=4,identity_uv=tuple(uv)==(1,1,0,0)))
    for name,pin in checked.items():need(dep.zip2.fingerprint(root/name)==pin,"owner_changed")
    need(len(rows)==9 and sum(r["bound"] for r in rows)==6 and sum(r["pointer_state"]=="null" for r in rows)==3,"slot_partition")
    tex=list(targets.values());by={x["ordinal"]:x for x in tex}
    pointers=sum(r["target_ordinal"] is not None for r in rows)
    payloads=sum(r["target_ordinal"] is not None and by[r["target_ordinal"]]["payload_state"] in VERIFIED for r in rows)
    bc=sum(r["target_ordinal"] is not None and by[r["target_ordinal"]]["bc_mip_chain"] is not None for r in rows)
    return dict(status="OBSERVED_P05_RANK2_SELECTED_MATERIAL_SOURCE_CLOSURE",prior_census_run=49428412384,exact_census_replay=True,exact_material_shader_rejoin=True,
        rank=2,selected_active_slots=284,geometry=expected["selected_candidate"]["geometry"],source_declared_properties=16,declared_families=dict(dc),declared_saved_partition=partition,
        saved_families=counts,saved_numeric_entries=30,saved_numeric_binary32_lanes=45,saved_uv_lanes=36,metadata=md,texture_stack=stack.shape(t),serialized_keywords=kw,
        slots=rows,distinct_targets=tex,verified_pointer_slots=pointers,verified_payload_slots=payloads,decoded_bc_slots=bc,
        distinct_verified_payload_bytes=sum(x["payload_bytes"] for x in tex if x["payload_state"] in VERIFIED),
        source_stream_files=len(staged),source_stream_provider_bytes_verified=spent[0],
        all_six_bound_payloads_verified=payloads==6,all_six_bound_bc_chains_verified=bc==6,source_only=True,source_identifiers_published=False,source_payloads_published=False,numeric_values_published=False,original_pixels_published=False,original_runtime_binding_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();census.selftest()
    need(descriptor(dict(m_Width=4,m_Height=8,m_MipCount=1,m_TextureFormat=12,m_TextureDimension=2,m_ImageCount=1))==dict(width=4,height=8,mips=1,format=12,dimension=2,images=1),"descriptor_fixture")
    need(descriptor(dict(m_Width=True))["width"] is None,"descriptor_negative")
    raw=bytes([127,0])+bytes(6)+struct.pack("<HHI",0xf800,0,0)
    tree=dict(m_Width=4,m_Height=4,m_MipCount=1,m_TextureFormat=12,m_TextureDimension=2,m_ImageCount=1,m_MipsStripped=0,m_CompleteImageSize=16)
    tree["image data"]=raw
    q=texture_payload(tree,None,{},set(),[0])
    need(q["payload_state"]=="inline_original_bytes_verified" and q["bc_mip_chain"]["decoded_mips"]==1,"payload_fixture")
    tree["image data"]=raw[:-1]
    q=texture_payload(tree,None,{},set(),[0]);need(q["bc_mip_chain"] is None,"extent_negative")
    print("GT_P05_RANK2_SELECTED_SOURCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not any(x.exists() for x in (a.work,a.project,a.out)),"paths")
        with (a.out.parent/"gt-p05-rank2-selected-source-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK2_SELECTED_SOURCE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"census_receipt","census_scope","decode_population","decoded_payload","duplicate_selection","exact_census_replay","source_classes","shader_rejoin","rank2_property_count","saved_population","saved_family_replay","source_uv","uv_binary32","null_pointer","owner_changed","slot_partition","paths","stream_checkout_disk","stream_checkout_authentication","stream_checkout_arguments","stream_checkout_missing_blob","stream_checkout_other"}
        print("GT_P05_RANK2_SELECTED_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
