Shader "WM01/VertexDefault" {
 SubShader {
 Tags { "RenderType"="Opaque" "Queue"="Geometry" }
 Pass {
 Cull Off ZWrite On ZTest LEqual Blend Off
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #pragma target 4.5
 #pragma use_dxc
 #include "UnityCG.cginc"
 struct Input { float4 p:POSITION; float3 n:NORMAL; float4 t:TANGENT; float2 uv:TEXCOORD0; float2 uv1:TEXCOORD1; };
 struct Vary { float4 pos:SV_POSITION; nointerpolation float4 observed:TEXCOORD0; };
 Vary vert(Input v) {
   Vary o; o.pos=UnityObjectToClipPos(float4(v.p.xyz,1));
   float ok=all(v.n==float3(0,0,1))&&all(v.t==float4(0,1,0,-1))&&all(v.uv==float2(.25,.75))?1.0:-2.0;
   o.observed=float4(v.p.w,v.uv1,ok);return o;
 }
 float4 frag(Vary i):SV_Target {return i.observed;}
 ENDHLSL
 }
 }
 Fallback Off
}
