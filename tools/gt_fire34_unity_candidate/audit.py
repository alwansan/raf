"""Stage exact recovered candidate outside Unity Assets until private editor guard.
Verify only fixed aggregate fields; private candidate, packet, raw logs never uploaded.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
from tools.gt_fire34_keyword_candidate.audit import run,STATUS as SOURCE_STATUS
from tools.gt_fire34_program_routes.audit import need

STATUS="OBSERVED_FIRE34_PRIVATE_UNITY_VULKAN_IMPORT_REGISTRATION"
FALSE={"original_material_binding_verified":False,"original_runtime_keyword_selection_verified":False,
       "original_fragment_alpha_dependency_verified":False,"same_export_verified":False,
       "original_game_runtime_verified":False,"black_fire_restored":False,"production":False,
       "android_device":False,"XAPK":False,"original_identifiers_exported":False,
       "original_payload_exported":False}
CHECKPOINTS=("entry","vulkan_ready","source_verified","candidate_copied","before_import",
             "imported","material_ready","properties_checked","before_keyword",
             "keywords_registered","before_cleanup","cleanup_done","complete")
PHASES=set(CHECKPOINTS)|{"guard","candidate","import","properties","keyword","cleanup"}
BOOL_FIELDS=("unityVersionMatched","vulkan","shaderImported","shaderSupported","onePass","keywordValid",
             "keywordOverridable","warmupObserved","warmupDeferred","shaderHasError","privateAssetRemoved")
COUNT_FIELDS=("propertiesMatched","numericDefaultsMatched","textureDefaultsMatched",
              "keywordVariantsRegistered","keywordReadbackCases","shaderErrorCount")
def observations(raw,out):
    for k in BOOL_FIELDS:
        if type(raw.get(k)) is bool:out[k]=raw[k]
    for k in COUNT_FIELDS:
        v=raw.get(k)
        if type(v) is int and 0<=v<=100000:out[k]=v

def safe_path(p):
    p=p.absolute()
    return not any(x.is_symlink() for x in (p,*p.parents))

def prepare(original,manifest,project,private,out,run_id,editor,*,recover=run):
    need(project.name=="gt-fire34-unity-project" and private.name=="gt-fire34-unity-private"
         and project.parent.absolute()==private.parent.absolute(),"stage_paths")
    need(all(safe_path(p) and not p.exists() for p in (project,private,out)) and
         editor.is_file() and safe_path(editor) and editor.stat().st_size<=65536 and
         bool(run_id) and len(run_id)<=128,"unsafe_stage")
    project.mkdir();private.mkdir(mode=0o700)
    source={"status":"INCONCLUSIVE",**FALSE}
    try:
        def admit(text,parsed,slot,keyword):
            raw=text.encode("utf-8")
            need(0<len(raw)<=8*1024*1024,"candidate_size")
            props=[]
            for p in parsed["m_PropInfo"]["m_Props"]:
                props.append({"name":p["m_Name"],"type":p["m_Type"],
                    "values":[p[f"m_DefValue[{i}]"] for i in range(4)],
                    "textureDimension":p["m_DefTexture"]["m_TexDim"],
                    "textureDefault":p["m_DefTexture"]["m_DefaultName"]})
            need(len(props)==3 and sum(p["type"]==4 for p in props)==1 and
                 sum(p["name"]==slot and p["type"]==4 for p in props)==1,"property_contract")
            (private/"candidate.shader").write_bytes(raw)
            (private/"packet.json").write_text(json.dumps({"runId":run_id,
                "sha":sha256(raw).hexdigest(),"keyword":keyword,"textureSlot":slot,
                "properties":props}),encoding="utf-8")
        recover(SimpleNamespace(original=original,manifest=manifest,out=out),source,admit_candidate=admit)
        need(source.get("status")==SOURCE_STATUS and source.get("independent_vs_routed_spirv_exact_stages")==4 and
             source.get("validated_compiles")==8 and (private/"packet.json").is_file(),"source_recovery")
        (project/"Assets/Editor").mkdir(parents=True)
        (project/"Packages").mkdir();(project/"ProjectSettings").mkdir()
        shutil.copyfile(editor,project/"Assets/Editor/Fire34UnityValidation.cs")
        (project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
        (project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
        need(not list((project/"Assets").rglob("*.shader")),"private_asset_preimport")
    except BaseException:
        shutil.rmtree(project);shutil.rmtree(private)
        raise
    return {"status":"FIRE34_PRIVATE_CANDIDATE_STAGED_OUTSIDE_ASSETS",
            "exact_source_route_comparisons":4,"source_properties":3,"source_texture_properties":1,
            "private_candidate_outside_assets":True,**FALSE}

def verify(private,run_id,exit_code):
    out={"status":"INCONCLUSIVE","phase":"guard","warmup_deferred":True,**FALSE}
    try:
        need(safe_path(private) and private.is_dir(),"private_missing")
        def present(name):
            p=private/name
            return safe_path(p) and p.is_file()
        def read(name,max_bytes,reason):
            p=private/name
            need(present(name) and 0<p.stat().st_size<=max_bytes,reason)
            return p.read_bytes()
        out.update(guard_marker_present=present("editor-output-private"),
                   wrapper_exit_present=present("editor-exit-code"),
                   editor_final_receipt_present=present("editor-result.json"))
        marker=read("editor-output-private",512,"guard_marker_missing").decode().strip()
        need(marker==run_id,"guard_run_mismatch")
        out["guard_run_verified"]=True
        packet=json.loads(read("packet.json",32768,"source_packet_missing"))
        digest=sha256(read("candidate.shader",8*1024*1024,"candidate_missing")).hexdigest()
        need(packet.get("runId")==run_id and packet.get("sha")==digest,"source_packet_mismatch")
        out["private_source_packet_verified"]=True
        if out["wrapper_exit_present"]:
            code=read("editor-exit-code",32,"wrapper_exit_invalid").decode().strip()
            need(code.isascii() and code.isdecimal() and 0<=int(code)<=255,"wrapper_exit_invalid")
            out["editor_process_exit_code"]=int(code)
        count=0;last=None;gap=False
        for i,phase in enumerate(CHECKPOINTS):
            name=f"checkpoint-{i:02}.json"
            if not present(name):
                gap=True
                continue
            need(not gap,"checkpoint_gap")
            row=json.loads(read(name,32768,"checkpoint_invalid"))
            need(row.get("runId")==run_id and row.get("phase")==phase,"checkpoint_identity")
            if i>=3:need(row.get("importedSha")==digest,"checkpoint_candidate_mismatch")
            count+=1;last=row
            out.update(checkpoint_count=count,last_checkpoint=phase,phase=phase)
            observations(row,out)
        if not out["editor_final_receipt_present"]:
            out.update(status="INCONCLUSIVE",failure_reason="editor_final_receipt_missing")
            return out
        raw=json.loads(read("editor-result.json",32768,"editor_final_receipt_missing"))
        need(raw.get("runId")==run_id,"editor_run_mismatch")
        out.update(phase=raw.get("phase") if raw.get("phase") in PHASES else out["phase"],
                   exact_candidate_sha_match=(raw.get("importedSha")==digest))
        observations(raw,out)
        required={"unityVersionMatched":True,"vulkan":True,"shaderImported":True,"shaderSupported":True,
                  "onePass":True,"keywordValid":True,"warmupDeferred":True,"warmupObserved":False,
                  "shaderHasError":False,"privateAssetRemoved":True,"propertiesMatched":3,
                  "numericDefaultsMatched":2,"textureDefaultsMatched":1,
                  "keywordVariantsRegistered":2,"keywordReadbackCases":2,"shaderErrorCount":0}
        need(exit_code==0 and out.get("editor_process_exit_code")==0 and
             count==len(CHECKPOINTS) and last is not None and last.get("phase")=="complete" and
             raw.get("phase")=="complete" and out["exact_candidate_sha_match"] and
             all(type(out.get(k)) is type(v) and out.get(k)==v and
                 type(last.get(k)) is type(v) and last.get(k)==v for k,v in required.items()),"editor_contract")
        out.update(status=STATUS,phase="complete")
    except (OSError,ValueError,TypeError,KeyError) as exc:
        safe={"private_missing","guard_marker_missing","guard_run_mismatch","source_packet_missing",
              "candidate_missing","source_packet_mismatch","wrapper_exit_invalid","checkpoint_gap",
              "checkpoint_invalid","checkpoint_identity","checkpoint_candidate_mismatch",
              "editor_final_receipt_missing","editor_run_mismatch","editor_contract"}
        out["failure_reason"]=str(exc) if str(exc) in safe else "private_evidence_invalid"
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","private","out","editor"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and safe_path(a.out) and not a.out.exists(),"unsafe_report")
    if a.mode=="stage":
        try:result=prepare(a.original,a.manifest,a.project,a.private,a.out,a.run_id,a.editor)
        except Exception as exc:result={"status":"INCONCLUSIVE","phase":"stage","failure_type":type(exc).__name__,**FALSE}
    else:result=verify(a.private,a.run_id,a.exit_code)
    a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"] in (STATUS,"FIRE34_PRIVATE_CANDIDATE_STAGED_OUTSIDE_ASSETS") else 2
if __name__=="__main__":raise SystemExit(main())
