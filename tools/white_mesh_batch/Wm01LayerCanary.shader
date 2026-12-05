Shader "Hidden/WM01/LayerCanary" {
 SubShader { Pass {
  Cull Off ZWrite Off ZTest Always Blend Off
  HLSLPROGRAM
  #pragma target 4.5
  #pragma only_renderers vulkan
  #pragma vertex vs
  #pragma fragment fs
  #pragma multi_compile_local __ WM01_BLUE
  float4 vs(float3 p:POSITION):SV_POSITION {return float4(p,1);}
  float4 fs():SV_Target {
  #if defined(WM01_BLUE)
    return float4(0,0,1,1);
  #else
    return float4(1,0,0,1);
  #endif
  }
  ENDHLSL
 } }
}
