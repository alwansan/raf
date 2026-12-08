#version 450
layout(set=0,binding=2,std140) uniform A { vec4 prefix; vec4 coefficient; } a;
layout(set=0,binding=5,std140) uniform B { vec4 prefix; vec4 coefficient; } b;
layout(location=0) out vec4 first;
layout(location=1) out vec4 second;
void main(){ first=a.coefficient; second=b.coefficient; }
