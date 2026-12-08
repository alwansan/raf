// Authored-only ShaderLab MRT output calibration, no original module.
Shader "Hidden/GT/AttachmentCanary" {
 Properties { _GTValue("Authored vector", Vector) = (0,0,0,0) }
 SubShader {
  Pass {
   Cull Off ZWrite Off ZTest Always Blend Off ColorMask RGBA
   HLSLPROGRAM
   #pragma target 4.5
   #pragma only_renderers vulkan
   #pragma vertex vert
   #pragma fragment frag
   float4 _GTValue;
   float4 vert(uint id : SV_VertexID) : SV_POSITION {
       float2 p = id==0 ? float2(-1,-1) : (id==1 ? float2(3,-1) : float2(-1,3));
       return float4(p,0,1);
   }
   struct Out { float4 a : SV_Target0; float4 b : SV_Target1; };
   Out frag() {
       Out o; o.a=_GTValue; o.b=float4(.875,.625,.375,.125); return o;
   }
   ENDHLSL
  }
 }
 Fallback Off
}
