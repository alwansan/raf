Shader "Hidden/WM01/CubeProbe" {
 Properties { _Cube ("Cube", Cube) = "" {} }
 SubShader {
  Cull Off ZWrite Off ZTest Always
  Pass {
   CGPROGRAM
   #pragma target 3.5
   #pragma vertex vert_img
   #pragma fragment frag
   #include "UnityCG.cginc"
   samplerCUBE _Cube;
   float _MipCount;
   float4 frag(v2f_img i) : SV_Target {
     int mips=(int)_MipCount;
     int j=min(6*mips-1,(int)floor(i.uv.x*(6*mips)));
     int f=j/mips, m=j-f*mips;
     float3 d=f==0?float3(1,0,0):f==1?float3(-1,0,0):f==2?float3(0,1,0):f==3?float3(0,-1,0):f==4?float3(0,0,1):float3(0,0,-1);
     return texCUBElod(_Cube,float4(d,(float)m));
   }
   ENDCG
  }
 }
 Fallback Off
}
