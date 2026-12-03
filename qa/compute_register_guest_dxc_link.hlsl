// Authored equivalent of the earlier two-entry assembly fixture.
[[vk::binding(0,0)]] StructuredBuffer<uint> Source : register(t0,space0);
[[vk::binding(1,0)]] RWStructuredBuffer<uint> OutputA : register(u0,space0);
[[vk::binding(3,0)]] RWStructuredBuffer<uint> OutputB : register(u1,space0);
[numthreads(4,1,1)]
void KernelA(uint3 id : SV_DispatchThreadID) {
    if (id.x < 13) OutputA[id.x]=3*Source[id.x]+100+id.x;
}
[numthreads(8,1,1)]
void KernelB(uint3 id : SV_DispatchThreadID) {
    if (id.x < 13) OutputB[id.x]=5*Source[id.x]+200+2*id.x;
}
