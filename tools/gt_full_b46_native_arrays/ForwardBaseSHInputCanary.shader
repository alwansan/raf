// Authored SH coefficient input calibration; no game source or asset.
Shader "Hidden/GT/ForwardBaseSHInputCanary" {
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
   #include "UnityCG.cginc"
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
    float4 pos:SV_POSITION;
    nointerpolation float vr:TEXCOORD0;
    nointerpolation float vm:TEXCOORD1;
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
    o.vr=unity_SHAr.w;
    o.vm=Mask();
    return o;
   }
   float4 frag(Interp i):SV_Target {
    UNITY_SETUP_INSTANCE_ID(i);
    float fm=Mask();
    return float4(i.vr,unity_SHAg.w,unity_SHAb.w,(fm==i.vm?(fm*8+4)/255.0:-1.0));
   }
   ENDHLSL
  }
 }
 Fallback Off
}
