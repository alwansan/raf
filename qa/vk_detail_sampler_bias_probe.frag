#version 450
layout(set=0,binding=0) uniform sampler2DArray images;
layout(push_constant) uniform Params {int bias8;} p;
layout(location=0) flat in uvec4 h;
layout(location=1) flat in uvec4 d;
layout(location=2) flat in uvec4 m;
layout(location=3) flat in uvec3 info;
layout(location=4) noperspective in vec2 uv;
layout(location=0) out uvec4 color;
void main(){
    vec2 dx=dFdx(uv),dy=dFdy(uv);
    uint l=m.y;
    vec3 pos=vec3(uv,float(l));
    vec4 sampleValue=texture(images,pos,float(p.bias8)/8.0);
    uvec4 v=uvec4(round(sampleValue*255.0));
    uint packed=v.r|(v.g<<8u)|(v.b<<16u)|(v.a<<24u);
    uint grad=uint(round(abs(dx.x)*4.0))|(uint(round(abs(dy.y)*4.0))<<8u);
    uint crossGrad=uint(round(abs(dx.y)*4.0))|(uint(round(abs(dy.x)*4.0))<<8u);
    uint selected=v.r>=31u?(v.r-31u)/64u:255u;
    color=uvec4(packed,grad,crossGrad,0x80000000u|(info.z<<24u)|(l<<16u)|(m.z<<8u)|selected);
}
