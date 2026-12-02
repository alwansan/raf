"""Scope exact missing exported TerrainLayer texture resources by descriptor.
No resource acquisition, texture payload decoding, identifiers or raw paths published.
"""
import argparse
import contextlib
import csv
import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_layer_same_export import audit as ex

a,r,c,scene,prior=ex.a,ex.r,ex.c,ex.scene,ex.prior
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-same-export-actual-46921898552.json")
RECEIPT_BLOB="368c4485cf811807b7f94bca39f7e358fd8aeb17"
PASS="OBSERVED_SCOPED_TERRAIN_TEXTURE_STREAM_DESCRIPTORS"
# Only standard Unity provider basenames in the fixed Raft_Data root may leave
# the private reader. No arbitrary manifest names or path fragments.
NAME=re.compile(r"(?:sharedassets(?:[0-9]|[1-3][0-9])\.assets|resources\.assets|globalgamemanagers\.assets)\.resS|(?:sharedassets(?:[0-9]|[1-3][0-9])|resources)\.resource")
MAX_TEXTURE_BYTES=64*1024**2
PUBLIC_PINS={
    "TextureAssetExporter.cs":"eb8ebe66d42b328dd751244f6e58e20680dd5401",
    "Texture2DExtensions.cs":"7f38e5d9f53f27117053d0f12aff389cd1dcdd44",
    "StreamingInfoExtensions.cs":"c86b6f0afdb92b264d311db089f4529d03f07d46",
    "AssetExportCollection.cs":"5e9f5ca6457a9a31db5f566b76af138c207df389",
}

def plan():
    rows,catalog=ex.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46921898552 and q["actual_conclusion"]=="failure"
              and q["failed_step"]=="compare" and q["export"]["actual_export_completed"] is True
              and q["export"]["private_trace_files_present"]==3
              and q["stage"]["source_layer_objects"]==14 and q["stage"]["source_nonnull_texture_links"]==26
              and x["status"]=="PARTIAL_TERRAINLAYER_SAME_EXPORT_FIELDS"
              and x["layer_documents_compared"]==14 and x["distinct_texture_targets_mapped"]==19
              and x["float32_observations_equal"]==42 and x["pointer_observations_equal"]==16
              and x["texture_export_files_verified"]==0 and x["source_unchanged"] is True
              and q["derived_nonnull_pointer_tuples_equal_before_file_check"]==26
              and x["field_states"]["m_DiffuseTexture"]=={"export_texture_file_unproven":14}
              and x["field_states"]["m_NormalMapTexture"]=={"export_texture_file_unproven":12,"null_equal":2}
              and x["terrain_layer_payload_verified"] is False
              and x["same_export_mapping_proven"] is False
              and x["texture_payload_or_importer_verified"] is False,"prior_partial_export")
    return rows,catalog

def manifest_streams(source):
    r.authenticate_manifest(source)
    result={}
    with (source/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:
        reader=csv.DictReader(f,delimiter="\t")
        a.require(reader.fieldnames==["kind","bytes","sha256","mode","relative_path_under_Raft"],"manifest_schema")
        for row in reader:
            rel=row["relative_path_under_Raft"]
            if not rel.startswith("Raft_Data/"): continue
            name=rel[len("Raft_Data/"):]
            if not NAME.fullmatch(name): continue
            a.require(name not in result and row["kind"] in ("plain","split")
                      and re.fullmatch(r"[0-9a-f]{64}",row["sha256"])
                      and re.fullmatch(r"[1-9][0-9]*",row["bytes"]),"stream_manifest_row")
            result[name]=(int(row["bytes"]),row["kind"])
    return result

def descriptor(data,manifest):
    if not isinstance(data,dict): return "tree_shape_unknown",None
    if "image data" not in data: return "inline_field_absent",None
    inline=data["image data"]
    if not isinstance(inline,(bytes,bytearray,memoryview,list,tuple)):
        return "inline_shape_unknown",None
    if len(inline)>MAX_TEXTURE_BYTES: return "inline_budget_exceeded",None
    if len(inline): return "inline_nonempty",None
    s=data.get("m_StreamData")
    if not isinstance(s,dict): return "stream_descriptor_absent_or_unknown",None
    path,offset,size=s.get("path"),s.get("offset"),s.get("size")
    if type(path) is not str or type(offset) is not int or type(size) is not int:
        return "stream_field_type_unknown",None
    if not path and offset==size==0: return "empty_inline_and_stream",None
    if offset<0 or not 0<size<=MAX_TEXTURE_BYTES or len(path)>4096 or any(ord(ch)<32 or ord(ch)==127 for ch in path):
        return "stream_extent_or_path_invalid",None
    parts=path.replace(chr(92),"/").split("/")
    if not all(p and p not in (".","..") for p in parts) or (len(parts)!=1 and parts[0]!="archive:"):
        return "stream_path_shape_unknown",None
    name=parts[-1]
    if not NAME.fullmatch(name): return "stream_provider_outside_fixed_scope",None
    if name not in manifest: return "stream_provider_manifest_missing",None
    if offset+size>manifest[name][0]: return "stream_extent_outside_manifest",None
    return "stream_extent_within_manifest_not_staged",name

def summarize(states,links,providers,decoded):
    a.require(sum(states.values())==19 and sum(links.values())==26
              and decoded<=19,"observation_partition")
    a.require(sum(providers.values())==states["stream_extent_within_manifest_not_staged"],"provider_partition")
    return {"status":PASS if decoded==19 else "PARTIAL_TERRAIN_TEXTURE_STREAM_DESCRIPTOR_OBSERVATION",
            "source_commit":scene.PIN,"selected_owners":2,"verified_bytes":ex.ext.TOTAL,
            "distinct_texture_targets":19,"strict_decoded":decoded,"nonnull_layer_links":26,
            "unique_target_states":dict(states),"link_weighted_states":dict(links),
            "manifest_stream_provider_candidate_counts":dict(providers),
            "source_unchanged":True,"stream_payload_read":False,
            "manifest_extent_is_not_payload_integrity":True,
            "missing_export_cause_proven":False,"same_export_mapping_proven":False,
            "texture_payload_or_importer_verified":False,"terrain_layer_payload_verified":False,
            "full_dependency_closure_proven":False,"actual_export":False,
            "Unity_import_verified":False,"production_integration":False,"device":False,"XAPK":False}

def run(source,dest):
    import UnityPy
    rows,catalog=plan()
    ex.verify_original(source,rows)
    staged=ex.stage_files(source,dest,{"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in rows.items()})
    a.require(staged["verified_bytes"]==ex.ext.TOTAL and len(staged["owners"])==2
              and not staged["lfs_used"],"stage_budget")
    ex.verify_staged(dest,rows)
    manifest=manifest_streams(source)
    model=ex.source_model(dest,catalog)
    targets=Counter(v for row in model.values() for v in row["pointers"].values() if v is not None)
    a.require(len(targets)==19 and sum(targets.values())==26 and all(k[0] in rows for k in targets),"target_population")
    states,links,providers=Counter(),Counter(),Counter()
    decoded=0
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env=UnityPy.load(str(dest/"Raft_Data"/owner))
            a.require(getattr(env.file,"unity_version",None)==ex.ext.layer.dep.shapes.EXPECTED_VERSION,"version")
            for (name,ident),weight in targets.items():
                if name!=owner: continue
                obj=env.file.objects.get(ident)
                state,provider="target_header_unproven",None
                if obj is not None and prior.native_id(obj,ident,ex.ext.layer.TEXTURE):
                    try:
                        tree=obj.read_typetree(check_read=True)
                        if not isinstance(tree,dict): raise ValueError("tree")
                        decoded+=1
                        state,provider=descriptor(tree,manifest)
                    except Exception:
                        state,provider="strict_reader_unresolved",None
                states[state]+=1
                links[state]+=weight
                if provider is not None: providers[provider]+=1
            del env
    ex.verify_staged(dest,rows)
    ex.verify_original(source,rows)
    return summarize(states,links,providers,decoded)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x=p.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="gt-terrain-stream-") as td:
            report=run(x.source,Path(td))
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAIN_TEXTURE_STREAM_OBSERVATION",
                "stream_payload_read":False,"actual_export":False,"XAPK":False}
    x.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_TEXTURE_STREAM "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    raise SystemExit(main())
