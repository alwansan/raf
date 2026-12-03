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
    else if(p.mode==2u){
        const float scales[4]=float[4](1.0,1.5,2.0,3.0);
        value=textureLod(images,uv,log2(scales[info.z]));
    }else if(p.mode==3u)value=textureLod(images,uv,float(info.z)*0.5);
    else{
        const float lod[4]=float[4](0.0,1.0,1.0,2.0);
        value=textureLod(images,uv,lod[info.z]);
    }
    uvec4 v=uvec4(round(clamp(value,0.0,1.0)*255.0));
    uint packed=v.r|(v.g<<8u)|(v.b<<16u)|(v.a<<24u);
    uint grad=uint(round(abs(dx.x)*32.0))|(uint(round(abs(dy.y)*32.0))<<8u);
    uint crossGrad=uint(round(abs(dx.y)*32.0))|(uint(round(abs(dy.x)*32.0))<<8u);
    color=uvec4(packed,grad,crossGrad,0x80000000u|(info.z<<24u)|(m.z<<8u));
}
