#version 450
layout(set=0,binding=0) uniform sampler2DArray src;
layout(push_constant) uniform Params {uint layer;uint mip;uint opaque;} p;
layout(location=0) out vec4 color;
void main(){color=texelFetch(src,ivec3(ivec2(gl_FragCoord.xy),int(p.layer)),int(p.mip));if(p.opaque!=0u)color.a=1.0;}
