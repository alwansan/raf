// Authored source-free keyword witness; no original game content.
Shader "Hidden/GT/EngineKeywordRoutingCanary" {
    SubShader {
        Pass {
            ZWrite Off ZTest Always Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma multi_compile __ DIRECTIONAL
            #pragma multi_compile __ LIGHTPROBE_SH
            #pragma multi_compile __ SHADOWS_SCREEN
            #pragma multi_compile __ VERTEXLIGHT_ON
            #pragma multi_compile __ INSTANCING_ON
            #include "UnityCG.cginc"
            #if defined(DIRECTIONAL)
            float gt_kw_bit_0_1() { return 1.0; }
            #define GT_KW_0 gt_kw_bit_0_1()
            #else
            float gt_kw_bit_0_0() { return 0.0; }
            #define GT_KW_0 gt_kw_bit_0_0()
            #endif
            #if defined(LIGHTPROBE_SH)
            float gt_kw_bit_1_1() { return 1.0; }
            #define GT_KW_1 gt_kw_bit_1_1()
            #else
            float gt_kw_bit_1_0() { return 0.0; }
            #define GT_KW_1 gt_kw_bit_1_0()
            #endif
            #if defined(SHADOWS_SCREEN)
            float gt_kw_bit_2_1() { return 1.0; }
            #define GT_KW_2 gt_kw_bit_2_1()
            #else
            float gt_kw_bit_2_0() { return 0.0; }
            #define GT_KW_2 gt_kw_bit_2_0()
            #endif
            #if defined(VERTEXLIGHT_ON)
            float gt_kw_bit_3_1() { return 1.0; }
            #define GT_KW_3 gt_kw_bit_3_1()
            #else
            float gt_kw_bit_3_0() { return 0.0; }
            #define GT_KW_3 gt_kw_bit_3_0()
            #endif
            #if defined(INSTANCING_ON)
            float gt_kw_bit_4_1() { return 1.0; }
            #define GT_KW_4 gt_kw_bit_4_1()
            #else
            float gt_kw_bit_4_0() { return 0.0; }
            #define GT_KW_4 gt_kw_bit_4_0()
            #endif
            float4 frag(v2f_img i) : SV_Target { return float4(GT_KW_0, GT_KW_1, GT_KW_2, (GT_KW_3 + 2.0 * GT_KW_4) / 3.0); }
            ENDHLSL
        }
        Pass {
            ZWrite Off ZTest Always Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma multi_compile_local __ GT_ROUTE_LOCAL_A
            #pragma multi_compile __ GT_ROUTE_GLOBAL_B
            #include "UnityCG.cginc"
            #if defined(GT_ROUTE_LOCAL_A)
            float gt_kw_bit_0_1() { return 1.0; }
            #define GT_KW_0 gt_kw_bit_0_1()
            #else
            float gt_kw_bit_0_0() { return 0.0; }
            #define GT_KW_0 gt_kw_bit_0_0()
            #endif
            #if defined(GT_ROUTE_GLOBAL_B)
            float gt_kw_bit_1_1() { return 1.0; }
            #define GT_KW_1 gt_kw_bit_1_1()
            #else
            float gt_kw_bit_1_0() { return 0.0; }
            #define GT_KW_1 gt_kw_bit_1_0()
            #endif
            float4 frag(v2f_img i) : SV_Target { return float4(GT_KW_0, GT_KW_1, 0.0, 1.0); }
            ENDHLSL
        }
        Pass {
            Tags { "LightMode"="ForwardBase" }
            ZWrite Off ZTest Always Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma multi_compile_fwdbase
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            #if defined(DIRECTIONAL)
            float gt_kw_bit_0_1() { return 1.0; }
            #define GT_KW_0 gt_kw_bit_0_1()
            #else
            float gt_kw_bit_0_0() { return 0.0; }
            #define GT_KW_0 gt_kw_bit_0_0()
            #endif
            #if defined(LIGHTPROBE_SH)
            float gt_kw_bit_1_1() { return 1.0; }
            #define GT_KW_1 gt_kw_bit_1_1()
            #else
            float gt_kw_bit_1_0() { return 0.0; }
            #define GT_KW_1 gt_kw_bit_1_0()
            #endif
            #if defined(SHADOWS_SCREEN)
            float gt_kw_bit_2_1() { return 1.0; }
            #define GT_KW_2 gt_kw_bit_2_1()
            #else
            float gt_kw_bit_2_0() { return 0.0; }
            #define GT_KW_2 gt_kw_bit_2_0()
            #endif
            #if defined(VERTEXLIGHT_ON)
            float gt_kw_bit_3_1() { return 1.0; }
            #define GT_KW_3 gt_kw_bit_3_1()
            #else
            float gt_kw_bit_3_0() { return 0.0; }
            #define GT_KW_3 gt_kw_bit_3_0()
            #endif
            #if defined(INSTANCING_ON)
            float gt_kw_bit_4_1() { return 1.0; }
            #define GT_KW_4 gt_kw_bit_4_1()
            #else
            float gt_kw_bit_4_0() { return 0.0; }
            #define GT_KW_4 gt_kw_bit_4_0()
            #endif
            float4 frag(v2f_img i) : SV_Target { return float4(GT_KW_0, GT_KW_1, GT_KW_2, (GT_KW_3 + 2.0 * GT_KW_4) / 3.0); }
            ENDHLSL
        }
    }
    Fallback Off
}
