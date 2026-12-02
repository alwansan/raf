#version 450
layout(set=0,binding=0) uniform sampler2DArray images;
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
    uint lodq=2u*info.z+1u;
    if(p.mode==1u)lodq=4u*(lodq/4u);
    vec2 uv=(vec2(q)+0.5)/4.0;
    uvec4 v=uvec4(round(textureLod(images,vec3(uv,float(l)),float(lodq)*0.25)*255.0));
    uint f=m.x;
    uvec4 tint=(h*(4u-f)+d*f+2u)/4u;
    uint eff=p.mode==6u?v.a:(v.a*tint.a+127u)/255u;
    if(p.mode==7u?eff<=m.w:eff<m.w)discard;
    color=uvec4((v.rgb*tint.rgb+127u)/255u,0x80000000u|(info.z<<24u)|(lodq<<20u)|(l<<16u)|(m.z<<8u)|eff);
}
