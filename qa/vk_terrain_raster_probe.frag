#version 450
layout(location=0) noperspective in vec3 value;
layout(location=0) out uvec4 color;
layout(set=0,binding=0) uniform usampler2DArray layerTex;
layout(set=0,binding=1) uniform usampler2D weightTex;
layout(push_constant) uniform Params {uint mode;} p;
const uint scales[4]=uint[4](1,2,3,1);
const uvec2 offsets[4]=uvec2[4](uvec2(0,1),uvec2(1,3),uvec2(2,0),uvec2(3,2));
void main(){
    uvec2 q=uvec2(value.yz*2.0);
    if(p.mode==3u)q=q.yx;
    uvec4 w=texelFetch(weightTex,ivec2(q/2u),0);
    if(p.mode==5u)w=w.wzyx;
    uvec3 acc=uvec3(0),fallback=uvec3(0);
    for(uint j=0u;j<4u;j++){
        uvec2 uv=(q*scales[j]+offsets[j])%4u;
        uvec3 s=texelFetch(layerTex,ivec3(uv,p.mode==4u?3u-j:j),0).rgb;
        acc+=w[j]*s;
        if(j==(p.mode==6u?3u:0u))fallback=s;
    }
    uint den=w.x+w.y+w.z+w.w;
    color=uvec4(den==0u?fallback:(acc+den/2u)/den,uint(round(value.x*4.0))+256u);
}
