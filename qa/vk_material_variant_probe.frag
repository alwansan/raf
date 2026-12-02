#version 450
layout(set=0,binding=0) uniform sampler2D src;
layout(std140,set=0,binding=1) uniform Material {vec4 tint;vec4 bias;} material;
layout(constant_id=3) const uint SWIZZLE=0u;
layout(constant_id=7) const uint USE_BIAS=1u;
layout(location=0) out vec4 color;
void main(){
    ivec2 xy=ivec2(gl_FragCoord.xy);
    vec4 sampled=texelFetch(src,ivec2(xy.x%2,xy.y),0);
    vec4 v=sampled*material.tint;
    if(USE_BIAS!=0u)v+=material.bias;
    if(SWIZZLE!=0u)v=vec4(v.gbr,v.a);
    color=clamp(v,0.0,1.0);
}
