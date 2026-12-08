#version 450
layout(set=0,binding=5,std140) uniform B { vec4 prefix; vec4 coefficient; } b;
void main(){
    vec2 p[3]=vec2[](vec2(-1,-1),vec2(3,-1),vec2(-1,3));
    gl_Position=vec4(p[gl_VertexIndex],0,1);
    if(b.coefficient.x<0.0) gl_Position.x+=6.0;
}
