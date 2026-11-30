Shader "Hidden/GT/Fire34ImportControl" {
SubShader { Pass { Cull Off ZWrite Off ZTest Always ColorMask RGB Blend Off
CGPROGRAM
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
struct app { float4 vertex:POSITION; };
float4 vert(app v):SV_POSITION {return UnityObjectToClipPos(v.vertex);}
float4 frag():SV_Target {return float4(.8,.2,.4,.9);}
ENDCG
} } }
