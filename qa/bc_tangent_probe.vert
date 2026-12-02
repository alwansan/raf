#version 450
layout(location=0) in vec2 pos;
layout(location=1) in vec2 uv;
layout(location=2) in vec3 normal;
layout(location=3) in vec4 tangent;
layout(location=0) out vec2 v_uv;
layout(location=1) flat out vec3 v_n;
layout(location=2) flat out vec4 v_t;
void main(){gl_Position=vec4(pos,0.0,1.0);v_uv=uv;v_n=normal;v_t=tangent;}
