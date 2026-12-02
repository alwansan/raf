#version 450
layout(location=0) flat out uint layer;
void main(){
    vec2 v=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
    gl_Position=vec4(v*2.0-1.0,0.0,1.0);
    layer=uint(gl_InstanceIndex);
}
