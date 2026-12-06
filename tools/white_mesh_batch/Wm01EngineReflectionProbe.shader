Shader "Hidden/WM01/EngineReflectionProbe" {
 Properties { _Field ("Diagnostic field", Int) = 12 }
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  Pass {
   Tags { "LightMode"="ForwardBase" }
   Cull Off ZWrite Off ZTest Always
   CGPROGRAM
   #pragma target 3.5
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fwdbase
   #include "UnityCG.cginc"
   int _Field;
   struct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; };
   v2f vert(appdata_base v) { v2f o; o.pos=UnityObjectToClipPos(v.vertex);o.uv=v.texcoord.xy;return o; }
   float4 frag(v2f i):SV_Target {
     int j=min(17,max(0,(int)floor(i.uv.x*18)));
     int f=j/3, m=j-f*3;
     float3 d=f==0?float3(1,0,0):f==1?float3(-1,0,0):f==2?float3(0,1,0):f==3?float3(0,-1,0):f==4?float3(0,0,1):float3(0,0,-1);
     if(_Field==0)return UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,d,m);
     if(_Field==1)return UNITY_SAMPLE_TEXCUBE_SAMPLER_LOD(unity_SpecCube1,unity_SpecCube0,d,m);
     if(_Field==2)return unity_SpecCube0_HDR;
     if(_Field==3)return unity_SpecCube1_HDR;
     if(_Field==4)return float4(DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,d,m),unity_SpecCube0_HDR),1);
     if(_Field==5)return float4(DecodeHDR(UNITY_SAMPLE_TEXCUBE_SAMPLER_LOD(unity_SpecCube1,unity_SpecCube0,d,m),unity_SpecCube1_HDR),1);
     if(_Field==6)return unity_SpecCube0_BoxMax;
     if(_Field==7)return unity_SpecCube0_BoxMin;
     if(_Field==8)return unity_SpecCube0_ProbePosition;
     if(_Field==9)return unity_SpecCube1_BoxMax;
     if(_Field==10)return unity_SpecCube1_BoxMin;
     if(_Field==11)return unity_SpecCube1_ProbePosition;
     return float4(1+(float)j/64,.5,2,1);
   }
   ENDCG
  }
 }
 Fallback Off
}
