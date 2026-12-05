// Authored source-free forward camera route marker. No game asset.
Shader "Hidden/GT/ForwardBaseCameraKeywordCanary" {
 Properties { _GTReference ("Authored mask reference", Vector) = (0,0,0,0) }
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  Pass {
   Tags { "LightMode"="ForwardBase" }
   Cull Off ZWrite On ZTest LEqual
   HLSLPROGRAM
   #pragma target 3.5
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fwdbase
   #pragma multi_compile_instancing
   #pragma multi_compile_local __ GT_REFERENCE_MARKER
   #include "UnityCG.cginc"
   float4 _GTReference;
   float Mask() {
    float m=0;
    #if defined(DIRECTIONAL)
    m+=1;
    #endif
    #if defined(LIGHTPROBE_SH)
    m+=2;
    #endif
    #if defined(SHADOWS_SCREEN)
    m+=4;
    #endif
    #if defined(VERTEXLIGHT_ON)
    m+=8;
    #endif
    #if defined(INSTANCING_ON)
    m+=16;
    #endif
    return m;
   }
   struct App { float4 vertex:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
   struct Interp {
    float4 pos:SV_POSITION; float vertexMask:TEXCOORD0;
    UNITY_VERTEX_INPUT_INSTANCE_ID
    UNITY_VERTEX_OUTPUT_STEREO
   };
   Interp vert(App v) {
    Interp o;
    UNITY_SETUP_INSTANCE_ID(v);
    UNITY_INITIALIZE_OUTPUT(Interp,o);
    UNITY_TRANSFER_INSTANCE_ID(v,o);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    o.pos=UnityObjectToClipPos(v.vertex);
    #if defined(GT_REFERENCE_MARKER)
    o.vertexMask=_GTReference.x;
    #else
    o.vertexMask=Mask();
    #endif
    return o;
   }
   float4 frag(Interp i):SV_Target {
    UNITY_SETUP_INSTANCE_ID(i);
    float f=Mask();
    #if defined(GT_REFERENCE_MARKER)
    f=_GTReference.y;
    #endif
    return float4((i.vertexMask*8+4)/255.0,(f*8+4)/255.0,173.0/255.0,1);
   }
   ENDHLSL
  }
  Pass {
   Tags { "LightMode"="ShadowCaster" }
   ZWrite On ZTest LEqual Cull Off
   HLSLPROGRAM
   #pragma target 3.0
   #pragma vertex shadowVert
   #pragma fragment shadowFrag
   #pragma multi_compile_shadowcaster
   #include "UnityCG.cginc"
   struct V { V2F_SHADOW_CASTER; };
   V shadowVert(appdata_base v) { V o; TRANSFER_SHADOW_CASTER_NORMALOFFSET(o) return o; }
   float4 shadowFrag(V i):SV_Target { SHADOW_CASTER_FRAGMENT(i) }
   ENDHLSL
  }
 }
 Fallback Off
}
