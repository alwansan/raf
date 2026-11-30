Shader "Hidden/GT/AuthoredMrtControl" {
 SubShader {
 Cull Off ZWrite Off ZTest Always Blend Off ColorMask RGBA
 HLSLINCLUDE
 struct In { float4 pos:POSITION; };
 float4 vert(In v):SV_Position { return v.pos; }
 struct Two { float4 a:SV_Target0; float4 b:SV_Target1; };
 struct Three { float4 a:SV_Target0; float4 b:SV_Target1; float4 c:SV_Target2; };
 Two fragTwo() { Two o; o.a=float4(.25,-.5,1.5,2); o.b=float4(3,.75,-1,.125); return o; }
 Three fragThree() { Three o; o.a=float4(.25,-.5,1.5,2); o.b=float4(3,.75,-1,.125); o.c=float4(-2,4,.5,-.25); return o; }
 ENDHLSL
 Pass {
 HLSLPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment fragTwo
 ENDHLSL
 }
 Pass {
 HLSLPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment fragThree
 ENDHLSL
 }
 }
 Fallback Off
}
