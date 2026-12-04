Shader "WM01/AuthoredRasterSurrogate" {
 Properties {
  _MainTex ("Authored native blocks", 2D) = "white" {}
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
  sampler2D _MainTex;
  float4 _MainTex_ST;
  struct App { float4 vertex:POSITION; float2 uv:TEXCOORD0; };
  struct Varying { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; };
  Varying vert(App v) { Varying o; o.pos=UnityObjectToClipPos(v.vertex); o.uv=TRANSFORM_TEX(v.uv,_MainTex); return o; }
  fixed4 frag(Varying i):SV_Target { return tex2D(_MainTex,i.uv); }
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
