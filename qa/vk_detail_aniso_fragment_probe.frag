#version 450
layout(set=0,binding=0) uniform sampler2D images;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) flat in uvec4 h;
layout(location=1) flat in uvec4 d;
layout(location=2) flat in uvec4 m;
layout(location=3) flat in uvec3 info;
layout(location=4) noperspective in vec2 uv;
layout(location=0) out uvec4 color;
void main(){
    vec2 dx=dFdx(uv),dy=dFdy(uv);
    vec4 value;
    if(p.mode==0u)value=texture(images,uv);
    else if(p.mode==1u)value=textureGrad(images,uv,dx,dy);
    else if(p.mode==2u)value=textureGrad(images,uv,dy,dx);
    else value=textureGrad(images,uv,-dx,-dy);
    uvec4 v=uvec4(round(clamp(value,0.0,1.0)*255.0));
    uint packed=v.r|(v.g<<8u)|(v.b<<16u)|(v.a<<24u);
    uint grad=uint(round(abs(dx.x)*16.0))|(uint(round(abs(dy.y)*16.0))<<8u);
    uint crossGrad=uint(round(abs(dx.y)*16.0))|(uint(round(abs(dy.x)*16.0))<<8u);
    color=uvec4(packed,grad,crossGrad,0x80000000u|(info.z<<24u)|(m.z<<8u));
}
