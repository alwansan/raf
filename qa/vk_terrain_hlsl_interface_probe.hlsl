// Authored unused inputs for strict post-cleanup interface testing.
#if defined(RAFT_VERTEX) == defined(RAFT_FRAGMENT)
#error Select exactly one stage
#endif
struct Varyings {
    float4 position : SV_Position;
    [[vk::location(0)]] nointerpolation uint4 payload : TEXCOORD0;
};
#if defined(RAFT_VERTEX)
cbuffer StageFirst : register(b2, space0) { uint4 first : packoffset(c1); };
cbuffer StageSecond : register(b5, space0) { uint4 second : packoffset(c3); };
struct VertexIn { [[vk::location(0)]] uint2 grid : POSITION; [[vk::location(3)]] uint4 unusedMesh : TEXCOORD3; };
Varyings main(VertexIn input) {
    Varyings o;
    o.position=float4(float2(input.grid)*0.25-1.0,0.25,1.0);
    o.payload=first+32u*second;
    return o;
}
#else
cbuffer StageFirst : register(b3, space0) { uint4 first : packoffset(c2); };
cbuffer StageSecond : register(b7, space0) { uint4 second : packoffset(c4); };
struct FragmentIn {
    float4 position : SV_Position;
    [[vk::location(0)]] nointerpolation uint4 payload : TEXCOORD0;
    [[vk::location(4)]] nointerpolation uint4 unusedFragment : TEXCOORD4;
};
uint4 main(FragmentIn input) : SV_Target0 {
    return ((uint(input.position.x)%2u)==0u)?input.payload:first+32u*second;
}
#endif
