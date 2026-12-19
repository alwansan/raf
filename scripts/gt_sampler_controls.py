"""Use Unity itself to identify packed sampler states; no game assets needed."""
import json
import sys
from pathlib import Path
import UnityPy

ROOT=Path("WaterProbe")
FILTERS={84:"Point",85:"Linear"}
SOURCE="""Shader "Control/FILTER" {
Properties { _Input ("Input", 2D) = "white" {} }
SubShader { Pass {
HLSLPROGRAM
#pragma target 5.0
#pragma vertex vert
#pragma fragment frag
Texture2D<float4> _Input;
SamplerState sampler_FILTER_Clamp;
float4 vert(float4 v:POSITION):SV_POSITION {return v;}
float4 frag(float4 p:SV_POSITION):SV_Target {return _Input.Sample(sampler_FILTER_Clamp,p.xy);}
ENDHLSL
} }
}
"""


def stage():
    rows=[]
    for packed,name in FILTERS.items():
        path="Assets/control%d.shader"%packed
        (ROOT/path).write_text(SOURCE.replace("FILTER",name))
        rows.append(dict(path=path,name="Control/"+name,id=packed,passes=1,properties=1))
    (ROOT/"request.json").write_text(json.dumps(dict(rows=rows)))


def verify():
    for packed,name in FILTERS.items():
        tree,=[o.read_typetree() for o in UnityPy.load(str(ROOT/"private"/("water%d"%packed))).objects
               if o.type.name=="Shader"]
        parsed=tree["m_ParsedForm"]
        if list(tree["platforms"])!=[18] or parsed["m_Name"]!="Control/"+name:
            raise ValueError("sampler_control_identity")
        ps,=parsed["m_SubShaders"][0]["m_Passes"]
        values={s["sampler"] for stage in ("progVertex","progFragment")
                for s in ps[stage]["m_CommonParameters"]["m_Samplers"]}
        print("ANDROID_SAMPLER_CONTROL",name,"Clamp",sorted(values),flush=True)
        if values!={packed}: raise ValueError("inline_sampler_state_not_proven")


if __name__=="__main__":
    {"stage":stage,"verify":verify}[sys.argv[1]]()
