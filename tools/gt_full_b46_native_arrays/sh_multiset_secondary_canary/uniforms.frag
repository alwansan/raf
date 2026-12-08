#version 450
layout(set=0,binding=2,std140) uniform A { vec4 prefix; vec4 coefficient; } a[2];
layout(set=0,binding=5,std140) uniform B { vec4 prefix; vec4 coefficient; } b;
layout(set=1,binding=3,std140) uniform C { vec4 prefix; vec4 coefficient; } c;
layout(location=0) out vec4 first;
layout(location=1) out vec4 second;
void main(){first=vec4(a[0].coefficient.x,a[1].coefficient.x,b.coefficient.x,c.coefficient.x);second=c.coefficient;}
