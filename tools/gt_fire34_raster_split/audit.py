"""Private Fire34 stage-split experiment: corrected vertex, original or canary
fragment, original or explicitly diagnostic neutral render state. No production
admission, no private program, identifiers, or frame data published.
"""
import argparse,json,re,math,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,need
from tools.gt_fire34_keyword_candidate.audit import compile_stage,switch_contract
from tools.gt_fire34_program_routes.audit import pair_stage_routes
from tools.gt_fire34_vertex_repair import audit as repair
from tools.gt_fire34_import_draw import audit as imported
from tools.gt_fire34_same_export import audit as same
from scripts.w1_depth_shaderlab import render_state
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from hashlib import sha256

STATUS="OBSERVED_FIRE34_RASTER_FRAGMENT_SPLIT"
STAGED="FIRE34_PRIVATE_RASTER_SPLIT_STAGED"
NAMES=("corrected","fixed_constant","neutral_constant","neutral_original")
FALSE=dict(repair.FALSE,original_fragment_preblend_runtime_equivalence_verified=False)
TOL=.0005
CONSTANT=(.25,.5,.75,.5)
CANARY="float4 main() : SV_Target { return float4(0.25,0.5,0.75,0.5); }"
def sha(b):return sha256(b).hexdigest()

def constant_fragment(text):
    fm="\n#elif defined(SHADER_STAGE_FRAGMENT)\n"
    end="\n#else\n#error Unsupported_stage\n#endif\n"
    starts=[m.end() for m in re.finditer(re.escape(fm),text)]
    need(len(starts)==2,"fragment_arms")
    spans=[]
    for a in starts:
        b=text.index(end,a)
        need(0<b-a<1024*1024,"fragment_bounds")
        spans.append((a,b))
    changed=text
    for a,b in reversed(spans):changed=changed[:a]+CANARY+changed[b:]
    need(changed.count(CANARY)==2,"constant_fragment_count")
    # Independently erase the two fragment bodies and compare the remainder.
    def envelope(s):
        return re.sub(re.escape(fm)+r".*?"+re.escape(end),lambda _:fm+"BODY"+end,s,flags=re.S)
    need(envelope(changed)==envelope(text),"non_fragment_drift")
    return changed

def neutral_state(text,original):
    need(text.count(original)==1,"state_identity")
    lines=original.splitlines()
    need("ColorMask RGB" in lines and sum(l.startswith("Blend ") for l in lines)==1
         and sum(l.startswith("BlendOp ") for l in lines)==1
         and not any(l in ("Stencil {","Fog {") for l in lines),"unsupported_neutral_scope")
    keep=[l for l in lines if not l.startswith(("Blend ","BlendOp ","ColorMask ","AlphaToMask ","ZTest ","ZWrite ","Cull ","Offset "))]
    replacement="\n".join(keep+["Blend Off","ColorMask RGBA","AlphaToMask Off","ZTest Always","ZWrite Off","Cull Off","Offset 0, 0"])
    corrected=text.replace(original,replacement,1)
    need(corrected.replace(replacement,original,1)==text,"state_only_change")
    return corrected

def body(text,keyword):
    switch="#if defined("+keyword+")\n"
    need(text.count(switch)==1,"keyword_switch")
    a=text.index(switch);b=text.index("ENDHLSL",a)
    return text[a:b]

def prepare(a):
    p=a.source_private
    proof=imported.read(p/"repair.json",65536)
    baseline=same.bounded(p/"candidate.shader",repair.SIZE)
    corrected=same.bounded(p/"corrected.shader",repair.SIZE)
    need(proof["runId"]==a.run_id and proof["baselineSha"]==sha(baseline) and proof["correctedSha"]==sha(corrected)
         and proof["semanticRows"]==6 and proof["fragmentExact"]==2,"prior_semantic_repair")
    shader,_=select_shader(a.original,a.manifest)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];pass_,=sub["m_Passes"]
    groups,common,uv,uf=pair_stage_routes(pass_["progVertex"],pass_["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,_=switch_contract(parsed,groups,common)
    source_state=render_state(pass_["m_State"],allow_selective_color_mask=True)
    text=corrected.decode("utf8")
    fixed=constant_fragment(text)
    variants={"corrected":text,"fixed_constant":fixed,"neutral_constant":neutral_state(fixed,source_state),
              "neutral_original":neutral_state(text,source_state)}
    need(body(variants["neutral_original"],keyword)==body(text,keyword)
         and body(variants["neutral_constant"],keyword)==body(fixed,keyword),"state_program_drift")
    counts=dict(vertex_stage_binary_matches=0,original_fragment_binary_matches=0,constant_fragment_binary_matches=0,validated_compiles=0)
    with TemporaryDirectory(prefix="gt-fire34-private-raster-",dir=p) as tmp:
        for enabled in (False,True):
            codes={}
            for name,variant in variants.items():
                for stage in (1,0):
                    codes[name,stage]=compile_stage(body(variant,keyword),stage,keyword,enabled,Path(tmp))
                    counts["validated_compiles"]+=1
            for name in NAMES[1:]:counts["vertex_stage_binary_matches"]+=int(codes[name,1]==codes["corrected",1])
            counts["original_fragment_binary_matches"]+=int(codes["neutral_original",0]==codes["corrected",0])
            counts["constant_fragment_binary_matches"]+=int(codes["neutral_constant",0]==codes["fixed_constant",0])
    need(counts==dict(vertex_stage_binary_matches=6,original_fragment_binary_matches=2,
         constant_fragment_binary_matches=2,validated_compiles=16),"program_binary_drift")
    manifest=dict(runId=a.run_id,baselineSha=sha(baseline),arms=[])
    for name in NAMES:
        data=variants[name].encode("utf8");need(0<len(data)<=repair.SIZE,"variant_size")
        dst=p/("split-"+name+".shader")
        with dst.open("xb") as f:f.write(data)
        dst.chmod(0o600)
        manifest["arms"].append(dict(name=name,sha=sha(data)))
    with (p/"split.json").open("x",encoding="utf8") as f:json.dump(manifest,f)
    (p/"split.json").chmod(0o600)
    return dict(status=STAGED,phase="complete",**counts,private_variants=4,**FALSE)

def transfer(a):
    packet=imported.read(a.private/"packet.json",65536);p=a.source_private
    m=imported.read(p/"split.json",65536)
    need(m["runId"]==packet["runId"]==a.run_id and m["baselineSha"]==packet["items"][0]["sha"]
         and [x["name"] for x in m["arms"]]==list(NAMES),"transfer_identity")
    for x in m["arms"]:
        name="split-"+x["name"]+".shader"
        need(sha(same.bounded(p/name,repair.SIZE))==x["sha"],"transfer_digest")
        need(not (a.private/name).exists(),"fresh_private_output")
        shutil.copyfile(p/name,a.private/name)
    need(not (a.private/"split.json").exists(),"fresh_private_output")
    shutil.copyfile(p/"split.json",a.private/"split.json")
    return dict(status="FIRE34_RASTER_SPLIT_TRANSFERRED",**FALSE)

def close(a,b):return abs(a-b)<=TOL
def frames(f,*,neutral=False,constant=False):
    need(type(f) is dict and set(f)=={"black","gray","repeat","control"},"frame_schema")
    for v in f.values():
        need(type(v) is list and len(v)==4096 and all(type(x) in (int,float) and math.isfinite(x) for x in v),"frame_shape")
    black,gray,repeat,control=(f[k] for k in ("black","gray","repeat","control"))
    need(all(close(a,b) for a,b in zip(black,repeat)),"repeat_drift")
    need(all(close(control[i],.375) for i in range(3,4096,4)),"canary_mask")
    def changed(v,bg):
        return sum(any(not close(v[i+j],bg) for j in range(3)) for i in range(0,4096,4))
    canary=changed(control,0.)
    need(canary>0,"canary_zero")
    out=dict(rgb_black=changed(black,0.),rgb_gray=changed(gray,.5),canary_rgb=canary)
    if not neutral:
        need(all(close(v[i],.375) for v in (black,gray,repeat) for i in range(3,4096,4)),"original_rgb_mask")
        return out
    writes=nonzero_rgb=positive_alpha=constant_matches=0
    for i in range(0,4096,4):
        x,y=black[i:i+4],gray[i:i+4]
        untouched=all(close(a,b) for a,b in zip(x,(0.,0.,0.,.375))) and all(close(a,b) for a,b in zip(y,(.5,.5,.5,.375)))
        if untouched:continue
        # A neutral replacement pass should overwrite independently of clear color.
        need(all(close(a,b) for a,b in zip(x,y)),"neutral_background_dependency")
        writes+=1
        nonzero_rgb+=int(any(abs(q)>TOL for q in x[:3]))
        positive_alpha+=int(x[3]>TOL)
        constant_matches+=int(all(close(a,b) for a,b in zip(x,CONSTANT)))
    if constant:need(constant_matches==writes,"constant_color_drift")
    out.update(overwritten_rgba_pixels=writes,nonzero_rgb_pixels=nonzero_rgb,positive_alpha_pixels=positive_alpha,
               constant_rgba_matching_pixels=constant_matches if constant else 0)
    return out

def evaluate(arms):
    need(set(arms)=={"baseline","rollback",*NAMES},"arm_population")
    for name,v in arms.items():
        need(all(close(a,b) for a,b in zip(v["control"],arms["baseline"]["control"])),"canary_drift")
    for k in arms["baseline"]:
        need(all(close(a,b) for a,b in zip(arms["baseline"][k],arms["rollback"][k])),"rollback_drift")
    summary={name:frames(v,neutral=name.startswith("neutral_"),constant=name=="neutral_constant") for name,v in arms.items()}
    fixed=summary["fixed_constant"]["rgb_black"];neutral=summary["neutral_constant"]["overwritten_rgba_pixels"]
    raw=summary["neutral_original"]["overwritten_rgba_pixels"]
    if not neutral:classification="NO_RASTER_COVERAGE_WITH_NEUTRAL_CONSTANT"
    elif not fixed:classification="NEUTRAL_STATE_RECOVERS_CONSTANT_COVERAGE"
    elif not raw:classification="CONSTANT_RASTER_COVERAGE_BUT_ORIGINAL_FRAGMENT_NO_WRITE"
    elif not summary["neutral_original"]["positive_alpha_pixels"]:classification="ORIGINAL_FRAGMENT_WRITES_NO_POSITIVE_ALPHA"
    elif not summary["neutral_original"]["nonzero_rgb_pixels"]:classification="ORIGINAL_FRAGMENT_WRITES_NO_NONZERO_RGB"
    else:classification="ORIGINAL_FRAGMENT_RAW_RGB_AND_ALPHA_OBSERVED"
    return dict(arms=summary,classification=classification,rollback_pixel_parity=True,
                diagnostic_neutral_fragment_output_only=True)

def verify(a):
    q=imported.checked_receipt(a.private,a.run_id,a.exit_code)
    need(q["status"]==imported.STATUS,"baseline_import")
    m=imported.read(a.private/"split.json",65536)
    p=imported.read(a.private/"packet.json",65536)
    need(m["runId"]==p["runId"]==a.run_id and m["baselineSha"]==p["items"][0]["sha"]
         and [x["name"] for x in m["arms"]]==list(NAMES),"split_identity")
    hashes={x["name"]:x["sha"] for x in m["arms"]}
    for k,v in hashes.items():need(sha(same.bounded(a.private/("split-"+k+".shader"),repair.SIZE))==v,"split_digest")
    hashes.update(baseline=m["baselineSha"],rollback=m["baselineSha"])
    arms={}
    for name in ("baseline",*NAMES,"rollback"):
        q1=imported.read(a.private/("arm-"+name+".json"),2*1024*1024)
        need(q1.get("runId")==a.run_id and q1.get("arm")==name and q1.get("shaderSha")==hashes[name]
             and q1.get("referencesAndFilesVerified") is True,"arm_identity")
        arms[name]=q1["frames"]
    end=imported.read(a.private/"split-complete.json",65536)
    need(end==dict(runId=a.run_id,baselineRestored=True,allArmsVerified=True),"rollback_receipt")
    return dict(status=STATUS,phase="complete",**evaluate(arms),**{**FALSE,"original_material_binding_verified":True},
                gpu_alpha_texels=q["gpu_alpha_texels"],gpu_alpha_mismatches=q["gpu_alpha_mismatches"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","transfer","verify"))
    for k in ("original","manifest","source-private","private","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=1)
    a=p.parse_args()
    need(a.out is not None and not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and all(not a.out.resolve().is_relative_to(x.resolve()) for x in (a.private,a.source_private) if x is not None),"unsafe_report")
    try:q={"prepare":prepare,"transfer":transfer,"verify":verify}[a.mode](a)
    except Exception as e:
        known={"prior_semantic_repair","route_population","fragment_arms","fragment_bounds","constant_fragment_count",
               "non_fragment_drift","state_identity","unsupported_neutral_scope","state_only_change","keyword_switch",
               "state_program_drift","program_binary_drift","variant_size","transfer_identity","transfer_digest",
               "fresh_private_output","frame_schema","frame_shape","repeat_drift","canary_mask","canary_zero","original_rgb_mask",
               "neutral_background_dependency","constant_color_drift","arm_population","canary_drift","rollback_drift",
               "baseline_import","split_identity","split_digest","arm_identity","rollback_receipt"}
        q=dict(status="INCONCLUSIVE",phase=a.mode,failure_reason=str(e) if str(e) in known else "private_failure_"+type(e).__name__,**FALSE)
    a.out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(json.dumps(q,sort_keys=True))
    return 0 if q["status"] in (STATUS,STAGED,"FIRE34_RASTER_SPLIT_TRANSFERRED") else 2
if __name__=="__main__":raise SystemExit(main())
