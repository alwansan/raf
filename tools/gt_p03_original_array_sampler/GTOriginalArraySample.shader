Shader "Hidden/GTOriginalArraySample" {
    Properties {
        _GTArray ("Original array", 2DArray) = "" {}
        _GTWrapU ("Imported U mode for independent tap witness", Int) = 0
        _GTWrapV ("Imported V mode for independent tap witness", Int) = 0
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
            SamplerState sampler_GTArray;
            int _GTWrapU,_GTWrapV;
            int address(int p,int w,int mode) {
                if(mode==0) return ((p%w)+w)%w;
                if(mode==1) return clamp(p,0,w-1);
                if(mode==2) {
                    int t=((p%(2*w))+2*w)%(2*w);
                    return t<w?t:2*w-1-t;
                }
                return clamp(p<0?-p-1:p,0,w-1);
            }
            float4 frag(v2f_img i) : SV_Target {
                uint x=(uint)i.pos.x, row=(uint)i.pos.y;
                uint layer=row/11u, mip=row%11u;
                if(x==0u) return float4(layer,mip,row,-1.0);
                uint k=(x-1u)/9u, tap=(x-1u)%9u;
                float w=(float)(1024u>>mip);
                float2 uv;
                float lod=(float)mip;
                if(k==0u) uv=float2(.5,.5)/w;
                else if(k==1u) uv=float2(1.25,1.75)/w;
                else if(k==2u) uv=float2(-.25,.75)/w;
                else if(k==3u) uv=float2(1+.25/w,1-.25/w);
                else if(k==4u) uv=float2(.75,-.25)/w;
                else if(k==5u) uv=float2(1-.25/w,1+.25/w);
                else if(k==6u){uv=float2(.375,.625);lod=min(10.0,lod+.25);}
                else {uv=float2(.625,.375);lod=min(10.0,lod+.75);}
                // SampleLevel uses the imported texture's own bound sampler.
                if(tap==0u)return _GTArray.SampleLevel(sampler_GTArray,float3(uv,layer),lod);
                uint level=min(10u,mip+(tap>=5u?1u:0u));
                int n=(int)(1024u>>level);
                uint t=(tap-1u)%4u;
                int2 p=(int2)floor(uv*(float)n-.5)+int2(t%2u,t/2u);
                p=int2(address(p.x,n,_GTWrapU),address(p.y,n,_GTWrapV));
                return _GTArray.Load(int4(p,layer,level));
            }
            ENDCG
        }
    }
    Fallback Off
}
