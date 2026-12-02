#version 450
layout(location=0) in uvec2 corner;
layout(location=1) in uvec4 rect;
layout(location=2) in uvec4 healthy;
layout(location=3) in uvec4 dry;
layout(location=4) in uvec4 meta;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) flat out uvec4 value;
void main(){
    uvec2 extent=p.mode==1u?rect.wz:rect.zw;
    uvec2 pos=rect.xy+corner*extent;
    gl_Position=vec4(vec2(pos)*0.25-1.0,0.0,1.0);
    if(meta.w==0u&&p.mode!=5u)gl_Position=vec4(2.0,2.0,0.0,1.0);
    uint f=p.mode==7u?2u:meta.x;
    if(p.mode==2u)f=4u-f;
    uvec4 tint=(healthy*(4u-f)+dry*f+2u)/4u;
    uint kind=p.mode==6u?29u-meta.y:meta.y;
    value=uvec4(tint.rgb,0x80000000u|(uint(gl_InstanceIndex)<<24u)|(kind<<16u)|(meta.z<<8u)|tint.a);
}
