Shader "Hidden/RaftQA/DepthWitness" {
    SubShader { Pass {
        Cull Off ZWrite Off ZTest LEqual
        HLSLPROGRAM
        #pragma vertex vert
        #pragma fragment frag
        float4 vert(float4 p:POSITION):SV_POSITION { return float4(p.xy,0.5,1); }
        float4 frag():SV_Target { return float4(1,0,0,1); }
        ENDHLSL
    } }
}
