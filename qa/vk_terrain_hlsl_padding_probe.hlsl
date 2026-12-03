// Authored only. Two valid stage-local array layouts; no original shader.
#if defined(RAFT_VERTEX) == defined(RAFT_FRAGMENT)
#error Select exactly one stage
#endif
struct Varyings {
    float4 position : SV_Position;
    [[vk::location(0)]] nointerpolation uint4 payload : TEXCOORD0;
};
#if defined(RAFT_VERTEX)
[[vk::binding(0,0)]]
#else
[[vk::binding(1,0)]]
#endif
cbuffer Globals {
    uint2 dataPairs[3] : packoffset(c1);
    uint4 tags : packoffset(c4);
};
uint packPair(uint2 v){return v.x+32u*v.y;}
uint packTags(){return tags.x|(tags.y<<5)|(tags.z<<10)|(tags.w<<15);}
uint4 payloadAt(uint rot){
    return uint4(packPair(dataPairs[rot]),packPair(dataPairs[(rot+1u)%3u]),packPair(dataPairs[(rot+2u)%3u]),packTags());
}
#if defined(RAFT_VERTEX)
struct VertexIn { [[vk::location(0)]] uint2 grid : POSITION; };
Varyings main(VertexIn input) {
    Varyings o;
    o.position=float4(float2(input.grid)*0.25-1.0,0.25,1.0);
    o.payload=payloadAt(0u);
    return o;
}
#else
uint4 main(Varyings input) : SV_Target0 {
    uint x=uint(input.position.x);
    return (x%2u==0u)?input.payload:payloadAt((x/2u)%3u);
}
#endif
