#version 450
layout(push_constant) uniform State { uint width; uint phase; } state;
layout(location=0) out vec4 color;
const vec3 palette[6]=vec3[6](vec3(1,0,0),vec3(0,1,0),vec3(0,0,1),vec3(1,1,0),vec3(0,1,1),vec3(1,0,1));
const uvec2 pairs[12]=uvec2[12](uvec2(0,1),uvec2(1,0),uvec2(2,3),uvec2(3,2),uvec2(4,5),uvec2(5,4),uvec2(0,2),uvec2(2,0),uvec2(1,5),uvec2(5,1),uvec2(3,4),uvec2(4,3));
void main(){
    uvec2 pair=pairs[state.phase];
    color=vec4(palette[gl_FragCoord.x<float(state.width)*0.5?pair.x:pair.y],1);
}
