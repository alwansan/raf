#version 450
layout(push_constant) uniform Input { vec4 value; } inputValue;
layout(location=0) out vec4 color0;
layout(location=1) out vec4 color1;
void main() {
    color0 = inputValue.value;
    color1 = vec4(0.875,0.625,0.375,0.125);
}
