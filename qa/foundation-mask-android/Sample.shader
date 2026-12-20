Shader "Hidden/RaftQA/SampleMask" {
    Properties { _MainTex ("Mask", 2D) = "white" {} }
    SubShader { Pass {
        Cull Off ZTest Always ZWrite Off
        CGPROGRAM
        #pragma target 3.0
        #pragma vertex vert_img
        #pragma fragment frag
        #include "UnityCG.cginc"
        sampler2D _MainTex;
        float _Mip;
        float4 frag(v2f_img i) : SV_Target {
            return tex2Dlod(_MainTex,float4(i.uv,0,_Mip));
        }
        ENDCG
    } }
}
