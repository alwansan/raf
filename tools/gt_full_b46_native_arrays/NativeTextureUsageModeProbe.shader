// Authored source-free diagnostic; not a replacement game shader.
Shader "Hidden/GT/UsageMetadataProbe" {
    Properties { _MainTex ("Texture", 2D) = "white" {} }
    SubShader {
        Cull Off ZWrite Off ZTest Always
        Pass {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            float4 frag(v2f_img i) : SV_Target {
                return tex2Dlod(_MainTex,float4(i.uv,0,0));
            }
            ENDCG
        }
        Pass {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            float4 frag(v2f_img i) : SV_Target {
                return float4(UnpackNormal(tex2Dlod(_MainTex,float4(i.uv,0,0))),1);
            }
            ENDCG
        }
    }
}
