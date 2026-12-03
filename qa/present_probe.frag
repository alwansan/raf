#version 450
layout(push_constant) uniform State { uint width; uint phase; } state;
layout(location=0) out vec4 color;
void main(){
    bool red=(gl_FragCoord.x<float(state.width)*0.5)!=(state.phase!=0u);
    color=red?vec4(1,0,0,1):vec4(0,1,0,1);
}
