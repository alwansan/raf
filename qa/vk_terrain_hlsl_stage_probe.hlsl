// Authored data only; each compiled entry selects exactly one Globals declaration.
#if defined(RAFT_VERTEX) == defined(RAFT_FRAGMENT)
#error Select exactly one stage
#endif
struct Varyings {
    float4 position : SV_Position;
    [[vk::location(0)]] nointerpolation uint4 payload : TEXCOORD0;
};
#if defined(RAFT_VERTEX)
[[vk::binding(0,0)]] cbuffer Globals {
    uint4 first : packoffset(c1);
    uint4 second : packoffset(c3);
};
struct VertexIn { [[vk::location(0)]] uint2 grid : POSITION; };
Varyings main(VertexIn input) {
    Varyings o;
    o.position=float4(float2(input.grid)*0.25-1.0,0.25,1.0);
#if defined(RAFT_UNUSED)
    o.payload=uint4(3,5,7,11);
#else
    o.payload=first+32u*second;
#endif
    return o;
}
#else
[[vk::binding(1,0)]] cbuffer Globals {
    uint4 first : packoffset(c2);
    uint4 second : packoffset(c4);
};
uint4 main(Varyings input) : SV_Target0 {
#if defined(RAFT_UNUSED)
    return ((uint(input.position.x)%2u)==0u)?input.payload:uint4(3,5,7,11);
#else
    return ((uint(input.position.x)%2u)==0u)?input.payload:first+32u*second;
#endif
}
#endif
