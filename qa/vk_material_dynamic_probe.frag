#version 450
layout(set=0,binding=0) uniform sampler2D src;
layout(std140,set=0,binding=1) uniform Material {vec4 tint;vec4 bias;} material;
layout(location=0) out vec4 color;
void main(){
    ivec2 xy=ivec2(gl_FragCoord.xy);
    vec4 sampled=texelFetch(src,ivec2(xy.x%2,xy.y),0);
    color=clamp(sampled*material.tint+material.bias,0.0,1.0);
}
