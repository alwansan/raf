#version 450
layout(location=0) out uvec4 color;
layout(push_constant) uniform Params {uint face;uint texel;uint layer;} p;
void main(){color=uvec4(32u+p.face,32u+p.texel,64u+p.layer,255u);}
