#version 450
layout(set=0,binding=0) uniform sampler2D fft_result;
layout(location=0) out vec4 color;
void main() {
    ivec2 p=ivec2(gl_FragCoord.xy);
    vec2 v=textureLod(fft_result,(vec2(p)+vec2(1.0))/4.0,0.0).rg;
    const float opacity[4]=float[4](0.0,0.25,0.5,1.0);
    // Straight (not premultiplied) color, all inputs are binary fractions.
    color=vec4(v/256.0+0.5,float(1+p.x+4*p.y)/32.0,opacity[p.x]);
}
