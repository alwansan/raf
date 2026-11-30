"""Fire34 source-authenticated vertex semantic correction and private A/B/A GPU witness.
Only vertex input semantic tokens may change. The same imported Material, Texture2D,
metadata, shader GUID, saved state and original fixed-function pass remain intact.
"""
import argparse,json,re,math,shutil
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract,compile_stage
from tools.gt_fire34_vertex_abi.audit import input_signature,fields,FIELD,compare,state_contract
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.gt_particle108_unity_bindings import variant_parameter_layout,bind_stage_parameters
from scripts.b25_foam_cb_namebridge import original_name_registry

STATUS="OBSERVED_FIRE34_VERTEX_SEMANTIC_COUNTERFACTUAL"
STAGED="FIRE34_VERTEX_SEMANTIC_ONLY_CORRECTION_STAGED"
SIZE=8*1024*1024
TOL=.0005
FALSE=dict(same.FALSE,original_shader_draw_verified=False,
           original_vertex_runtime_binding_verified=False,vertex_semantics_runtime_cause_proven=False)
def sha(b):return sha256(b).hexdigest()

def patch_vertex(rows,reflection,text,raw_fields):
    before=fields(text)
    need(len(rows)==len(before)==3 and
         {(x["semantic"],x["index"]) for x in rows}=={("POSITION",0),("COLOR",0),("TEXCOORD",0)}
         and all(not x["system"] and x["used"] and x["type"]==3 for x in rows),"source_semantic_scope")
    observation=compare(rows,reflection,raw_fields,before)
    need(observation.get("joined_used_rows")==3 and observation.get("semantic_drift_rows")==3
         and observation.get("input_interface_unchanged_by_named_parameter_bridge")==1,"prior_exact_join")
    byname={}
    for row in rows:
        name="v"+str(row["register"])
        typ,_,_=before[name]
        need(re.fullmatch(r"float[1-4]?",typ) is not None,"source_input_type")
        width=int(typ[-1]) if typ[-1].isdigit() else 1
        need(row["mask"] & ~((1<<width)-1)==0 and row["used"] & ~((1<<width)-1)==0,
             "source_input_components")
        refl=[v for v in reflection["inputs"] if v.get("name")==name and v.get("location")==row["register"]]
        need(len(refl)==1 and refl[0].get("type")==("float" if width==1 else "vec"+str(width)),
             "source_input_type")
        token=row["semantic"]+("0" if row["semantic"]=="TEXCOORD" else "")
        byname[name]=(row["semantic"],row["index"],token)
    m,=list(re.finditer(r"\bstruct\s+SPIRV_Cross_Input\s*\{([^{}]*)\}\s*;",text,re.S))
    edits=[]
    for f in FIELD.finditer(m.group(1)):
        name=f.group(2);need(name in byname,"field_join")
        a,b=f.span(3);edits.append((m.start(1)+a,m.start(1)+b,byname[name][2]))
    need(len(edits)==3,"field_join")
    corrected=text
    for a,b,replacement in reversed(edits):corrected=corrected[:a]+replacement+corrected[b:]
    after=fields(corrected)
    need(set(after)==set(before) and all(after[n]==(before[n][0],*byname[n][:2]) for n in before),"corrected_semantic_contract")
    # The reverse splice must recover the exact text, not just its parsed shape.
    shift=0;reverse=[]
    for a,b,replacement in edits:
        reverse.append((a+shift,a+shift+len(replacement),text[a:b]))
        shift+=len(replacement)-(b-a)
    restored=corrected
    for a,b,original in reversed(reverse):restored=restored[:a]+original+restored[b:]
    need(restored==text and corrected!=text,"token_only_change")
    return corrected

def patch_candidate(text,keyword,arms):
    switch="#if defined("+keyword+")\n"
    vm="#if defined(SHADER_STAGE_VERTEX)\n";fm="\n#elif defined(SHADER_STAGE_FRAGMENT)\n"
    need(text.count(switch)==1 and text.count(vm)==2 and set(arms)=={True,False},"candidate_structure")
    begin=text.index(switch);end=text.index("ENDHLSL",begin)
    need(text[begin:end].count(vm)==2,"candidate_structure")
    starts=[m.end() for m in re.finditer(re.escape(vm),text)]
    replacements=[]
    for enabled,start in zip((True,False),starts):
        stop=text.index(fm,start)
        before,after=arms[enabled]
        need(text[start:stop]==before,"exact_vertex_body_mismatch")
        replacements.append((start,stop,after))
    corrected=text
    for a,b,new in reversed(replacements):corrected=corrected[:a]+new+corrected[b:]
    for item in ("ColorMask RGB","HLSLPROGRAM","ENDHLSL"):
        need(corrected.count(item)==text.count(item),"candidate_structure")
    return corrected,text[begin:end],corrected[corrected.index(switch):corrected.index("ENDHLSL",corrected.index(switch))]

def prepare(a):
    out=dict(status="INCONCLUSIVE",phase="source",**FALSE)
    shader,slot=select_shader(a.original,a.manifest)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    state=state_contract(p["m_State"])
    need(state["rgb_mask"] and state["destination_factor_one"] and state["source_alpha_factor"]
         and state["rgb_add_operation"] and not state["two_background_can_identify_effective_alpha"],"prior_blend")
    approval=imported.read(a.source_private/"approval.json",65536)
    baseline=same.bounded(a.source_private/"candidate.shader",SIZE)
    need(sha(baseline)==approval["candidate_sha256"] and len(baseline)==approval["candidate_bytes"],"baseline_identity")
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    names=original_name_registry(p["m_NameIndices"]);arms={}
    with TemporaryDirectory(prefix="gt-fire34-private-semantic-",dir=a.source_private) as scratch:
        root=Path(scratch)
        for enabled,key in routes.items():
            bucket,ordinal,meta=groups[0][key]
            dx,_=linked_program(meta,tables[0],1)
            rows=input_signature(dx);folder=root/str(int(enabled));folder.mkdir(mode=0o700)
            tr=translate(dx,1,folder)
            need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
            text=(folder/"private.hlsl").read_text()
            refl=read_reflection(folder/"original.spv")
            layout=variant_parameter_layout(p["progVertex"],tables[0],bucket,ordinal)
            named,_,_,_=bind_stage_parameters(text,dx,1,p["progVertex"],p["m_NameIndices"],names,layout,folder/"named")
            arms[enabled]=(named,patch_vertex(rows,refl,named,fields(text)))
        corrected,before_body,after_body=patch_candidate(baseline.decode("utf8"),keyword,arms)
        vertex_equal=0;fragment_equal=0
        for enabled in (False,True):
            for stage in (1,0):
                x=compile_stage(before_body,stage,keyword,enabled,root)
                y=compile_stage(after_body,stage,keyword,enabled,root)
                if stage==1:vertex_equal+=int(x==y)
                else:fragment_equal+=int(x==y)
        need(fragment_equal==2,"fragment_program_drift")
    payload=corrected.encode("utf8")
    need(0<len(payload)<=SIZE and payload!=baseline,"corrected_candidate")
    private=dict(runId=a.run_id,baselineSha=sha(baseline),correctedSha=sha(payload),
                 semanticRows=6,vertexRoutes=2,fragmentExact=fragment_equal,vertexBinaryExact=vertex_equal)
    for path,data in ((a.source_private/"corrected.shader",payload),
                      (a.source_private/"repair.json",json.dumps(private).encode())):
        need(not path.exists(),"fresh_private_output")
        with path.open("xb") as f:f.write(data)
        path.chmod(0o600)
    out.update(status=STAGED,phase="complete",corrected_vertex_semantic_rows=6,vertex_routes=2,
               validated_compiles=8,fragment_stage_binaries_exact=fragment_equal,
               vertex_stage_binaries_exact=vertex_equal,only_input_semantic_tokens_changed=True,
               original_fixed_function_state_preserved=True)
    return out

def transfer(a):
    packet=imported.read(a.private/"packet.json",65536)
    proof=imported.read(a.source_private/"repair.json",65536)
    data=same.bounded(a.source_private/"corrected.shader",SIZE)
    need(proof["runId"]==packet["runId"]==a.run_id and packet["items"][0]["sha"]==proof["baselineSha"]
         and proof["correctedSha"]==sha(data) and proof["semanticRows"]==6 and proof["fragmentExact"]==2,"repair_transfer")
    for name in ("corrected.shader","repair.json"):
        target=a.private/name
        need(not target.exists(),"fresh_private_output")
        shutil.copyfile(a.source_private/name,target);target.chmod(0o600)
    return dict(status="FIRE34_CORRECTION_TRANSFERRED_TO_GUARDED_PROJECT",**FALSE)

def frame_metrics(f):
    need(type(f) is dict and set(f)=={"black","gray","repeat","control"},"frame_schema")
    for k in f:
        v=f[k]
        need(type(v) is list and len(v)==4096 and all(type(x) in (float,int) and math.isfinite(x) for x in v),"frame_shape")
    black,gray,repeat,control=(f[k] for k in ("black","gray","repeat","control"))
    need(all(abs(v[i]-.375)<=TOL for v in (black,gray,repeat,control) for i in range(3,4096,4)),"original_rgb_mask")
    need(all(abs(a-b)<=TOL for a,b in zip(black,repeat)),"repeat_drift")
    def changed(v,bg):
        return sum(any(abs(v[i+j]-bg)>TOL for j in range(3)) for i in range(0,4096,4))
    n=changed(control,0.)
    need(n>0,"canary_zero")
    return dict(rgb_changed_black=changed(black,0.),rgb_changed_gray=changed(gray,.5),control_rgb_changed=n)

def compare_arms(arms):
    need(set(arms)=={"baseline","corrected","rollback"},"arm_population")
    summaries={k:frame_metrics(v) for k,v in arms.items()}
    for k in ("black","gray","repeat","control"):
        need(all(abs(a-b)<=TOL for a,b in zip(arms["baseline"][k],arms["rollback"][k])),"rollback_pixel_drift")
    need(all(abs(a-b)<=TOL for a,b in zip(arms["baseline"]["control"],arms["corrected"]["control"])),"canary_drift")
    changed=sum(any(abs(arms["corrected"]["black"][i+j]-arms["baseline"]["black"][i+j])>TOL
                    for j in range(3)) for i in range(0,4096,4))
    visible=summaries["baseline"]["rgb_changed_black"]==0 and summaries["rollback"]["rgb_changed_black"]==0 and summaries["corrected"]["rgb_changed_black"]>0 and changed>0
    return dict(arms=summaries,corrected_vs_baseline_rgb_changed=changed,rollback_pixel_parity=True,
                limited_zero_rgb_recovery_observed=visible)

def verify(a):
    out=dict(status="INCONCLUSIVE",phase="baseline",**FALSE)
    prior=imported.checked_receipt(a.private,a.run_id,a.exit_code)
    out["baseline_import_status"]=prior["status"]
    try:
        need(prior["status"]==imported.STATUS,"baseline_import")
        packet=imported.read(a.private/"packet.json",65536)
        proof=imported.read(a.private/"repair.json",65536)
        need(proof["runId"]==packet["runId"]==a.run_id and packet["items"][0]["sha"]==proof["baselineSha"]
             and proof["correctedSha"]==sha(same.bounded(a.private/"corrected.shader",SIZE))
             and proof["semanticRows"]==6 and proof["vertexRoutes"]==2 and proof["fragmentExact"]==2,"repair_identity")
        out.update(phase="counterfactual",semantic_rows=6,fragment_stage_binaries_exact=2)
        arms={}
        for name in ("baseline","corrected","rollback"):
            p=a.private/("arm-"+name+".json")
            need(p.is_file(),"arm_missing")
            row=imported.read(p,2*1024*1024)
            expected=proof["correctedSha"] if name=="corrected" else proof["baselineSha"]
            need(row.get("runId")==a.run_id and row.get("arm")==name and row.get("shaderSha")==expected
                 and row.get("referencesAndFilesVerified") is True,"arm_identity")
            arms[name]=row["frames"]
            out["last_arm_verified"]=name
        out.update(compare_arms(arms))
        final=imported.read(a.private/"repair-complete.json",65536)
        need(final==dict(runId=a.run_id,baselineRestored=True,allArmsVerified=True),"rollback_receipt")
        out.update(status=STATUS,phase="complete",original_material_binding_verified=True,
                   original_shader_draw_verified=False,original_fragment_alpha_dependency_verified=False,
                   original_pass_and_material_files_unchanged=True,exact_shader_rollback_verified=True,
                   gpu_alpha_texels=prior["gpu_alpha_texels"],gpu_alpha_mismatches=prior["gpu_alpha_mismatches"])
    except Exception as e:
        allowed={"baseline_import","repair_identity","arm_missing","arm_identity","frame_schema","frame_shape",
                 "original_rgb_mask","repeat_drift","canary_zero","arm_population","rollback_pixel_drift","canary_drift","rollback_receipt"}
        out["failure_reason"]=str(e) if str(e) in allowed else "private_evidence_unavailable_"+type(e).__name__
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x is not None),"unsafe_report")
    try:out={"prepare":prepare,"transfer":transfer,"verify":verify}[a.mode](a)
    except Exception as e:
        known={"source_semantic_scope","prior_exact_join","source_input_type","source_input_components","field_join",
               "corrected_semantic_contract","token_only_change","candidate_structure","exact_vertex_body_mismatch",
               "prior_blend","baseline_identity","program_table","route_population","translation","fragment_program_drift",
               "corrected_candidate","fresh_private_output","repair_transfer"}
        out=dict(status="INCONCLUSIVE",phase=a.mode,failure_reason=str(e) if str(e) in known else "private_failure_"+type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,STAGED,"FIRE34_CORRECTION_TRANSFERRED_TO_GUARDED_PROJECT") else 2
if __name__=="__main__":raise SystemExit(main())
