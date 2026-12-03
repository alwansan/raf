// Authored HLSL resource-register namespace probe. No game data.
#ifdef QA_EXPLICIT
#define SLOT(n) [[vk::binding(n, 0)]]
#else
#define SLOT(n)
#endif
SLOT(2) cbuffer Params : register(b0, space0) {
    uint count;
    uint bias;
    uint2 padding;
};
SLOT(7) StructuredBuffer<uint> InputValues : register(t0, space0);
SLOT(8) Texture2D<float4> InputTexture : register(t1, space0);
SLOT(11) RWStructuredBuffer<uint> OutputValues : register(u0, space0);
SLOT(13) SamplerState InputSampler : register(s0, space0);
[numthreads(4,1,1)]
void Kernel(uint3 id : SV_DispatchThreadID) {
    if (id.x < count) {
        float4 sampleValue = InputTexture.SampleLevel(InputSampler,float2(0.25,0.25),0.0);
        OutputValues[id.x] = InputValues[id.x] + bias + uint(sampleValue.x*255.0+0.5);
    }
}
