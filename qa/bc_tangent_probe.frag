#version 450
layout(set=0,binding=0) uniform sampler2D src;
layout(push_constant) uniform Params {uint mode;} p;
layout(location=0) in vec2 v_uv;
layout(location=1) flat in vec3 v_n;
layout(location=2) flat in vec4 v_t;
layout(location=0) out vec4 color;
void main(){
    ivec2 xy=clamp(ivec2(floor(v_uv*4.0)),ivec2(0),ivec2(3));
    if(p.mode==3u)xy.x=3-xy.x;
    vec4 q=texelFetch(src,xy,0);
    vec2 n=q.ag*2.0-1.0;
    float z=sqrt(max(0.0,1.0-dot(n,n)));
    vec3 N=normalize(v_n);
    vec3 T=p.mode==2u?vec3(1,0,0):normalize(v_t.xyz);
    T=normalize(T-dot(T,N)*N);
    vec3 B=cross(N,T)*(p.mode==1u?1.0:v_t.w);
    vec3 world=T*n.x+B*n.y+N*z;
    color=vec4(world*0.5+0.5,clamp(dot(world,vec3(0.36,0.48,0.8)),0.0,1.0));
}
