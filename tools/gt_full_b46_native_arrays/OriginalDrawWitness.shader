// Authored geometry and depth visibility controls, not the original shader.
Shader "Hidden/GT/OriginalDrawWitness" {
 SubShader {
  Pass {
   Cull Off ZWrite On ZTest LEqual
   HLSLPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma only_renderers vulkan
   #include "UnityCG.cginc"
   float4 vert(float4 v:POSITION):SV_POSITION{return UnityObjectToClipPos(v);}
   float4 frag():SV_Target{return float4(.75,.125,.875,1);}
   ENDHLSL
  }
  Pass {
   Cull Off ZWrite Off ZTest Equal
   HLSLPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma only_renderers vulkan
   #include "UnityCG.cginc"
   float4 vert(float4 v:POSITION):SV_POSITION{return UnityObjectToClipPos(v);}
   float4 frag():SV_Target{return float4(.875,.75,.125,1);}
   ENDHLSL
  }
 }
}
