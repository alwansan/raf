import fs from 'node:fs';
// Independent aggregate audit for GT pass0 engine pragma vs explicit diagnostic selectors. Pinned source 85f7153fdcbcd376c3104bb2c2d7c484197e2970. Authenticate actual job, stage, head, steps and artifact upload/API separately. Aggregate output cannot identify individual failed masks; complete measurement != full compiler admission.
function audit(stage,o){
 const n=(x,min=0,max=1e9)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
 const sum=a=>a.reduce((x,y)=>x+y,0);
 const map=x=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.values(x).every(y=>n(y));
 const eq=(x,y)=>x&&y&&Object.keys(x).length===Object.keys(y).length&&Object.keys(x).every(k=>x[k]===y[k]);
 const checks={};
 const scope={shaders:1,passes:4,paired_routes:8,projected_candidates:8,renderer_weight:5883};
 const masks=Array.from({length:16},(_,i)=>2*i+1);
 checks.stage=stage?.status==='STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE'&&stage.phase==='complete'&&stage.source_unchanged===true&&eq(stage.source_scope,scope)&&stage.diagnostic_wrappers===2&&stage.other_passes_preserved_as_explicit_controls===3&&JSON.stringify(stage.requested_masks)===JSON.stringify(masks)&&n(stage.expected_interface_locations,1,100000);
 checks.scope=o?.status==='OBSERVED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE'&&o.phase==='complete'&&o.source_unchanged===true&&eq(o.source_scope,scope);
 checks.boundary=['original_identifiers_exported','original_payload_exported','original_fragment_identity_proven','original_runtime_keyword_route_verified','whole_program_equivalence_verified','production','device','XAPK'].every(k=>o?.[k]===false);
 const arms=o?.arms,exact='unity_pair_exact_source_interface',notVisited='route_not_visited';
 const categories=new Set([exact,notVisited,'route_compiler_or_stage_marker_unproved','combined_format_unproven','combined_module_validation_or_reflection_unproven','combined_module_model_unproven','unity_pair_source_interface_drift','unity_pair_source_interface_unproven','unity_pair_interface_drift']);
 checks.armShape=Array.isArray(arms)&&arms.length===2&&arms.every((a,i)=>a?.arm===['explicit_selector','engine_pragma'][i]&&['shader_imported','import_has_error','serialized_scope'].every(k=>typeof a[k]==='boolean')&&n(a.actual_passes,0,4)&&n(a.observed_routes,0,16)&&map(a.states)&&map(a.partition)&&map(a.interface_counts));
 if(!checks.armShape)return {checks,measurement_admission:false,full_compiler_admission:false};
 let partition=true,interfaceChecks=true;const p=[],q=[],exactCounts=[];
 for(const a of arms){
  const st=a.states,ps=a.partition,c=a.interface_counts;
  // State vocabulary may evolve; reject unexpected positive state keys unless
  // they are the exact known "unproven"/"drift" classifications.
  const allowed=k=>categories.has(k)||/^unity_pair_[a-z_]+_(?:unproven|drift|mismatch)$/.test(k);
  if(!Object.keys(st).every(allowed)||sum(Object.values(st))!==16||sum(Object.values(ps))!==16||sum(Object.entries(ps).filter(([k])=>k.startsWith('paired_')).map(([,v])=>v))!==8||sum(Object.entries(ps).filter(([k])=>k.startsWith('projected_')).map(([,v])=>v))!==8||!Object.keys(ps).every(k=>/^(paired|projected)_/.test(k)&&allowed(k.replace(/^(paired|projected)_/,'')))||!Object.entries(st).every(([k,v])=>(ps['paired_'+k]||0)+(ps['projected_'+k]||0)===v)||!Object.keys(ps).every(k=>Object.hasOwn(st,k.replace(/^(paired|projected)_/,'')))||(st[notVisited]||0)!==16-a.observed_routes||(ps['paired_'+notVisited]||0)!==Math.max(0,8-a.observed_routes)||(ps['projected_'+notVisited]||0)!==Math.min(8,16-a.observed_routes))partition=false;
  const e=st[exact]||0,mods=c.validated_combined_modules||0;
  p.push(ps['paired_'+exact]||0);q.push(ps['projected_'+exact]||0);exactCounts.push(e);
  if(!n(mods,2*e,2*a.observed_routes)||mods%2!==0||e!==p.at(-1)+q.at(-1))interfaceChecks=false;
  if(e===16){
    if(mods!==32||c.expected_vertex_outputs+c.expected_fragment_inputs!==stage.expected_interface_locations||!['vertex','fragment'].every(k=>{const x=k==='vertex'?'outputs':'inputs',v=c['expected_'+k+'_'+x];return n(v)&&c['actual_'+k+'_'+x]===v&&c[k+'_exact_location_types']===v&&c['actual_'+k+'_locations_matched']===v&&c[k+'_extra_locations']===0&&c[k+'_missing_locations']===0&&c[k+'_type_drift']===0}))interfaceChecks=false;
  }
 }
 checks.partition=partition;checks.interfaces=interfaceChecks;
 const overlap=(v,a,b)=>n(v,Math.max(0,a+b-8),Math.min(a,b));
 checks.overlap=overlap(o.common_exact_paired_routes,p[0],p[1])&&overlap(o.common_exact_projected_candidates,q[0],q[1])&&o.common_exact_interface_routes===o.common_exact_paired_routes+o.common_exact_projected_candidates&&n(o.whole_combined_container_byte_equal,0,o.common_exact_interface_routes)&&n(o.whole_combined_container_byte_different,0,o.common_exact_interface_routes)&&o.whole_combined_container_byte_equal+o.whole_combined_container_byte_different===o.common_exact_interface_routes;
 const full=o.common_exact_interface_routes===16&&arms.every(a=>a.shader_imported===true&&a.import_has_error===false&&a.serialized_scope===true&&a.actual_passes===4);
 checks.claim=typeof o.all_engine_routes_compiler_and_interface_verified==='boolean'&&o.all_engine_routes_compiler_and_interface_verified===full;
 const admitted=Object.values(checks).every(x=>x===true);
 return {checks,measurement_admission:admitted,full_compiler_admission:admitted&&full,mask_specific_failed_requests_reconstructed:false,original_game_proved:false};
}
function selfTest(){
 const sc={shaders:1,passes:4,paired_routes:8,projected_candidates:8,renderer_weight:5883};
 const stage={status:'STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE',phase:'complete',source_unchanged:true,source_scope:sc,diagnostic_wrappers:2,other_passes_preserved_as_explicit_controls:3,requested_masks:Array.from({length:16},(_,i)=>2*i+1),expected_interface_locations:160};
 const exact='unity_pair_exact_source_interface',fail='route_compiler_or_stage_marker_unproved';
 const counts={validated_combined_modules:32,expected_vertex_outputs:96,actual_vertex_outputs:96,vertex_exact_location_types:96,actual_vertex_locations_matched:96,vertex_extra_locations:0,vertex_missing_locations:0,vertex_type_drift:0,expected_fragment_inputs:64,actual_fragment_inputs:64,fragment_exact_location_types:64,actual_fragment_locations_matched:64,fragment_extra_locations:0,fragment_missing_locations:0,fragment_type_drift:0};
 const arm=(a)=>({arm:a,shader_imported:true,import_has_error:false,serialized_scope:true,actual_passes:4,observed_routes:16,states:{[exact]:16},partition:{['paired_'+exact]:8,['projected_'+exact]:8},interface_counts:counts});
 const o={status:'OBSERVED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE',phase:'complete',source_unchanged:true,source_scope:sc,arms:[arm('explicit_selector'),arm('engine_pragma')],common_exact_interface_routes:16,common_exact_paired_routes:8,common_exact_projected_candidates:8,whole_combined_container_byte_equal:11,whole_combined_container_byte_different:5,all_engine_routes_compiler_and_interface_verified:true};
 for(const k of ['original_identifiers_exported','original_payload_exported','original_fragment_identity_proven','original_runtime_keyword_route_verified','whole_program_equivalence_verified','production','device','XAPK'])o[k]=false;
 function partial(x){const a=x.arms[1];a.states={[exact]:9,[fail]:7};a.partition={['paired_'+exact]:7,['projected_'+exact]:2,['paired_'+fail]:1,['projected_'+fail]:6};a.interface_counts={validated_combined_modules:18};x.common_exact_interface_routes=9;x.common_exact_paired_routes=7;x.common_exact_projected_candidates=2;x.whole_combined_container_byte_equal=6;x.whole_combined_container_byte_different=3;x.all_engine_routes_compiler_and_interface_verified=false;}
 const tests=[],check=(name,want,full,edit=()=>{})=>{let a=JSON.parse(JSON.stringify(stage)),b=JSON.parse(JSON.stringify(o));edit(b,a);const r=audit(a,b);tests.push({name,pass:r.measurement_admission===want&&r.full_compiler_admission===full})};
 check('all',true,true);check('partial_measurement',true,false,partial);check('partial_false_green',false,false,x=>{partial(x);x.all_engine_routes_compiler_and_interface_verified=true});check('impossible_overlap',false,false,x=>{partial(x);x.common_exact_projected_candidates=3;x.common_exact_interface_routes=10;x.whole_combined_container_byte_different=4});check('wrong_byte_total',false,false,x=>x.whole_combined_container_byte_equal=12);check('game_claim',false,false,x=>x.original_runtime_keyword_route_verified=true);check('projection_claim',false,false,x=>x.original_fragment_identity_proven=true);check('equivalence_claim',false,false,x=>x.whole_program_equivalence_verified=true);check('stage_mask_drift',false,false,(x,s)=>s.requested_masks[0]=0);check('scope_drift',false,false,x=>x.source_scope.renderer_weight=5882);check('partition_drift',false,false,x=>x.arms[0].partition['paired_'+exact]=7);check('bad_state_count',false,false,x=>x.arms[0].states[exact]=15);check('interface_drift',false,false,x=>x.arms[0].interface_counts.vertex_type_drift=1);check('wrong_module_count',false,false,x=>x.arms[0].interface_counts.validated_combined_modules=30);check('import_error_measurement',true,false,x=>{x.arms[1].import_has_error=true;x.all_engine_routes_compiler_and_interface_verified=false});check('import_error_false_green',false,false,x=>x.arms[1].import_has_error=true);check('stage_locations_wrong',false,false,(x,s)=>s.expected_interface_locations=159);check('both_byte_identical',true,true,x=>{x.whole_combined_container_byte_equal=16;x.whole_combined_container_byte_different=0});return {passed:tests.filter(x=>x.pass).length,total:tests.length,tests};
}
const a=process.argv.slice(2);try{const r=a.length===1&&a[0]==='--self-test'?selfTest():a.length===2?audit(JSON.parse(fs.readFileSync(a[0],'utf8')),JSON.parse(fs.readFileSync(a[1],'utf8'))):null;if(!r)throw Error('usage');console.log(JSON.stringify(r,null,2));process.exitCode=(a[0]==='--self-test'?r.passed===r.total:r.measurement_admission)?0:2;}catch{console.log(JSON.stringify({measurement_admission:false,error:'invalid input'}));process.exitCode=2;}
