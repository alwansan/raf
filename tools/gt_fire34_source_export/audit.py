"""Authenticate and restore one Fire34 Shader48 in a disposable actual export.
No manual GUID or material YAML rewrite; no complete Unity/game/texture claim.
"""
import argparse,json,os,hashlib
from pathlib import Path
from types import SimpleNamespace
from tools.gt_fire34_program_routes.audit import select_shader,need
from tools.gt_fire34_keyword_candidate.audit import run as recover,STATUS as CANDIDATE_STATUS
from tools.gt_fire34_same_export import audit as same
from scripts import b05_verify_material_texenv_bindings as b05
from scripts.w1_audit_export_material_shaders import ENGINE

STATUS="OBSERVED_FIRE34_DISTINCT_SOURCE_SHADER_EXPORT"
def sha(data):return hashlib.sha256(data).hexdigest()
def patch(tool,source):
    dest=tool/"Source/AssetRipper.Export.UnityProjects"
    p=dest/"ProjectExporter.cs"
    a="\t\tList<IExportCollection> collections = CreateCollections(fileCollection);"
    text=p.read_text(encoding="utf8")
    need(text.count(a)==1 and text.count("RaftExportLineage.Capture(container, collections);")==1,
         "source_override_patch_anchor")
    c=dest/"RaftGTFire34SourceExporter.cs"
    need(not c.exists(),"source_override_already_staged")
    c.write_bytes(source.read_bytes())
    p.write_text(text.replace(a,"\t\tRaftGTFire34SourceExporter.Register(this, fileCollection, CreateCollection);\n"+a),encoding="utf8")
def source_data(original,manifest):
    data={}
    def admit(s,m,t,doc,slot,uv):
        need(not data,"duplicate_source_admission")
        data.update(keys=(s,m,t),src=doc,slot=slot,uv=uv)
    select_shader(original,manifest,admit_identity=admit)
    need(bool(data),"source_admission")
    return data
def prepare(a,out):
    need(not a.private.exists() and not any(p.is_symlink() for p in (a.private,*a.private.parents)) and
         not a.private.resolve().is_relative_to(a.original.resolve()),"private_stage")
    a.private.mkdir(mode=0o700)
    d=source_data(a.original,a.manifest);s=d["keys"][0];staged={}
    def admit(text,parsed,slot,keyword):
        need(not staged and slot==d["slot"],"candidate_material_slot")
        raw=text.encode("utf-8")
        need(0<len(raw)<=8*1024*1024,"candidate_bounds")
        staged.update(owner=s[0],path_id=s[1],candidate_bytes=len(raw),candidate_sha256=sha(raw))
        (a.private/"candidate.shader").write_bytes(raw)
        (a.private/"approval.json").write_text(json.dumps(staged),encoding="utf-8")
        os.chmod(a.private/"approval.json",0o600);os.chmod(a.private/"candidate.shader",0o600)
    result={}
    recover(SimpleNamespace(original=a.original,manifest=a.manifest,out=a.out),result,admit_candidate=admit)
    need(result.get("status")==CANDIDATE_STATUS and result.get("independent_vs_routed_spirv_exact_stages")==4 and
         result.get("validated_compiles")==8 and bool(staged),"candidate_stage_receipt")
    out.update(status="FIRE34_PRIVATE_EXACT_SOURCE_CANDIDATE_STAGED",phase="complete",
               source_shader_links=1,source_material_links=1,source_texture_links=1,
               exact_source_route_comparisons=4,validated_compiles=8,candidate_outside_export=True)
def check_prior(prior,key,approval,w1):
    need(type(prior) is dict and prior.get("alias_count")==2 and
         prior.get("candidate_sha256")==approval["candidate_sha256"],"private_prior_shape")
    selected=b05._trace_source({"source":prior["selected"]})
    peer=b05._trace_source({"source":prior["peer"]})
    need(selected==key and peer!=key,"private_prior_identity")
    ptr=b05._trace_export({"export":prior["prior"]})
    need(ptr[0]>0 and ptr[1] in ENGINE and ptr[2]==0,"private_prior_engine")
    actual,_,info=same.trace_observation(w1,48,peer)
    need(actual==ptr and info["destination_category"]=="UNIQUE_BUILTIN" and
         info["pointer_source_count"]==1,"prior_peer_not_preserved")
    return True
def verify(a,out):
    d=source_data(a.original,a.manifest);s=d["keys"][0]
    approval=json.loads(same.bounded(a.private/"approval.json",65536))
    candidate=same.bounded(a.private/"candidate.shader",8*1024*1024)
    need((approval["owner"],approval["path_id"])==s and approval["candidate_bytes"]==len(candidate) and
         approval["candidate_sha256"]==sha(candidate),"private_candidate_identity")
    prior=json.loads(same.bounded(a.private/"prior-redirect.json",65536))
    w1=json.loads(same.bounded(a.w1,same.MAX_TRACE));b02=json.loads(same.bounded(a.b02,same.MAX_TRACE))
    out["phase"]="classify"
    same.classify(d["keys"],d["src"],d["slot"],d["uv"],a.project,w1,b02,out)
    out["phase"]="admit_exact_export"
    out["prior_shared_builtin_peer_preserved"]=check_prior(prior,s,approval,w1)
    need(out["status"]==same.STATUS and out["all_three_destination_identities_unique"] is True and
         out["selected_shader_destination"]["destination_category"]=="UNIQUE_CUSTOM" and
         out["export_shader_status"]=="PROGRAMMED_STRUCTURAL_ONLY" and
         out["source_shader_pptr_matches_same_export_trace"] is True and
         out["source_texture_pptr_matches_same_export_trace"] is True and
         out["source_texture_uv_matches"] is True and out["source_saved_keyword_set_matches"] is True and
         out["saved_values_matched"]==20 and all(out[k]==0 for k in
            ("saved_values_missing","saved_values_extra","saved_values_changed")),"corrected_export_graph")
    ptr=same.trace_pointer(w1,48,s)
    entries=list((a.project/"Assets").rglob("*"))
    meta=same.selected_meta(entries,ptr[1])
    need(meta is not None and meta.name.endswith(".shader.meta") and ptr[0]==4800000 and ptr[2]==3,
         "exporter_shader_meta_identity")
    raw=same.bounded(meta.with_suffix(""),8*1024*1024)
    need(raw==candidate,"exact_exported_candidate_bytes")
    out.update(status=STATUS,phase="complete",exact_exported_candidate_bytes=True,
               exporter_generated_shader_guid_used=True,prior_shared_builtin_peer_preserved=True,
               original_material_shader_pptr_repaired_in_bounded_export=True,
               all20_source_saved_values_preserved=True,source_texture_link_and_uv_preserved=True,
               original_shader_program_same_export_equivalence_proven=False,
               original_material_binding_verified=False,same_export_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","prepare","verify"))
    for k in ("tool","source","original","manifest","private","project","w1","b02","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="patch":patch(a.tool,a.source);return 0
    need(a.out is not None and not a.out.exists() and not any(p.is_symlink() for p in (a.out,*a.out.parents))
         and not any(a.out.resolve().is_relative_to(p.resolve()) for p in (a.original,a.project) if p is not None),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase=a.mode,bounded_export_without_large_stream=True,**same.FALSE)
    try:
        if a.mode=="prepare":prepare(a,out)
        else:verify(a,out)
    except Exception as exc:
        safe={"private_stage","duplicate_source_admission","source_admission","candidate_material_slot","candidate_bounds",
              "candidate_stage_receipt","private_prior_shape","private_prior_identity","private_prior_engine","prior_peer_not_preserved",
              "private_candidate_identity","corrected_export_graph","exporter_shader_meta_identity","exact_exported_candidate_bytes"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in safe else "unclassified_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,"FIRE34_PRIVATE_EXACT_SOURCE_CANDIDATE_STAGED") else 2
if __name__=="__main__":raise SystemExit(main())
