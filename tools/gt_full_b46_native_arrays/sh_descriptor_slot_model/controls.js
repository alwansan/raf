"use strict";
// Authored metadata-only model; no handles, payloads, original data, or native observer proof.
const TYPES=["sampler","combined_image_sampler","sampled_image","storage_image","uniform_texel_buffer","storage_texel_buffer","uniform_buffer","storage_buffer","dynamic_uniform_buffer","dynamic_storage_buffer","input_attachment","unknown"];
function integer(n,min,max){return Number.isSafeInteger(n)&&n>=min&&n<=max}

function typeName(t){return integer(t,0,10)?TYPES[t]:"unknown"}

function checkedLayout(layout){
  if(layout==null)return {status:"layout_unknown"};
  if(layout.flags!==0||layout.pNext!==false||!Array.isArray(layout.bindings)||layout.bindings.length>256)return {status:"layout_unsupported"};
  const map=new Map();let dynamicCount=0;
  for(const b of layout.bindings){
    if(!b||!integer(b.binding,0,4294967295)||!integer(b.count,1,4096)||typeof b.immutable!=="boolean"||map.has(b.binding))return {status:"layout_unsupported"};
    map.set(b.binding,b);
    if(b.type===8||b.type===9)dynamicCount+=b.count;
    if(typeName(b.type)==="unknown"||dynamicCount>4096)return {status:"layout_unsupported"};
  }
  return {status:"layout_supported",map,dynamicCount};
}

function classifyTemplate(layout,entries){
  if(!Array.isArray(entries)||entries.length<1||entries.length>256)throw Error("entry_extent");
  const typeRows=Object.fromEntries(TYPES.map(x=>[x,0]));
  const entryStatus=Object.fromEntries(["eligible","layout_unknown","layout_unsupported","entry_type_unknown","binding_unknown","immutable_binding","type_mismatch","range_unsupported","entry_invalid"].map(x=>[x,0]));
  const l=checkedLayout(layout);
  for(const e of entries){
    if(!e||typeof e!=="object")throw Error("entry_shape");
    const t=typeName(e.type);typeRows[t]++;
    let status;
    if(!integer(e.binding,0,4294967295)||!integer(e.first,0,4294967295)||!integer(e.count,1,4294967295))status="entry_invalid";
    else if(t==="unknown")status="entry_type_unknown";
    else if(l.status!=="layout_supported")status=l.status;
    else {
      const b=l.map.get(e.binding);
      if(!b)status="binding_unknown";
      else if(b.immutable)status="immutable_binding";
      else if(b.type!==e.type)status="type_mismatch";
      else if(e.first>=b.count||e.count>b.count-e.first)status="range_unsupported";
      else status="eligible";
    }
    entryStatus[status]++;
  }
  return {typeRows,entryStatus,eligible:entryStatus.eligible===entries.length};
}

function dynamicSlots(firstSet,layouts,offsetCount){
  if(!integer(firstSet,0,31)||!Array.isArray(layouts)||layouts.length<1||firstSet+layouts.length>32||!integer(offsetCount,0,4096))return {status:"bind_extent",slots:[]};
  let slots=[];
  for(let i=0;i<layouts.length;i++){
    const l=checkedLayout(layouts[i]);
    if(l.status!=="layout_supported")return {status:l.status,slots:[]};
    if(slots.length+l.dynamicCount>4096)return {status:"bind_extent",slots:[]};
    const sorted=[...l.map.values()].sort((a,b)=>a.binding-b.binding);
    for(const b of sorted)if(b.type===8||b.type===9)for(let a=0;a<b.count;a++)slots.push([firstSet+i,b.binding,a,b.type]);
  }
  return slots.length===offsetCount?{status:"eligible",slots}:{status:"offset_count_mismatch",slots:[]};
}

function selftest(){
  const b=(binding,type,count=1,immutable=false)=>({binding,type,count,immutable});
  const l=(bindings,flags=0,pNext=false)=>({bindings,flags,pNext});
  const e=(binding,type,first=0,count=1)=>({binding,type,first,count});
  let count=0;
  const eq=(a,z)=>{count++;if(JSON.stringify(a)!==JSON.stringify(z))throw Error("control_"+count)};
  const c=(layout,entry,reason)=>eq(classifyTemplate(layout,[entry]).entryStatus[reason],1);
  const all=classifyTemplate(l(Array.from({length:11},(_,i)=>b(i,i))),Array.from({length:11},(_,i)=>e(i,i)));
  eq(all.typeRows,Object.fromEntries(TYPES.map((x,i)=>[x,i===11?0:1])));
  eq(all.eligible,true);
  c(l([b(0,8,3)]),e(0,8,1,2),"eligible");
  c(l([b(0,8,3),b(1,8,2)]),e(0,8,2,2),"range_unsupported");
  c(l([b(0,8,3)]),e(0,8,3,1),"range_unsupported");
  c(l([b(0,8)]),e(0,9),"type_mismatch");
  c(l([b(0,0,1,true)]),e(0,0),"immutable_binding");
  c(l([b(0,8)]),e(1,8),"binding_unknown");
  c(null,e(0,8),"layout_unknown");
  c(l([b(0,8),b(0,8)]),e(0,8),"layout_unsupported");
  c(l([b(0,8)],1),e(0,8),"layout_unsupported");
  c(l([b(0,8)],0,true),e(0,8),"layout_unsupported");
  c(l([b(0,8)]),e(0,1000138000),"entry_type_unknown");
  c(l([b(0,1000138000)]),e(0,8),"layout_unsupported");
  c(l([b(0,8)]),e(0,8,0,0),"entry_invalid");
  c(l([b(0,8)]),e(0,8,-1),"entry_invalid");
  c(l([b(0,8)]),e(0,8,4294967295,1),"range_unsupported");
  const a=l([b(9,8,2),b(2,9,2),b(4,6)]);
  const z=l([b(7,8),b(1,9)]);
  eq(dynamicSlots(3,[a,z],6),{status:"eligible",slots:[[3,2,0,9],[3,2,1,9],[3,9,0,8],[3,9,1,8],[4,1,0,9],[4,7,0,8]]});
  eq(dynamicSlots(3,[a],4),{status:"eligible",slots:[[3,2,0,9],[3,2,1,9],[3,9,0,8],[3,9,1,8]]});
  eq(dynamicSlots(4,[z],2),{status:"eligible",slots:[[4,1,0,9],[4,7,0,8]]});
  eq(dynamicSlots(0,[a],3),{status:"offset_count_mismatch",slots:[]});
  eq(dynamicSlots(0,[a],5),{status:"offset_count_mismatch",slots:[]});
  eq(dynamicSlots(0,[a,null],4),{status:"layout_unknown",slots:[]});
  eq(dynamicSlots(0,[l([b(0,8)],1)],1),{status:"layout_unsupported",slots:[]});
  eq(dynamicSlots(31,[a,z],6),{status:"bind_extent",slots:[]});
  eq(dynamicSlots(0,[l([b(1,6),b(3,7)])],0),{status:"eligible",slots:[]});
  eq(dynamicSlots(0,[l([b(1,8,4096),b(2,9)])],4096),{status:"layout_unsupported",slots:[]});
  eq(dynamicSlots(0,[l([b(1,8,4096)]),l([b(2,9)])],4096),{status:"bind_extent",slots:[]});
  // A partial template update does not change the number or order of layout dynamic slots.
  eq(classifyTemplate(a,[e(9,8,1,1)]).eligible,true);
  eq(dynamicSlots(3,[a],4).slots.length,4);
  let rejected=false;try{classifyTemplate(a,[])}catch{rejected=true}eq(rejected,true);
  rejected=false;try{classifyTemplate(a,Array.from({length:257},()=>e(9,8)))}catch{rejected=true}eq(rejected,true);
  return {scope:"authored_metadata_only",controls:count,descriptor_core_types:11,unknown_bucket:true,rollover_admitted:false,original_binding_verified:false,descriptor_payload_read:false,mapped_memory_bytes_read:false,production:false,device:false,XAPK:false};
}

if(require.main===module){if(process.argv.length!==3||process.argv[2]!=="--selftest")process.exit(2);console.log("GT_SH_DESCRIPTOR_SLOT_MODEL "+JSON.stringify(selftest()));}
module.exports={classifyTemplate,dynamicSlots,selftest};
