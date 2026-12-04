Shader "WM01/AuthoredMeshDraw" {
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  Pass {
   Cull Off ZWrite On ZTest LEqual Blend Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma target 3.0
   #include "UnityCG.cginc"
   struct Input { float4 vertex : POSITION; float2 uv : TEXCOORD0; };
   struct Varying { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
   Varying vert(Input v) { Varying o; o.pos=UnityObjectToClipPos(v.vertex); o.uv=v.uv; return o; }
   fixed4 frag(Varying i) : SV_Target {
     // Binary channels avoid gamma/quantization ambiguity.
     float x=step(0.5,i.uv.x), y=step(0.5,i.uv.y);
     return fixed4(1-x,x, y,1);
   }
   ENDCG
  }
 }
 Fallback Off
}
