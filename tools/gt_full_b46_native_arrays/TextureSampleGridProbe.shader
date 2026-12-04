// Authored-only point/linear and integer texel-load witness, no original source.
Shader "Hidden/GT/TextureSampleGridProbe" {
    Properties {
        _GTAuthoredTexA ("A", 2D) = "white" {}
        _GTAuthoredTexB ("B", 2D) = "black" {}
        _ProbeUV ("UV", Vector) = (0.25,0.25,0,0)
        _ProbeLoad ("Load", Float) = 0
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
            float4 _ProbeUV;
            float _ProbeLoad;
            float4 SampleA() {
                if (_ProbeLoad > 0.5) return _GTAuthoredTexA.Load(int3(int2(_ProbeUV.xy*2.0),0));
                return _GTAuthoredTexA.SampleLevel(sampler_GTAuthoredTexA,_ProbeUV.xy,0);
            }
            float4 SampleB() {
                if (_ProbeLoad > 0.5) return _GTAuthoredTexB.Load(int3(int2(_ProbeUV.xy*2.0),0));
                return _GTAuthoredTexB.SampleLevel(sampler_GTAuthoredTexB,_ProbeUV.xy,0);
            }
            struct GTOut { float4 pos : SV_POSITION; [[vk::location(0)]] float2 value : TEXCOORD0; };
            struct GTIn { [[vk::location(0)]] float2 value : TEXCOORD0; };
            GTOut gt_vs_main(appdata_img v) {
                GTOut o; o.pos=UnityObjectToClipPos(v.vertex);o.value=float2(SampleA().r,SampleB().g);return o;
            }
            float4 gt_fs_main(GTIn i) : SV_Target { return float4(i.value,SampleA().b,SampleB().a); }
            ENDHLSL
        }
    }
    Fallback Off
}
