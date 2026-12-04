// Authored only. No original source or proprietary payload.
Shader "Hidden/GT/UnityResourceNamesProbe" {
    Properties { _GTAuthoredTexA ("A", 2D) = "white" {} _GTAuthoredTexB ("B", 2D) = "black" {} }
    SubShader {
        Cull Off ZWrite Off ZTest Always
        Pass {
            HLSLPROGRAM
            #pragma target 5.0
            #pragma only_renderers vulkan
            #pragma use_dxc vulkan
            #pragma vertex gt_vs_main
            #pragma fragment gt_fs_main
            #pragma multi_compile __ GT_API_ALTERNATE
            #include "UnityCG.cginc"
            Texture2D<float4> _GTAuthoredTexA, _GTAuthoredTexB;
            SamplerState sampler_GTAuthoredTexA, sampler_GTAuthoredTexB;
            cbuffer GTAuthoredBlockA { float4 gtAuthoredTintA; };
            cbuffer GTAuthoredBlockB { float4 gtAuthoredTintB; };
            float4 gtResourceA(float2 uv) { return _GTAuthoredTexA.SampleLevel(sampler_GTAuthoredTexA,uv,0)*gtAuthoredTintA; }
            float4 gtResourceB(float2 uv) { return _GTAuthoredTexB.SampleLevel(sampler_GTAuthoredTexB,uv,0)*gtAuthoredTintB; }
            struct GTOut {
                float4 pos : SV_POSITION;
                [[vk::location(0)]] float4 o0 : TEXCOORD0;
                [[vk::location(3)]] float4 o3 : TEXCOORD3;
            };
            struct GTIn { [[vk::location(3)]] float4 v3 : TEXCOORD3; };
            #if defined(GT_API_ALTERNATE)
            float4 gt_api_marker_1() { return gtResourceA(float2(0.25,0.75))+gtResourceB(float2(0.75,0.25))*0.25; }
            GTOut gt_vs_main(appdata_img v) {
                GTOut o; o.pos=UnityObjectToClipPos(v.vertex);
                o.o0=gtResourceA(v.texcoord.xy); o.o3=gt_api_marker_1(); return o;
            }
            float4 gt_fs_main(GTIn i) : SV_Target { return i.v3*0.5+gt_api_marker_1()*0.25; }
            #else
            float4 gt_api_marker_0() { return gtResourceB(float2(0.25,0.75))+gtResourceA(float2(0.75,0.25))*0.5; }
            GTOut gt_vs_main(appdata_img v) {
                GTOut o; o.pos=UnityObjectToClipPos(v.vertex);
                o.o0=gtResourceB(v.texcoord.xy); o.o3=gt_api_marker_0(); return o;
            }
            float4 gt_fs_main(GTIn i) : SV_Target { return i.v3*0.75+gt_api_marker_0()*0.125; }
            #endif
            ENDHLSL
        }
    }
    Fallback Off
}
