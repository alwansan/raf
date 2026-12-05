// Authored BC7 diagnostic; not an original game shader.
Shader "Hidden/GT/BC7Format25Probe" {
    Properties { _MainTex ("Texture", 2D) = "white" {} _ProbeLod ("Mip", Float) = 0 }
    SubShader {
        Cull Off ZWrite Off ZTest Always
        Pass {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            float _ProbeLod;
            float4 frag(v2f_img i) : SV_Target { return tex2Dlod(_MainTex,float4(i.uv,0,_ProbeLod)); }
            ENDCG
        }
    }
}
