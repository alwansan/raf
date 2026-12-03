#version 450
layout(location=0) in uvec2 grid;
layout(location=0) flat out uvec4 fromVertex;
layout(std140,set=0,binding=0) uniform Parameters {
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
void main(){
    gl_Position=vec4(vec2(grid)*0.25-1.0,0.25,1.0);
    fromVertex=payload();
}
