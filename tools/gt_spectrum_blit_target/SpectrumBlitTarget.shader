Shader "Hidden/GT/AuthoredSpectrumBlitTarget"
{
    Properties { _MainTex ("Authored source", 2D) = "black" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always Blend Off
        CGINCLUDE
        #include "UnityCG.cginc"
        sampler2D _MainTex;
        float4 fragOther(v2f_img i) : SV_Target { return float4(1,0,1,1); }
        float4 frag2(v2f_img i) : SV_Target {
            return float4(tex2D(_MainTex,i.uv).r,102.0/255.0,204.0/255.0,1);
        }
        float4 frag5(v2f_img i) : SV_Target {
            return float4(204.0/255.0,tex2D(_MainTex,i.uv).g,51.0/255.0,1);
        }
        ENDCG
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment fragOther
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment fragOther
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag2
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment fragOther
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment fragOther
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag5
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment fragOther
            ENDCG
        }
    }
    Fallback Off
}
