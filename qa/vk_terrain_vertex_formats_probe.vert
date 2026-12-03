#version 450
layout(location=0) in uvec2 grid;
layout(location=1) in vec4 unormValue;
layout(location=2) in vec4 snormValue;
layout(location=3) in uvec4 unsignedValue;
layout(location=4) in ivec4 signedValue;
layout(location=0) flat out uvec4 packed;
uint packBytes(uvec4 v){return v.x|(v.y<<8)|(v.z<<16)|(v.w<<24);}
void main(){
    gl_Position=vec4(vec2(grid)*0.25-1.0,0.25,1.0);
    uvec4 u=uvec4(round(unormValue*255.0));
    uvec4 s=uvec4(ivec4(round(snormValue*127.0))+ivec4(128));
    packed=uvec4(packBytes(u),packBytes(s),packBytes(unsignedValue),packBytes(uvec4(signedValue+ivec4(128))));
}
