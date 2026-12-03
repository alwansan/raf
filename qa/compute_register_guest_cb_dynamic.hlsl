// Authored two-view/two-sampler association control. No game resources.
[[vk::binding(2,0)]] cbuffer Params : register(b0,space0) {
    uint count;
    uint bias;
    uint2 padding;
    uint4 table[4];
};
[[vk::binding(7,0)]] StructuredBuffer<uint> InputValues : register(t0,space0);
[[vk::binding(8,0)]] Texture2D<float4> InputTexture : register(t1,space0);
[[vk::binding(9,0)]] Texture2D<float4> OtherTexture : register(t2,space0);
[[vk::binding(11,0)]] RWStructuredBuffer<uint> OutputValues : register(u0,space0);
[[vk::binding(13,0)]] SamplerState InputSampler : register(s0,space0);
[[vk::binding(14,0)]] SamplerState OtherSampler : register(s1,space0);
[numthreads(4,1,1)]
void Kernel(uint3 id : SV_DispatchThreadID) {
    if (id.x < count) {
        float4 a=InputTexture.SampleLevel(InputSampler,float2(0.25,0.25),0.0);
        float4 b=OtherTexture.SampleLevel(OtherSampler,float2(0.25,0.25),0.0);
        OutputValues[id.x]=InputValues[id.x]+bias+table[id.x & 3u].x+uint(a.x*255.0+0.5)+3u*uint(b.x*255.0+0.5);
    }
}
