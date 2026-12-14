#!/usr/bin/env python3
"""Source-only direct-kill input closure; no runtime binding or pixel parity claim."""
import argparse,contextlib,hashlib,json,math,struct
from collections import Counter
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_discard_material_join as old
from scripts import gt_p05_eighteenth_texture_stream_payload_retry as stream
from scripts import gt_p05_rank18_rank20_source_mip_chains as chains
from tools.gt_top_engine_cohort_payload import mip_census as mip
need=old.need
BASE=old.BASE
PROOF=BASE/"p05-top-route0-discard-material-join-actual-49376037164.json"
VALUES=BASE/"p05-top-weighted-residual-material-values-actual-49094044349.json"
VERIFIED={"inline_original_bytes_verified","stream_original_bytes_verified"}
KINDS={"Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","RenderTexture"}

def previous():
    old.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49376037164 and r["head"]=="1eb570aa725281dafcfb498c497b0567139c823c" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"prior_receipt")
    need(q["exact_source_pair"] and q["exact_host_kill_replay"] and q["exact_prior_property_replay"] and q["focus"]["texture_and_sampler_source_name_equal"] and q["focus"]["exact_source_uniform_members"]==2 and q["focus"]["unresolved_uniform_loads"]==0 and all(x["sampled_texture"]["saved_state"]=="saved_bound" and x["uniform_member_class_counts"]=={"float:saved_numeric_nonzero":1,"not_declared:not_saved":1} for x in q["materials"]),"prior_scope")
    v=json.loads(VALUES.read_text());s=v["observed"]
    need(v["run"]==49094044349 and v["conclusion"]=="success" and v["actual_observed"] and v["independent_aggregate_pass"] and v["cleanup_pass"] and s["exact_same_export_replay"] and s["selected_source_materials"]==3 and s["texture_pointer_partition"]["exact_external_trace_meta"]==6 and s["saved_value_totals"]["float32"]["mismatches"]==s["saved_value_totals"]["texture_uv"]["mismatches"]==0,"value_receipt")
    return q

def relation(name,image,slots):
    for suffix,label in (("_ST","scale_offset"),("_TexelSize","texel_size"),("_HDR","hdr_decode")):
        if name==image+suffix:return "sampled_texture_"+label
        if any(name==k+suffix for k in slots):return "other_saved_texture_"+label
    return "no_saved_texture_name_relation"

def alpha_counts(raw,w,h,fmt):
    from PIL import Image
    need(len(raw)==mip.layout(w,h,1,fmt)[0][3] and w*h<=16*1024**2,"alpha_extent")
    fourcc=mip.FORMATS[fmt][1]
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,h,w,len(raw),0,1)
            +bytes(44)+struct.pack("<8I",32,4,int.from_bytes(fourcc,"little"),0,0,0,0,0)
            +struct.pack("<5I",0x1000,0,0,0,0))
    need(len(header)==128,"dds_header")
    with Image.open(BytesIO(header+raw)) as im:
        rgba=im.convert("RGBA");need(rgba.size==(w,h),"alpha_geometry")
        hist=rgba.getchannel("A").histogram()
    need(len(hist)==256 and sum(hist)==w*h,"alpha_histogram")
    return dict(texels=w*h,zero_alpha=hist[0],intermediate_alpha=sum(hist[1:255]),full_alpha=hist[255])

def observe_bc(tree,first,second):
    q=chains.classify(tree,first,second)
    rows=mip.layout(q["width"],q["height"],q["mips"],q["format"])
    al=[]
    for i,(w,h,off,size) in enumerate(rows):
        a=alpha_counts(bytes(first[off:off+size]),w,h,q["format"])
        b=alpha_counts(bytes(second[off:off+size]),w,h,q["format"])
        need(a==b,"alpha_replay")
        al.append(dict(level=i,**a))
    return dict(state="decoded_bc_chain",mip_observation=q,alpha_class_counts=al)

def payload(tree,a,pins,staged,spent):
    captured=[];orig=stream.authenticate
    fmt,w,h,n=(tree.get(k) for k in ("m_TextureFormat","m_Width","m_Height","m_MipCount"))
    supported=(fmt in mip.FORMATS and type(w) is int and type(h) is int and 0<w and 0<h and w*h<=16*1024**2
               and type(n) is int and 0<n<=max(w,h).bit_length() and tree.get("m_TextureDimension")==2
               and tree.get("m_ImageCount")==1 and tree.get("m_MipsStripped",0) in (None,0))
    def auth(parts,total,digest,offset,length):
        if not supported or length>chains.MAX_CAPTURE:return orig(parts,total,digest,offset,length)
        first,second=chains.capture(parts,total,digest,offset,length)
        try:q=observe_bc(tree,first,second)
        except ValueError:q=dict(state="bc_decode_or_extent_unproved")
        captured.append(q);return length
    with patch.object(stream,"authenticate",side_effect=auth):q=stream.payload(tree,a,pins,staged,spent)
    need(len(captured)<=1,"capture_population")
    if q["payload_state"]=="inline_original_bytes_verified" and supported and q["payload_bytes"]<=chains.MAX_CAPTURE:
        raw=bytes(next(tree[k] for k in ("image data","m_ImageData") if k in tree))
        try:captured.append(observe_bc(tree,raw,raw))
        except ValueError:captured.append(dict(state="bc_decode_or_extent_unproved"))
    return dict(**q,content=captured[0] if captured else dict(state="unsupported_or_unverified_bc_decode"))

def source_closure(a,cap,declared,image,sampler,fields,record):
    import UnityPy
    dep=old.prop.top.dep;need(dep is stream.old.dep,"shared_resolver")
    need(image is not None and image==sampler and declared.get(image)=="texture" and len(fields)==2,"focus_identity")
    source_members={name:[(b,m) for b in record["source_constant_buffer_layouts"] for m in b["members"] if m["name"]==name] for name in fields}
    need(all(len(x)==1 for x in source_members.values()),"uniform_identity")
    saved=[x for x in fields if declared.get(x)=="float"];unsaved=[x for x in fields if x not in declared]
    need(len(saved)==len(unsaved)==1,"uniform_partition")
    saved,unsaved=saved[0],unsaved[0]
    def shape(name):
        b,m=source_members[name][0]
        # Only known safe numeric shape fields, not original names or offsets.
        return dict(rows=m["rows"],columns=m["columns"],array_size=m["array_size"],matrix=bool(m["matrix"]),
                    buffer_name_class="unity_per_material" if b["name"]=="UnityPerMaterial" else "globals" if b["name"]=="$Globals" else "other_source_buffer")
    pins=dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    envs={};checked={};targets={};staged=set();spent=[0];rows=[];values=[];uvs=[]
    def owner(name):
        rel="Raft_Data/"+name;path=root/name
        if rel not in pins or not path.is_file():return None
        if name not in envs:
            pin=pins[rel][1:];need(dep.zip2.fingerprint(path)==pin,"owner_pin")
            checked[name]=pin;envs[name]=UnityPy.load(str(path))
        return envs[name]
    for key,weight in sorted(cap["selected"].items(),key=lambda item:item[1][0]):
        e=owner(key[0]);need(e is not None,"material_owner")
        o=e.file.objects.get(key[1]);need(o is not None and o.type.name=="Material","material_class")
        props=o.read_typetree(check_read=False)["m_SavedProperties"];owned,_,_=old.prop.families.normalize_private_saved_properties(props);slots=old.prop.normalize_texenvs(props["m_TexEnvs"])
        need(image in slots and old.numeric_class(props,owned,saved)=="saved_numeric_nonzero" and old.numeric_class(props,owned,unsaved)=="not_saved","saved_input_replay")
        ptr,uv=slots[image];need(ptr[1]!=0 and uv is not None and len(uv)==4 and all(math.isfinite(x) for x in uv),"uv_input")
        v=dict(props["m_Floats"])[saved];values.append(struct.pack("<f",v));uvs.append(tuple(uv))
        t,how=dep.resolve(key[0],ptr,cap["tables"])
        ordinal=None;state=how
        if t is not None:
            target_owner=owner(t[0]);obj=target_owner.file.objects.get(t[1]) if target_owner is not None else None
            if obj is None or obj.type.name not in KINDS:state="provider_or_class_unproved"
            else:
                state="verified_"+how
                if t not in targets:
                    if obj.type.name=="RenderTexture":q=dict(payload_state="render_target_no_static_payload_claim",payload_bytes=0,content=dict(state="unsupported_or_unverified_bc_decode"))
                    else:
                        try:tree=obj.read_typetree(check_read=False)
                        except Exception:q=dict(payload_state="typetree_unreadable",payload_bytes=0,content=dict(state="unsupported_or_unverified_bc_decode"))
                        else:q=payload(tree,a,pins,staged,spent)
                    targets[t]=dict(ordinal=len(targets),texture_class=obj.type.name,**q)
                ordinal=targets[t]["ordinal"]
        rows.append(dict(scene_slots=weight[0],all_owner_slots=weight[1],pointer_state=state,target_ordinal=ordinal,
                         uv_components=4,uv_identity=tuple(uv)==(1,1,0,0),unsaved_uniform_name_relation=relation(unsaved,image,slots)))
    for name,pin in checked.items():need(dep.zip2.fingerprint(root/name)==pin,"owner_changed")
    need(len(rows)==3 and sum(r["scene_slots"] for r in rows)==10721 and sum(r["all_owner_slots"] for r in rows)==10724,"population")
    unique=list(targets.values());by={x["ordinal"]:x for x in unique}
    pointers=sum(r["target_ordinal"] is not None for r in rows)
    payloads=sum(r["target_ordinal"] is not None and by[r["target_ordinal"]]["payload_state"] in VERIFIED for r in rows)
    return dict(materials=rows,distinct_targets=unique,verified_pointer_slots=pointers,verified_payload_slots=payloads,
                distinct_verified_payloads=sum(x["payload_state"] in VERIFIED for x in unique),distinct_verified_payload_bytes=sum(x["payload_bytes"] for x in unique),
                verified_payload_slot_bytes=sum(by[r["target_ordinal"]]["payload_bytes"] for r in rows if r["target_ordinal"] is not None),
                source_stream_files=len(staged),source_stream_provider_bytes_verified=spent[0],saved_float_shape=shape(saved),unsaved_uniform_shape=shape(unsaved),
                distinct_saved_float32_values=len(set(values)),distinct_saved_uv_transforms=len(set(uvs)),one_payload_proof_per_target=True,
                all_three_bound_pointers_verified=pointers==3,all_three_static_payloads_verified=payloads==3)

def actual(a):
    expected=previous();reports=[];records=[];focus=old.focus;materials=old.material_rows
    def capture_focus(dis,record):
        r=focus(dis,record);records.append(record);return r
    def capture_materials(args,cap,declared,image,sampler,fields):
        q=materials(args,cap,declared,image,sampler,fields)
        need(len(records)==1 and not reports,"capture_scope")
        reports.append(source_closure(args,cap,declared,image,sampler,fields,records[0]))
        return q
    with patch.object(old,"focus",side_effect=capture_focus),patch.object(old,"material_rows",side_effect=capture_materials):q=old.actual(a)
    need(q==expected and len(reports)==1,"exact_prior_replay")
    return dict(status="OBSERVED_P05_TOP_ROUTE0_DISCARD_TEXTURE_SOURCE",prior_join_run=49376037164,prior_values_run=49094044349,
                exact_prior_material_join_replay=True,**reports[0],source_only=True,source_identifiers_published=False,source_payloads_published=False,original_pixels_published=False,numeric_uniform_values_published=False,actual_runtime_uniform_binding_verified=False,actual_sample_component_or_kill_cause_verified=False,actual_android_import_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();old.selftest()
    need(relation("A_ST","A",{"A","B"})=="sampled_texture_scale_offset" and relation("B_TexelSize","A",{"A","B"})=="other_saved_texture_texel_size" and relation("A_HDX","A",{"A"})=="no_saved_texture_name_relation","relation_control")
    for fmt in (10,12):
        raw=struct.pack("<HHI",0xf800,0,0)
        if fmt==12:raw=bytes([127,0])+bytes(6)+raw
        tree=dict(m_Width=4,m_Height=4,m_MipCount=1,m_TextureFormat=fmt,m_TextureDimension=2,m_ImageCount=1,m_MipsStripped=0,m_CompleteImageSize=len(raw))
        q=observe_bc(tree,raw,raw);a=q["alpha_class_counts"][0]
        need(a["texels"]==16 and a["zero_alpha"]==0 and a["intermediate_alpha"]==(16 if fmt==12 else 0) and a["full_alpha"]==(0 if fmt==12 else 16),"alpha_control")
        try:observe_bc(tree,raw,raw[:-1])
        except ValueError:pass
        else:raise AssertionError("truncated payload accepted")
    print("GT_P05_TOP_ROUTE0_DISCARD_TEXTURE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-route0-discard-texture-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ROUTE0_DISCARD_TEXTURE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"prior_receipt","prior_scope","value_receipt","shared_resolver","focus_identity","uniform_identity","uniform_partition","owner_pin","material_owner","material_class","saved_input_replay","uv_input","owner_changed","population","capture_scope","exact_prior_replay","paths","capture_population"}
        print("GT_P05_TOP_ROUTE0_DISCARD_TEXTURE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
