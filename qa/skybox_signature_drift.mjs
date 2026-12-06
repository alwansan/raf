// Private signature drift classifier for the exact sample.signature/pass_modules schema
// reviewed at WM 3049e28f12131a6e7beb0de85a552c9e11b77a5a.
// Run only inside caller-owned private scratch, never publish signature inputs.
// Does not compare UBOs, actual binding, original ShaderLab state, or runtime.
import fs from "node:fs";
function compareSignatures(expected,actual) {
  const need=(x)=>{if(!x)throw Error("signature_contract")};
  const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  const uint=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
  const str=x=>typeof x==="string"&&x.length>0&&x.length<=512&&!/[\u0000-\u001f\u007f]/.test(x);
  const kinds=["separate_images","separate_samplers","textures","images","ssbos"];
  const descriptorKinds=kinds.slice(0,2);
  const array=x=>Array.isArray(x)&&x.length<=16&&x.every(n=>uint(n,2147483647));
  const key=x=>JSON.stringify(x);
  function count(rows){const m=new Map();for(const [k,n] of rows)m.set(k,(m.get(k)||0)+n);return m}
  function overlap(a,b){let s=0;for(const [k,n] of a)s+=Math.min(n,b.get(k)||0);return s}
  const total=m=>[...m.values()].reduce((a,b)=>a+b,0);
  function partition(a,b){const shared=overlap(a,b),source=total(a),candidate=total(b);return {source,candidate,shared,source_only:source-shared,candidate_only:candidate-shared,exact:source===shared&&candidate===shared}}
  function io(raw){
    need(obj(raw)&&Object.keys(raw).length<=256);
    for(const [loc,typ] of Object.entries(raw))need(/^(0|[1-9][0-9]*)$/.test(loc)&&uint(Number(loc))&&str(typ));
    return raw;
  }
  function compareIO(x,y){
    x=io(x);y=io(y);const a=Object.keys(x),b=Object.keys(y);
    const shared=a.filter(k=>Object.hasOwn(y,k));
    const same=shared.filter(k=>x[k]===y[k]).length;
    const types=partition(count(Object.values(x).map(t=>[t,1])),count(Object.values(y).map(t=>[t,1])));
    const exact=same===a.length&&same===b.length;
    return {source:a.length,candidate:b.length,shared_locations:shared.length,same_location_type:same,same_location_different_type:shared.length-same,source_only_locations:a.length-shared.length,candidate_only_locations:b.length-shared.length,type_multiset_exact:types.exact,exact,location_permutation_possible_not_proven:types.exact&&!exact};
  }
  function resources(raw){
    need(Array.isArray(raw)&&raw.length<=256);
    const out=new Map();let nsum=0;
    for(const r of raw){
      need(Array.isArray(r)&&r.length===5);
      const [k,n,t,a,c]=r;
      need(kinds.includes(k)&&(n===null||n===""||str(n))&&(t===null||str(t))&&array(a)&&uint(c,256)&&c>0);
      const z=key([k,n,t,a]);need(!out.has(z));out.set(z,c);nsum+=c;
    }
    need(nsum<=256);return out;
  }
  function reduceResources(m,project){return count([...m].map(([k,n])=>[key(project(JSON.parse(k))),n]))}
  function desc(raw){
    need(Array.isArray(raw)&&raw.length<=256);
    const m=new Map();
    for(const d of raw){
      need(obj(d)&&descriptorKinds.includes(d.kind)&&(d.name===null||d.name===""||str(d.name))&&(d.type===null||str(d.type))&&array(d.array));
      need((d.binding===null||uint(d.binding,2147483647))&&(d.set===null||uint(d.set,2147483647)));
      const k=key([d.kind,d.name,d.type,d.array]);
      const a=m.get(k)||[];a.push([d.set,d.binding]);m.set(k,a);
    }
    return m;
  }
  function compareDescriptors(x,y){
    const a=desc(x),b=desc(y);
    let matched=0,exact=0,changed=0,unknown=0,ambiguous=0;
    const multiset=partition(count([...a].map(([k,v])=>[k,v.length])),count([...b].map(([k,v])=>[k,v.length])));
    for(const [k,v] of a){
      if(!b.has(k))continue;const w=b.get(k),row=JSON.parse(k);
      if(v.length!==1||w.length!==1||!str(row[1])||!str(row[2])){ambiguous+=Math.min(v.length,w.length);continue}
      matched++;
      if(v[0].includes(null)||w[0].includes(null))unknown++;
      else if(key(v[0])===key(w[0]))exact++;
      else changed++;
    }
    need(matched+ambiguous===multiset.shared&&exact+changed+unknown===matched);
    return {identity_multiset:multiset,unique_named_matches:matched,ambiguous_shared_occurrences:ambiguous,exact_set_binding:exact,changed_set_binding:changed,unknown_set_binding:unknown,all_descriptor_identities_and_bindings_exact:multiset.exact&&ambiguous===0&&unknown===0&&changed===0};
  }
  function pair(x,y){
    need(obj(x)&&obj(y));
    const a=resources(x.resources),b=resources(y.resources);
    const named=partition(a,b);
    const shape=partition(reduceResources(a,r=>[r[0],r[2],r[3]]),reduceResources(b,r=>[r[0],r[2],r[3]]));
    const incomplete=[...a.keys(),...b.keys()].some(k=>{const r=JSON.parse(k);return !str(r[1])||!str(r[2])});
    return {inputs:compareIO(x.inputs,y.inputs),outputs:compareIO(x.outputs,y.outputs),resources:{named_multiset:named,kind_type_array_multiset:shape,missing_name_or_type:incomplete,name_drift_only_possible_not_proven:!incomplete&&shape.exact&&!named.exact},image_sampler_descriptors:compareDescriptors(x.descriptors,y.descriptors)};
  }
  need(obj(expected)&&obj(actual)&&Object.keys(expected).sort().join(",")==="0,4"&&Object.keys(actual).sort().join(",")==="0,4");
  need(["0","4"].every(k=>Array.isArray(actual[k])&&actual[k].length===1));
  const vertex=pair(expected["0"],actual["0"][0]),fragment=pair(expected["4"],actual["4"][0]);
  const compatible=Object.entries(actual["4"][0].inputs).every(([k,t])=>actual["0"][0].outputs[k]===t);
  return {schema:"RAFT_PRIVATE_SKYBOX_SIGNATURE_DRIFT_V1",vertex,fragment,candidate_interstage_location_type_compatible:compatible,source_reflection_names_are_not_binding_proof:true,uniform_buffers_not_covered:true,full_spirv_identity_verified:false,source_names_or_locations_exported:false,runtime_verified:false};
}
function selfTest(){
 const base={inputs:{"0":"vec3"},outputs:{"0":"vec2","1":"vec3"},resources:[],descriptors:[]};
 const frag={inputs:{"0":"vec2","1":"vec3"},outputs:{"0":"vec4"},resources:[["separate_images","authoredImage","textureCube",[],1],["separate_samplers","authoredSampler","sampler",[],1]],descriptors:[{kind:"separate_images",name:"authoredImage",type:"textureCube",array:[],binding:0,set:0},{kind:"separate_samplers",name:"authoredSampler",type:"sampler",array:[],binding:1,set:0}]};
 const expected={"0":base,"4":frag},actual={"0":[base],"4":[frag]};
 let tests=0;
 function test(change,p){const a=JSON.parse(JSON.stringify(actual));change(a);const r=compareSignatures(expected,a);if(!p(r))throw Error("control_failure");tests++}
 function reject(change){const a=JSON.parse(JSON.stringify(actual));change(a);let rejected=false;try{compareSignatures(expected,a)}catch{rejected=true}if(!rejected)throw Error("negative_control");tests++}
 test(()=>{},r=>r.candidate_interstage_location_type_compatible&&r.fragment.resources.named_multiset.exact&&r.fragment.image_sampler_descriptors.all_descriptor_identities_and_bindings_exact);
 test(a=>{a["0"][0].outputs={"3":"vec2","4":"vec3"};a["4"][0].inputs={"3":"vec2","4":"vec3"}},r=>r.vertex.outputs.location_permutation_possible_not_proven&&r.fragment.inputs.location_permutation_possible_not_proven&&r.candidate_interstage_location_type_compatible);
 test(a=>a["4"][0].inputs["0"]="vec4",r=>!r.fragment.inputs.type_multiset_exact&&!r.candidate_interstage_location_type_compatible);
 test(a=>{a["4"][0].resources[0][1]="differentName";a["4"][0].descriptors[0].name="differentName"},r=>r.fragment.resources.name_drift_only_possible_not_proven&&r.fragment.image_sampler_descriptors.identity_multiset.shared===1);
 test(a=>{a["4"][0].resources[0][2]="texture2D";a["4"][0].descriptors[0].type="texture2D"},r=>!r.fragment.resources.kind_type_array_multiset.exact);
 test(a=>{a["4"][0].descriptors[0].binding=8},r=>r.fragment.image_sampler_descriptors.changed_set_binding===1&&r.fragment.resources.named_multiset.exact);
 test(a=>a["4"][0].descriptors[0].binding=null,r=>r.fragment.image_sampler_descriptors.unknown_set_binding===1&&!r.fragment.image_sampler_descriptors.all_descriptor_identities_and_bindings_exact);
 test(a=>a["4"][0].descriptors.push({...a["4"][0].descriptors[0]}),r=>r.fragment.image_sampler_descriptors.ambiguous_shared_occurrences===1);
 test(a=>a["4"][0].resources[0][4]=2,r=>r.fragment.resources.named_multiset.candidate_only===1);
 test(a=>{a["4"][0].resources[0][1]=null;a["4"][0].descriptors[0].name=null},r=>r.fragment.resources.missing_name_or_type&&!r.fragment.resources.name_drift_only_possible_not_proven);
 reject(a=>a["4"].push(frag));reject(a=>a["0"][0].inputs["01"]="vec2");reject(a=>a["4"][0].resources.push([...a["4"][0].resources[0]]));reject(a=>a["4"][0].descriptors[0].binding=-1);reject(a=>a["4"][0].resources[0][4]=0);
 const result=JSON.stringify(compareSignatures(expected,actual));
 if(result.includes("authoredImage")||result.includes("authoredSampler")||result.includes("textureCube")||result.includes("vec3"))throw Error("private_leak");tests++;
 return tests;
}
export {compareSignatures};
function read(path){const s=fs.lstatSync(path);if(!s.isFile()||s.isSymbolicLink()||s.size<1||s.size>1024*1024)throw Error("private_input_extent");return JSON.parse(fs.readFileSync(path,"utf8"));}
try {
  if(process.argv[2]==="--self-test"&&process.argv.length===3)console.log("SKYBOX_SIGNATURE_DRIFT_CONTROLS_PASS",selfTest());
  else if(process.argv[1]?.endsWith("skybox_signature_drift.mjs")) {
    if(process.argv.length!==4)throw Error("arguments");
    console.log(JSON.stringify(compareSignatures(read(process.argv[2]),read(process.argv[3]))));
  }
} catch {console.error("SKYBOX_SIGNATURE_DRIFT_INCONCLUSIVE");process.exitCode=2;}
