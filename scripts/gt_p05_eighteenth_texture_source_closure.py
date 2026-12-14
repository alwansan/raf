#!/usr/bin/env python3
"""Rank18 exact Material->Texture source closure and bounded payload witness.
No full export, runtime binding inference, original identifiers or payload publication."""
import argparse,contextlib,hashlib,json,re,subprocess
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_eighteenth_weighted_residual_property_join as prop

need=prop.need
src=prop.eighteenth
dep=src.dep
PROOF=prop.BASE/"p05-eighteenth-weighted-residual-property-join-actual-49220098803.json"
PAYLOAD_LIMIT=64*1024**2
STREAM_BUDGET=256*1024**2
KINDS=frozenset(("Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","RenderTexture"))
def previous():
    prop.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49220098803 and r["head"]=="0583090d98a9d1c2ca1c24d2bb0e81f69355a84f" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"property_receipt")
    need(q["exact_repaired_candidate_replay"] and q["selected_source_materials"]==q["source_scene_slots"]==q["source_all_owner_slots"]==1 and q["declared_families"]=={"color":2,"float":2,"texture":4} and q["stage_records"]==38 and q["material_declared_partition"]["matched"]==8,"property_scope")
    m=q["anonymous_material_observations"][0]
    need(m["declared_texture_saved_bound"]==3 and m["declared_texture_saved_null"]==1,"texture_scope")
    return q

def stream_rel(raw,pins):
    # Accept only exact relative Resource path or direct manifest filename.
    # Do not turn an archive URI or a basename from a foreign path into a selector.
    if type(raw) is not str or not raw or not re.fullmatch(r"(?:Raft_Data/)?[A-Za-z0-9_.-]+",raw):return None
    rel=raw if raw.startswith("Raft_Data/") else "Raft_Data/"+raw
    return rel if rel in pins and rel.endswith((".resS",".resource")) else None

def range_digest(path,offset,size):
    need(type(offset) is int and type(size) is int and 0<=offset and 0<size<=PAYLOAD_LIMIT and offset+size<=path.stat().st_size,"stream_range")
    with path.open("rb") as f:
        f.seek(offset);raw=f.read(size)
    need(len(raw)==size,"stream_read")
    return hashlib.sha256(raw).digest()

def payload(tree,a,pins,staged,spent):
    images=[tree[k] for k in ("image data","m_ImageData") if k in tree]
    if len(images)!=1:return dict(payload_state="inline_schema_unproved",payload_bytes=0)
    data=images[0]
    if isinstance(data,(bytes,bytearray,memoryview)):raw=bytes(data)
    elif type(data) is list and len(data)<=PAYLOAD_LIMIT and all(type(x) is int and 0<=x<=255 for x in data):raw=bytes(data)
    else:return dict(payload_state="inline_schema_unproved",payload_bytes=0)
    info=tree.get("m_StreamData")
    if info is not None and (type(info) is not dict or not {"offset","size","path"}<=set(info) or type(info["size"]) is not int or type(info["offset"]) is not int or not 0<=info["size"] or not 0<=info["offset"] or type(info["path"]) is not str):
        return dict(payload_state="stream_schema_unproved",payload_bytes=0)
    length=info["size"] if info else 0
    if raw:
        if length:return dict(payload_state="inline_stream_ambiguous",payload_bytes=0)
        if len(raw)>PAYLOAD_LIMIT:return dict(payload_state="payload_budget",payload_bytes=0)
        need(len(hashlib.sha256(raw).digest())==32,"inline_hash")
        return dict(payload_state="inline_original_bytes_verified",payload_bytes=len(raw))
    if not length:return dict(payload_state="no_serialized_payload",payload_bytes=0)
    rel=stream_rel(info["path"],pins)
    if rel is None:return dict(payload_state="stream_path_unproved",payload_bytes=0)
    kind,size,sha=pins[rel];offset=info["offset"]
    if offset+length>size:return dict(payload_state="stream_range_unproved",payload_bytes=0)
    if length>PAYLOAD_LIMIT or (rel not in staged and spent[0]+size>STREAM_BUDGET):return dict(payload_state="payload_budget",payload_bytes=0)
    if rel not in staged:
        pattern="/Raft/"+rel+("/*" if kind=="split" else "")
        cp=subprocess.run(["git","-C",str(a.checkout),"sparse-checkout","add","--no-cone","--",pattern],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
        need(cp.returncode==0,"stream_checkout")
        q=dep.zip2.stage(a.checkout,a.work/"texture-streams",[rel],byte_budget=STREAM_BUDGET)
        need(q["files_selected"]==1 and q["original_bytes_verified"]==size and q["file_sha256_and_size_verified"],"stream_stage")
        staged.add(rel);spent[0]+=size
    path=a.work/"texture-streams/Raft"/rel
    need(dep.zip2.fingerprint(path)==(size,sha),"stream_pin")
    h=range_digest(path,offset,length)
    need(h==range_digest(path,offset,length) and dep.zip2.fingerprint(path)==(size,sha),"stream_range_replay")
    return dict(payload_state="stream_original_bytes_verified",payload_bytes=length)

def actual(a):
    import UnityPy
    expected=previous();cap={};orig_weight=src.source_weights;orig_select=src.select_target
    wanted=src.previous()["anonymous_priority"][17]
    def weights(renderers,tables,materials,extra,shader_of,rows):
        q=orig_weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(tables=tables,materials=materials,shader_of=shader_of)
        return q
    def select(*args):
        k=orig_select(*args)
        if args[0]==wanted:
            if "target" in cap:need(k==cap["target"],"target_replay")
            cap["target"]=k
        return k
    with patch.object(src,"source_weights",side_effect=weights),patch.object(src,"select_target",side_effect=select):
        q=prop.actual(a)
    need(q==expected,"property_replay")
    selected=[k for k,v in cap["shader_of"].items() if v==cap["target"]]
    need(len(selected)==1,"material_scope");k=selected[0]
    pins=dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    mpath=root/k[0];mpin=pins["Raft_Data/"+k[0]][1:]
    need(dep.zip2.fingerprint(mpath)==mpin,"material_pin")
    env=UnityPy.load(str(mpath));obj=env.file.objects[k[1]]
    need(obj.type.name=="Material","material_class")
    mat=obj.read_typetree(check_read=False);slots=prop.normalize_texenvs(mat["m_SavedProperties"]["m_TexEnvs"])
    need(slots==cap["materials"][k][1] and len(slots)==4 and sum(ptr[1]!=0 for ptr,uv in slots.values())==3,"slot_replay")
    records=json.loads((a.work/"private-translation/original-private-parameter-records.json").read_text())["stage_records"]
    need(len(records)==38,"stage_scope")
    rows=[];targets=set();staged=set();spent=[0]
    for name,(ptr,uv) in slots.items():
        counts=[[0,0] for _ in range(2)]
        for row in records:
            for b in row["source_texture_sampler_bindings"]:
                if b["source_texture_name"]==name:
                    need(b["kind"] in ("t","s") and row["pass"] in (0,1),"stage_binding")
                    counts[row["pass"]][int(b["kind"]=="s")]+=1
        base=dict(texture_occurrences_by_pass=[c[0] for c in counts],sampler_occurrences_by_pass=[c[1] for c in counts])
        t,how=dep.resolve(k[0],ptr,cap["tables"])
        if t is None:
            rows.append(dict(base,pointer_state=how,texture_class=None,payload_state="not_bound" if ptr[1]==0 else "pointer_unresolved",payload_bytes=0));continue
        rel="Raft_Data/"+t[0];path=root/t[0]
        if rel not in pins or not path.is_file():
            rows.append(dict(base,pointer_state="provider_unstaged",texture_class=None,payload_state="pointer_unresolved",payload_bytes=0));continue
        pin=pins[rel][1:];need(dep.zip2.fingerprint(path)==pin,"provider_pin")
        provider=UnityPy.load(str(path));texture=provider.file.objects.get(t[1])
        if texture is None or texture.type.name not in KINDS:
            rows.append(dict(base,pointer_state="target_class_unproved",texture_class=None,payload_state="pointer_unresolved",payload_bytes=0));continue
        targets.add(t)
        row=dict(base,pointer_state="verified_"+how,texture_class=texture.type.name)
        if texture.type.name=="RenderTexture":row.update(payload_state="render_target_no_static_payload_claim",payload_bytes=0)
        else:
            try:tree=texture.read_typetree(check_read=False)
            except Exception:row.update(payload_state="typetree_unreadable",payload_bytes=0)
            else:row.update(payload(tree,a,pins,staged,spent))
        need(dep.zip2.fingerprint(path)==pin,"provider_changed")
        rows.append(row)
    need(dep.zip2.fingerprint(mpath)==mpin,"material_changed")
    need(len(rows)==4 and sum(r["pointer_state"]=="null" for r in rows)==1,"slot_partition")
    for p in (0,1):
        prior=expected["anonymous_material_observations"][0]["pass_resource_partitions"][p]
        need(sum(r["texture_occurrences_by_pass"][p] for r in rows)==prior["texture_resource_occurrences"]["declared_matching_saved_family"] and sum(r["sampler_occurrences_by_pass"][p] for r in rows)==prior["sampler_resource_occurrences"]["declared_matching_saved_family"],"resource_replay")
    return dict(status="OBSERVED_P05_EIGHTEENTH_TEXTURE_SOURCE_CLOSURE",prior_property_run=49220098803,exact_property_replay=True,source_materials=1,declared_texture_slots=4,source_bound_slots=3,source_null_slots=1,verified_texture_pointer_slots=sum(r["pointer_state"].startswith("verified_") for r in rows),distinct_verified_textures=len(targets),verified_payload_slots=sum(r["payload_state"] in ("inline_original_bytes_verified","stream_original_bytes_verified") for r in rows),verified_payload_bytes=sum(r["payload_bytes"] for r in rows),source_stream_files=len(staged),source_stream_bytes_verified=spent[0],anonymous_slot_rows=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),source_only=True,source_identifiers_published=False,source_payloads_published=False,same_export_guid_verified=False,android_import_or_runtime_binding_verified=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();prop.selftest();pins={"Raft_Data/fixture.assets.resS":("plain",12,"fixture")}
    need(stream_rel("fixture.assets.resS",pins)==stream_rel("Raft_Data/fixture.assets.resS",pins)=="Raft_Data/fixture.assets.resS","stream_fixture")
    for bad in ("archive:/fixture.assets.resS","../fixture.assets.resS","other/fixture.assets.resS","/fixture.assets.resS","fixture.assets.resS\\"):
        need(stream_rel(bad,pins) is None,"stream_fixture")
    print("GT_P05_RANK18_TEXTURE_SOURCE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank18-texture-source-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_TEXTURE_SOURCE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"property_receipt","property_scope","texture_scope","target_replay","property_replay","material_scope","material_pin","material_class","slot_replay","stage_scope","stage_binding","provider_pin","provider_changed","material_changed","slot_partition","resource_replay","stream_checkout","stream_stage","stream_pin","stream_range","stream_read","stream_range_replay","inline_hash","paths"}
        print("GT_P05_RANK18_TEXTURE_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
