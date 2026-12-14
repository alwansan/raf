#!/usr/bin/env python3
"""Private software Vulkan numeric binding readback on source-declaration diagnostic clones.
Original shader bodies are NOT executed by this probe; original candidate files and raw metadata
persistence are independently reverified. No original runtime or in-game claim."""
import argparse,contextlib,json,re,struct
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_metadata_persistence as meta
BASE,need,sha,dump=meta.BASE,meta.need,meta.sha,meta.dump
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20NumericUniformProbe.cs")
PROOF=BASE/"p05-rank18-rank20-metadata-persistence-actual-49331328350.json"
BLOCKED=BASE/"p05-rank18-rank20-numeric-uniform-phase-diagnostic-blocked-49336240859.json"
def previous():
    meta.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49331328350 and r["head"]=="24e7c54fd9565d930a41db920e4a299ec6d489b7"
         and r["job"]==151800995909 and r["conclusion"]=="success" and r["actual_observed"]
         and r["metadata_persistence_gate_pass"] and r["raw_persistence_gate_pass"] and not r["strict_material_gate_pass"]
         and r["cleanup_pass"] and r["independent_aggregate_pass"] and r["artifact_api_and_upload_log_digest_agree"]
         and q["admitted_source_metadata_persistence_verified"] and q["metadata_fields_yaml_exact"]==10
         and q["saved_numeric_binary32_lanes"]==65 and q["authored_reference_getters_verified"]
         and not q["strict_source_numeric_api_exact"] and not q["source_shader_uniform_execution_verified"],"metadata_receipt")
    b=json.loads(BLOCKED.read_text());v=b["editor_phase"];u=v["uniform_rows"]
    need(b["run"]==49336240859 and b["head"]=="8e7ddbe96227c3b54240fa82ce497e27e82c0886"
         and b["job"]==151818738511 and b["conclusion"]=="failure" and b["actual_observed"]
         and b["source_stage_pass"] and b["cleanup_pass"] and b["editor_evidence_step_pass"]
         and b["artifact_api_and_upload_log_digest_agree"] and not b["uniform_probe_gate_pass"]
         and v["phase"]==6519 and len(u)==2 and u[0]["rank"]==18 and u[0]["completed_properties"]==4
         and u[0]["readback_counts"]==dict(lanes=10,source_exact=7,getter_exact=7,reference_exact=10,candidate_repeat_exact=10,reference_repeat_exact=10)
         and u[1]["rank"]==20 and u[1]["sourceFloatFlagged"]==1 and u[1]["sourceFloatFlagsOr"]==1
         and u[1]["currentProperty"]==1 and not u[1]["referenceInputsExact"] and u[1]["completed_properties"]==0,"prior_uniform_blocked")
    return r
def property_block(text):
    m=re.search(r"\bProperties\s*\{",text);need(m is not None,"property_block")
    start=m.start();i=m.end();depth=1;quote=False;escape=False
    while i<len(text):
        c=text[i]
        if quote:
            if escape:escape=False
            elif c=="\\":escape=True
            elif c=='"':quote=False
        elif c=='"':quote=True
        elif text.startswith("//",i):
            j=text.find("\n",i);need(j>=0,"property_comment");i=j
        elif text.startswith("/*",i):
            j=text.find("*/",i+2);need(j>=0,"property_comment");i=j+1
        elif c=="{":depth+=1
        elif c=="}":
            depth-=1
            if depth==0:return text[start:i+1]
        i+=1
    raise ValueError("property_block_end")
def source_hidden_prefix(block,name):
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",name) is not None,"property_identifier")
    lines=re.findall(r"^[ \t]*((?:\[[^\]\r\n]+\][ \t]*)*)"+re.escape(name)+r"[ \t]*\(",block,re.M)
    need(len(lines)==1,"property_declaration_line")
    attrs=re.findall(r"\[([^\]\r\n]+)\]",lines[0])
    need(attrs.count("HideInInspector")<=1,"duplicate_hidden_flag")
    return "[HideInInspector] " if "HideInInspector" in attrs else ""
def pass_code(name=None,kind=None):
    if name is None:decl="";value="float4(0.25,-0.5,1.25,1.0)"
    else:
        need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",name) is not None,"property_identifier")
        decl=("float4 " if kind=="color" else "float ")+name+";"
        value=name if kind=="color" else "float4("+name+",-0.5,1.25,1.0)"
    return "\n Pass { Cull Off ZWrite Off ZTest Always Blend Off\n CGPROGRAM\n #pragma target 4.5\n #pragma vertex vert_img\n #pragma fragment frag\n #include \"UnityCG.cginc\"\n "+decl+"\n float4 frag(v2f_img i):SV_Target { return "+value+"; }\n ENDCG\n }\n"
def make_shaders(root,n):
    rank=n["rank"];need(rank in (18,20),"rank")
    src=(root/("Assets/GTSourceRank%d.shader"%rank)).read_text()
    block=property_block(src)
    items=[(s["name"],k) for key,k in (("colors","color"),("floats","float")) for s in n[key]]
    need(len(items)==(4 if rank==18 else 8) and len({x[0] for x in items})==len(items),"declared_population")
    props=[];passes=[pass_code()];refs=[pass_code()]
    for i,(name,kind) in enumerate(items):
        passes.append(pass_code(name,kind));rn="_GTRef%d"%i
        prefix=source_hidden_prefix(block,name)
        need(not prefix or kind=="float","unsupported_hidden_color")
        props.append(prefix+rn+' ("Reference", '+("Color) = (0,0,0,1)" if kind=="color" else "Float) = 0"))
        refs.append(pass_code(rn,kind))
    def shader(name,p,ps):return ('Shader "Hidden/'+name+'"\n{\n'+p+'\n SubShader {'+"".join(ps)+'\n }\n}\n').encode()
    return {
      "Assets/GTUniformCandidate%d.shader"%rank:shader("GTUniformCandidate%d"%rank,block,passes),
      "Assets/GTUniformReference%d.shader"%rank:shader("GTUniformReference%d"%rank,"Properties {\n"+"\n".join(props)+"\n}",refs)}
def shader_files(root):
    cfg=json.loads((root/"GTPrivate/numeric-input.json").read_text());files={}
    for n in cfg["materials"]:
        for path,data in make_shaders(root,n).items():
            need(path not in files,"shader_collision");files[path]=data
    need(len(files)==4,"shader_population");return files
def stage(a):
    r=previous()
    with patch.object(meta,"EDITOR",EDITOR):q=meta.stage(a)
    need(q==r["source_stage"],"metadata_stage_replay")
    files=shader_files(a.project)
    for path,data in files.items():
        with (a.project/path).open("xb") as f:f.write(data)
    dump(a.project/"GTPrivate/uniform-input-state.json",{k:sha(v) for k,v in files.items()})
    q.update(status="STAGED_P05_RANK18_RANK20_NUMERIC_UNIFORM_PROBE",prior_metadata_persistence_run=49331328350,
             diagnostic_shader_count=4,declared_probe_properties=12,declared_probe_lanes=21,
             original_shader_body_execution_claim=False)
    return q
def word(v):return struct.unpack("<i",struct.pack("<f",v))[0]
PADDING=[word(-.5),word(1.25),word(1)]
def classify(row,n,w):
    need(row["ordinal"]==n["ordinal"] and row["rank"]==n["rank"]
         and all(row[k] is True for k in ("declarationExact","cloneStoredExact","originalUnchanged","controlExact")),"uniform_editor")
    items=[(x["bits"],y["candidateColor"],4) for x,y in zip(n["colors"],w["colors"],strict=True)]
    items += [(x["bits"],[v],1) for x,v in zip(n["floats"],w["floatBits"],strict=True)]
    need(row["passCount"]==len(items)+1 and len(row["reads"])==len(items),"uniform_population")
    counts=dict(declared_lanes=0,source_bits_exact=0,source_getter_bits_exact=0,authored_reference_bits_exact=0,repeated_bits_exact=0,padding_lanes_exact=0)
    for i,(x,(source,getter,width)) in enumerate(zip(row["reads"],items,strict=True)):
        need(x["ordinal"]==i and set(x)=={"ordinal","candidate","repeatCandidate","reference","repeatReference"},"uniform_read_order")
        for k in ("candidate","repeatCandidate","reference","repeatReference"):
            need(type(x[k]) is list and len(x[k])==4 and all(type(b) is int and -2**31<=b<2**31 for b in x[k]),"uniform_words")
        a,b=x["candidate"],x["reference"]
        need(a==x["repeatCandidate"] and b==x["repeatReference"],"uniform_repeat")
        if width==1:
            need(a[1:]==b[1:]==PADDING,"uniform_padding");counts["padding_lanes_exact"]+=3
        for j in range(width):
            counts["declared_lanes"]+=1
            counts["source_bits_exact"]+=int(a[j]==source[j])
            counts["source_getter_bits_exact"]+=int(a[j]==getter[j])
            counts["authored_reference_bits_exact"]+=int(a[j]==b[j])
            counts["repeated_bits_exact"]+=1
    return counts
def verify(a):
    r=previous()
    with patch.object(meta,"EDITOR",EDITOR):q=meta.verify(a)
    need(q==r["observed"],"metadata_result_replay")
    p=a.project/"GTPrivate";files=shader_files(a.project)
    state=json.loads((p/"uniform-input-state.json").read_text())
    need(state=={k:sha(v) for k,v in files.items()} and all((a.project/k).read_bytes()==v for k,v in files.items()),"uniform_shader_drift")
    cfg=json.loads((p/"numeric-input.json").read_text());v=json.loads((p/"result.json").read_text())
    need(v["runId"]==cfg["runId"]==a.run_id and v["uniformProbeComplete"] is True and v["softwareVulkanFloatTarget"] is True,"uniform_receipt")
    for row,n,w,u in zip(q["rows"],cfg["materials"],v["materials"],v["uniformRows"],strict=True):
        row["numeric_uniform_probe"]=classify(u,n,w["rawAfter"])
    sums={k:sum(row["numeric_uniform_probe"][k] for row in q["rows"]) for k in q["rows"][0]["numeric_uniform_probe"]}
    need(sums["declared_lanes"]==sums["repeated_bits_exact"]==21 and sums["padding_lanes_exact"]==27,"uniform_counts")
    q.update(status="OBSERVED_P05_RANK18_RANK20_NUMERIC_UNIFORM_PROBE",prior_metadata_persistence_run=49331328350,
             diagnostic_shader_count=4,exact_source_declaration_clone=True,software_vulkan_float_readback=True,
             diagnostic_clone_uniform_counts=sums,diagnostic_reference_uniform_match=sums["authored_reference_bits_exact"]==21,
             diagnostic_clone_only=True,original_shader_body_executed=False,source_shader_uniform_execution_verified=False,
             source_variant_execution_verified=False,original_material_binding_verified=False,device=False,game=False,production=False,XAPK=False)
    return q
def selftest():
    previous();meta.selftest();need(EDITOR.is_file(),"editor")
    need(property_block('Shader "X" { Properties { _T ("}", 2D) = "white" {} /* } */ } SubShader {} }')=='Properties { _T ("}", 2D) = "white" {} /* } */ }',"property_fixture")
    block='Properties {\n [HideInInspector] [Toggle] _F ("F", Float) = 0\n _G ("G", Range(0,1)) = 1\n}'
    need(source_hidden_prefix(block,"_F")=="[HideInInspector] " and source_hidden_prefix(block,"_G")=="","hidden_flag_fixture")
    for name in ("_Missing","_"):
        try:source_hidden_prefix(block,name)
        except ValueError:pass
        else:raise AssertionError("absent declaration accepted")
    n=dict(ordinal=0,rank=18,colors=[],floats=[dict(bits=[word(2)])]);w=dict(colors=[],floatBits=[word(2)])
    a=[word(2)]+PADDING
    row=dict(ordinal=0,rank=18,passCount=2,declarationExact=True,cloneStoredExact=True,originalUnchanged=True,controlExact=True,
             reads=[dict(ordinal=0,candidate=a,repeatCandidate=a,reference=a,repeatReference=a)])
    need(classify(row,n,w)["authored_reference_bits_exact"]==1,"uniform_fixture")
    row["reads"][0]["repeatReference"]=[word(3)]+PADDING
    try:classify(row,n,w)
    except ValueError:pass
    else:raise AssertionError("repeat mutation accepted")
    print("GT_P05_RANK18_RANK20_NUMERIC_UNIFORM_PROBE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_NUMERIC_UNIFORM_PROBE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"metadata_receipt","property_block","property_block_end","property_comment","property_identifier","rank","declared_population","shader_collision","shader_population","metadata_stage_replay","metadata_result_replay","uniform_editor","uniform_population","uniform_read_order","uniform_words","uniform_repeat","uniform_padding","uniform_shader_drift","uniform_receipt","uniform_counts","paths"}
        print("GT_P05_RANK18_RANK20_NUMERIC_UNIFORM_PROBE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
