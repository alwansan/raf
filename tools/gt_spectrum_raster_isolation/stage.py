"""Runner-private one-pass diagnostic shaders; preserve exact source VS and state independently."""
import argparse,hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.gt_spectrum_private_stage_buffer_isolation import STAGE_BRANCH
from scripts.b49_shaderlab_pass_contract import pass_coverage

PASSES=(2,5)
ARMS=("authored_neutral","authored_source","source_neutral","source_source")
NEUTRAL="Cull Off\nZWrite Off\nZTest Always\nBlend Off\nColorMask RGBA"
AUTHORED_VS='''#include "UnityCG.cginc"
float4 main(float4 p:POSITION):SV_POSITION { return UnityObjectToClipPos(p); }'''
CONSTANT_FS="float4 main():SV_Target { return float4(1.5,0.5,-0.5,1.0); }"

def req(ok,reason):
    if not ok:raise ValueError(reason)

def generate(raw,states):
    matches=list(STAGE_BRANCH.finditer(raw))
    req(len(matches)==7 and pass_coverage(raw)["subshader_pass_counts"]==[7],"source_pass_count")
    req(set(states)==set(PASSES),"state_keys")
    first=raw.index("\nPass {")
    header=raw[:first]
    req(header.startswith('Shader "') and header.count("SubShader {")==1,"source_header")
    result={}
    for p in PASSES:
        state=states[p]
        req(state and len(state)<65536 and "\x00" not in state,"state_size")
        # Prove the independently serialized state bytes occur at this exact pass.
        start=raw.rfind("\nPass {",0,matches[p].start())
        pre=raw[start:matches[p].start()]
        req(pre.startswith("\nPass {\n"+state+"\nHLSLPROGRAM\n"),"state_not_exact_pass")
        vs=matches[p].group(2)
        req(vs.strip() and len(vs)<1048576,"vertex_size")
        for arm in ARMS:
            use_source_vs=arm.startswith("source_")
            use_source_state=arm.endswith("_source")
            shader_id="Hidden/GT/PrivateRaster/"+str(p)+"/"+arm
            prefix,n=re.subn(r'^Shader "[^"\n]+" \{','Shader "'+shader_id+'" {',header,count=1)
            req(n==1,"shader_header")
            text=(prefix+"\nPass {\n"+(state if use_source_state else NEUTRAL)+
                  "\nHLSLPROGRAM\n#pragma target 5.0\n#pragma vertex main\n#pragma fragment main\n"+
                  "#if defined(SHADER_STAGE_VERTEX)\n"+(vs if use_source_vs else AUTHORED_VS)+
                  "\n#elif defined(SHADER_STAGE_FRAGMENT)\n"+CONSTANT_FS+
                  "\n#else\n#error Unsupported_stage\n#endif\nENDHLSL\n}\n}\nFallback Off\n}\n")
            req(pass_coverage(text)["subshader_pass_counts"]==[1],"diagnostic_pass_count")
            result[p,arm]=text
    return result

def main():
    a=argparse.ArgumentParser();a.add_argument("--project",type=Path,required=True)
    a.add_argument("--states",type=Path,required=True);a.add_argument("--out",type=Path,required=True);a=a.parse_args()
    source=a.project/"Assets/GTPrivateSpectrum.shader"
    req(source.is_file() and not source.is_symlink() and source.stat().st_size<16*1024*1024,"private_source")
    states={p:(a.states/f"source-pass-{p:02d}.state.txt").read_text() for p in PASSES}
    output=generate(source.read_text(),states)
    for (p,arm),text in output.items():
        path=a.project/"Assets"/f"Raster-{p}-{arm}.shader"
        with path.open("x") as f:f.write(text)
    data={"status":"PRIVATE_RASTER_DIAGNOSTICS_STAGED","shader_count":len(output),
          "source_vertex_retained_arms":4,"source_render_state_retained_arms":4,
          "constant_fragment_all_arms":True,"original_fragment_executed":False,
          "candidate_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
          "private_diagnostics_sha256":{str(p)+"-"+arm:hashlib.sha256(text.encode()).hexdigest() for (p,arm),text in output.items()},
          "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(data,sort_keys=True)+"\n")
    print("GT_RASTER_STAGE_SAFE",json.dumps(data,sort_keys=True))
if __name__=="__main__":main()
