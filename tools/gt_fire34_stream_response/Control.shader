Shader "Hidden/GT/Fire34StreamResponseControl" {
SubShader {
Pass { Cull Off ZWrite Off ZTest Always ColorMask RGB Blend Off
CGPROGRAM
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
struct app { float4 vertex:POSITION; };
float4 vert(app v):SV_POSITION {return UnityObjectToClipPos(v.vertex);}
float4 frag():SV_Target {return float4(.8,.2,.4,.9);}
ENDCG
}
Pass { Cull Off ZWrite Off ZTest Always ColorMask RGBA Blend Off
CGPROGRAM
#pragma target 3.0
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
struct app {float4 vertex:POSITION;float2 uv:TEXCOORD0;float4 color:COLOR;};
struct v2f {float4 position:SV_POSITION;float4 data:TEXCOORD0;};
v2f vert(app v){v2f o;o.position=UnityObjectToClipPos(v.vertex);o.data=float4(v.uv,v.color.rg);return o;}
float4 frag(v2f i):SV_Target{return i.data;}
ENDCG
}
Pass { Cull Off ZWrite Off ZTest Always ColorMask RGBA Blend Off
CGPROGRAM
#pragma target 3.0
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
struct app {float4 vertex:POSITION;float4 color:COLOR;};
struct v2f {float4 position:SV_POSITION;float4 data:TEXCOORD0;};
v2f vert(app v){v2f o;o.position=UnityObjectToClipPos(v.vertex);o.data=float4(v.color.ba,.625,.25);return o;}
float4 frag(v2f i):SV_Target{return i.data;}
ENDCG
}
} }
