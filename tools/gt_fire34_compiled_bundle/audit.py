"""Bounded private Standalone Vulkan compiler bundle census; not live editor pipeline identity."""
import argparse,json,hashlib,shutil,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from tools.gt_fire34_reemit_unity import audit as reemit
from tools.gt_fire34_alpha_numeric import audit as numeric
from tools.gt_fire34_compiled_bundle import numeric_compare as compiled_numeric
from tools.gt_fire34_compiled_bundle import parameter_join,calibration,interface_link
from tools.gt_fire34_interstage_repair import semantic
from scripts.gt_runtime_keyword_contract import strict_bundle_route_key
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
NAMES=("fixed_corrected","fixed_reemit","fixed_restored","fixed_source")
LINK_NAMES=(*NAMES,"fixed_interstage")
LIMIT=16*1024*1024
STATUS="OBSERVED_FIRE34_UNITY_SERIALIZED_VULKAN_PROGRAMS"
FALSE=dict(reemit.FALSE,original_editor_bound_pipeline_binary_verified=False,unity_compiler_cause_verified=False)
def digest(data):return hashlib.sha256(data).hexdigest()
def write(path,data):
    with path.open("xb") as f:f.write(data)
    path.chmod(0o600)
def stage(a):
    p=a.source_private;m=imported.read(p/"probe.json",65536)
    reemit.validate(m,a.run_id,digest(same.bounded(p/"candidate.shader",LIMIT)))
    saved={}
    def identity(s,m,t,material,slot,uv):saved.update(material=material)
    shader,slot=select_shader(a.original,a.manifest,admit_identity=identity)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];q,=sub["m_Passes"]
    groups,common,uv,uf=pair_stage_routes(q["progVertex"],q["progFragment"])
    need(uv==uf==0,"route_population")
    keyword,_=switch_contract(parsed,groups,common)
    need(not a.project.exists() and not a.private.exists(),"private_stage")
    a.private.mkdir(mode=0o700)
    reference=compiled_numeric.prepare_reference(a,m,shader,slot,saved["material"])
    baseline=same.bounded(p/"probe-fixed_corrected.shader",LIMIT).decode("utf8")
    reference["interstage_links"],maps=interface_link.source_reference(a,shader,reference,baseline)
    corrected,edits=semantic.apply(baseline,keyword,maps)
    need(edits==10,"serialized_link_reference")
    reference_bytes=json.dumps(reference,sort_keys=True).encode()
    write(a.private/"numeric-reference.json",reference_bytes)
    hashes={x["name"]:x["sha"] for x in m["arms"]};arms=[]
    for name in NAMES:
        raw=same.bounded(p/("probe-"+name+".shader"),LIMIT)
        need(digest(raw)==hashes[name],"source_digest")
        write(a.private/(name+".shader"),raw);arms.append(dict(name=name,sha=hashes[name]))
    need(hashes["fixed_corrected"]==hashes["fixed_restored"] and hashes["fixed_reemit"]!=hashes["fixed_corrected"]
         and hashes["fixed_source"]!=hashes["fixed_corrected"],"source_aba")
    raw=corrected.encode();write(a.private/"fixed_interstage.shader",raw);arms.append(dict(name="fixed_interstage",sha=digest(raw)))
    controls=[]
    for name in calibration.CASES:
        raw=calibration.shader(name).encode();write(a.private/(name+".shader"),raw);controls.append(dict(name=name,sha=digest(raw)))
    write(a.private/"bundle-packet.json",json.dumps(dict(runId=a.run_id,shaderName=parsed["m_Name"],keyword=keyword,active=m["active"],arms=arms,calibrations=controls,referenceSha=digest(reference_bytes))).encode())
    (a.project/"Assets/Editor").mkdir(parents=True)
    (a.project/"Packages").mkdir();(a.project/"ProjectSettings").mkdir()
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (a.project/"ProjectSettings/ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: Fire34Compiler\n  m_ActiveColorSpace: 1\n")
    shutil.copyfile(a.editor,a.project/"Assets/Editor/Fire34CompiledBundle.cs")
    return dict(status="FIRE34_PRIVATE_BUNDLE_STAGED",private_arms=5,source_interstage_links=5,source_interstage_token_edits=edits,exact_source_aba=True,private_numeric_reference_authenticated=True,authored_calibration_cases=2,**FALSE)
def route_modules(parsed,entries,keyword,decode):
    names=parsed["m_KeywordNames"];keys={frozenset(),frozenset((keyword,))}
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass_population")
    p=subs[0]["m_Passes"][0];need(p["m_Type"]==0,"pass_population")
    tables={k:stage_variants(v) for k,v in p.items() if k.startswith("prog") and isinstance(v,dict)}
    need(all(not v for k,v in tables.items() if k not in ("progVertex","progFragment")),"unexpected_stage")
    vertex=tables["progVertex"];fragment=tables["progFragment"];need(vertex,"missing_stage")
    cache={};out={}
    for stage,rows in ((0,vertex),(4,fragment or vertex)):
        for _,_,row in rows:
            key=strict_bundle_route_key(names,row,keys);idx=row.get("m_BlobIndex")
            need(type(idx) is int and 0<=idx<len(entries),"blob_index")
            if idx not in cache:cache[idx]=decode(entries[idx][1])
            ms=[x for x in cache[idx] if x["model"]==stage];need(len(ms)==1,"missing_or_ambiguous_stage")
            k=(bool(key),stage);x=dict(ms[0],blob_index=idx)
            need(k not in out or out[k]["canonical"]==x["canonical"],"ambiguous_route");out[k]=x
    need(set(out)=={(k,s) for k in (False,True) for s in (0,4)},"route_coverage")
    return out,len(cache),not bool(fragment)
def census(asm):
    defs,rows,_,_,_,_=numeric.parse(asm);counts=Counter()
    for _,op,args in rows:
        if op=="OpLoad":
            try:_,storage=numeric.ptr_root(defs,args[1])
            except (ValueError,KeyError,IndexError):counts["unresolved_loads"]+=1;continue
            if storage=="Uniform":counts["uniform_loads"]+=1
            if storage=="Input":counts["input_loads"]+=1
        elif op.startswith("OpImageSample"):counts["sample_operations"]+=1
        elif op in ("OpFMul","OpFAdd","OpFSub","OpFDiv","OpFNegate","OpFRem","OpFMod"):counts["float_arithmetic"]+=1
        elif op=="OpExtInst":counts["extended_operations"]+=1
        elif op=="OpBitcast" or op.startswith("OpConvert"):counts["conversion_operations"]+=1
        elif op in ("OpSelect","OpBranchConditional","OpSwitch"):counts["conditional_operations"]+=1
    return {k:counts[k] for k in ("uniform_loads","input_loads","sample_operations","float_arithmetic","extended_operations","conversion_operations","conditional_operations","unresolved_loads")}
def command(args,data=None):
    p=subprocess.run([str(x) for x in args],input=data,capture_output=True,timeout=40)
    need(p.returncode==0,"private_tool_failed");return p.stdout
def inspect_bundle(path,packet,decoder,*,capture_metadata=False):
    import UnityPy
    raw=same.bounded(path,LIMIT)
    shaders=[o.read_typetree() for o in UnityPy.load(raw).objects if o.type.name=="Shader"]
    need(len(shaders)==1 and shaders[0]["m_ParsedForm"]["m_Name"]==packet["shaderName"],"shader_identity")
    shader=shaders[0];need(list(shader["platforms"])==[18],"vulkan_only")
    [(platform,segments)]=list(decoded_platforms(shader));need(platform==18,"vulkan_only")
    with TemporaryDirectory(prefix="gt-fire34-private-bundle-",dir=path.parent) as tmp:
        tmp=Path(tmp);counter=0
        def decode(blob):
            nonlocal counter
            out=[]
            for data in unity_vulkan_modules(blob):
                if data[:4]==b"LOMS":data=command([decoder],data)
                need(20<=len(data)<=LIMIT,"module_bounds")
                models=spirv_execution_models(data);need(len(models)==1 and models<={0,4},"module_stage")
                model=next(iter(models));src=tmp/(str(counter)+".spv");dst=tmp/(str(counter)+"-canonical.spv");counter+=1
                src.write_bytes(data);command(["spirv-val","--target-env","vulkan1.1",src])
                asm=command(["spirv-dis","--raw-id",src]).decode()
                command(["spirv-opt","--strip-debug","--compact-ids",src,"-o",dst])
                command(["spirv-val","--target-env","vulkan1.1",dst])
                out.append(dict(model=model,canonical=digest(dst.read_bytes()),raw=digest(data),counts=census(asm) if model==4 else {},asm=asm))
            need(out,"empty_blob");return out
        parsed=shader["m_ParsedForm"];entries=records(segments)
        results,count,combined=route_modules(parsed,entries,packet["keyword"],decode)
        if capture_metadata:
            key=(packet["active"],4)
            results[key]["private_metadata"]=parameter_join.selected_metadata(parsed,entries,packet["keyword"],packet["active"],results[key]["blob_index"])
        return results,count,combined
def compare(results,active):
    need(set(results)==set(NAMES) and type(active) is bool,"case_population")
    a,b,c,l=(results[k] for k in NAMES);key=(active,4)
    def eq(x,y,k):return x[k]["canonical"]==y[k]["canonical"]
    return dict(exact_route_stage_population=16,canonical_aba_all_routes_and_stages=all(eq(a,c,k) for k in a),
                raw_aba_all_routes_and_stages=all(a[k]["raw"]==c[k]["raw"] for k in a),
                vertex_canonical_parity_all_arms=all(eq(a,q,(r,0)) for q in (b,c,l) for r in (False,True)),
                alternate_fragment_canonical_parity=all(eq(a,q,(not active,4)) for q in (b,c,l)),
                saved_reemit_fragment_canonical_equal=eq(a,b,key),saved_literal_fragment_canonical_equal=eq(a,l,key),
                saved_fragment_instruction_census={name:results[name][key]["counts"] for name in NAMES})
def verify(a):
    p=a.private;m=imported.read(p/"bundle-packet.json",65536);r=imported.read(p/"bundle-result.json",65536)
    need(a.exit_code==0 and (p/"editor-exit-code").read_text().strip()=="0"
         and (p/"editor-output-private").read_text().strip()==a.run_id,"editor_exit")
    need(m["runId"]==r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["standaloneVulkanOnly"] is True
         and r["editorVulkan"] is True and r["completed"] is True,"editor_receipt")
    need([x["name"] for x in m["arms"]]==[x["name"] for x in r["arms"]]==list(LINK_NAMES),"case_population")
    results={};blobs=[];combined=[]
    for src,row in zip(m["arms"],r["arms"]):
        name=src["name"];path=p/"bundles"/name/"probe"
        need(digest(same.bounded(p/(name+".shader"),LIMIT))==src["sha"]==row["sourceSha"]
             and row["errors"]==0 and row["registered"]==2 and row["built"] is True
             and digest(same.bounded(path,LIMIT))==row["bundleSha"],"bundle_receipt")
        results[name],count,co=inspect_bundle(path,m,a.decoder,capture_metadata=name=="fixed_corrected");blobs.append(count);combined.append(co)
    q=dict(status=STATUS,phase="compiled_source_binding_join",standalone_vulkan_bundle_only=True,all_modules_vulkan11_validated=True,
           decoded_blob_counts=blobs,combined_stage_tables=combined,**compare({k:results[k] for k in NAMES},m["active"]),**FALSE)
    try:
        q["phase"]="authored_descriptor_coordinate_calibration"
        views=calibration.verify(p,m,r,a.decoder,q)
        q["phase"]="compiled_source_binding_join"
        ref_bytes=same.bounded(p/"numeric-reference.json",LIMIT)
        need(digest(ref_bytes)==m["referenceSha"],"compiler_numeric_reference")
        ref=json.loads(ref_bytes);need(ref["active"]==m["active"] and ref["keyword"]==m["keyword"],"compiler_numeric_reference")
        q["phase"]="serialized_interstage_identity"
        interface_link.compare_arms(results,ref,q)
        compiled_numeric.compare_numeric(a,ref,results,q,q,views=views)
        q.update(phase="complete")
    except Exception as e:
        q.update(status="INCONCLUSIVE",numeric_status="INCONCLUSIVE",numeric_failure_reason=str(e) if str(e) in compiled_numeric.SAFE|parameter_join.SAFE|calibration.SAFE|interface_link.SAFE else "private_failure_"+type(e).__name__)
    return q
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","source-private","private","project","editor","decoder","runner","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args();need(a.out and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
        and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x),"unsafe_report")
    try:q={"stage":stage,"verify":verify}[a.mode](a)
    except Exception as e:
        safe={"private_stage","source_digest","source_aba","route_population","pass_population","unexpected_stage","missing_stage","blob_index",
              "missing_or_ambiguous_stage","ambiguous_route","route_coverage","shader_identity","vulkan_only","module_bounds","module_stage",
              "empty_blob","private_tool_failed","case_population","editor_exit","editor_receipt","bundle_receipt",
              "original_runtime_bundle_unmapped_exact_keyword_set","original_runtime_bundle_keyword_indices_invalid","original_runtime_keyword_scope_unproved"}
        q=dict(status="INCONCLUSIVE",phase=a.mode,failure_reason=str(e) if str(e) in safe|parameter_join.SAFE|calibration.SAFE|interface_link.SAFE else "private_failure_"+type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print(json.dumps(q,sort_keys=True))
    return 0 if q["status"] in (STATUS,"FIRE34_PRIVATE_BUNDLE_STAGED") else 2
if __name__=="__main__":raise SystemExit(main())
