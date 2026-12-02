#version 450
layout(std430,set=0,binding=2) readonly buffer State {uint words[224];} s;
layout(push_constant) uniform Params {uint width;uint height;uint shift;uint mode;uint frame;} p;
layout(location=0) out vec4 color;
layout(constant_id=0) const uint manualEncode=0u;
vec3 encodeSRGB(vec3 x){return mix(1.055*pow(x,vec3(1.0/2.4))-0.055,12.92*x,lessThanEqual(x,vec3(0.0031308)));}
void main(){
    uint x=uint(gl_FragCoord.x),route=uint(gl_FragCoord.y);
    float exposure=route==0u?uintBitsToFloat(s.words[0]):route==1u?uintBitsToFloat(s.words[4u+72u*p.frame+69u]):1.0;
    vec4 hdr=vec4(0.125*float(x+1u),0.5+0.25*float(x),2.0+0.5*float(x),0.125*float(x));
    vec3 exposed=hdr.rgb*exposure;
    vec3 linear=exposed/(vec3(1.0)+exposed);
    color=vec4(manualEncode!=0u?encodeSRGB(linear):linear,hdr.a);
}
