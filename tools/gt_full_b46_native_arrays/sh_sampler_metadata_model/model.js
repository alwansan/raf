"use strict";
// Authored event model, not a Vulkan interception layer. No original resources.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const LIMIT = 4096;
const TYPES = new Set(["sampler", "combined", "other"]);
const ROUTES = ["immutable", "direct", "copy", "template-unknown", "unwritten", "stale", "unsupported"];
function integer(v, max=LIMIT) {
  if (!Number.isSafeInteger(v) || v<0 || v>max) throw Error("integer bound");
  return v;
}
function id(v) { if (typeof v !== "string" || !/^[a-zA-Z0-9_-]{1,64}$/.test(v)) throw Error("identity"); return v; }
function flag(v) { if (typeof v!=="boolean") throw Error("flag"); return v; }
function finite(v, lo, hi) { if (typeof v!=="number" || !Number.isFinite(v) || v<lo || v>hi) throw Error("numeric bound"); return v; }
function exactKeys(o, names) {
  if (!o || typeof o!=="object" || Array.isArray(o) || Object.keys(o).sort().join(",")!==names.split(" ").sort().join(",")) throw Error("event shape");
}
class Replay {
  constructor() {
    this.samplers=new Map(); this.layouts=new Map(); this.pools=new Map(); this.sets=new Map(); this.templates=new Map();
    this.gen=0; this.count=0; this.observations=[]; this.counts={create:0,destroy:0,direct:0,immutable:0,copy:0,templateUnknown:0,unsupported:0,poolReset:0};
  }
  insert(map,k,v) {
    id(k); if(map.has(k)||map.size>=LIMIT) throw Error("duplicate live object");
    map.set(k,v);
  }
  get(map,k) { id(k); if(!map.has(k)) throw Error("unknown object"); return map.get(k); }
  remove(map,k) { const v=this.get(map,k); map.delete(k); return v; }
  slot(s,b,a,n,type) {
    integer(b);integer(a);integer(n);
    if(n===0) throw Error("empty range");
    const binding=s.layout.bindings.get(b);
    if(!binding||binding.type!==type||a>binding.count||n>binding.count-a) throw Error("unsupported one-binding range");
    return {binding, values:s.slots.get(b),a,n};
  }
  association(sampler,route) {
    const obj=this.samplers.get(id(sampler));
    return obj?{object:obj,route}:{object:null,route:"unsupported"};
  }
  observed(s,b,a) {
    const binding=s.layout.bindings.get(integer(b));
    if(!binding||integer(a)>=binding.count||binding.type==="other") return {route:"unsupported",aniso:null,maxAniso:null};
    const v=s.slots.get(b)[a];
    if(!v.object) return {route:v.route,aniso:null,maxAniso:null};
    if(this.samplers.get(v.object.handle)!==v.object) return {route:"stale",aniso:null,maxAniso:null};
    // maxAniso is not an effective anisotropy claim; preserve the requested value only.
    return {route:v.route,aniso:v.object.aniso,maxAniso:v.object.maxAniso};
  }
  event(e) {
    if(++this.count>LIMIT) throw Error("event limit");
    if(!e||typeof e.op!=="string") throw Error("event");
    switch(e.op) {
      case "sampler": {
        exactKeys(e,"op handle aniso maxAniso supported");
        const v={handle:id(e.handle),gen:++this.gen,aniso:flag(e.aniso),maxAniso:finite(e.maxAniso,0,65536),supported:flag(e.supported)};
        if(v.aniso&&v.maxAniso<1) throw Error("invalid enabled anisotropy");
        this.insert(this.samplers,e.handle,v); this.counts.create++; break;
      }
      case "destroySampler": exactKeys(e,"op handle");this.remove(this.samplers,e.handle);this.counts.destroy++;break;
      case "layout": {
        exactKeys(e,"op handle bindings");
        if(!Array.isArray(e.bindings)||e.bindings.length>256) throw Error("layout extent");
        const bindings=new Map();
        for(const b of e.bindings) {
          exactKeys(b,"binding type count immutable");
          integer(b.binding);integer(b.count,256);
          if(!b.count||!TYPES.has(b.type)||bindings.has(b.binding)) throw Error("layout binding");
          if(b.immutable!==null&&(!Array.isArray(b.immutable)||b.immutable.length!==b.count||b.type==="other")) throw Error("immutable range");
          const imm=b.immutable===null?null:b.immutable.map(h=>{
            const x=this.get(this.samplers,h);return {object:x,route:"immutable"};
          });
          bindings.set(b.binding,{type:b.type,count:b.count,imm});
        }
        this.insert(this.layouts,e.handle,{gen:++this.gen,bindings});break;
      }
      case "destroyLayout": exactKeys(e,"op handle");this.remove(this.layouts,e.handle);break;
      case "pool": exactKeys(e,"op handle");this.insert(this.pools,e.handle,{gen:++this.gen});break;
      case "allocate": {
        exactKeys(e,"op handle pool layout");
        const pool=this.get(this.pools,e.pool),layout=this.get(this.layouts,e.layout),slots=new Map();
        for(const [b,x] of layout.bindings) {
          slots.set(b,x.imm?x.imm.slice():Array.from({length:x.count},()=>({object:null,route:"unwritten"})));
          if(x.imm)this.counts.immutable+=x.count;
        }
        this.insert(this.sets,e.handle,{gen:++this.gen,pool,layout,slots});break;
      }
      case "free": {
        exactKeys(e,"op handle pool");
        const s=this.get(this.sets,e.handle);
        if(s.pool!==this.get(this.pools,e.pool)) throw Error("wrong pool generation");
        this.remove(this.sets,e.handle);break;
      }
      case "resetPool":
      case "destroyPool": {
        exactKeys(e,"op handle");
        const p=this.get(this.pools,e.handle);
        for(const [k,s] of this.sets)if(s.pool===p)this.sets.delete(k);
        this.remove(this.pools,e.handle);
        if(e.op==="resetPool"){this.insert(this.pools,e.handle,{gen:++this.gen});this.counts.poolReset++;}
        break;
      }
      case "write": {
        exactKeys(e,"op set binding first count type samplers");
        const s=this.get(this.sets,e.set),r=this.slot(s,e.binding,e.first,e.count,e.type);
        // Immutable sampler fields are ignored by Vulkan; never use passed sampler values.
        if(r.binding.imm||r.binding.type==="other") {
          if(e.samplers!==null) throw Error("ignored field must not be read");
          break;
        }
        if(!Array.isArray(e.samplers)||e.samplers.length!==r.n) throw Error("direct extent");
        for(let j=0;j<r.n;j++){
          const v=this.association(e.samplers[j],"direct");
          if(v.route==="unsupported")this.counts.unsupported++;
          r.values[r.a+j]=v;this.counts.direct++;
        }break;
      }
      case "copy": {
        exactKeys(e,"op src srcBinding srcFirst dst dstBinding dstFirst count type");
        const a=this.slot(this.get(this.sets,e.src),e.srcBinding,e.srcFirst,e.count,e.type);
        const b=this.slot(this.get(this.sets,e.dst),e.dstBinding,e.dstFirst,e.count,e.type);
        if(a.binding.imm||b.binding.imm||e.type==="other") throw Error("unsupported copy route");
        if(a.values===b.values&&a.a<b.a+b.n&&b.a<a.a+a.n)throw Error("overlapping copy");
        const snapshot=a.values.slice(a.a,a.a+a.n);
        for(let j=0;j<b.n;j++){
          const v=snapshot[j];
          b.values[b.a+j]=v.object?{object:v.object,route:"copy"}:{object:null,route:v.route};
          this.counts.copy++;
        }break;
      }
      case "template": {
        exactKeys(e,"op handle layout entries");
        const layout=this.get(this.layouts,e.layout);
        if(!Array.isArray(e.entries)||!e.entries.length||e.entries.length>256) throw Error("template entries");
        const entries=e.entries.map(x=>{
          exactKeys(x,"binding first count type offset stride");
          integer(x.offset,1048576);integer(x.stride,1048576);
          const b=layout.bindings.get(integer(x.binding));integer(x.first);integer(x.count);
          if(!b||b.type!==x.type||!x.count||x.first>b.count||x.count>b.count-x.first)throw Error("template extent");
          return {...x};
        });
        this.insert(this.templates,e.handle,{gen:++this.gen,layout,entries});break;
      }
      case "templateUpdate": {
        exactKeys(e,"op handle set");
        const t=this.get(this.templates,e.handle),s=this.get(this.sets,e.set);
        if(t.layout!==s.layout)throw Error("template layout generation mismatch");
        for(const x of t.entries) {
          const r=this.slot(s,x.binding,x.first,x.count,x.type);
          if(r.binding.imm||r.binding.type==="other")continue;
          // No pData is accepted by this model. Invalidate prior sampler identity.
          for(let j=0;j<r.n;j++){r.values[r.a+j]={object:null,route:"template-unknown"};this.counts.templateUnknown++;}
        }break;
      }
      case "destroyTemplate": exactKeys(e,"op handle");this.remove(this.templates,e.handle);break;
      case "observe": {
        exactKeys(e,"op set binding index");
        const s=this.get(this.sets,e.set);let row=this.observed(s,e.binding,e.index);
        const raw=s.slots.get(e.binding)?.[e.index];
        if(raw?.object&&row.route!=="stale"&&!raw.object.supported)row={route:"unsupported",aniso:null,maxAniso:null};
        this.observations.push(row);break;
      }
      default: throw Error("unsupported event");
    }
  }
  finish() {
    if(this.samplers.size||this.layouts.size||this.pools.size||this.sets.size||this.templates.size)throw Error("live objects at end");
    const partition=Object.fromEntries(ROUTES.map(r=>[r,0]));
    for(const r of this.observations)partition[r.route]++;
    return {scope:"authored_sampler_association_model_only",events:this.count,counts:this.counts,observations:this.observations,partition,original_source_acquired:false,native_vulkan:false,template_payload_read:false,game_render_verified:false,production:false,device:false,XAPK:false};
  }
}
function replay(events) { if(!Array.isArray(events)||events.length>LIMIT)throw Error("events extent");const r=new Replay();for(const e of events)r.event(e);return r.finish(); }
const sampler=(handle,aniso,maxAniso,supported=true)=>({op:"sampler",handle,aniso,maxAniso,supported});
const bind=(binding,type,count,immutable=null)=>({binding,type,count,immutable});
const layout=(handle,bindings)=>({op:"layout",handle,bindings});
const obj=(op,handle)=>({op,handle});
const alloc=(handle,pool,layout)=>({op:"allocate",handle,pool,layout});
const write=(set,binding,first,count,type,samplers)=>({op:"write",set,binding,first,count,type,samplers});
const obs=(set,binding,index)=>({op:"observe",set,binding,index});
const template=(handle,layout,entries)=>({op:"template",handle,layout,entries});
const entry=(binding,first,count,type,offset=0,stride=32)=>({binding,first,count,type,offset,stride});
const update=(handle,set)=>({op:"templateUpdate",handle,set});
function base(){return [sampler("A",false,1),sampler("B",true,16),sampler("C",false,1),layout("L",[bind(2,"sampler",1,["C"]),bind(0,"sampler",2),bind(1,"combined",1),bind(3,"other",1)]),obj("pool","P"),alloc("S","P","L")];}
function end(){return [obj("destroyPool","P"),obj("destroyLayout","L"),obj("destroySampler","A"),obj("destroySampler","B"),obj("destroySampler","C")];}
function one(middle){return replay([...base(),...middle,...end()]);}
function row(route,aniso=null,maxAniso=null){return {route,aniso,maxAniso};}
function selftest(){
  let n=0;
  const test=(name,fn)=>{try{fn();n++;}catch(e){throw Error(name+": "+e.message);}};
  const reject=(name,fn)=>test(name,()=>assert.throws(fn));
  test("unwritten",()=>assert.deepEqual(one([obs("S",0,0)]).observations,[row("unwritten")]));
  test("immutable initialization",()=>assert.deepEqual(one([obs("S",2,0)]).observations,[row("immutable",false,1)]));
  test("separate array order",()=>assert.deepEqual(one([write("S",0,0,2,"sampler",["A","B"]),obs("S",0,0),obs("S",0,1)]).observations,[row("direct",false,1),row("direct",true,16)]));
  test("combined",()=>assert.deepEqual(one([write("S",1,0,1,"combined",["B"]),obs("S",1,0)]).observations,[row("direct",true,16)]));
  test("partial overwrite",()=>assert.deepEqual(one([write("S",0,0,2,"sampler",["A","B"]),write("S",0,1,1,"sampler",["C"]),obs("S",0,0),obs("S",0,1)]).observations,[row("direct",false,1),row("direct",false,1)]));
  test("immutable ignored",()=>assert.deepEqual(one([write("S",2,0,1,"sampler",null),obs("S",2,0)]).observations,[row("immutable",false,1)]));
  test("non-sampler ignored",()=>assert.deepEqual(one([write("S",3,0,1,"other",null),obs("S",3,0)]).observations,[row("unsupported")]));
  test("unknown sampler not guessed",()=>assert.deepEqual(one([write("S",0,0,1,"sampler",["missing"]),obs("S",0,0)]).observations,[row("unsupported")]));
  test("unsupported sampler pNext",()=>assert.deepEqual(one([sampler("D",true,4,false),write("S",0,0,1,"sampler",["D"]),obs("S",0,0),obj("destroySampler","D")]).observations,[row("unsupported")]));
  test("template clears only touched slot",()=>assert.deepEqual(one([write("S",0,0,2,"sampler",["A","B"]),template("T","L",[entry(0,1,1,"sampler",64,48)]),update("T","S"),obs("S",0,0),obs("S",0,1),obj("destroyTemplate","T")]).observations,[row("direct",false,1),row("template-unknown")]));
  test("immutable template retains association",()=>assert.deepEqual(one([template("T","L",[entry(2,0,1,"sampler")]),update("T","S"),obs("S",2,0),obj("destroyTemplate","T")]).observations,[row("immutable",false,1)]));
  test("direct after template restores known",()=>assert.deepEqual(one([template("T","L",[entry(1,0,1,"combined")]),update("T","S"),write("S",1,0,1,"combined",["B"]),obs("S",1,0),obj("destroyTemplate","T")]).observations,[row("direct",true,16)]));
  const copy={op:"copy",src:"S",srcBinding:0,srcFirst:1,dst:"Q",dstBinding:0,dstFirst:0,count:1,type:"sampler"};
  test("copy known",()=>assert.deepEqual(one([alloc("Q","P","L"),write("S",0,1,1,"sampler",["B"]),copy,obs("Q",0,0)]).observations,[row("copy",true,16)]));
  test("copy unknown",()=>assert.deepEqual(one([alloc("Q","P","L"),template("T","L",[entry(0,1,1,"sampler")]),update("T","S"),copy,obs("Q",0,0),obj("destroyTemplate","T")]).observations,[row("template-unknown")]));
  test("pool reset new set generation",()=>assert.deepEqual(one([write("S",0,0,1,"sampler",["B"]),obj("resetPool","P"),alloc("S","P","L"),obs("S",0,0),obs("S",2,0)]).observations,[row("unwritten"),row("immutable",false,1)]));
  test("free and reuse",()=>assert.deepEqual(one([write("S",0,0,1,"sampler",["B"]),{op:"free",handle:"S",pool:"P"},alloc("S","P","L"),obs("S",0,0)]).observations,[row("unwritten")]));
  test("sampler handle reuse is stale",()=>assert.deepEqual(one([write("S",0,0,1,"sampler",["B"]),obj("destroySampler","B"),sampler("B",false,1),obs("S",0,0),write("S",0,0,1,"sampler",["B"]),obs("S",0,0)]).observations,[row("stale"),row("direct",false,1)]));
  test("layout lifetime retained by set",()=>assert.deepEqual(replay([...base(),obj("destroyLayout","L"),layout("L",[bind(0,"sampler",1)]),obs("S",2,0),...end()]).observations,[row("immutable",false,1)]));
  reject("duplicate sampler",()=>one([sampler("A",false,1)]));
  reject("unknown destroy",()=>one([obj("destroySampler","D")]));
  reject("immutable values must not be inspected",()=>one([write("S",2,0,1,"sampler",["B"])]));
  reject("write rollover",()=>one([write("S",0,1,2,"sampler",["A","B"])]));
  reject("type mismatch",()=>one([write("S",0,0,1,"combined",["A"])]));
  reject("empty range",()=>one([write("S",0,0,0,"sampler",[])]));
  reject("template layout handle reuse",()=>one([template("T","L",[entry(0,0,1,"sampler")]),obj("destroyLayout","L"),layout("L",[bind(0,"sampler",2)]),alloc("Q","P","L"),update("T","Q")]));
  reject("template payload forbidden",()=>one([template("T","L",[entry(0,0,1,"sampler")]),{...update("T","S"),pData:["A"]}]));
  reject("template rollover",()=>one([template("T","L",[entry(0,1,2,"sampler")])]));
  reject("overlapping copy",()=>one([{...copy,srcFirst:0,dst:"S",count:2}]));
  reject("wrong pool generation",()=>one([obj("pool","Q"),{op:"free",handle:"S",pool:"Q"}]));
  reject("stale set",()=>one([obj("resetPool","P"),obs("S",0,0)]));
  reject("invalid enabled anisotropy",()=>one([sampler("D",true,0)]));
  reject("duplicate layout binding",()=>one([layout("D",[bind(0,"sampler",1),bind(0,"combined",1)])]));
  reject("unretired template",()=>one([template("T","L",[entry(0,0,1,"sampler")])]));
  reject("immutable count mismatch",()=>one([layout("D",[bind(0,"sampler",2,["A"])])]));
  assert.equal(n,34);
  return {controls:n,scope:"authored_sampler_model",native_vulkan:false,original_source_acquired:false,production:false,device:false,XAPK:false};
}
if(require.main===module) {
  if(process.argv.length!==3)throw Error("usage: model.js --selftest OR event.json");
  if(process.argv[2]==="--selftest")console.log("GT_SH_SAMPLER_MODEL "+JSON.stringify(selftest()));
  else {
    const path=process.argv[2],st=fs.lstatSync(path);
    if(!st.isFile()||st.isSymbolicLink()||st.size>1048576)throw Error("input extent");
    console.log("GT_SH_SAMPLER_REPLAY "+JSON.stringify(replay(JSON.parse(fs.readFileSync(path,"utf8")))));
  }
}
module.exports={replay,selftest};
