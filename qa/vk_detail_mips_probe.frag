#version 450
layout(set=0,binding=0) uniform usampler2DArray images;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) flat in uvec4 h;
layout(location=1) flat in uvec4 d;
layout(location=2) flat in uvec4 m;
layout(location=3) flat in uvec3 info;
layout(location=0) out uvec4 color;
void main(){
    uvec2 q=uvec2(gl_FragCoord.xy)-info.xy;
    if(p.mode==5u)q.y=3u-q.y;
    uint l=p.mode==4u?(m.y+1u)%3u:m.y;
    uint mip=p.mode==1u?0u:p.mode==2u?2u:p.mode==3u?(info.z%3u+1u)%3u:info.z%3u;
    uvec4 v=texelFetch(images,ivec3(q>>mip,l),int(mip));
    uint f=m.x;
    uvec4 tint=(h*(4u-f)+d*f+2u)/4u;
    uint eff=p.mode==6u?v.a:(v.a*tint.a+127u)/255u;
    if(p.mode==7u?eff<=m.w:eff<m.w)discard;
    color=uvec4((v.rgb*tint.rgb+127u)/255u,0x80000000u|(info.z<<24u)|(mip<<20u)|(l<<16u)|(m.z<<8u)|eff);
}
