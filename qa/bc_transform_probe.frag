#version 450
layout(set=0,binding=0) uniform sampler2D src;
layout(location=0) in vec2 v_uv;
layout(location=1) flat in vec3 v_n;
layout(location=2) flat in vec4 v_t;
layout(location=0) out vec4 color;
void main(){
    ivec2 xy=clamp(ivec2(floor(v_uv*4.0)),ivec2(0),ivec2(3));
    vec4 q=texelFetch(src,xy,0);
    vec2 n=q.ag*2.0-1.0;
    float z=sqrt(max(0.0,1.0-dot(n,n)));
    vec3 B=cross(v_n,v_t.xyz)*v_t.w;
    vec3 world=v_t.xyz*n.x+B*n.y+v_n*z;
    color=vec4(world*0.5+0.5,clamp(dot(world,vec3(0.36,0.8,0.48)),0.0,1.0));
}
