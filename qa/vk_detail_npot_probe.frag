#version 450
layout(set=0,binding=0) uniform sampler2DArray images;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) out uvec4 color;
void main(){
    uvec2 q=uvec2(gl_FragCoord.xy);uint i=q.y*8u+q.x,l=p.mode%3u;
    if(i>=42u){color=uvec4(0x11223344u,0x55667788u,0x99aabbccu,0xddeeff00u|i);return;}
    uint m=i<35u?0u:i<41u?1u:2u,rel=i-(m==0u?0u:m==1u?35u:41u);
    uvec3 dims=uvec3(textureSize(images,int(m)));
    uint x=rel%dims.x,y=rel/dims.x;
    uvec4 v=uvec4(round(texelFetch(images,ivec3(x,y,l),int(m))*255.0));
    color=uvec4(v.r|(v.g<<8u)|(v.b<<16u)|(v.a<<24u),dims.x|(dims.y<<8u)|(dims.z<<16u),uint(textureQueryLevels(images)),0x80000000u|(l<<24u)|(m<<16u)|(y<<8u)|x);
}
