Shader "Hidden/RaftQA/SamplePattern" {
    SubShader { Pass {
        Cull Off ZTest Always ZWrite Off
        CGPROGRAM
        #pragma target 3.5
        #pragma vertex vert_img
        #pragma fragment frag
        #include "UnityCG.cginc"
        UNITY_DECLARE_TEX2DARRAY(_PatternArray);
        float _Level, _Layer;
        float4 frag(v2f_img i) : SV_Target {
            return UNITY_SAMPLE_TEX2DARRAY_LOD(_PatternArray,float3(i.uv,_Layer),_Level);
        }
        ENDCG
    } }
}
