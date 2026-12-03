#version 450
layout(location=0) in uvec2 grid;
layout(location=1) in uint heightValue;
layout(location=2) in uint w4;
layout(location=3) in uint auxValue;
layout(location=0) smooth out vec2 perspectivePayload;
layout(location=1) noperspective out float affinePayload;
layout(location=2) flat out uint flatPayload;
void main(){
    float w=float(w4)*0.25;
    vec2 ndc=vec2(grid)*0.25-1.0;
    gl_Position=vec4(ndc*w,0.25*w,w);
    perspectivePayload=vec2(float(heightValue),float(auxValue));
    affinePayload=float(heightValue);
    flatPayload=heightValue;
}
