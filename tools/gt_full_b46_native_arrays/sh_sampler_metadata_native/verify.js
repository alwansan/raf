"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {replay,selftest}=require("../sh_sampler_metadata_model/model.js");
assert.equal(process.argv.length,3);
const path=process.argv[2],st=fs.lstatSync(path);
assert(st.isFile()&&!st.isSymbolicLink()&&st.size>0&&st.size<=1048576);
const trace=JSON.parse(fs.readFileSync(path,"utf8"));
assert(Array.isArray(trace)&&trace.length<=4096);
const ops=trace.map(e=>e.op);
const expectedOps=["sampler","sampler","sampler","layout","pool","allocate","allocate","checkpoint","write","write","write","write","checkpoint","copy","checkpoint","template","templateUpdate","checkpoint","copy","checkpoint","write","write","checkpoint","destroyTemplate","free","allocate","checkpoint","resetPool","allocate","checkpoint","destroyPool","destroyLayout","destroySampler","destroySampler","destroySampler"];
assert.deepEqual(ops,expectedOps);
const expanded=[];
for(const e of trace) {
  if(e.op!=="checkpoint"){expanded.push(e);continue;}
  assert.deepEqual(Object.keys(e).sort(),["op","set"]);
  for(const [binding,index] of [[0,0],[0,1],[1,0],[2,0],[3,0],[4,0]])expanded.push({op:"observe",set:e.set,binding,index});
}
const result=replay(expanded);
const R=(route,aniso=null,maxAniso=null)=>({route,aniso,maxAniso});
const U=R("unwritten"),X=R("unsupported"),I=R("immutable",false,1),J=R("immutable",true,16),A=R("direct",false,1),B=R("direct",true,16),C=R("copy",true,16),T=R("template-unknown");
const expected=[
 [U,U,U,I,J,X],
 [A,B,B,I,J,X],
 [C,U,U,I,J,X],
 [A,T,T,I,J,X],
 [C,T,U,I,J,X],
 [A,A,A,I,J,X],
 [U,U,U,I,J,X],
 [U,U,U,I,J,X]
].flat();
assert.deepEqual(result.observations,expected);
assert.deepEqual(result.counts,{create:3,destroy:3,direct:5,immutable:8,copy:2,templateUnknown:2,unsupported:0,poolReset:1});
assert.deepEqual(result.partition,{immutable:16,direct:7,copy:2,"template-unknown":3,unwritten:12,stale:0,unsupported:8});
assert.equal(result.events,75);
assert.equal(selftest().controls,34);
console.log("GT_SH_SAMPLER_NATIVE "+JSON.stringify({scope:"authored_native_recording_only_sampler_metadata",native_vulkan:true,original_source_acquired:false,controls:34,trace_events:trace.length,checkpoints:8,observations:expected.length,counts:result.counts,partition:result.partition,template_payload_read:false,draw_or_submit:false,game_render_verified:false,production:false,device:false,XAPK:false}));
