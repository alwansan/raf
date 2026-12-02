#version 450
layout(set=0,binding=0) uniform sampler2D sourceImage;
layout(set=0,binding=1) uniform sampler2D prefilterImage;
layout(set=0,binding=2) uniform sampler2D coarseImage;
layout(push_constant) uniform Params {uint mode;uint srgbTarget;} p;
layout(location=0) out vec4 color;
vec3 encodeSRGB(vec3 x){return mix(1.055*pow(x,vec3(1.0/2.4))-0.055,12.92*x,lessThanEqual(x,vec3(0.0031308)));}
void main(){
    ivec2 xy=ivec2(gl_FragCoord.xy);
    vec4 s=texelFetch(sourceImage,xy,0);
    vec2 uv=(vec2(xy)+vec2(0.5))/8.0;
    vec3 h=s.rgb;
    if(p.mode!=3u)h+=0.5*textureLod(prefilterImage,uv,0.0).rgb+0.25*textureLod(coarseImage,uv,0.0).rgb;
    if(p.mode==2u)h=min(h,vec3(1));
    vec3 e=h*(p.mode==5u?1.0:1.5);
    vec3 t=e/(vec3(1)+e);
    bool manualEncode=(p.srgbTarget==0u)!=(p.mode==1u);
    float a=s.a;
    if(p.mode==4u)a=encodeSRGB(vec3(a)).r;
    color=vec4(manualEncode?encodeSRGB(t):t,a);
}
