#version 450
layout(location=0) smooth in vec2 perspectivePayload;
layout(location=1) noperspective in float affinePayload;
layout(location=2) flat in uint flatPayload;
layout(location=0) out uvec4 color;
uint q(float x){return uint(floor(x*42.0+0.5));}
void main(){color=uvec4(q(perspectivePayload.x),q(affinePayload),q(perspectivePayload.y),flatPayload);}
