// Authored fixture only; state words 84/85 use Clamp U/V/W, Point/Linear.
// Exercise the recovered inline naming convention in both graphics stages.
Shader "Hidden/GT/InlineArraySamplerProbe" {
    Properties { _Input ("Array", 2DArray) = "" {} }
    SubShader {
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #include "UnityCG.cginc"
        Texture2DArray<float4> _Input;
        SamplerState gt_Point_Clamp_sampler3;
        SamplerState gt_Linear_Clamp_sampler5;
        float4 _Query; // normalized UV, exact slice, explicit integer mip
        int _UseLinear;
        float4 QueryArray() {
            if (_UseLinear == 0)
                return _Input.SampleLevel(gt_Point_Clamp_sampler3, _Query.xyz, _Query.w);
            return _Input.SampleLevel(gt_Linear_Clamp_sampler5, _Query.xyz, _Query.w);
        }
        struct Varying { float4 pos : SV_POSITION; float4 value : TEXCOORD0; };
        Varying VertexForFragment(appdata_img v) {
            Varying o; o.pos=UnityObjectToClipPos(v.vertex); o.value=0; return o;
        }
        Varying VertexSample(appdata_img v) {
            Varying o; o.pos=UnityObjectToClipPos(v.vertex); o.value=QueryArray(); return o;
        }
        float4 FragmentSample(Varying i) : SV_Target { return QueryArray(); }
        float4 FragmentFromVertex(Varying i) : SV_Target { return i.value; }
        ENDHLSL
        Pass {
            HLSLPROGRAM
            #pragma target 4.5
            #pragma only_renderers vulkan
            #pragma vertex VertexForFragment
            #pragma fragment FragmentSample
            ENDHLSL
        }
        Pass {
            HLSLPROGRAM
            #pragma target 4.5
            #pragma only_renderers vulkan
            #pragma vertex VertexSample
            #pragma fragment FragmentFromVertex
            ENDHLSL
        }
    }
    Fallback Off
}
