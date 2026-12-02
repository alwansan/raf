#version 450
layout(location=0) in uvec2 grid;
layout(location=1) in uint heightValue;
layout(location=0) noperspective out vec3 value;
void main(){
    vec2 p=vec2(grid);
    gl_Position=vec4(p*0.5-1.0,float(heightValue)/65536.0,1.0);
    value=vec3(float(heightValue),p);
}
