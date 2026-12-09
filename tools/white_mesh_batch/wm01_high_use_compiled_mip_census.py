"""Selected known-white high-use material: original vs compiled texture mips.

Reuse the exact prior private material/scene and provider scope. No player,
guest, new rendering, production mutation, or texture payload publication.
"""
import argparse
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.white_mesh_batch import wm01_high_use_restored_scene_raster as high
from tools.white_mesh_batch import wm01_reconcile_high_use_receipt as historical
from tools.white_mesh_batch import wm01_sample_mip_cross_codec as codec
from tools.white_mesh_batch import wm01_untested_saved_set_dependencies as dep

need=high.need
load=high.load
sha=high.sha
breadth=high.breadth
aba=high.aba
binary=aba.binary
SOURCE_STATUS="PREPARED_WM01_HIGH_USE_SOURCE_MIPS"
STATUS="OBSERVED_WM01_HIGH_USE_COMPILED_MIP_CENSUS"
PRIVATE="high-use-source-mips-private.json"
TOP=3145728
PROVIDER_BYTES=1779131136

def history():
    high.history()
    codec.history()
    old=historical.reconcile(load(historical.RECEIPT))
    need(old["conservative_white_to_chromatic_positions"]==38 and old["strict_original_geometry_admitted"])
    r=load(Path("clients/WHITE_MESH/actual-48209705866.json"))
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"])==(48209705866,147982484444,"77f80ea94ae5a1d6a05cb565e88a4d0dbc1642c0","success"))
    need(r["observation"]["status"]==historical.STATUS and r["observation"]["conservative_white_to_chromatic_positions"]==38)
    r=load(Path("clients/WHITE_MESH/actual-48257149114.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48257149114,148141572596,"b3b37c32706d9b7aea2fc5fdf1dd603ce9740761","success",7,16))
    need(q["status"]=="OBSERVED_WM01_BASELINE_TEXTURE_DESCRIPTOR_CENSUS" and q["source_rehash_gate_passed"] and r["cleanup_success"])
    need((q["texdesc_texture_identity_count"],q["texdesc_sampler_all_six_exact"],q["texdesc_unavailable_importers"],
          q["texdesc_source_present_mip_levels"]+q["texdesc_source_absent_mip_levels"])==(1222,170,1052,13318))
    need(q["texdesc_explicit_difference_textures"]==q["texdesc_unresolved_textures"]==0 and q["texdesc_compiled_mips_verified"] is False)

def identity(p):
    need(p["breadth_sample_index"]==1 and p["high_use_restored_scene"] is True
         and p["high_use_source_slots"]==5695 and p["high_use_history_run"]==48202610021)
    rows=p["textures"];files={x["path"]:x["sha256"] for x in p["files"]}
    need(len(rows)==3 and len({x["guid"] for x in rows})==3 and len(files)==len(p["files"]))
    need(len({x["path"] for x in rows})==3)
    wanted={s for x in rows for s in (x["path"],x["path"]+".meta")}
    need(len(wanted)==6 and wanted<=set(files) and all(x["file_id"]==2800000 for x in rows))
    m=p["material"]
    return dict(run_id=p["run_id"],export_instance=p["export_instance"],material={k:m[k] for k in
                ("guid","file_id","path","sha256","source_shader","source_shader_sha256")},
                textures=sorted(rows,key=lambda x:x["guid"]),texture_files={k:files[k] for k in sorted(wanted)})

def check_snapshot(q):
    need(q["chain_status"]=="OBSERVED_BC_CHAIN" and q["format"] in (10,12)
         and q["sampler"] is not None and len(q["sampler"])==6)
    raw=bytes.fromhex(q["private_payload_hex"])
    need(len(raw)==q["payload_bytes"] and sha(raw)==q["payload_sha256"])
    need(len(q["levels"])==q["mips"] and sum(x["bytes"] for x in q["levels"])==len(raw))
    for i,(row,layout) in enumerate(zip(q["levels"],codec.layout(q["width"],q["height"],q["mips"],q["format"]),strict=True)):
        w,h,off,n=layout
        need((row["level"],row["width"],row["height"],row["bytes"],row["raw_sha256"])==(i,w,h,n,sha(raw[off:off+n])))

def capture(cfg,src,w,mk,p):
    binding=identity(p);_,_,keys=dep.source_refs(src,mk);need(len(keys)==3)
    b=load(high.single.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==p["export_instance"])
    folder=src.a.original/"Raft_Data"
    staged={x.name for x in folder.iterdir() if x.is_file() and not x.is_symlink()
            and "Raft_Data/"+x.name in src.records and not x.name.endswith((".resS",".resource"))}
    trace,rejected=high.single.trace_map(w,b,keys,staged)
    need(not rejected and len(trace)==3 and {v[1] for v in trace.values()}=={x["guid"] for x in p["textures"]})
    rows={}
    for k in sorted(keys):
        fid,g,kind=trace[(28,*k)];need(fid==2800000 and str(kind)=="3")
        obj=src.obj(k,"Texture2D");tree=obj.read_typetree(check_read=False);tex=obj.read()
        stream=getattr(tex,"m_StreamData",None);where=folder
        if stream is not None and stream.size:
            where=high.scope.staged_stream(src,Path(stream.path.replace(chr(92),"/")).name)
        raw,_=codec.pixels.exact_payload(tex,where,src.a.manifest)
        q=codec.snapshot(tree,bytes(raw));check_snapshot(q);rows[g]=q
    need(len(rows)==3 and sum(x["width"]*x["height"] for x in rows.values())==TOP
         and sum(x["payload_bytes"] for x in rows.values())<=64*1024**2)
    path=high.ROOT/PRIVATE;need(not path.exists())
    path.write_text(json.dumps(dict(binding=binding,targets=rows),sort_keys=True)+"\n")

def stage(a,o):
    history()
    old=high.packet
    def packet(cfg,src,project,w,key,mk,material,keywords,selected,*,sample_index=1):
        need(sample_index==1)
        result=old(cfg,src,project,w,key,mk,material,keywords,selected,sample_index=sample_index)
        capture(cfg,src,w,mk,result[0]);return result
    with patch.object(high,"packet",packet):
        high.stage(a,o)
    need(o["status"]=="PREPARED_WM01_HIGH_USE_RESTORED_SCENE" and o["source_rehash_gate_passed"]
         and o["contrast_both_export_inventories_unchanged"] and o["contrast_augmented_input_rehashed"])
    need((o["contrast_selected_provider_count"],o["contrast_provider_bytes"],o["contrast_pixel_budget"],
          o["contrast_pixel_RAW_MATCH"],o["contrast_pixel_SOURCE_DECLARED_UNPACK_MATCH"],o["high_use_textures"])
         ==(1,PROVIDER_BYTES,TOP,2,1,3))
    private=load(high.ROOT/PRIVATE);need(private["binding"]==identity(load(high.ROOT/"input.json")))
    o.update(high_use_source_mips_snapshot_complete=True,high_use_source_mips=sum(x["mips"] for x in private["targets"].values()),
             high_use_source_texture_bytes=sum(x["payload_bytes"] for x in private["targets"].values()))
    # Preserve high.stage's status for all existing source gates.
    need(o["source_rehash_gate_passed"])

def compiled_scene(p,arm):
    z=arm["scenes"][0];need(z["case_index"]==0 and z["built"])
    path=aba.ROOT/"arms"/arm["name"]/"scenes"/"case0"/"wm01-fifth-scene"
    objects,res=breadth.baseline.open_bundle(path,z)
    rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
    row=rr[0].read_typetree();need(len(row["m_Materials"])==1)
    mat=res.ptr(rr[0],row["m_Materials"][0],"Material")
    slots=binary.bundle_texenvs(mat.read_typetree()["m_SavedProperties"]["m_TexEnvs"])
    wanted={x["name"]:x for x in p["material"]["slots"]};need(set(wanted)==set(slots) and len(slots)==9)
    out={};seen=set()
    for name,(pp,uv) in slots.items():
        x=wanted[name];need(binary.uv_bits(uv)==binary.uv_bits(x["scale"]+x["offset"]))
        obj=res.ptr(mat,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
        if not x["file_id"]:need(obj is None);continue
        need(obj is not None and x["guid"] not in out and binary.objkey(obj) not in seen)
        seen.add(binary.objkey(obj))
        tree=obj.read_typetree(check_read=False);raw=bytes(obj.read().get_image_data())
        q=codec.snapshot(tree,raw)
        need((q["width"],q["height"],q["mips"],q["format"],q["payload_bytes"],q["payload_sha256"])==binary.texture_sig(obj))
        out[x["guid"]]=q
    need(set(out)=={x["guid"] for x in p["textures"]} and len(out)==3)
    return out

def compare_arms(original,arms):
    need(len(arms)==3 and arms[0]==arms[1]==arms[2] and set(original)==set(arms[0]) and len(original)==3)
    for q in original.values():check_snapshot(q)
    rows=[codec.compare(original[k],arms[1][k]) for k in sorted(original)]
    need(len(rows)==3)
    def total(k):return sum(q[k] for q in rows)
    return dict(texture_comparisons=3,texture_arm_snapshots=9,compiled_texture_mips_invariant_across_arms=True,
                source_mips=total("source_mips"),compiled_mips=total("compiled_mips"),
                mip_count_exact_textures=sum(q["metadata_exact"]["mips"] is True for q in rows),
                sampler_exact_textures=sum(q["sampler_fields_exact"]==q["sampler_fields_expected"]==6 for q in rows),
                full_raw_chain_exact_textures=sum(q["full_raw_chain_exact"] for q in rows),
                full_decoded_chain_exact_textures=sum(q["full_decoded_chain_exact"] for q in rows),
                decoded_levels_compared=total("decoded_level_comparisons"),decoded_levels_exact=total("decoded_levels_exact"),
                semantic_cross_codec_levels=total("semantic_cross_codec_levels"),
                decoded_pixel_coordinates_compared=total("decoded_pixel_coordinates_compared"),
                per_texture_metrics=rows)

def verify(a,o):
    history()
    s=load(a.source);v=load(a.bundle_verify)
    p=load(aba.ROOT/"input.json");r=load(aba.ROOT/"receipt.json")
    need(s["status"]=="PREPARED_WM01_HIGH_USE_RESTORED_SCENE" and s["source_rehash_gate_passed"]
         and s["high_use_source_mips_snapshot_complete"] and s["contrast_provider_bytes"]==PROVIDER_BYTES)
    need(s["run_id"]==p["run_id"]==r["run_id"]==a.run_id)
    breadth.gate(v,a.run_id,p);need(v["strict_original_geometry_admitted"])
    need(r["input_sha256"]==sha((aba.ROOT/"input.json").read_bytes()) and r["phase"]=="complete" and r["status"]=="OBSERVED")
    for f in p["files"]:need(sha((aba.ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    snap=load(aba.ROOT/PRIVATE);need(snap["binding"]==identity(p))
    original=snap["targets"];need(sum(q["mips"] for q in original.values())==s["high_use_source_mips"])
    need([x["name"] for x in r["arms"]]==list(aba.NAMES))
    o["phase"]="compiled_scene_texture_snapshots"
    rows=compare_arms(original,[compiled_scene(p,arm) for arm in r["arms"]])
    o.update(rows,status=STATUS,phase="complete",historical_high_use_source_slots=5695,
             historical_white_to_chromatic_positions=38,new_guest_launched=False,
             source_rehash_gate_passed=True,independent_bundle_gate_passed=True,
             texture_payload_published=False,all_game_mips_verified=False,gpu_sampler_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","tool","out","source","bundle-verify"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,
           production_modified=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_HIGH_USE_MIP_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in (STATUS,"PREPARED_WM01_HIGH_USE_RESTORED_SCENE") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        t=dict(m_Width=4,m_Height=4,m_MipCount=3,m_TextureFormat=10,m_ColorSpace=1,m_LightmapFormat=0,
               m_TextureSettings=dict(m_FilterMode=1,m_Aniso=1,m_MipBias=0.0,m_WrapU=0,m_WrapV=0,m_WrapW=0))
        return codec.snapshot(t,bytes(24))
    def test_mip_chain_and_tamper(self):
        q=self.fixture();check_snapshot(q)
        with self.assertRaises(ValueError):check_snapshot(dict(q,private_payload_hex="01"+q["private_payload_hex"][2:]))
    def test_compiled_arm_invariance(self):
        q=self.fixture();orig={str(i):q for i in range(3)}
        m=compare_arms(orig,[orig,orig,orig])
        self.assertEqual(m["full_raw_chain_exact_textures"],3)
        self.assertEqual(m["decoded_levels_exact"],9)
        with self.assertRaises(ValueError):compare_arms(orig,[orig,dict(orig,**{"0":dict(q,mips=2)}),orig])
    def test_drift_is_observation_not_repair(self):
        q=self.fixture();t=dict(m_Width=4,m_Height=4,m_MipCount=3,m_TextureFormat=10,m_ColorSpace=1,m_LightmapFormat=0,
                                m_TextureSettings=dict(m_FilterMode=1,m_Aniso=1,m_MipBias=0.0,m_WrapU=0,m_WrapV=0,m_WrapW=0))
        other=codec.snapshot(t,bytes(16)+bytes([255])*8)
        orig={str(i):q for i in range(3)};changed=dict(orig,**{"0":other})
        m=compare_arms(orig,[changed]*3)
        self.assertEqual(m["full_raw_chain_exact_textures"],2)
        self.assertEqual(m["sampler_exact_textures"],3)

if __name__=="__main__":raise SystemExit(main())
