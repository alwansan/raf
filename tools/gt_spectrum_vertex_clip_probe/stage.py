"""Private source vertex position probe; no game data or original symbol names in safe output."""
import argparse,hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.gt_spectrum_private_stage_buffer_isolation import STAGE_BRANCH
from scripts.b49_shaderlab_pass_contract import pass_coverage
PASSES=(2,5)
FIELD=re.compile(r"(?m)^\s*(?:(?:nointerpolation|linear|centroid|noperspective|sample)\s+)?(float[1-4]?|int[1-4]?|uint[1-4]?)\s+(\w+)\s*:\s*(\w+)\s*;")
ENTRY=re.compile(r"\bSPIRV_Cross_Output\s+main\s*\(\s*SPIRV_Cross_Input\s+(\w+)\s*\)")
BUFFER=re.compile(r"\bcbuffer\s+(\w+)\s*:\s*register\s*\(\s*b(\d+)\s*\)\s*\{([^{}]+)\}\s*;?",re.S)
BANK=re.compile(r"\s*float4\s+(\w+)\s*\[\s*(\d+)\s*\]\s*:\s*packoffset\s*\(\s*c(\d+)\s*\)\s*;")
NEUTRAL="Cull Off\nZWrite Off\nZTest Always\nBlend Off\nColorMask RGBA"
def req(ok,why):
    if not ok:raise ValueError(why)
def fields(text,name):
    m=re.search(r"\bstruct\s+"+name+r"\s*\{([^{}]+)\}\s*;",text,re.S)
    req(m is not None,"source_struct")
    rows=FIELD.findall(m.group(1))
    req(rows and not FIELD.sub("",m.group(1)).strip(),"source_struct_fields")
    return rows
def parse(vs):
    inp=fields(vs,"SPIRV_Cross_Input")
    out=fields(vs,"SPIRV_Cross_Output")
    pos=[name for typ,name,sem in out if typ=="float4" and sem.lower()=="sv_position"]
    req(len(pos)==1,"position_output")
    renamed,n=ENTRY.subn(r"SPIRV_Cross_Output GTSourceMain(SPIRV_Cross_Input \1)",vs)
    req(n==1,"source_entry")
    buffers=[]
    for m in BUFFER.finditer(vs):
        name,reg,body=m.groups()
        members=list(BANK.finditer(body))
        req(members and not BANK.sub("",body).strip(),"unsupported_source_cbuffer_layout")
        rows=[{"name":x.group(1),"count":int(x.group(2)),"offset":int(x.group(3))} for x in members]
        used=set()
        for x in rows:
            slots=set(range(x["offset"],x["offset"]+x["count"]))
            req(0<x["count"]<=64 and not slots&used,"buffer_bounds_overlap")
            used|=slots
        count=max(used)+1
        req(count<=64 and len(buffers)<8,"buffer_limit")
        buffers.append({"name":name,"register":int(reg),"count":count,"members":rows})
    req(len(buffers)==len(re.findall(r"\bcbuffer\s+",vs)) and len({x["name"] for x in buffers})==len(buffers),"buffer_parse")
    req(len(buffers)>0,"no_source_cbuffers")
    return inp,pos[0],renamed,buffers
def wrapper(vs,selector=None):
    inp,pos,renamed,buffers=parse(vs)
    assigns=[]
    for typ,name,sem in inp:
        req(sem.lower().startswith(("texcoord","position","color","normal","tangent")),"unsupported_source_input_semantic")
        width=int(typ[-1]) if typ[-1].isdigit() else 1
        swizzle="xyzw"[:width]
        assigns.append("    src."+name+" = ("+typ+")GTProbeInput."+swizzle+";")
    if selector is None:
        result="\n".join(["SPIRV_Cross_Input src = (SPIRV_Cross_Input)0;",*assigns,
            "SPIRV_Cross_Output source_result = GTSourceMain(src);","o.value = source_result."+pos+";"])
    else:
        b,m,slot=selector
        result="o.value = "+buffers[b]["members"][m]["name"]+"["+str(slot)+"];"
    return renamed+'''
#include "UnityCG.cginc"
float4 GTProbeInput;
struct GTProbeOut { float4 position:SV_POSITION; nointerpolation float4 value:TEXCOORD0; };
GTProbeOut GTProbeMain(float4 p:POSITION) {
    GTProbeOut o;
    o.position=UnityObjectToClipPos(p);
'''+result+"\nreturn o;\n}\n",buffers
def shader(name,vertex):
    return '''Shader "Hidden/GT/Clip/'''+name+'''" {
SubShader {
Pass {
'''+NEUTRAL+'''
HLSLPROGRAM
#pragma target 5.0
#pragma vertex GTProbeMain
#pragma fragment main
#if defined(SHADER_STAGE_VERTEX)
'''+vertex+'''
#elif defined(SHADER_STAGE_FRAGMENT)
float4 main(nointerpolation float4 value:TEXCOORD0):SV_Target { return value; }
#else
#error Unsupported_stage
#endif
ENDHLSL
}
}
Fallback Off
}
'''
def main():
    a=argparse.ArgumentParser();a.add_argument("--project",type=Path,required=True);a.add_argument("--states",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True);a=a.parse_args()
    source=a.project/"Assets/GTPrivateSpectrum.shader"
    raw=source.read_text();branches=list(STAGE_BRANCH.finditer(raw))
    req(len(branches)==7 and pass_coverage(raw)["subshader_pass_counts"]==[7],"source_topology")
    rows=[]
    for p in PASSES:
        vs=branches[p].group(2)
        v,buffers=wrapper(vs)
        specs=[]
        for b,buffer in enumerate(buffers):
            # Every declared vector slot gets its own independent shader-side readback.
            for m,member in enumerate(buffer["members"]):
                for slot in range(member["count"]):
                    name=f"{p}-bank-{b}-{m}-{slot}"
                    text=shader(name,wrapper(vs,(b,m,slot))[0])
                    (a.project/"Assets"/f"Clip-{name}.shader").write_text(text)
                    specs.append({"shader":f"Assets/Clip-{name}.shader","bank":b,"offset":member["offset"]+slot})
        req(len(specs)<=128,"probe_count")
        name=f"{p}-position"
        (a.project/"Assets"/f"Clip-{name}.shader").write_text(shader(name,v))
        inp,pos,_,_=parse(vs)
        rows.append({"pass":p,"shader":f"Assets/Clip-{name}.shader","buffers":buffers,"witnesses":specs,
            "input_field_count":len(inp)})
    # Only the runner-local project receives source names and layouts.
    (a.project/"GTClipPrivate.json").write_text(json.dumps({"passes":rows}))
    data={"status":"PRIVATE_VERTEX_CLIP_PROBE_STAGED","source_candidate_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
          "passes":[{"pass":r["pass"],"input_field_count":r["input_field_count"],"bank_vector_counts":[b["count"] for b in r["buffers"]],
                     "witness_slots":len(r["witnesses"])} for r in rows],"source_body_retained":True,
          "source_names_published":False,"authored_clip_raster_wrapper":True,"original_game_runtime_verified":False}
    a.out.write_text(json.dumps(data,sort_keys=True)+"\n")
    print("GT_CLIP_STAGE_SAFE",json.dumps(data,sort_keys=True))
if __name__=="__main__":main()
