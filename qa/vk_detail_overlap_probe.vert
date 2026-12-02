#version 450
layout(location=0) in uvec2 corner;
layout(location=1) in uvec4 rect;
layout(location=2) in uvec4 healthy;
layout(location=3) in uvec4 dry;
layout(location=4) in uvec4 meta;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) flat out uvec4 h;
layout(location=1) flat out uvec4 d;
layout(location=2) flat out uvec4 m;
layout(location=3) flat out uvec3 info;
void main(){
    uint parity=(uint(gl_InstanceIndex)&1u)^(p.mode==6u?1u:0u);
    gl_Position=vec4(vec2(rect.xy+corner*rect.zw)*0.25-1.0,parity==0u?0.25:0.75,1.0);
    h=healthy;d=dry;m=meta;info=uvec3(rect.xy,uint(gl_InstanceIndex));
}
