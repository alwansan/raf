#version 450
layout(set=0,binding=0) uniform sampler2D fft_result;
layout(location=0) out vec4 color;
void main() {
    ivec2 p=ivec2(gl_FragCoord.xy);
    vec2 uv=(vec2(p)+vec2(1.0))/4.0;
    vec2 v=textureLod(fft_result,uv,0.0).rg;
    color=vec4(v,float(p.x+4*p.y),1.0);
}
