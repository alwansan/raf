// Authored equivalents of the previously executed GLSL storage texel fixture.
// No original game resources or Unity compiler claims.
[[vk::binding(0,0)]] [[vk::image_format("rgba32f")]] RWBuffer<float4> wide : register(u0,space0);
[[vk::binding(1,0)]] [[vk::image_format("rgba16f")]] RWBuffer<float4> narrow : register(u1,space0);
[numthreads(2,2,1)]
void main(uint3 tid : SV_DispatchThreadID) {
    int index=int(tid.x)+4*int(tid.y);
    float x=float(tid.x), y=float(tid.y);
    wide[index]=float4(x+4*y,2*x-y,3*y+x,1+x-y);
    narrow[index]=float4(2*x+4*y,x-y,2*y+x,1+2*x-y);
}
