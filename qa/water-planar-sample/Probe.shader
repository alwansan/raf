Shader "QA/ReflectionProbeRead" {
 Properties { _PlanarReflectionTex ("Map", 2D)="black" {} _PlanarReflectionMipBias ("Bias", Float)=0 }
 SubShader { Pass {
 Cull Off ZWrite Off ZTest Always
 CGPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment frag
 #include "UnityCG.cginc"
 sampler2D _PlanarReflectionTex;
 float4x4 _PlanarReflectionProj;
 float _PlanarReflectionMipBias;
 float4 vert(uint id:SV_VertexID):SV_POSITION {
    return float4(id==1?3.0:-1.0,id==2?3.0:-1.0,0.5,1);
 }
 float4 frag(float4 pos:SV_POSITION):SV_Target {
    uint i=(uint)pos.x;
    float3 world=float3((float(i%32)-15.5)*.09,.07+float(i%5)*.03,(float(i/32)-7.5)*.22);
    float4 q=mul(_PlanarReflectionProj,float4(world,1));
    float2 uv=q.xy/q.w;
    float4 tag=tex2Dlod(_PlanarReflectionTex,float4(uv,0,3+_PlanarReflectionMipBias));
    return float4(uv,tag.rg);
 }
 ENDCG
 } }
}
