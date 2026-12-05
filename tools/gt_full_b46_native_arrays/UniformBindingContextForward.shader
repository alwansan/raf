// Authored source-free uniform binding diagnostic. No game bytes or source layout inferred.
Shader "Hidden/GT/UniformBindingContextForward" {
 Properties { _GTMaterialVector ("Authored material vector", Vector) = (0,0,0,0) }
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  Pass {
   Tags { "LightMode"="ForwardBase" }
   Cull Off ZWrite Off ZTest Always
   HLSLPROGRAM
   #pragma target 5.0
   #pragma only_renderers vulkan
   #pragma use_dxc vulkan
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fwdbase
   #pragma multi_compile_local __ GT_PACKED_BINDINGS
   #pragma multi_compile_local __ GT_READ_VERTEX
   #if defined(GT_PACKED_BINDINGS)
   // Deliberately authored sparse named blocks: test the style emitted by
   // recovery, not the exact proprietary layout of any original shader.
   cbuffer UnityPerDraw {
     column_major float4x4 unity_ObjectToWorld : packoffset(c0);
   };
   cbuffer UnityPerCamera {
     float3 _WorldSpaceCameraPos : packoffset(c4);
   };
   cbuffer UnityLighting {
     float4 _WorldSpaceLightPos0 : packoffset(c0);
   };
   cbuffer gt_vs_raft921_cb0_Globals {
     float4 _LightColor0 : packoffset(c0);
     float4 _GTMaterialVector : packoffset(c1);
     float4 _GTGlobalVector : packoffset(c2);
   };
   #else
   #include "UnityCG.cginc"
   #include "UnityLightingCommon.cginc"
   float4 _GTMaterialVector;
   float4 _GTGlobalVector;
   #endif
   struct App { float4 vertex:POSITION; float2 uv:TEXCOORD0; };
   struct I {
     float4 pos:SV_POSITION; float2 uv:TEXCOORD0;
     float4 a0:TEXCOORD1; float4 a1:TEXCOORD2; float4 a2:TEXCOORD3;
     float4 a3:TEXCOORD4; float4 a4:TEXCOORD5; float4 a5:TEXCOORD6;
     float4 a6:TEXCOORD7;
   };
   float4 Probe(int lane) {
      if (lane==0) return float4(.125,.25,.5,1);
      if (lane==1) return _GTMaterialVector;
      if (lane==2) return _GTGlobalVector;
      if (lane==3) return float4(_WorldSpaceCameraPos,1);
      if (lane==4) return float4(unity_ObjectToWorld[0][3],unity_ObjectToWorld[1][3],unity_ObjectToWorld[2][3],1);
      if (lane==5) return _LightColor0;
      return _WorldSpaceLightPos0;
   }
   I vert(App v) {
      I o; o.pos=float4(v.vertex.xy,.5,1); o.uv=v.uv;
      o.a0=Probe(0);o.a1=Probe(1);o.a2=Probe(2);o.a3=Probe(3);
      o.a4=Probe(4);o.a5=Probe(5);o.a6=Probe(6);return o;
   }
   float4 frag(I i):SV_Target {
      int lane=clamp((int)floor(i.uv.x*7),0,6);
      #if defined(GT_READ_VERTEX)
      if(lane==0)return i.a0;
      if(lane==1)return i.a1;
      if(lane==2)return i.a2;
      if(lane==3)return i.a3;
      if(lane==4)return i.a4;
      if(lane==5)return i.a5;
      return i.a6;
      #else
      return Probe(lane);
      #endif
   }
   ENDHLSL
  }
 }
 Fallback Off
}
