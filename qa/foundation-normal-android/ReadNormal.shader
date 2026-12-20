Shader "Hidden/RaftQA/ReadNormal" {
    Properties { _MainTex ("Normal", 2D) = "bump" {} }
    SubShader { Pass {
        Cull Off ZTest Always ZWrite Off
        CGPROGRAM
        #pragma vertex vert_img
        #pragma fragment frag
        #include "UnityCG.cginc"
        sampler2D _MainTex;
        float4 frag(v2f_img i) : SV_Target {
            return float4(UnpackNormal(tex2D(_MainTex,i.uv)),1);
        }
        ENDCG
    } }
}
