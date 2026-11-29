Shader "Hidden/GTParticleDepthOccluder" {
SubShader {
 Tags { "RenderType"="Opaque" "Queue"="Geometry" }
 Pass {
  Cull Off ZWrite On ZTest LEqual Blend Off
  CGPROGRAM
  #pragma vertex vert
  #pragma fragment frag
  #include "UnityCG.cginc"
  float4 vert(float4 p:POSITION):SV_POSITION { return UnityObjectToClipPos(p); }
  float4 frag():SV_Target { return float4(.125,.25,.5,1); }
  ENDCG
 }
 Pass {
  Tags { "LightMode"="ShadowCaster" }
  Cull Off ZWrite On ZTest LEqual
  CGPROGRAM
  #pragma vertex vert
  #pragma fragment frag
  #include "UnityCG.cginc"
  float4 vert(float4 p:POSITION):SV_POSITION { return UnityObjectToClipPos(p); }
  float4 frag():SV_Target { return 0; }
  ENDCG
 }
}
Fallback Off
}
