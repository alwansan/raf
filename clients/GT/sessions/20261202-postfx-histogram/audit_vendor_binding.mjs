// Pinned upstream source audit; accepts a local checkout of the public vendor tree only.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
const files={
  "compute": [
    "PostProcessing/Resources/Shaders/EyeHistogram.compute",
    "6ae7e4dde5a2c01ea982d6b780dd4951c9cd22b6"
  ],
  "include": [
    "PostProcessing/Resources/Shaders/EyeAdaptation.cginc",
    "f2d1e1def735552d7d9404eefa44f9803086d674"
  ],
  "common": [
    "PostProcessing/Resources/Shaders/Common.cginc",
    "d70f2e5cc4cc9fedd74fd1c59f3003df7459bdd6"
  ],
  "shader": [
    "PostProcessing/Resources/Shaders/EyeAdaptation.shader",
    "8ec509d6ff4823a8b0b390f3d2fea27ca0bd6bbc"
  ],
  "component": [
    "PostProcessing/Runtime/Components/EyeAdaptationComponent.cs",
    "c5e319791c6be5061669b43ababd26155349f2e0"
  ],
  "model": [
    "PostProcessing/Runtime/Models/EyeAdaptationModel.cs",
    "aa2020b815473b27886f56b340d1856ae5eb2732"
  ]
};
function utf8(s){return Array.from(encodeURIComponent(s).match(/%[0-9A-F]{2}|./g)||[],x=>x[0]==="%"?parseInt(x.slice(1),16):x.charCodeAt(0));}
function gitblob(s){
 const b=utf8(s); const a=utf8("blob "+b.length+"\0").concat(b), bits=a.length*8;
 a.push(128); while(a.length%64!==56)a.push(0); for(let i=7;i>=0;i--)a.push(Math.floor(bits/Math.pow(256,i))&255);
 const rot=(x,n)=>(x<<n)|(x>>>(32-n));
 let h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0];
 for(let p=0;p<a.length;p+=64){
  const w=[];for(let i=0;i<16;i++)w[i]=(a[p+4*i]<<24)|(a[p+4*i+1]<<16)|(a[p+4*i+2]<<8)|a[p+4*i+3];
  for(let i=16;i<80;i++)w[i]=rot(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);
  let [aa,bb,cc,dd,ee]=h;
  for(let i=0;i<80;i++){let f,k;if(i<20){f=(bb&cc)|(~bb&dd);k=0x5a827999;}else if(i<40){f=bb^cc^dd;k=0x6ed9eba1;}else if(i<60){f=(bb&cc)|(bb&dd)|(cc&dd);k=0x8f1bbcdc;}else{f=bb^cc^dd;k=0xca62c1d6;}let t=(rot(aa,5)+f+ee+k+w[i])|0;ee=dd;dd=cc;cc=rot(bb,30);bb=aa;aa=t;}
  h=h.map((x,i)=>(x+[aa,bb,cc,dd,ee][i])|0);
 }
 return h.map(x=>(x>>>0).toString(16).padStart(8,"0")).join("");
}
function audit(raw,files){
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const need=(ok,label)=>{if(!ok)throw Error(label)};
 for(const [key,[,sha]] of Object.entries(files))need(gitblob(raw[key])===sha,"source_pin_"+key);
 const strip=s=>s.replace(/\/\*[\s\S]*?\*\//g,"").replace(/\/\/[^\r\n]*/g,"");
 const t=Object.fromEntries(Object.entries(raw).map(([k,s])=>[k,strip(s)]));
 const extract=(s,re)=>Array.from(s.matchAll(re),m=>m[1]);
 const includes=s=>extract(s,/^\s*#include\s+"([^"]+)"/gm);
 const dims=Object.fromEntries(Array.from(t.include.matchAll(/^\s*#define\s+(HISTOGRAM_BINS|HISTOGRAM_THREAD_X|HISTOGRAM_THREAD_Y)\s+(\d+)\s*$/gm),m=>[m[1],Number(m[2])]));
 need(eq(dims,{HISTOGRAM_BINS:64,HISTOGRAM_THREAD_X:16,HISTOGRAM_THREAD_Y:16}),"include_dims");
 const cdims=Object.fromEntries(Array.from(t.component.matchAll(/\bconst int k_(HistogramBins|HistogramThreadX|HistogramThreadY)\s*=\s*(\d+)\s*;/g),m=>[m[1],Number(m[2])]));
 need(eq(cdims,{HistogramBins:64,HistogramThreadX:16,HistogramThreadY:16}),"component_dims");
 const kernels=Array.from(t.compute.matchAll(/#pragma\s+kernel\s+(\w+)\s*\[numthreads\(([^)]+)\)\]\s*void\s+(\w+)\s*\(/g),m=>[m[1],m[2].split(",").map(v=>v.trim()),m[3]]);
 need(eq(kernels,[["KEyeHistogram",["HISTOGRAM_THREAD_X","HISTOGRAM_THREAD_Y","1"],"KEyeHistogram"],["KEyeHistogramClear",["HISTOGRAM_THREAD_X","1","1"],"KEyeHistogramClear"]]),"kernel_abi");
 need(eq(extract(t.component,/m_EyeCompute\.FindKernel\("([^"]+)"\)/g),["KEyeHistogramClear","KEyeHistogram"]),"dispatch_order");
 need(t.component.includes('Resources.Load<ComputeShader>("Shaders/EyeHistogram")')&&t.component.includes('new ComputeBuffer(k_HistogramBins, sizeof(uint))'),"resource_buffer");
 const normalized=t.component.replace(/\s+/g,"");
 const seq=["FindKernel(\"KEyeHistogramClear\")","SetBuffer(kernel,Uniforms._Histogram,m_HistogramBuffer)","Dispatch(kernel,Mathf.CeilToInt(k_HistogramBins/(float)k_HistogramThreadX),1,1)","FindKernel(\"KEyeHistogram\")","SetBuffer(kernel,Uniforms._Histogram,m_HistogramBuffer)","SetTexture(kernel,Uniforms._Source,rt)","SetVector(Uniforms._ScaleOffsetRes,scaleOffsetRes)","Dispatch(kernel,Mathf.CeilToInt(rt.width/(float)k_HistogramThreadX),Mathf.CeilToInt(rt.height/(float)k_HistogramThreadY),1)","material.SetBuffer(Uniforms._Histogram,m_HistogramBuffer)"];
 let pos=0;for(const s of seq){const i=normalized.indexOf(s,pos);need(i>=0,"binding_order");pos=i+s.length;}
 need(/RWStructuredBuffer<uint>\s+_Histogram\s*;/.test(t.compute)&&/Texture2D<float4>\s+_Source\s*;/.test(t.compute)&&/float4\s+_ScaleOffsetRes\s*;/.test(t.compute)&&/StructuredBuffer<uint>\s+_Histogram\s*;/.test(t.shader),"typed_bindings");
 const propIDs=Object.fromEntries(Array.from(t.component.matchAll(/\b(\w+)\s*=\s*Shader\.PropertyToID\("([^"]+)"\)/g),m=>[m[1],m[2]]));
 const materialProperties=[...new Set(extract(t.component,/\bmaterial\.Set(?:Buffer|Vector|Float)\(Uniforms\.(\w+),/g))].sort();
 const expected=["_DebugWidth","_ExposureCompensation","_Histogram","_Params","_ScaleOffsetRes","_Speed"];
 need(eq(materialProperties,expected)&&expected.every(k=>propIDs[k]===k&&new RegExp("\\b(?:float[24]?|int|StructuredBuffer<uint>)\\s+"+k+"\\s*;").test(t.shader)),"material_properties");
 need(["_Histogram","_Source","_ScaleOffsetRes"].every(k=>propIDs[k]===k),"compute_properties");
 const pass=Array.from(t.shader.matchAll(/\bPass\s*\{\s*CGPROGRAM\s*#pragma\s+vertex\s+(\w+)\s*#pragma\s+fragment\s+(\w+)\s*ENDCG\s*\}/g),m=>[m[1],m[2]]);
 need(eq(pass,[["VertDefault","FragAdaptProgressive"],["VertDefault","FragAdaptFixed"],["VertEditorHisto","FragEditorHisto"]]),"pass_order");
 need((t.shader.match(/\bPass\s*\{/g)||[]).length===3,"pass_count");
 need(/enum\s+EyeAdaptationType\s*\{\s*Progressive\s*,\s*Fixed\s*\}/.test(t.model)&&normalized.includes("Graphics.Blit(null,m_CurrentAutoExposure,material,(int)EyeAdaptationModel.EyeAdaptationType.Fixed)")&&normalized.includes("Graphics.Blit(src,dst,material,(int)settings.adaptationType)")&&normalized.includes("Graphics.Blit(null,m_DebugHistogram,material,2)"),"pass_consumers");
 need(t.shader.includes('Shader "Hidden/Post FX/Eye Adaptation"')&&t.component.includes('materialFactory.Get("Hidden/Post FX/Eye Adaptation")'),"shader_lookup");
 need(/#pragma\s+multi_compile\s+__\s+AUTO_KEY_VALUE\b/.test(t.shader)&&t.component.includes('material.EnableKeyword("AUTO_KEY_VALUE")'),"keyword_route");
 need(eq(includes(t.compute),["Common.cginc","EyeAdaptation.cginc"])&&eq(includes(t.shader),["UnityCG.cginc","Common.cginc","EyeAdaptation.cginc"])&&eq(includes(t.common),["UnityCG.cginc"])&&eq(includes(t.include),[]),"include_graph");
 need(t.compute.includes("dispatchThreadId.x < (uint)_ScaleOffsetRes.z && dispatchThreadId.y < (uint)_ScaleOffsetRes.w")&&t.compute.includes("dispatchThreadId < HISTOGRAM_BINS"),"dispatch_bounds");
 need(t.shader.includes("uint ix = (uint)(round(i.uv.x * HISTOGRAM_BINS));")&&t.shader.includes("_Histogram[ix]")&&normalized.includes("newRenderTexture(256,128,0,RenderTextureFormat.ARGB32)"),"debug_index_source");
 // Mathematical diagnostic only: assume canonical unmodified pixel-centre UV,
 // not measured Unity interpolation or a device read.
 const debugIndices=Array.from({length:256},(_,i)=>Math.floor(((i+0.5)/256)*64+0.5));
 return {status:"OBSERVED_PINNED_UPSTREAM_SOURCE_CONTRACT",source_blobs:6,kernels:2,clear_before_gather:true,typed_compute_bindings:3,material_property_bindings:6,passes:3,pass_indices:[0,1,2],keyword_routes:2,include_edges:6,bins:64,group:[16,16,1],debug_pixel_center_arithmetic:{assumed_width:256,bin_count:64,index_equal_bin_count:debugIndices.filter(i=>i===64).length,outside_count:debugIndices.filter(i=>i>=64).length,actual_gpu_observed:false},original_raft_equivalence:false,unity_import:false,device:false,XAPK:false};
}
const dir=process.argv[2];if(!dir)throw Error('Specify pinned public PostProcessing checkout');
const raw=Object.fromEntries(Object.entries(files).map(([k,[p]])=>[k,readFileSync(join(dir,p),'utf8')]));
console.log(JSON.stringify(audit(raw,files),null,2));
