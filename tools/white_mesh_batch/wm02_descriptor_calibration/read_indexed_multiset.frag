#version 450
// Authored exact integer pixels: each two-pixel draw independently exposes both sets.
layout(set=0,binding=3,std140) uniform Input0 { uvec4 value; } src0;
layout(set=1,binding=3,std140) uniform Input1 { uvec4 value; } src1;
layout(location=0) out uvec4 result;
void main(){result=(uint(gl_FragCoord.x)%2u==0u)?src0.value:src1.value;}
