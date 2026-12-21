Shader "QA/ReadLevel" {
 Properties { _MainTex ("Reflection",2D)="black" {} _Level ("Level",Float)=0 }
 SubShader { Pass {
 ZTest Always ZWrite Off Cull Off
 CGPROGRAM
 #pragma target 3.0
 #pragma vertex vert_img
 #pragma fragment frag
 #include "UnityCG.cginc"
 sampler2D _MainTex;
 float _Level;
 float4 _ShiftUV;
 float4 frag(v2f_img i):SV_Target {return tex2Dlod(_MainTex,float4(i.uv+_ShiftUV.xy,0,_Level));}
 ENDCG
 } }
}
