#version 450
layout(push_constant) uniform Depth {float z;} p;
void main(){vec2 v=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));gl_Position=vec4(v*2.0-1.0,p.z,1.0);}
