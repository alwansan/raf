Shader "Hidden/GTOriginalArrayLoad" {
    Properties {
        _GTArray ("Diagnostic array", 2DArray) = "" {}
        _GTMode ("Sentinel mode", Int) = 0
    }
    SubShader {
        Cull Off ZWrite Off ZTest Always
        Pass {
            CGPROGRAM
            #pragma target 4.5
            #pragma only_renderers vulkan
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            Texture2DArray<float4> _GTArray;
            int _GTMode;
            float4 frag(v2f_img i) : SV_Target {
                uint x=(uint)i.pos.x;
                uint row=(uint)i.pos.y;
                uint layer=row/11u, mip=row%11u;
                if(x==0u) return float4(layer,mip,row,-1.0);
                uint w=1024u>>mip;
                uint n=min(w,4u);
                uint slot=x-1u;
                if(slot>=n*n) return float4(-2.0,-2.0,-2.0,-2.0);
                uint2 pos=n==1u?uint2(0,0):uint2(slot%n,slot/n)*(w-1u)/(n-1u);
                if(_GTMode==1)return _GTArray.Load(int4(0,0,0,0));
                return _GTArray.Load(int4(pos,layer,mip));
            }
            ENDCG
        }
    }
    Fallback Off
}
