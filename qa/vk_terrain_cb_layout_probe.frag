#version 450
layout(location=0) flat in uvec4 fromVertex;
layout(location=0) out uvec4 color;
layout(std140,set=0,binding=1) uniform Parameters {
    layout(offset=16) mat2x3 columns;
    layout(row_major,offset=64) mat2x3 rows;
    layout(offset=128) uvec2 pairs[2];
    layout(offset=176) uvec4 tags;
} u;
uint six(mat2x3 m){
    return uint(m[0][0])|(uint(m[0][1])<<5)|(uint(m[0][2])<<10)|(uint(m[1][0])<<15)|(uint(m[1][1])<<20)|(uint(m[1][2])<<25);
}
uint four(uvec4 v){return v.x|(v.y<<5)|(v.z<<10)|(v.w<<15);}
uvec4 payload(){return uvec4(six(u.columns),six(u.rows),four(uvec4(u.pairs[0],u.pairs[1])),four(u.tags));}
void main(){color=(uint(gl_FragCoord.x)%2u==0u)?fromVertex:payload();}
