// Authored test shader, not a replacement for a game shader.
Shader "Hidden/GT/RendererInterpolationCanary" {
 Properties {
  _GTColor ("CPU candidate", Vector) = (0,0,0,0)
  _GTA ("Endpoint A", Vector) = (0,0,0,0)
  _GTB ("Endpoint B", Vector) = (0,0,0,0)
  _GTT ("Weight", Float) = 0
  _GTMode ("GPU arithmetic mode", Float) = 0
 }
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  Pass {
   Tags { "LightMode"="ForwardBase" }
   Cull Off ZWrite On ZTest LEqual Blend Off
   HLSLPROGRAM
   #pragma target 3.5
   #pragma vertex vert
   #pragma fragment frag
   #include "UnityCG.cginc"
   float4 _GTColor, _GTA, _GTB;
   float _GTT, _GTMode;
   struct App { float4 vertex : POSITION; };
   struct Varying { float4 pos : SV_POSITION; };
   Varying vert(App v) { Varying o; o.pos=UnityObjectToClipPos(v.vertex); return o; }
   float4 frag(Varying v) : SV_Target {
    if (_GTMode < 0.5) return _GTColor;
    float t = clamp(_GTT,0.0,1.0);
    return _GTA + (_GTB - _GTA)*t;
   }
   ENDHLSL
  }
 }
 Fallback Off
}
