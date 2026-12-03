// Authored stage-local register declarations, no game resources.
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
struct VertexIn { [[vk::location(0)]] uint2 grid : POSITION; };
Varyings main(VertexIn input) {
    Varyings o;
    o.position=float4(float2(input.grid)*0.25-1.0,0.25,1.0);
    o.payload=first+32u*second;
    return o;
}
#else
cbuffer StageFirst : register(b3, space0) { uint4 first : packoffset(c2); };
cbuffer StageSecond : register(b7, space0) { uint4 second : packoffset(c4); };
uint4 main(Varyings input) : SV_Target0 {
    return ((uint(input.position.x)%2u)==0u)?input.payload:first+32u*second;
}
#endif
