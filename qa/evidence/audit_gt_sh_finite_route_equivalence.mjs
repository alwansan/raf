// Independent aggregate-only finite Pass0 diagnostic wrapper audit.
// Exact module bytes and provenance require separate producer and official run checks.
// This verifier does not establish original game route or original binary identity.
import {readFileSync} from "node:fs";
function audit(q){
 const fail=n=>({pass:false,checks:[{name:n,pass:false}]});
 const obj=o=>o!==null&&typeof o==="object"&&!Array.isArray(o);
 const keys=(o,k)=>obj(o)&&Object.keys(o).length===k.length&&k.every(x=>Object.prototype.hasOwnProperty.call(o,x));
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),int=(n,a,b)=>Number.isSafeInteger(n)&&n>=a&&n<=b;
 const claims=["original_runtime_keyword_route_verified","original_binary_module_identity_verified","original_projected_fragment_identity_verified","actual_runtime_descriptor_values_verified","complete_gpu_submission_coverage_verified","production","device","XAPK"];
 const counts=["admitted_draws","exact_pair_match_draws","expected_mask_only_draws","expected_mask_in_match_draws","expanded_static_candidates","paired_source_mask_candidates","projected_mask_candidates"];
 const flags=["complete_finite_wrapper_candidate_population","scoped_diagnostic_mask_class_verified","admitted_arm_pair_classes_disjoint","prior_live_aggregate_exact","prior_four_static_candidates_exact","candidate_provenance_verified"];
 if(!keys(q,["scope","candidate_equivalence_classes","unavailable_static_candidates","windows",...counts,...flags,...claims]))return fail("exact aggregate schema");
 const checks=[];const ck=(name,ok)=>checks.push({name,pass:!!ok});
 const mask=m=>int(m,1,31)&&m%2===1;const valid=x=>Array.isArray(x)&&x.length===2&&mask(x[0])&&int(x[1],0,1);const id=x=>x.join(":");
 const universe=new Set(Array.from({length:16},(_,i)=>[`${2*i+1}:0`,`${2*i+1}:1`]).flat());const seen=new Set(),groups=new Map(),missing=new Set();
 ck("types and source scope",q.scope==="original_derived_pass0_finite_diagnostic_wrapper_route_equivalence"&&counts.every(k=>int(q[k],0,32))&&[...flags,...claims].every(k=>typeof q[k]==="boolean")&&flags.slice(3).every(k=>q[k]===true)&&claims.every(k=>q[k]===false));
 if(!Array.isArray(q.candidate_equivalence_classes)||q.candidate_equivalence_classes.length>32||!Array.isArray(q.unavailable_static_candidates)||q.unavailable_static_candidates.length>32)return fail("candidate list bounds");
 let classOK=true;
 for(let i=0;i<q.candidate_equivalence_classes.length;i++){
  const c=q.candidate_equivalence_classes[i];
  if(!keys(c,["group","members","mask_count","target_count"])||c.group!==i+1||!Array.isArray(c.members)||!c.members.length||c.members.length>32||!c.members.every(valid)){classOK=false;continue;}
  const ms=new Set(c.members.map(x=>x[0])),ts=new Set(c.members.map(x=>x[1]));
  if(c.mask_count!==ms.size||c.target_count!==ts.size)classOK=false;
  for(const x of c.members){if(seen.has(id(x)))classOK=false;seen.add(id(x));}
  groups.set(c.group,{members:c.members,masks:ms});
 }
 ck("disjoint exact pair classes",classOK);
 let missOK=true;for(const x of q.unavailable_static_candidates){if(!valid(x)||missing.has(id(x))||seen.has(id(x))){missOK=false;continue;}missing.add(id(x));}
 ck("complete finite population partition",missOK&&seen.size+missing.size===32&&[...universe].every(x=>seen.has(x)||missing.has(x))&&q.expanded_static_candidates===seen.size&&q.complete_finite_wrapper_candidate_population===(seen.size===32));
 ck("paired versus projected counts",q.paired_source_mask_candidates===[...seen].filter(x=>(Number(x.split(":")[0])&8)===0).length&&q.projected_mask_candidates===[...seen].filter(x=>(Number(x.split(":")[0])&8)!==0).length&&q.paired_source_mask_candidates+q.projected_mask_candidates===seen.size);
 ck("prior four candidates retained",["3:0","3:1","19:0","19:1"].every(x=>seen.has(x)));
 if(!Array.isArray(q.windows)||q.windows.length!==6)return fail("six window population");
 let windowsOK=true,drawOK=true;let draws=[],arms=[new Set(),new Set()];
 for(let i=0;i<6;i++){
  const w=q.windows[i],witness=Math.floor(i/2),arm=i%2,m=arm?19:3;
  if(!keys(w,["witness","arm","expected_mask","admitted","draws"])||w.witness!==witness||w.arm!==arm||w.expected_mask!==m||w.admitted!==true||!Array.isArray(w.draws)||!int(w.draws.length,1,2)){windowsOK=false;continue;}
  for(const d of w.draws){
   if(!keys(d,["group","pair_matches","vertex_matches","fragment_matches","same_expected_mask_only","expected_mask_in_matches"])||!int(d.group,0,groups.size)){drawOK=false;continue;}
   const g=groups.get(d.group),n=g?g.members.length:0,ms=g?g.masks:new Set();
   if(d.pair_matches!==n||!int(d.vertex_matches,n,seen.size)||!int(d.fragment_matches,n,seen.size)||d.same_expected_mask_only!==(ms.size===1&&ms.has(m))||d.expected_mask_in_matches!==ms.has(m))drawOK=false;
   draws.push(d);arms[arm].add(d.group);
  }
 }
 ck("all six replayed draw windows",windowsOK);ck("draw class and stage match arithmetic",drawOK);
 const exact=draws.filter(d=>d.group!==0).length,only=draws.filter(d=>d.same_expected_mask_only===true).length,contains=draws.filter(d=>d.expected_mask_in_matches===true).length;
 ck("nine draw aggregate",draws.length===9&&q.admitted_draws===9&&q.exact_pair_match_draws===exact&&q.expected_mask_only_draws===only&&q.expected_mask_in_match_draws===contains&&only<=contains&&contains<=exact);
 const disjoint=arms.every(s=>s.size>0&&!s.has(0))&&[...arms[0]].every(x=>!arms[1].has(x));
 ck("scoped admission and independent arm disjointness",q.scoped_diagnostic_mask_class_verified===(seen.size===32&&only===9)&&q.admitted_arm_pair_classes_disjoint===disjoint);
 return {pass:checks.every(x=>x.pass),checks,classification:{finite_candidates:seen.size,unavailable:missing.size,pair_classes:groups.size,exact_pair_draws:exact,expected_mask_only_draws:only,expected_mask_in_match_draws:contains,diagnostic_mask_only:seen.size===32&&only===9,original_route:false,original_binary_identity:false,device:false}};
}
function selftest(){
 function make(){let groups=[],seen=new Set(),map=new Map();let mk=(members)=>{const id=groups.length+1;groups.push({group:id,members,mask_count:new Set(members.map(x=>x[0])).size,target_count:new Set(members.map(x=>x[1])).size});for(const k of members){seen.add(k.join(":"));map.set(k.join(":"),id);}return id};
 const a=mk([[3,0],[3,1]]),b=mk([[19,0],[19,1]]);
 for(let m=1;m<32;m+=2)for(let t=0;t<2;t++)if(!seen.has(`${m}:${t}`))mk([[m,t]]);
 let ws=Array.from({length:6},(_,i)=>({witness:Math.floor(i/2),arm:i%2,expected_mask:i%2?19:3,admitted:true,draws:Array.from({length:i<3?2:1},()=>({group:i%2?b:a,pair_matches:2,vertex_matches:2,fragment_matches:2,same_expected_mask_only:true,expected_mask_in_matches:true}))}));
 return {scope:"original_derived_pass0_finite_diagnostic_wrapper_route_equivalence",candidate_equivalence_classes:groups,unavailable_static_candidates:[],windows:ws,admitted_draws:9,exact_pair_match_draws:9,expected_mask_only_draws:9,expected_mask_in_match_draws:9,expanded_static_candidates:32,paired_source_mask_candidates:16,projected_mask_candidates:16,complete_finite_wrapper_candidate_population:true,scoped_diagnostic_mask_class_verified:true,admitted_arm_pair_classes_disjoint:true,prior_live_aggregate_exact:true,prior_four_static_candidates_exact:true,candidate_provenance_verified:true,original_runtime_keyword_route_verified:false,original_binary_module_identity_verified:false,original_projected_fragment_identity_verified:false,actual_runtime_descriptor_values_verified:false,complete_gpu_submission_coverage_verified:false,production:false,device:false,XAPK:false};}
 const cases=[["target aliases same mask",true,()=>{}],["partial candidate population",true,q=>{let k=q.candidate_equivalence_classes.pop().members[0];q.unavailable_static_candidates=[k];q.expanded_static_candidates=31;q.projected_mask_candidates=15;q.complete_finite_wrapper_candidate_population=false;q.scoped_diagnostic_mask_class_verified=false;}],["valid no pair draw",true,q=>{Object.assign(q.windows[0].draws[0],{group:0,pair_matches:0,vertex_matches:1,fragment_matches:1,same_expected_mask_only:false,expected_mask_in_matches:false});q.exact_pair_match_draws=q.expected_mask_only_draws=q.expected_mask_in_match_draws=8;q.scoped_diagnostic_mask_class_verified=false;q.admitted_arm_pair_classes_disjoint=false;}],["valid wrong expected mask",true,q=>{Object.assign(q.windows[0].draws[0],{group:2,same_expected_mask_only:false,expected_mask_in_matches:false});q.expected_mask_only_draws=q.expected_mask_in_match_draws=8;q.scoped_diagnostic_mask_class_verified=false;q.admitted_arm_pair_classes_disjoint=false;}],["duplicate key",false,q=>q.candidate_equivalence_classes[2].members=[[3,0]]],["even mask",false,q=>q.candidate_equivalence_classes[2].members=[[2,0]]],["wrong class number",false,q=>q.candidate_equivalence_classes[2].group=9],["wrong class cardinality",false,q=>q.candidate_equivalence_classes[0].target_count=1],["unaccounted key",false,q=>q.candidate_equivalence_classes.pop()],["missing overlaps seen",false,q=>q.unavailable_static_candidates=[[3,0]]],["prior candidate lost",false,q=>{q.candidate_equivalence_classes[0].members=[[3,1]];q.candidate_equivalence_classes[0].target_count=1;q.unavailable_static_candidates=[[3,0]];q.expanded_static_candidates=31;q.paired_source_mask_candidates=15;q.complete_finite_wrapper_candidate_population=false;q.scoped_diagnostic_mask_class_verified=false;}],["wrong partition count",false,q=>q.projected_mask_candidates=15],["wrong window arm",false,q=>q.windows[1].arm=0],["unadmitted window",false,q=>q.windows[0].admitted=false],["bad draw count",false,q=>q.windows[0].draws.pop()],["nonexistent class",false,q=>q.windows[0].draws[0].group=99],["stage count below pair count",false,q=>q.windows[0].draws[0].vertex_matches=1],["incorrect expected mask flag",false,q=>q.windows[0].draws[0].expected_mask_in_matches=false],["incorrect total",false,q=>q.exact_pair_match_draws=8],["false scoped admission",false,q=>q.scoped_diagnostic_mask_class_verified=false],["false disjointness",false,q=>q.admitted_arm_pair_classes_disjoint=false],["original route overclaim",false,q=>q.original_runtime_keyword_route_verified=true],["original binary overclaim",false,q=>q.original_binary_module_identity_verified=true],["extra schema",false,q=>q.extra=true]];
 return cases.map(([name,want,mutate])=>{const q=make();mutate(q);return{name,pass:audit(q).pass===want};});
}
if(process.argv[2]==="--self-test"){
 const r=selftest();console.log(JSON.stringify({pass:r.every(x=>x.pass),controls:r},null,2));process.exitCode=r.every(x=>x.pass)?0:2;
}else if(process.argv.length===3){
 try{const r=audit(JSON.parse(readFileSync(process.argv[2],"utf8")));console.log(JSON.stringify(r,null,2));process.exitCode=r.pass?0:2;}catch{console.error("invalid aggregate input");process.exitCode=2;}
}else{console.error("Usage: node audit_gt_sh_finite_route_equivalence.mjs --self-test OR RECEIPT.json");process.exitCode=2;}
