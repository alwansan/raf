Shader "Hidden/GTParticleDepthWitness" {
SubShader { Pass {
 Cull Off ZWrite Off ZTest Always Blend Off ColorMask RGBA
 CGPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment frag
 #include "UnityCG.cginc"
 UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
 float4 vert(float4 p:POSITION):SV_POSITION { return UnityObjectToClipPos(p); }
 float4 frag(float4 p:SV_POSITION):SV_Target {
   float d=SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture,p.xy/_ScreenParams.xy);
   return float4(d,.375,.625,1);
 }
 ENDCG
} }
Fallback Off
}
