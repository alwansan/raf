// Static SPIR-V consumer census; no shader names, IDs or program bytes in output.
// OpSampledImage construction is not an executed sample or even a sampling site.
// Unsupported SSA uses remain unclassified. Run only on caller-owned private SPIR-V.
import fs from "node:fs";
import {spawnSync} from "node:child_process";
function classify(disassembly){
 const need=(ok)=>{if(!ok)throw Error("disassembly_contract")};
 need(typeof disassembly==="string"&&disassembly.length>0&&disassembly.length<=8*1024*1024);
 const id=x=>/^%[1-9][0-9]*$/.test(x??"");
 const instructions=[],defs=new Map();
 for(const line of disassembly.split(/\r?\n/)){
   const s=line.trim();if(!s||s.startsWith(";"))continue;
   const m=/^(?:(%[1-9][0-9]*)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$/.exec(s);need(m);
   const r={result:m[1]??null,op:m[2],args:(m[3]??"").trim().split(/\s+/).filter(Boolean)};
   if(r.result){need(!defs.has(r.result));defs.set(r.result,r)}
   instructions.push(r);
 }
 need(instructions.length>0&&instructions.length<=200000);
 const pairs=new Map(),images=new Map();
 const info=()=>({sampling_sites:0,extract_sites:0,other_uses:0});
 for(const r of instructions){
   if(r.op==="OpSampledImage"){need(r.result&&r.args.length===3&&r.args.every(id));pairs.set(r.result,info())}
 }
 for(const r of instructions){
   if(r.op==="OpImage"){need(r.result&&r.args.length===2&&r.args.every(id));images.set(r.result,{parent:r.args[1],direct_sites:0,query_sites:0,other_uses:0})}
 }
 const sampleOps=new Set(["OpImageSampleImplicitLod","OpImageSampleExplicitLod","OpImageSampleDrefImplicitLod","OpImageSampleDrefExplicitLod","OpImageSampleProjImplicitLod","OpImageSampleProjExplicitLod","OpImageSampleProjDrefImplicitLod","OpImageSampleProjDrefExplicitLod","OpImageGather","OpImageDrefGather","OpImageSparseSampleImplicitLod","OpImageSparseSampleExplicitLod","OpImageSparseSampleDrefImplicitLod","OpImageSparseSampleDrefExplicitLod","OpImageSparseSampleProjImplicitLod","OpImageSparseSampleProjExplicitLod","OpImageSparseSampleProjDrefImplicitLod","OpImageSparseSampleProjDrefExplicitLod","OpImageSparseGather","OpImageSparseDrefGather"]);
 const directOps=new Set(["OpImageFetch","OpImageSparseFetch","OpImageRead","OpImageSparseRead","OpImageWrite"]);
 const queryOps=new Set(["OpImageQueryFormat","OpImageQueryOrder","OpImageQuerySizeLod","OpImageQuerySize","OpImageQueryLevels","OpImageQuerySamples"]);
 const ignored=new Set(["OpName","OpMemberName","OpDecorate","OpDecorateId","OpDecorateString","OpMemberDecorate","OpMemberDecorateString","OpGroupDecorate","OpGroupMemberDecorate","OpLine","OpNoLine","OpSource","OpSourceContinued","OpSourceExtension","OpString","OpModuleProcessed"]);
 let sampleSites=0,unknownSampleSites=0,directSites=0,directFromExtract=0,directFromLoad=0,directOther=0,querySites=0;
 for(const r of instructions){
   if(ignored.has(r.op))continue;
   const sample=sampleOps.has(r.op),direct=directOps.has(r.op),query=queryOps.has(r.op),extract=r.op==="OpImage";
   const index=r.op==="OpImageWrite"?0:1,operand=r.args[index];
   if(sample){sampleSites++;if(!pairs.has(operand))unknownSampleSites++}
   if(direct){
     directSites++;
     if(images.has(operand))directFromExtract++;
     else if(defs.get(operand)?.op==="OpLoad")directFromLoad++;
     else directOther++;
   }
   if(query)querySites++;
   for(let i=0;i<r.args.length;i++){
     const a=r.args[i],p=pairs.get(a),im=images.get(a);
     if(p){if(i===1&&sample)p.sampling_sites++;else if(i===1&&extract)p.extract_sites++;else p.other_uses++}
     if(im){if(i===index&&direct)im.direct_sites++;else if(i===index&&query)im.query_sites++;else im.other_uses++}
   }
 }
 const q={sample_only:0,extract_only:0,sample_and_extract:0,unused:0,other_consumer:0};
 let otherPairUses=0,extractSites=0;
 for(const p of pairs.values()){
   otherPairUses+=p.other_uses;extractSites+=p.extract_sites;
   if(p.other_uses)q.other_consumer++;
   else if(p.sampling_sites&&p.extract_sites)q.sample_and_extract++;
   else if(p.sampling_sites)q.sample_only++;
   else if(p.extract_sites)q.extract_only++;
   else q.unused++;
 }
 let extractionOtherUses=0,unknownExtractionParents=0,extractDirect=0,extractQuery=0,extractUnused=0;
 for(const im of images.values()){
   if(!pairs.has(im.parent))unknownExtractionParents++;
   extractionOtherUses+=im.other_uses;
   if(im.direct_sites)extractDirect++;
   if(im.query_sites)extractQuery++;
   if(!im.direct_sites&&!im.query_sites&&!im.other_uses)extractUnused++;
 }
 need(Object.values(q).reduce((a,b)=>a+b,0)===pairs.size&&directSites===directFromExtract+directFromLoad+directOther&&extractSites+unknownExtractionParents===images.size);
 return {schema:"RAFT_SAMPLED_IMAGE_CONSUMER_CENSUS_V1",sampled_image_constructions:pairs.size,construction_classes:q,static_sampling_sites:sampleSites,unresolved_sampling_sites:unknownSampleSites,extraction_sites:images.size,unknown_extraction_parents:unknownExtractionParents,extractions_with_direct_consumer:extractDirect,extractions_with_query_consumer:extractQuery,unused_extractions:extractUnused,direct_image_sites:directSites,direct_from_extraction:directFromExtract,direct_from_load:directFromLoad,direct_other_provenance:directOther,query_sites:querySites,unclassified_pair_uses:otherPairUses,unclassified_extraction_uses:extractionOtherUses,known_direct_ssa_consumers_only:unknownSampleSites===0&&unknownExtractionParents===0&&otherPairUses===0&&extractionOtherUses===0&&directOther===0,descriptor_binding_verified:false,executed_invocations_verified:false,original_runtime_verified:false};
}
function selfTest(){
 const src=`%1 = OpLoad %90 %80
%2 = OpLoad %91 %81
%3 = OpSampledImage %92 %1 %2
%4 = OpImageSampleImplicitLod %93 %3 %94
%5 = OpSampledImage %92 %1 %2
%6 = OpImageSampleExplicitLod %93 %5 %94 Lod %95
%7 = OpSampledImage %92 %1 %2
%8 = OpImage %90 %7
%9 = OpImageFetch %93 %8 %96 Lod %97`;
 let n=0;
 function good(s,p){if(!p(classify(s)))throw Error("control_failure");n++}
 function bad(s){let rejected=false;try{classify(s)}catch{rejected=true}if(!rejected)throw Error("negative");n++}
 good(src,r=>r.sampled_image_constructions===3&&r.static_sampling_sites===2&&r.construction_classes.sample_only===2&&r.construction_classes.extract_only===1&&r.direct_from_extraction===1&&r.known_direct_ssa_consumers_only);
 good(src+"\n%10 = OpImageSampleImplicitLod %93 %7 %94",r=>r.construction_classes.sample_and_extract===1&&r.static_sampling_sites===3);
 good(src.replace("%9 = OpImageFetch %93 %8 %96 Lod %97","%9 = OpImageFetch %93 %1 %96 Lod %97"),r=>r.direct_from_load===1&&r.unused_extractions===1);
 good(src+"\n%10 = OpImageQuerySizeLod %98 %8 %97",r=>r.extractions_with_query_consumer===1&&r.query_sites===1);
 good(src+"\n%10 = OpCopyObject %92 %7",r=>r.construction_classes.other_consumer===1&&!r.known_direct_ssa_consumers_only);
 good(src+"\n%10 = OpImageSampleImplicitLod %93 %99 %94",r=>r.unresolved_sampling_sites===1&&!r.known_direct_ssa_consumers_only);
 good(src+"\n%10 = OpImage %90 %99",r=>r.unknown_extraction_parents===1&&!r.known_direct_ssa_consumers_only);
 good(src+"\n%10 = OpSampledImage %92 %1 %2",r=>r.construction_classes.unused===1);
 good(src+"\nOpName %7 \"authored private test\"",r=>r.construction_classes.extract_only===1);
 good(src+"\n%10 = OpImageFetch %93 %99 %96 Lod %97",r=>r.direct_other_provenance===1&&!r.known_direct_ssa_consumers_only);
 bad(src+"\n%7 = OpSampledImage %92 %1 %2");bad(src.replace("OpSampledImage %92 %1 %2","OpSampledImage %92 %1"));
 return n;
}
try {
 if(process.argv[2]==="--self-test"&&process.argv.length===3)console.log("SAMPLED_IMAGE_CONSUMER_CONTROLS_PASS",selfTest());
 else {
   if(process.argv.length!==3)throw Error("arguments");
   const path=process.argv[2],st=fs.lstatSync(path);
   if(!st.isFile()||st.isSymbolicLink()||st.size<20||st.size>2*1024*1024)throw Error("input");
   const b=fs.readFileSync(path);
   const val=spawnSync("spirv-val",["--target-env","vulkan1.1","-"],{input:b,timeout:30000,maxBuffer:1024*1024});
   if(val.status!==0)throw Error("validation");
   const d=spawnSync("spirv-dis",["--raw-id","--no-header","-"],{input:b,encoding:"utf8",timeout:30000,maxBuffer:8*1024*1024});
   if(d.status!==0)throw Error("disassembly");
   console.log(JSON.stringify(classify(d.stdout)));
 }
} catch {console.error("SAMPLED_IMAGE_CONSUMER_INCONCLUSIVE");process.exitCode=2;}
