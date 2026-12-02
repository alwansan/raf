#version 450
layout(location=0) noperspective in vec3 value;
layout(location=0) out uvec4 color;
void main(){color=uvec4(uvec3(round(value*4.0)),255u);}
