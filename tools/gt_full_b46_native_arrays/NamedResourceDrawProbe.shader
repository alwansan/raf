// Authored-only resource upload witness.
Shader "Hidden/GT/NamedResourceDrawProbe" {
    Properties {
        _GTAuthoredTexA ("A", 2D) = "white" {}
        _GTAuthoredTexB ("B", 2D) = "black" {}
    }
    SubShader { Cull Off ZWrite Off ZTest Always
        Pass {
            HLSLPROGRAM
            #pragma target 5.0
            #pragma only_renderers vulkan
            #pragma use_dxc vulkan
            #pragma vertex gt_vs_main
            #pragma fragment gt_fs_main
            #include "UnityCG.cginc"
            Texture2D<float4> _GTAuthoredTexA, _GTAuthoredTexB;
            SamplerState sampler_GTAuthoredTexA, sampler_GTAuthoredTexB;
            cbuffer GTAuthoredBlockA { float4 gtAuthoredTintA; };
            cbuffer GTAuthoredBlockB { float4 gtAuthoredTintB; };
            struct GTOut {
                float4 pos : SV_POSITION;
                [[vk::location(0)]] float2 value : TEXCOORD0;
            };
            struct GTIn { [[vk::location(0)]] float2 value : TEXCOORD0; };
            GTOut gt_vs_main(appdata_img v) {
                GTOut o; o.pos=UnityObjectToClipPos(v.vertex);
                o.value=float2(_GTAuthoredTexA.SampleLevel(sampler_GTAuthoredTexA,float2(0.375,0.375),0).r*gtAuthoredTintA.x,
                    _GTAuthoredTexB.SampleLevel(sampler_GTAuthoredTexB,float2(0.375,0.375),0).g*gtAuthoredTintB.y);
                return o;
            }
            float4 gt_fs_main(GTIn i) : SV_Target {
                return float4(i.value,
                    _GTAuthoredTexA.SampleLevel(sampler_GTAuthoredTexA,float2(0.375,0.375),0).b*gtAuthoredTintA.z,
                    _GTAuthoredTexB.SampleLevel(sampler_GTAuthoredTexB,float2(0.375,0.375),0).a*gtAuthoredTintB.w);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
