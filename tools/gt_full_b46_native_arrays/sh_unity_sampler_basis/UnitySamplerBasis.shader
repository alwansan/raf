// Authored only: one-hot texel weights, no original material or shader.
Shader "Hidden/GT/UnitySamplerBasis" {
 Properties {
  _GTBasis ("Basis", 2D) = "white" {}
  _ProbeUV ("UV", Vector) = (0.25,0.25,0,0)
  _ProbeMode ("Mode", Float) = 0
  _ProbeStage ("Stage", Float) = 0
 }
 SubShader { Cull Off ZWrite Off ZTest Always
  Pass {
   HLSLPROGRAM
   #pragma target 5.0
   #pragma only_renderers vulkan
   #pragma use_dxc vulkan
   #pragma vertex gt_vs_main
   #pragma fragment gt_fs_main
   #include "UnityCG.cginc"
   Texture2D<float4> _GTBasis;
   SamplerState sampler_GTBasis;
   SamplerState gt_point_clamp_sampler, gt_linear_clamp_sampler;
   float4 _ProbeUV;
   float _ProbeMode, _ProbeStage;
   float4 Manual(float2 uv) {
     float2 s=uv*2.0-0.5;
     int2 i=int2(floor(s)); float2 f=frac(s);
     int2 lo=int2(0,0), hi=int2(1,1);
     float4 a=_GTBasis.Load(int3(clamp(i,lo,hi),0));
     float4 b=_GTBasis.Load(int3(clamp(i+int2(1,0),lo,hi),0));
     float4 c=_GTBasis.Load(int3(clamp(i+int2(0,1),lo,hi),0));
     float4 d=_GTBasis.Load(int3(clamp(i+int2(1,1),lo,hi),0));
     return lerp(lerp(a,b,f.x),lerp(c,d,f.x),f.y);
   }
   float4 Measure() {
     if(_ProbeMode>3.5) return Manual(_ProbeUV.xy);
     if(_ProbeMode>2.5) return _GTBasis.SampleLevel(gt_linear_clamp_sampler,_ProbeUV.xy,0);
     if(_ProbeMode>1.5) return _GTBasis.SampleLevel(gt_point_clamp_sampler,_ProbeUV.xy,0);
     return _GTBasis.SampleLevel(sampler_GTBasis,_ProbeUV.xy,0);
   }
   struct GTOut { float4 pos:SV_POSITION; [[vk::location(0)]] nointerpolation float4 value:TEXCOORD0; };
   struct GTIn { [[vk::location(0)]] nointerpolation float4 value:TEXCOORD0; };
   GTOut gt_vs_main(appdata_img v) {
      GTOut o; o.pos=UnityObjectToClipPos(v.vertex); o.value=Measure(); return o;
   }
   float4 gt_fs_main(GTIn i):SV_Target {return _ProbeStage<0.5?i.value:Measure();}
   ENDHLSL
  }
 }
 Fallback Off
}
