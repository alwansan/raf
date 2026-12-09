"""Read-only WM01 source mip/sampler descriptor census and baseline PNG metadata.

No additional stream acquisition, decoding, Unity import, mutation or runtime
admission. Only same-instance unique class28 targets may be compared.
"""
import argparse
import json
import math
import struct
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import yaml

from scripts.b15_texture_sampler_parity import FIELDS, MAX_META_BYTES, MIP_BIAS_UNSET
from scripts.gt_native_texture_route_sampler import proof, Unproven
from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census
from tools.white_mesh_batch import wm01_untested_saved_set_dependencies as dep
from tools.white_mesh_batch import wm01_single_provider_export_contrast as single
from tools.white_mesh_batch import wm01_missing_texture_storage_audit as audit

tx=census.tx
need=census.need
load=census.load
STATUS="OBSERVED_WM01_BASELINE_TEXTURE_DESCRIPTOR_CENSUS"
CLASSES=("exact","different","unset","unproved")
NAMES=("filter","aniso","bias","wrap_u","wrap_v","wrap_w")
MIP_CLASSES=("multi_enabled","multi_disabled","single_disabled","single_enabled","unproved")

def history():
    census.history()
    p=load(Path("clients/WHITE_MESH/actual-48250180948.json"))
    q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48250180948,148118344252,"a14dd68c60d3663d09304812cfe613bddaf9fd22","success",105,16))
    need(q["status"]=="OBSERVED_WM01_FULL_COHORT_RESOURCE_CLOSURE" and q["source_rehash_gate_passed"]
         and q["full_cohort_same_export"] and q["full_cohort_physical_png_closure_verified"]
         and q["unified_all_cohort_slots_closed"] and q["untested_both_inputs_rehashed"]
         and q["untested_both_exports_unchanged"] and p["cleanup_success"])
    need((q["full_cohort_material_closures"],q["unified_exact_slots"],q["full_baseline_texture_targets"],
          q["full_baseline_missing_texture_targets"],q["full_baseline_present_texture_targets"],
          q["full_baseline_reference_only_texture_targets"])==(450,34585,1222,1052,170,13))
    need(q["full_cohort_mip_sampler_verified"] is False and q["full_cohort_runtime_verified"] is False)

class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self,node,deep=False):
        result={}
        for key_node,value_node in node.value:
            k=self.construct_object(key_node,deep=deep)
            if type(k) not in (str,int) or k in result:
                raise ValueError("duplicate_or_invalid_yaml_key")
            result[k]=self.construct_object(value_node,deep=deep)
        return result

def importer(meta,guid):
    if type(meta) is not str or len(meta.encode("utf-8"))>MAX_META_BYTES:
        raise ValueError("invalid_metadata_extent")
    if any(isinstance(e,yaml.AliasEvent) for e in yaml.parse(meta,Loader=UniqueLoader)):
        raise ValueError("yaml_alias")
    doc=yaml.load(meta,Loader=UniqueLoader)
    if (type(doc) is not dict or type(doc.get("fileFormatVersion")) is not int
        or doc["fileFormatVersion"]!=2 or doc.get("guid")!=guid
        or type(doc.get("TextureImporter")) is not dict):
        raise ValueError("invalid_importer_identity")
    return doc["TextureImporter"]

def source_descriptor(tree):
    w,h,n=(tree.get(k) for k in ("m_Width","m_Height","m_MipCount"))
    if (not all(type(x) is int for x in (w,h,n)) or not 0<w<=16384
        or not 0<h<=16384 or not 1<=n<=max(w,h).bit_length()):
        return None,None
    return n,("single" if n==1 else "full" if n==max(w,h).bit_length() else "partial")

def source_sampler(tree):
    try:return proof(tree).values
    except Unproven:return None

def importer_field(settings,i):
    if type(settings) is not dict:return "unproved",None
    names=[k for k in FIELDS[i] if k in settings]
    if len(names)!=1:return "unproved",None
    v=settings[names[0]]
    if i==2:
        if type(v) not in (int,float):return "unproved",None
        try:
            if not math.isfinite(v):return "unproved",None
            if v==MIP_BIAS_UNSET:return "unset",None
            return "explicit",struct.unpack("<I",struct.pack("<f",v))[0]
        except (OverflowError,struct.error):return "unproved",None
    if type(v) is not int:return "unproved",None
    if v==-1:return "unset",None
    limit=2 if i==0 else 16 if i==1 else 3
    return ("explicit",v) if 0<=v<=limit else ("unproved",None)

def compare_sampler(source,settings):
    out=[]
    for i in range(6):
        state,value=importer_field(settings,i)
        if source is None:out.append("unproved")
        elif state=="explicit":out.append("exact" if source[i]==value else "different")
        else:out.append(state)
    return tuple(out)

def compare_mip_intent(n,settings):
    if n is None or type(settings) is not dict:return "unproved"
    v=settings.get("enableMipMap")
    if type(v) not in (bool,int) or v not in (0,1):return "unproved"
    return ("multi_" if n>1 else "single_")+("enabled" if v else "disabled")

def inspect(project,w,t,key,matches,hits,stats,details,progress):
    src=details["source"];known=details["known_ordered"]
    known_keys={r[0] for r in known};known_sets={tuple(r[2]) for r in known}
    old={k for k,s in matches.items() if s in known_sets}-known_keys
    new=set(matches)-old-known_keys
    slots=Counter(k for _,row in hits.values() for _,k in row)
    need((len(matches),len(hits),sum(slots.values()),len(old),len(new),len(known_keys),
          sum(slots[k] for k in old),sum(slots[k] for k in new),sum(slots[k] for k in known_keys))
         ==(450,31837,34585,356,89,5,31991,2247,347))
    progress["phase"]="texture_descriptor_exact_source_refs"
    refs={}
    for mk in sorted(matches):
        tree,env,ts=dep.source_refs(src,mk)
        need(src.resolve(mk[0],tree["m_Shader"])==key)
        refs[mk]=ts
    def keys(group):return set().union(*(refs[k] for k in group))
    older,newer,reference=keys(old),keys(new),keys(known_keys)
    all_keys=older|newer|reference
    need((len(older),len(newer),len(older&newer),len(reference-(older|newer)),len(all_keys))==(1027,188,6,13,1222))
    folder=src.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink()
            and "Raft_Data/"+p.name in src.records and not p.name.endswith((".resS",".resource"))}
    b=load(tx.ROOT/"b02.json")
    need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    trace,rejected=single.trace_map(w,b,all_keys,staged)
    need(not rejected and len(trace)==1222)
    snap=tx.transfer.inventory(project)
    idx=tx.transfer.meta_index(project,*snap)
    ix=tx.resources.file_index(project,{p[1] for p in trace.values()})
    physical={k[1:]:audit.physical_state(p[1],p,idx,ix,tx.transfer.reg) for k,p in trace.items()}
    need(Counter(physical.values())=={"no_registered_guid":1052,"png_importer":170})
    need(Counter(physical[k] for k in older)=={"no_registered_guid":886,"png_importer":141})
    need(Counter(physical[k] for k in newer)=={"no_registered_guid":172,"png_importer":16})
    progress["phase"]="texture_descriptor_and_importer_census"
    counts=Counter();differences=set();unknown=set()
    for i,k in enumerate(sorted(all_keys)):
        if i%64==0:progress["texture_descriptor_progress"]=i
        row=src.obj(k,"Texture2D").read_typetree(check_read=False)
        need(type(row) is dict)
        n,chain=source_descriptor(row)
        sampler=source_sampler(row)
        group="present" if physical[k]=="png_importer" else "absent"
        counts["texdesc_source_"+group+"_textures"]+=1
        counts["texdesc_source_"+group+"_chain_"+(chain or "unproved")]+=1
        if n is not None:counts["texdesc_source_"+group+"_mip_levels"]+=n
        counts["texdesc_source_"+group+"_sampler_"+("proved" if sampler is not None else "unproved")]+=1
        if group=="absent":continue
        _,g,_=trace[(28,*k)]
        path,meta=ix[g]
        try:
            imp=importer(meta,g)
            counts["texdesc_importer_schema_readable"]+=1
        except (ValueError,yaml.YAMLError,RecursionError):
            imp={}
            counts["texdesc_importer_schema_unproved"]+=1
        ss=compare_sampler(sampler,imp.get("textureSettings"))
        mi=compare_mip_intent(n,imp.get("mipmaps"))
        for name,state in zip(NAMES,ss,strict=True):
            counts["texdesc_sampler_"+name+"_"+state]+=1
        counts["texdesc_mip_intent_"+mi]+=1
        if all(s=="exact" for s in ss):counts["texdesc_sampler_all_six_exact"]+=1
        if "different" in ss:counts["texdesc_sampler_explicit_difference_textures"]+=1
        if any(s in ("unset","unproved") for s in ss):counts["texdesc_sampler_unresolved_textures"]+=1
        if "different" in ss or mi=="multi_disabled":differences.add(k)
        if any(s in ("unset","unproved") for s in ss) or mi in ("unproved","single_enabled"):unknown.add(k)
    for group,n in (("present",170),("absent",1052)):
        need(counts["texdesc_source_"+group+"_textures"]==n)
        need(sum(counts["texdesc_source_"+group+"_chain_"+c] for c in ("single","full","partial","unproved"))==n)
        need(sum(counts["texdesc_source_"+group+"_sampler_"+c] for c in ("proved","unproved"))==n)
    need(counts["texdesc_importer_schema_readable"]+counts["texdesc_importer_schema_unproved"]==170)
    for name in NAMES:
        need(sum(counts["texdesc_sampler_"+name+"_"+s] for s in CLASSES)==170)
    need(sum(counts["texdesc_mip_intent_"+s] for s in MIP_CLASSES)==170)
    for label,targets in (("explicit_difference",differences),("unresolved",unknown)):
        affected={mk for mk,ts in refs.items() if ts&targets}
        counts["texdesc_"+label+"_textures"]=len(targets)
        counts["texdesc_"+label+"_material_refs"]=len(affected)
        counts["texdesc_"+label+"_renderer_slot_weight"]=sum(slots[mk] for mk in affected)
    need(tx.transfer.inventory(project)==snap)
    return dict(counts,texdesc_texture_identity_count=1222,texdesc_compared_baseline_importers=170,
                texdesc_unavailable_importers=1052,texdesc_additional_provider_acquired=False,
                texdesc_export_inventory_unchanged=True,texdesc_compiled_mips_verified=False,
                texdesc_gpu_sampler_verified=False,texdesc_white_mesh_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,
             physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,out,inspect))
        out["phase"]="inherited_source_rehash"
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["texdesc_export_inventory_unchanged"]
             and captured["texdesc_texture_identity_count"]==1222 and not captured["texdesc_additional_provider_acquired"])
        out.update(captured,status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_BASELINE_TEXTURE_DESCRIPTOR_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_source_descriptor(self):
        t=dict(m_Width=8,m_Height=4,m_MipCount=4)
        self.assertEqual(source_descriptor(t),(4,"full"))
        self.assertEqual(source_descriptor(dict(t,m_MipCount=2)),(2,"partial"))
        self.assertEqual(source_descriptor(dict(t,m_MipCount=1)),(1,"single"))
        self.assertEqual(source_descriptor(dict(t,m_MipCount=5)),(None,None))
        self.assertEqual(source_descriptor(dict(t,m_MipCount=True)),(None,None))
    def test_source_and_explicit_exact(self):
        t={"m_TextureSettings":dict(m_FilterMode=2,m_Aniso=8,m_MipBias=-0.5,m_WrapU=1,m_WrapV=2,m_WrapW=3)}
        s=source_sampler(t)
        self.assertIsNotNone(s)
        self.assertEqual(compare_sampler(s,dict(filterMode=2,aniso=8,mipBias=-0.5,wrapU=1,wrapV=2,wrapW=3)),("exact",)*6)
        self.assertIsNone(source_sampler({"m_TextureSettings":{}}))
    def test_unset_is_not_exact_or_drift(self):
        s=(1,1,0,0,0,0)
        self.assertEqual(compare_sampler(s,dict(filterMode=-1,aniso=-1,mipBias=-100,wrapU=-1,wrapV=-1,wrapW=-1)),("unset",)*6)
    def test_explicit_difference_and_invalid(self):
        s=(1,1,0,0,0,0)
        self.assertEqual(compare_sampler(s,dict(filterMode=0,aniso=True,mipBias=-0.0,wrapU=0,wrapV=1,wrapW=3)),
                         ("different","unproved","different","exact","different","different"))
        self.assertEqual(importer_field(dict(filterMode=1,m_FilterMode=1),0),("unproved",None))
        self.assertEqual(importer_field(dict(filterMode=3),0),("unproved",None))
        self.assertEqual(importer_field(dict(mipBias=float("inf")),2),("unproved",None))
    def test_mip_intent_not_actual_count(self):
        self.assertEqual(compare_mip_intent(5,dict(enableMipMap=0)),"multi_disabled")
        self.assertEqual(compare_mip_intent(5,dict(enableMipMap=True)),"multi_enabled")
        self.assertEqual(compare_mip_intent(1,dict(enableMipMap=1)),"single_enabled")
        self.assertEqual(compare_mip_intent(1,dict(enableMipMap=0)),"single_disabled")
        self.assertEqual(compare_mip_intent(5,dict(enableMipMap="1")),"unproved")
    def test_metadata_identity_and_duplicates(self):
        m="fileFormatVersion: 2\nguid: abcdef0123456789abcdef0123456789\nTextureImporter:\n  textureSettings:\n    filterMode: 1\n  mipmaps:\n    enableMipMap: 1\n"
        g="abcdef0123456789abcdef0123456789"
        self.assertEqual(importer(m,g)["textureSettings"]["filterMode"],1)
        with self.assertRaises(ValueError):importer(m,"other")
        with self.assertRaises(ValueError):importer(m.replace("filterMode: 1","filterMode: 1\n    filterMode: 2"),g)
        with self.assertRaises(ValueError):importer(m.replace("textureSettings:","textureSettings: &a").replace("mipmaps:\n    enableMipMap: 1","mipmaps: *a"),g)

if __name__=="__main__":raise SystemExit(main())
