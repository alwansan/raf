#version 450
layout(set=0,binding=0) uniform sampler2DArray images;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) flat in uvec4 h;
layout(location=1) flat in uvec4 d;
layout(location=2) flat in uvec4 m;
layout(location=3) flat in uvec3 info;
layout(location=0) out uvec4 color;
void main(){
    if(p.mode<3u){
        uvec2 q=uvec2(gl_FragCoord.xy);uint i=q.y*8u+q.x;
        if(i==63u){color=uvec4(0x11223344u,0x55667788u,0x99aabbccu,0xddeeff00u);return;}
        uint mip=i<48u?0u:i<60u?1u:2u;
        uint rel=i-(mip==0u?0u:mip==1u?48u:60u),side=4u>>mip;
        uint l=rel/(side*side),j=rel%(side*side);
        color=floatBitsToUint(texelFetch(images,ivec3(j%side,j/side,l),int(mip)));
        return;
    }
    uint mode=p.mode-3u;
    uvec2 q=uvec2(gl_FragCoord.xy)-info.xy;
    if(mode==5u)q.y=3u-q.y;
    uint l=mode==4u?(m.y+1u)%3u:m.y;
    uint mip=mode==1u?0u:mode==2u?2u:mode==3u?(info.z%3u+1u)%3u:info.z%3u;
    uvec4 v=uvec4(round(texelFetch(images,ivec3(q>>mip,l),int(mip))*255.0));
    uint f=m.x;
    uvec4 tint=(h*(4u-f)+d*f+2u)/4u;
    uint eff=mode==6u?v.a:(v.a*tint.a+127u)/255u;
    uint cut=m.w;
    const uint boundary[4]=uint[4](153u,102u,192u,204u);
    if(mode>=9u)cut=boundary[info.z];
    if(mode==10u?eff<=cut:eff<cut)discard;
    color=uvec4((v.rgb*tint.rgb+127u)/255u,0x80000000u|(info.z<<24u)|(mip<<20u)|(l<<16u)|(m.z<<8u)|eff);
}
