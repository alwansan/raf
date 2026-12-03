#version 450
layout(location=0) in uvec2 corner;
layout(location=1) in uvec4 rect;
layout(location=2) in uvec4 healthy;
layout(location=3) in uvec4 dry;
layout(location=4) in uvec4 meta;
layout(location=0) flat out uvec4 h;
layout(location=1) flat out uvec4 d;
layout(location=2) flat out uvec4 m;
layout(location=3) flat out uvec3 info;
layout(location=4) noperspective out vec2 uv;
void main(){
    gl_Position=vec4(vec2(rect.xy+corner*rect.zw)*0.25-1.0,0.0,1.0);
    h=healthy;d=dry;m=meta;
    uint j=uint(gl_InstanceIndex);info=uvec3(rect.xy,j);
    const float scales[4]=float[4](1.0,1.5,2.0,3.0);
    uv=(vec2(corner)*scales[j]*4.0+vec2(1.0))/16.0;
}
