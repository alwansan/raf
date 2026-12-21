Shader "QA/Marker" {
 Properties { _Tint ("Tint",Vector)=(1,0,0,1) }
 SubShader { Pass {
 Cull Back ZWrite On
 CGPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "UnityCG.cginc"
 float4 _Tint;
 float4 vert(float4 p:POSITION):SV_POSITION{return UnityObjectToClipPos(p);}
 float4 frag():SV_Target{return _Tint;}
 ENDCG
 } }
}
