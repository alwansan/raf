Shader "Hidden/GT/AuthoredSpectrumBlitFloat" {
 Properties { _MainTex ("Authored source", 2D) = "black" {} }
 SubShader {
 Cull Off ZWrite Off ZTest Always Blend Off
 CGINCLUDE
 #include "UnityCG.cginc"
 sampler2D _MainTex;
 float4 copySample(v2f_img i):SV_Target { return tex2D(_MainTex,i.uv); }
 float4 passTwo(v2f_img i):SV_Target { return tex2D(_MainTex,i.uv).gbar; }
 float4 passFive(v2f_img i):SV_Target { return tex2D(_MainTex,i.uv).brga; }
 float4 unused(v2f_img i):SV_Target { return float4(10,20,30,40); }
 ENDCG
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment copySample
 ENDCG
 }
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment unused
 ENDCG
 }
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment passTwo
 ENDCG
 }
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment unused
 ENDCG
 }
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment unused
 ENDCG
 }
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment passFive
 ENDCG
 }
 Pass {
 CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment unused
 ENDCG
 }
 }
 Fallback Off
}
