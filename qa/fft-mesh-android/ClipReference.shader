Shader "Hidden/RaftQA/ClipReference" {
    SubShader { Pass {
        Cull Off ZTest Always ZWrite Off
        HLSLPROGRAM
        #pragma vertex vert
        #pragma fragment frag
        float4 _Shift;
        float4 vert(float4 position : POSITION) : SV_POSITION
        {
            // Direct clip-space control, independent of texture sampling and FFT translation.
            return float4(position.xz * 1.5 + _Shift.xy, 0.5, 1);
        }
        float4 frag() : SV_Target { return float4(1,1,1,1); }
        ENDHLSL
    } }
}
