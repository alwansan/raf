import fs from 'node:fs';
// Pinned GT c2a164280eb45c3c39633f3f3bd4539fb6d31ba6 color diagnosis aggregate checker. Run independent explicit-draw audit too (normalize only the final status). Authentication of official job/head/steps/upload separate. No proof of bound modules, original game colors or original source equivalence. Missing private route selector/frame flags remain unproved independently.
function audit(prior,stage,o){
 const n=(v,max=4096)=>Number.isSafeInteger(v)&&v>=0&&v<=max,eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sum=a=>a.reduce((x,y)=>x+y,0),inc=(m,k,v=1)=>m[k]=(m[k]||0)+v;
 const yes=(o,k)=>k.every(x=>o?.[x]===true),no=(o,k)=>k.every(x=>o?.[x]===false),checks={};
 const order=[17,19,23,21,1,3,7,5],views=[4,4,2],fields=['rgb','black','white','gray','chromatic','magenta','nonfinite'],flags=['inputIdentity','alternateExact','gpuControl','slotIsolation','restored'],deltas=['bRgbChanged','cRgbChanged','bcRgbChanged','restoreDifferences','outsideGeometryRgbChanged'];
 const validHist=h=>!!h&&fields.every(k=>n(h[k],k==='nonfinite'?16384:4096))&&h.rgb===h.black+h.white+h.gray+h.chromatic&&h.magenta<=h.chromatic;
 const clean=h=>validHist(h)&&h.magenta===0&&h.nonfinite===0;
 const mapEq=(a,b)=>a&&b&&Object.keys(a).every(k=>n(a[k],1e9)&&(b[k]||0)===a[k])&&Object.keys(b).every(k=>(a[k]||0)===b[k]);
 checks.prior=prior?.status==='OBSERVED_PRIORITY_NATIVE_EXPLICIT_DRAW'&&prior.phase==='complete'&&prior.all_three_isolated_explicit_math_draw_witnesses_exact===true&&Array.isArray(prior.draw_rows)&&prior.draw_rows.length===3&&prior.draw_rows.every((r,i)=>r.witness===i&&r.admitted===true&&r.views?.length===6&&r.views.every((v,j)=>v.view===j&&v.chromaticPixels===0&&n(v.sourceCoveredPixels)))&&sum(prior.draw_rows.flatMap(r=>r.views.map(v=>v.sourceCoveredPixels)))===6682;
 checks.stage=stage?.status==='STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW'&&stage.phase==='complete'&&yes(stage,['source_unchanged','geometry_packet_staged','color_effect_prepared'])&&stage.draw_geometry_exact===3&&stage.draw_material_join_exact===3&&stage.draw_mask===3&&stage.draw_route_ordinal===5&&stage.color_probe_slots===8&&stage.paired_route_sweep_count===24&&eq(stage.color_probe_views,views)&&stage.color_probe_texture_formats&&Object.entries(stage.color_probe_texture_formats).every(([k,v])=>['10','12','25'].includes(k)&&n(v,8))&&sum(Object.values(stage.color_probe_texture_formats))===8;
 checks.scope=o?.status==='OBSERVED_PRIORITY_NATIVE_COLOR_EFFECT_DIAGNOSIS'&&o.phase==='complete'&&o.draw_mask===3&&o.draw_pass===0&&o.draw_route_ordinal===5&&no(o,['actual_original_color_equivalence_verified','original_runtime_keyword_route_verified','actual_android_rendering_verified','original_scene_transform_verified','original_fragment_identity_proven','original_identifiers_exported','original_payload_exported','device','production','XAPK']);
 const rows=o?.color_probe_rows,draw=o?.draw_rows;
 checks.shape=Array.isArray(rows)&&rows.length<=3&&Array.isArray(draw)&&draw.length===rows.length&&rows.every((r,i)=>r.witness===i&&r.view===views[i]&&typeof r.baseline_aggregate_reproduced==='boolean'&&typeof r.route_restore_exact==='boolean'&&Array.isArray(r.routes)&&r.routes.length<=8&&Array.isArray(r.effects)&&r.effects.length<=5&&draw[i]?.witness===i);
 if(!checks.shape||!checks.prior||!checks.stage)return {checks,measurement_admitted:false,full_controls_admitted:false};
 const rc={},ec={},fc={},routeLabels=new Set(['valid_covered','valid_no_coverage','route_unproved']),rawStates=new Set(['not_visited','original_input_unproved','format_or_budget_unproved','effect_exception','observed']),validEffect=new Set(['different_authored_rgb_inputs_change_output','replacement_effect_without_rgb_separation','no_rgb_effect_observed']);
 let good=true,replay=true;const details=[];
 for(const [i,r] of rows.entries()){
  const baseline=eq(draw[i].views,prior.draw_rows[i].views)&&draw[i].views.length===6;
  replay&&=r.baseline_aggregate_reproduced===baseline;
  inc(rc,'baseline_aggregate_reproduced',Number(baseline));inc(rc,'route_restore_exact',Number(r.route_restore_exact));
  inc(rc,'route_not_visited',8-r.routes.length);
  for(const [j,v] of r.routes.entries()){
   const known=v&&v.mask===order[j]&&routeLabels.has(v.state)&&n(v.repeat_differences)&&n(v.covered_pixels)&&(v.colors===null||validHist(v.colors));
   if(!known){good=false;continue}
   inc(rc,v.state);
   if(v.state!=='route_unproved'){
    if(!clean(v.colors)||v.repeat_differences!==0||v.covered_pixels>v.colors.rgb||(v.state==='valid_covered')!==(v.covered_pixels>0))good=false;
    if(!v.colors)continue;
    inc(rc,'chromatic_route_views',Number(v.colors.chromatic>0));inc(rc,'white_pixels',v.colors.white);inc(rc,'black_pixels',v.colors.black);inc(rc,'other_gray_pixels',v.colors.gray);inc(rc,'chromatic_pixels',v.colors.chromatic);
   }
  }
  let last=-1;
  for(const v of r.effects){
   const q=v?.observed,f=v?.format;
   if(!q||!n(v.slot_ordinal,14)||v.slot_ordinal<=last||q.slot!==v.slot_ordinal||![10,12,25].includes(f)||!rawStates.has(q.state)||!flags.every(k=>typeof q[k]==='boolean')||!n(q.frames,4)||!deltas.every(k=>n(q[k]))){good=false;continue}
   last=v.slot_ordinal;inc(fc,String(f));
   let label=q.state;
   if(label==='observed'){
    if(![10,12].includes(f)||![q.a,q.b,q.c].every(validHist))good=false;
    const valid=[q.a,q.b,q.c].every(clean)&&q.frames===4&&yes(q,flags)&&q.restoreDifferences===0;
    label=!valid?'effect_control_unproved':q.bcRgbChanged>0?'different_authored_rgb_inputs_change_output':q.bRgbChanged>0||q.cRgbChanged>0?'replacement_effect_without_rgb_separation':'no_rgb_effect_observed';
    // Union of A/B and A/C RGB differences outside the geometry control is measured directly.
    if(q.outsideGeometryRgbChanged>q.bRgbChanged+q.cRgbChanged)good=false;
    details.push({witness:i,slot_ordinal:v.slot_ordinal,state:label,format:f,a_to_b_geometry_rgb_lower:Math.max(0,q.bRgbChanged-q.outsideGeometryRgbChanged),a_to_c_geometry_rgb_lower:Math.max(0,q.cRgbChanged-q.outsideGeometryRgbChanged),bc_geometry_rgb_lower_unproved:true});
   }
   if(v.state!==label)good=false;
   inc(ec,label);
  }
 }
 inc(rc,'route_not_visited',8*(3-rows.length));
 const visited=sum(Object.values(ec));if(visited>8)good=false;else inc(ec,'not_visited',8-visited);
 checks.replay=replay;checks.rowSemantics=good;
 checks.formats=Object.entries(fc).every(([k,v])=>v<=(stage.color_probe_texture_formats[k]||0))&&(visited!==8||mapEq(fc,stage.color_probe_texture_formats));
 checks.partition=mapEq(rc,o.color_route_counts)&&mapEq(ec,o.color_slot_effect_states)&&sum(['valid_covered','valid_no_coverage','route_unproved','route_not_visited'].map(k=>rc[k]||0))===24&&sum(Object.values(ec))===8;
 const full=o.all_three_isolated_explicit_math_draw_witnesses_exact===true&&rc.baseline_aggregate_reproduced===3&&rc.route_restore_exact===3&&(rc.valid_covered||0)+(rc.valid_no_coverage||0)===24&&sum([...validEffect].map(k=>ec[k]||0))===8;
 checks.claim=typeof o.all_color_diagnostic_controls_exact==='boolean'&&o.all_color_diagnostic_controls_exact===full;
 const admitted=Object.values(checks).every(x=>x===true);
 return {checks,measurement_admitted:admitted,full_controls_admitted:admitted&&full,route_counts:rc,slot_states:ec,geometry_effect_bounds:details,original_color_equivalence_proved:false,actual_module_at_draw_proved:false,raw_selector_and_frame_flags_independently_reconstructed:false};
}
function selfTest(){
 const prior={status:'OBSERVED_PRIORITY_NATIVE_EXPLICIT_DRAW',phase:'complete',all_three_isolated_explicit_math_draw_witnesses_exact:true,draw_rows:[0,1,2].map((witness)=>({witness,admitted:true,views:Array.from({length:6},(_,i)=>({view:i,chromaticPixels:0,sourceCoveredPixels:[[112,112,157,157,1099,1099],[313,313,466,466,523,523],[224,40,282,266,265,265]][witness][i]}))}))};
 const stage={status:'STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW',phase:'complete',source_unchanged:true,geometry_packet_staged:true,color_effect_prepared:true,draw_geometry_exact:3,draw_material_join_exact:3,draw_mask:3,draw_route_ordinal:5,color_probe_slots:8,paired_route_sweep_count:24,color_probe_views:[4,4,2],color_probe_texture_formats:{10:5,12:3}};
 const hist={rgb:10,black:3,white:4,gray:3,chromatic:0,magenta:0,nonfinite:0},q={state:'observed',inputIdentity:true,alternateExact:true,gpuControl:true,slotIsolation:true,restored:true,frames:4,bRgbChanged:2,cRgbChanged:3,bcRgbChanged:4,restoreDifferences:0,outsideGeometryRgbChanged:1,a:hist,b:hist,c:hist};
 const o={status:'OBSERVED_PRIORITY_NATIVE_COLOR_EFFECT_DIAGNOSIS',phase:'complete',draw_mask:3,draw_pass:0,draw_route_ordinal:5,actual_original_color_equivalence_verified:false,original_runtime_keyword_route_verified:false,actual_android_rendering_verified:false,original_scene_transform_verified:false,original_fragment_identity_proven:false,original_identifiers_exported:false,original_payload_exported:false,device:false,production:false,XAPK:false,all_three_isolated_explicit_math_draw_witnesses_exact:true,all_color_diagnostic_controls_exact:true,draw_rows:prior.draw_rows,color_probe_rows:[0,1,2].map((witness)=>({witness,view:[4,4,2][witness],baseline_aggregate_reproduced:true,route_restore_exact:true,routes:[17,19,23,21,1,3,7,5].map(mask=>({mask,state:'valid_covered',repeat_differences:0,covered_pixels:10,colors:hist})),effects:Array.from({length:witness===2?2:3},(_,slot)=>({slot_ordinal:slot,format:witness===0?12:10,state:'different_authored_rgb_inputs_change_output',observed:{...q,slot}}))})),color_route_counts:{baseline_aggregate_reproduced:3,route_restore_exact:3,valid_covered:24,white_pixels:96,black_pixels:72,other_gray_pixels:72,chromatic_pixels:0,chromatic_route_views:0,route_not_visited:0},color_slot_effect_states:{different_authored_rgb_inputs_change_output:8,not_visited:0}};
 // Synthetic old draw total matches calibrated prior, not actual image data.
 const tests=[],t=(name,a,b,edit=()=>{})=>{let p=JSON.parse(JSON.stringify(prior)),s=JSON.parse(JSON.stringify(stage)),x=JSON.parse(JSON.stringify(o));edit(p,s,x);const r=audit(p,s,x);tests.push({name,pass:r.measurement_admitted===a&&r.full_controls_admitted===b,failed:Object.keys(r.checks).filter(k=>!r.checks[k])})};
 t('full',true,true);t('wrong mask',false,false,(p,s,x)=>x.color_probe_rows[0].routes[0].mask=9);t('histogram drift',false,false,(p,s,x)=>x.color_probe_rows[0].routes[0].colors.gray=4);t('impossible coverage',false,false,(p,s,x)=>x.color_probe_rows[0].routes[0].covered_pixels=11);t('wrong partition',false,false,(p,s,x)=>x.color_route_counts.white_pixels++);t('false effect',false,false,(p,s,x)=>x.color_probe_rows[0].effects[0].observed.gpuControl=false);t('wrong format',false,false,(p,s,x)=>x.color_probe_rows[0].effects[0].format=25);t('wrong outside union',false,false,(p,s,x)=>x.color_probe_rows[0].effects[0].observed.outsideGeometryRgbChanged=6);t('false rollback',false,false,(p,s,x)=>x.color_probe_rows[0].route_restore_exact=false);t('false original',false,false,(p,s,x)=>x.actual_original_color_equivalence_verified=true);t('valid zero effect',true,true,(p,s,x)=>{let v=x.color_probe_rows[0].effects[0];Object.assign(v.observed,{bRgbChanged:0,cRgbChanged:0,bcRgbChanged:0,outsideGeometryRgbChanged:0});v.state='no_rgb_effect_observed';x.color_slot_effect_states.different_authored_rgb_inputs_change_output=7;x.color_slot_effect_states.no_rgb_effect_observed=1});t('valid unsupported partial',true,false,(p,s,x)=>{let v=x.color_probe_rows[0].effects[0];v.state=v.observed.state='format_or_budget_unproved';x.color_slot_effect_states.different_authored_rgb_inputs_change_output=7;x.color_slot_effect_states.format_or_budget_unproved=1;x.all_color_diagnostic_controls_exact=false});t('valid unvisited partial',true,false,(p,s,x)=>{x.color_probe_rows[0].effects.pop();x.color_slot_effect_states.different_authored_rgb_inputs_change_output=7;x.color_slot_effect_states.not_visited=1;x.all_color_diagnostic_controls_exact=false});t('valid route without coverage',true,true,(p,s,x)=>{let v=x.color_probe_rows[0].routes[0];v.state='valid_no_coverage';v.covered_pixels=0;x.color_route_counts.valid_covered=23;x.color_route_counts.valid_no_coverage=1});t('duplicate slot',false,false,(p,s,x)=>{let v=x.color_probe_rows[0].effects[1];v.slot_ordinal=v.observed.slot=0});return {passed:tests.filter(x=>x.pass).length,total:tests.length,tests};
}
const a=process.argv.slice(2);try{const r=a.length===1&&a[0]==='--self-test'?selfTest():a.length===3?audit(...a.map(p=>JSON.parse(fs.readFileSync(p,'utf8')))):null;if(!r)throw Error('usage');console.log(JSON.stringify(r,null,2));process.exitCode=(a[0]==='--self-test'?r.passed===r.total:r.measurement_admitted)?0:2;}catch{console.log(JSON.stringify({measurement_admitted:false,full_controls_admitted:false}));process.exitCode=2;}
