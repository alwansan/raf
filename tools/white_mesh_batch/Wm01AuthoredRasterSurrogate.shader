Shader "WM01/AuthoredRasterSurrogate" {
 Properties {
  _DiagnosticColor ("Diagnostic binary color", Vector) = (1,1,1,1)
  _Pad0 ("Unused 0", Float) = 0
  _Pad1 ("Unused 1", Float) = 0
  _Pad2 ("Unused 2", Float) = 0
  _Pad3 ("Unused 3", Float) = 0
  _Pad4 ("Unused 4", Float) = 0
  _Pad5 ("Unused 5", Float) = 0
  _Pad6 ("Unused 6", Float) = 0
  _Pad7 ("Unused 7", Float) = 0
  _Pad8 ("Unused 8", Float) = 0
  _Pad9 ("Unused 9", Float) = 0
  _Pad10 ("Unused 10", Float) = 0
  _Pad11 ("Unused 11", Float) = 0
  _Pad12 ("Unused 12", Float) = 0
  _Pad13 ("Unused 13", Float) = 0
  _Pad14 ("Unused 14", Float) = 0
 }
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  CGINCLUDE
  #include "UnityCG.cginc"
  float4 _DiagnosticColor;
  float4 vert(float4 vertex:POSITION):SV_POSITION { return UnityObjectToClipPos(vertex); }
  fixed4 frag():SV_Target { return _DiagnosticColor; }
  ENDCG
  Pass {
   Name "CONTROL0"
   Tags { "LightMode"="Always" }
   Cull Off ZWrite On ZTest LEqual Blend Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma target 3.0
   ENDCG
  }
  Pass {
   Name "CONTROL1"
   Tags { "LightMode"="Always" }
   Cull Off ZWrite On ZTest LEqual Blend Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma target 3.0
   ENDCG
  }
  Pass {
   Name "CONTROL2"
   Tags { "LightMode"="Always" }
   Cull Off ZWrite On ZTest LEqual Blend Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma target 3.0
   ENDCG
  }
  Pass {
   Name "CONTROL3"
   Tags { "LightMode"="Always" }
   Cull Off ZWrite On ZTest LEqual Blend Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma target 3.0
   ENDCG
  }
 }
 Fallback Off
}
