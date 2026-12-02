#version 450
layout(location=0) in vec2 pos;
layout(location=1) in vec2 uv;
layout(location=2) in vec3 normal;
layout(location=3) in vec4 tangent;
layout(push_constant) uniform Params {vec4 scale;uint mode;} p;
layout(location=0) out vec2 v_uv;
layout(location=1) flat out vec3 v_n;
layout(location=2) flat out vec4 v_t;
void main(){
    mat3 M=mat3(p.scale.x,0,0,0,p.scale.y,0,0,0,p.scale.z);
    gl_Position=vec4(M*vec3(pos,0.0),1.0);
    v_uv=uv;
    vec3 N=normalize(p.mode==1u?M*normal:transpose(inverse(M))*normal);
    vec3 T=p.mode==3u?tangent.xyz:M*tangent.xyz;
    T=normalize(T-dot(T,N)*N);
    v_n=N;v_t=vec4(T,tangent.w*(p.mode==2u?1.0:sign(determinant(M))));
}
