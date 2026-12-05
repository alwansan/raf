import fs from 'node:fs';
// Independent aggregate-only audit of GT priority five-bit mask relation, pinned worker bbba9ae2164e85287218a5fea979c1b831a86437. Prior saved-valid population 0, original priority 33 paired + 8 projected, 3 materials and 5883 renderer weight. Authentication of official run/job/steps/digest separate. Public mask 0 cannot establish empty private full keyword set; enumerate feasible relation categories rather than assert exact private key.
function audit(o){
 const int=(x,min=0,max=1e9)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
 const sum=a=>a.reduce((s,x)=>s+x,0);
 const eq=(a,b)=>a&&b&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>a[k]===b[k]);
 const add=(a,b)=>{for(const [k,v] of Object.entries(b))a[k]=(a[k]||0)+v;return a};
 const safeMap=m=>m&&typeof m==='object'&&!Array.isArray(m)&&Object.values(m).every(x=>int(x));
 const bits=[0,1,3,5,7,9,11,17,19,21],seen=new Set(bits),checks={};
 const p=o?.pass_reports;
 checks.scope=o?.status==='OBSERVED_PRIORITY_ORIGINAL_KEYWORD_MASK_RELATION'&&o.phase==='complete'&&o.source_unchanged===true&&eq(o.source_scope,{shaders:1,passes:4,paired_routes:33,projected_candidates:8,materials:3,renderer_slots:5883});
 checks.boundaries=['original_identifiers_exported','original_payload_exported','original_fragment_identity_proven','original_runtime_keyword_route_verified','original_compiler_route_verified','unity','production','device','XAPK'].every(k=>o?.[k]===false)&&o?.projection_is_candidate_only===true&&o?.canary_mask_overlap_is_not_original_compiler_route===true;
 checks.bitOrder=JSON.stringify(o?.five_bit_order)===JSON.stringify(['DIRECTIONAL','LIGHTPROBE_SH','SHADOWS_SCREEN','VERTEXLIGHT_ON','INSTANCING_ON'])&&JSON.stringify(o?.synthetic_canary_masks)===JSON.stringify(bits);
 checks.passPopulation=Array.isArray(p)&&p.length===4&&p.every((r,i)=>r?.pass_ordinal===i&&int(r.paired_routes,1,33)&&int(r.projected_candidates,0,8)&&int(r.five_bit_keyword_count,0,5)&&int(r.other_public_engine_keyword_count)&&int(r.private_or_unclassified_keyword_count))&&sum(p.map(r=>r.paired_routes))===33&&sum(p.map(r=>r.projected_candidates))===8;
 if(!checks.passPopulation)return {checks,aggregate_admission:false};
 const agg={},pairedF={},fullF={};let groupsValid=true,factorsValid=true;let compatibleMasks=0,canaryMasks=0,oneMask=0;
 const dimNames=['independent_binary_dimension','exclusive_optional_dimension','exclusive_required_dimension','correlated_dimension_unproved_pragma'];
 const factors=(f,n)=>safeMap(f)&&f.routes===n&&int(f.fixed_keywords)&&((f.lossless_factorized_passes===1&&int(f.factor_dimensions)&&f.factor_dimensions===sum(dimNames.map(k=>f[k]||0))&&f.passes_with_correlated_dimension===Number((f.correlated_dimension_unproved_pragma||0)>0)&&!f.factorization_bound_exceeded)||(f.factorization_bound_exceeded===1&&!f.lossless_factorized_passes));
 const alternatives=[];
 for(const r of p){
  const g=r.public_mask_groups,c={};
  if(!Array.isArray(g)||g.length===0||!g.every((x,i)=>x&&int(x.mask,0,31)&&(!i||x.mask>g[i-1].mask)&&int(x.paired,0,33)&&int(x.projected_candidate,0,8)&&x.paired+x.projected_candidate>0&&x.synthetic_canary_mask_observed===seen.has(x.mask))){groupsValid=false;continue}
  const union=g.reduce((a,x)=>a|x.mask,0);
  if(g.length>2**r.five_bit_keyword_count||union.toString(2).replace(/0/g,'').length>r.five_bit_keyword_count||sum(g.map(x=>x.paired))!==r.paired_routes||sum(g.map(x=>x.projected_candidate))!==r.projected_candidates)groupsValid=false;
  for(const x of g){const n=x.paired+x.projected_candidate;add(c,{distinct_five_bit_masks:1,[n===1?'singleton_masks':'collision_masks']:1,routes_in_collision_masks:n>1?n:0,mixed_exact_projected_masks:Number(x.paired>0&&x.projected_candidate>0),[seen.has(x.mask)?'paired_routes_with_canary_mask':'paired_routes_without_canary_mask']:x.paired,[seen.has(x.mask)?'projected_routes_with_canary_mask':'projected_routes_without_canary_mask']:x.projected_candidate})}
  if(!eq(c,r.mask_counts))groupsValid=false;
  add(agg,c);compatibleMasks+=g.length;canaryMasks+=g.filter(x=>seen.has(x.mask)).length;oneMask+=Number(g.length===1);
  const zero=g.find(x=>x.mask===0),kind=r.projected_candidates?'multiple_mixed':r.paired_routes===1?'unique_paired':'multiple_paired_only';
  alternatives.push(['no_exact',...(zero?.paired?['exact_paired']:[]),...(zero?.projected_candidate?['exact_unpaired']:[])].map(x=>x+'__'+kind));
  if(!factors(r.paired_relation_factors,r.paired_routes)||!factors(r.full_vertex_relation_factors,r.paired_routes+r.projected_candidates))factorsValid=false;
  if(safeMap(r.paired_relation_factors))add(pairedF,r.paired_relation_factors);
  if(safeMap(r.full_vertex_relation_factors))add(fullF,r.full_vertex_relation_factors);
 }
 checks.maskRows=groupsValid;checks.maskAggregate=eq(agg,o.aggregate_mask_counts);
 checks.factors=factorsValid&&eq(pairedF,o.paired_relation_factors)&&eq(fullF,o.full_vertex_relation_factors);
 checks.savedSource=eq(o.source_export_saved_keyword_states,{exact:3});
 const s=o.saved_keyword_counts;
 checks.emptySaved=!!s&&s.valid===0&&s.valid_five_bit===0&&s.valid_other_public===0&&s.valid_private_or_unclassified===0&&int(s.invalid,0,92);
 checks.compatibility=groupsValid&&s?.compatible_paired_candidates===99&&s.compatible_projected_candidates===24&&s.compatible_distinct_masks===3*compatibleMasks&&s.compatible_canary_masks===3*canaryMasks&&s.material_passes_with_one_mask===3*oneMask&&s.material_passes_with_multiple_masks===3*(4-oneMask)&&s.material_passes_without_mask===0;
 let feasible=false;
 function enumerate(i,c,w){if(i===alternatives.length){if(eq(c,o.material_pass_relation_states)&&eq(w,o.weighted_material_pass_relation_states))feasible=true;return}for(const k of alternatives[i])enumerate(i+1,add({...c},{[k]:3}),add({...w},{[k]:5883}))}
 if(groupsValid&&alternatives.length===4)enumerate(0,{},{});
 checks.relationFeasible=feasible;
 return {checks,aggregate_admission:Object.values(checks).every(x=>x===true),exact_empty_full_key_recomputed:false,original_runtime_route_proved:false,authentication_required_separately:true};
}
function test(){
 const counts=[8,8,8,9],orph=[2,2,2,2],can=[0,1,3,5,7,9,11,17,19,21];
 const add=(a,b)=>{for(const [k,v] of Object.entries(b))a[k]=(a[k]||0)+v;return a};
 const fact=n=>({fixed_keywords:0,routes:n,lossless_factorized_passes:1,factor_dimensions:1,correlated_dimension_unproved_pragma:1,passes_with_correlated_dimension:1});
 const pass_reports=counts.map((n,i)=>({pass_ordinal:i,paired_routes:n,projected_candidates:orph[i],five_bit_keyword_count:1,other_public_engine_keyword_count:0,private_or_unclassified_keyword_count:4,paired_relation_factors:fact(n),full_vertex_relation_factors:fact(n+orph[i]),mask_counts:{distinct_five_bit_masks:2,collision_masks:2,routes_in_collision_masks:n+2,mixed_exact_projected_masks:1,paired_routes_with_canary_mask:n,projected_routes_with_canary_mask:2},public_mask_groups:[{mask:0,paired:n-2,projected_candidate:2,synthetic_canary_mask_observed:true},{mask:1,paired:2,projected_candidate:0,synthetic_canary_mask_observed:true}]}));
 const o={status:'OBSERVED_PRIORITY_ORIGINAL_KEYWORD_MASK_RELATION',phase:'complete',source_unchanged:true,source_scope:{shaders:1,passes:4,paired_routes:33,projected_candidates:8,materials:3,renderer_slots:5883},projection_is_candidate_only:true,canary_mask_overlap_is_not_original_compiler_route:true,five_bit_order:['DIRECTIONAL','LIGHTPROBE_SH','SHADOWS_SCREEN','VERTEXLIGHT_ON','INSTANCING_ON'],synthetic_canary_masks:can,pass_reports,aggregate_mask_counts:pass_reports.reduce((a,r)=>add(a,r.mask_counts),{}),paired_relation_factors:pass_reports.reduce((a,r)=>add(a,r.paired_relation_factors),{}),full_vertex_relation_factors:pass_reports.reduce((a,r)=>add(a,r.full_vertex_relation_factors),{}),source_export_saved_keyword_states:{exact:3},saved_keyword_counts:{valid:0,invalid:4,valid_five_bit:0,valid_other_public:0,valid_private_or_unclassified:0,compatible_paired_candidates:99,compatible_projected_candidates:24,compatible_distinct_masks:24,compatible_canary_masks:24,material_passes_with_one_mask:0,material_passes_with_multiple_masks:12,material_passes_without_mask:0},material_pass_relation_states:{exact_paired__multiple_mixed:6,no_exact__multiple_mixed:6},weighted_material_pass_relation_states:{exact_paired__multiple_mixed:11766,no_exact__multiple_mixed:11766}};
 for(const k of ['original_identifiers_exported','original_payload_exported','original_fragment_identity_proven','original_runtime_keyword_route_verified','original_compiler_route_verified','unity','production','device','XAPK'])o[k]=false;
 const cases=[],check=(name,want,edit=()=>{})=>{const x=JSON.parse(JSON.stringify(o));edit(x);const r=audit(x);cases.push({name,pass:r.aggregate_admission===want,failed:Object.keys(r.checks).filter(k=>!r.checks[k])})};
 check('complete',true);check('projection_claim',false,x=>x.original_fragment_identity_proven=true);check('engine_claim',false,x=>x.original_runtime_keyword_route_verified=true);check('wrong_order',false,x=>x.five_bit_order.reverse());check('wrong_canary',false,x=>x.synthetic_canary_masks.pop());check('bad_pass',false,x=>x.pass_reports[1].pass_ordinal=0);check('mask_duplicate',false,x=>x.pass_reports[0].public_mask_groups[1].mask=0);check('mask_outside_range',false,x=>x.pass_reports[0].public_mask_groups[1].mask=32);check('false_canary',false,x=>x.pass_reports[0].public_mask_groups[1].synthetic_canary_mask_observed=false);check('bad_count',false,x=>x.pass_reports[0].public_mask_groups[0].paired++);check('wrong_group_aggregate',false,x=>x.aggregate_mask_counts.collision_masks++);check('bad_factor',false,x=>x.pass_reports[0].paired_relation_factors.factor_dimensions=2);check('saved_not_empty',false,x=>x.saved_keyword_counts.valid=1);check('wrong_compatible_count',false,x=>x.saved_keyword_counts.compatible_paired_candidates=98);check('wrong_overlap',false,x=>x.saved_keyword_counts.compatible_canary_masks=23);check('wrong_weight',false,x=>x.weighted_material_pass_relation_states.exact_paired__multiple_mixed=11767);check('unrealizable_relation',false,x=>{x.material_pass_relation_states={exact_paired__multiple_mixed:5,no_exact__multiple_mixed:7}});check('source_drift',false,x=>x.source_export_saved_keyword_states={exact:2,drift:1});check('absent_scope',false,x=>delete x.source_scope);check('unpaired_exact_is_not_original_fragment',true,x=>{x.material_pass_relation_states={exact_unpaired__multiple_mixed:6,no_exact__multiple_mixed:6};x.weighted_material_pass_relation_states={exact_unpaired__multiple_mixed:11766,no_exact__multiple_mixed:11766}});
 return {passed:cases.filter(c=>c.pass).length,total:cases.length,cases};
}
const a=process.argv.slice(2);try{if(a.length!==1)throw Error('usage');const r=a[0]==='--self-test'?test():audit(JSON.parse(fs.readFileSync(a[0],'utf8')));console.log(JSON.stringify(r,null,2));process.exitCode=(a[0]==='--self-test'?r.passed===r.total:r.aggregate_admission)?0:2;}catch{console.log(JSON.stringify({aggregate_admission:false,error:'invalid input'}));process.exitCode=2;}
