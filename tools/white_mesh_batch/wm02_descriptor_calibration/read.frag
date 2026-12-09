#version 450
// Exact integer output avoids color conversion and quantization.
layout(set=0,binding=3,std140) uniform Input { uvec4 value; } src;
layout(location=0) out uvec4 result;
void main(){result=src.value;}
