#version 450
layout(set=0,binding=0) uniform sampler2D tex;
layout(push_constant) uniform Params { vec4 p; } pc;
vec4 manualBilinear(vec2 uv){
    vec2 s=uv*2.0-0.5;
    ivec2 i=ivec2(floor(s));vec2 f=fract(s);
    ivec2 lo=ivec2(0),hi=ivec2(1);
    vec4 a=texelFetch(tex,clamp(i,lo,hi),0);
    vec4 b=texelFetch(tex,clamp(i+ivec2(1,0),lo,hi),0);
    vec4 c=texelFetch(tex,clamp(i+ivec2(0,1),lo,hi),0);
    vec4 d=texelFetch(tex,clamp(i+ivec2(1,1),lo,hi),0);
    return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}
vec4 measure(){return pc.p.z>0.5?manualBilinear(pc.p.xy):textureLod(tex,pc.p.xy,0.0);}
layout(location=0) flat in vec4 vertexWeight;
layout(location=0) out vec4 first;
layout(location=1) out vec4 second;
void main(){first=vertexWeight;second=measure();}
