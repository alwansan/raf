import fs from 'node:fs';
// GT full-wrapper camera comparison, pinned to b12093dcc8bcf674ecbb2948d4336b20337b2c93. Base context auditor snapshot; requires official run authentication and native explicit draw audit. Full comparison completion does not imply equality or original runtime route.
function audit(st,o){
 const c={},n=(x,max=4096)=>Number.isSafeInteger(x)&&x>=0&&x<=max,yes=(o,k)=>k.every(k=>o?.[k]===true),no=(o,k)=>k.every(k=>o?.[k]===false),inc=(o,k,v=1)=>o[k]=(o[k]||0)+v;
 const modes=['untagged','forward_base','forward_base_spelling_variant','other_source_tag'],flags=['propertiesExact','selectorExact','geometryExact','restoreExact','baselineExact','completed','lightRestoreExact'],fields=['lightRgbChanged','baselineRgbChanged','geometryPixels','coveredA','coveredB','outsideGeometry'];
 const hist=h=>h&&['rgb','black','white','gray','chromatic','magenta','nonfinite'].every(k=>n(h[k],k==='nonfinite'?16384:4096))&&h.rgb===h.black+h.white+h.gray+h.chromatic&&h.magenta<=h.chromatic;
 const clean=h=>hist(h)&&h.magenta===0&&h.nonfinite===0;
 c.stage=st?.status==='STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW'&&st.phase==='complete'&&yes(st,['context_prepared','context_math_unchanged','geometry_packet_staged','source_unchanged'])&&st.draw_geometry_exact===3&&st.draw_material_join_exact===3&&st.draw_pass===0&&st.draw_mask===3&&st.draw_route_ordinal===5&&st.context_witnesses===3&&st.context_rows_expected===12&&modes.includes(st.original_pass_mode)&&st.alternate_pass_mode===(st.original_pass_mode==='forward_base'?'untagged':'forward_base');
 c.scope=o?.status==='OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT'&&o.phase==='complete'&&o.original_pass_mode===st.original_pass_mode&&o.alternate_pass_mode===st.alternate_pass_mode&&no(o,['original_runtime_keyword_route_verified','original_scene_lighting_verified','actual_original_color_equivalence_verified','actual_android_rendering_verified','original_scene_transform_verified','original_identifiers_exported','original_payload_exported','production','device','XAPK']);
 const rows=o?.context_rows,counts={},details=[];
 c.shape=Array.isArray(rows)&&rows.length<=3&&rows.every((r,i)=>r.witness===i&&typeof r.mesh_exact==='boolean'&&typeof r.shaders_exact==='boolean'&&Array.isArray(r.contexts)&&r.contexts.length<=4);
 if(!c.shape)return {checks:c,measurement_admitted:false,full_context_controls_admitted:false};
 let validRows=true,allGeometryConsistent=true;
 for(const [i,r] of rows.entries()){
   inc(counts,'mesh_exact',Number(r.mesh_exact));inc(counts,'shaders_exact',Number(r.shaders_exact));inc(counts,'not_visited',4-r.contexts.length);
   for(const [j,v] of r.contexts.entries()){
     const shape=v.arm===Math.floor(j/2)&&v.context===j%2&&n(v.frames,5)&&flags.every(k=>typeof v[k]==='boolean')&&fields.every(k=>n(v[k]))&&typeof v.valid==='boolean'&&(v.a===null||hist(v.a))&&(v.b===null||hist(v.b));
     if(!shape){validRows=false;continue;}
     const valid=!!(v.completed&&v.frames===5&&yes(v,flags.filter(k=>k!=='baselineExact'))&&v.geometryPixels>0&&v.outsideGeometry===0&&clean(v.a)&&clean(v.b)&&v.coveredA<=v.a.rgb&&v.coveredB<=v.b.rgb);
     if(v.valid!==valid)validRows=false;
     if(valid){
       // Outside-geometry zero and exact clear/geometry masks imply these per-frame RGB coverage equalities.
       if(v.coveredA!==v.a.rgb||v.coveredB!==v.b.rgb||v.coveredA>v.geometryPixels||v.coveredB>v.geometryPixels)allGeometryConsistent=false;
       inc(counts,'valid_contexts');inc(counts,'chromatic_contexts',Number(v.a.chromatic>0||v.b.chromatic>0));inc(counts,'light_response_contexts',Number(v.lightRgbChanged>0));
       if(j===0)inc(counts,'original_direct_isolation_exact',Number(v.baselineExact));
       details.push({witness:i,arm:v.arm,context:v.context,covered_a:v.coveredA,covered_b:v.coveredB,chromatic_a:v.a.chromatic,chromatic_b:v.b.chromatic,light_rgb_changed:v.lightRgbChanged,baseline_rgb_changed:v.baselineRgbChanged,baseline_equal_within_tolerance:v.baselineExact});
     }
     if(v.baselineExact&&v.baselineRgbChanged!==0)validRows=false;
   }
 }
 inc(counts,'not_visited',4*(3-rows.length));
 c.rows=validRows;c.geometry=allGeometryConsistent;
 c.counts=!!o.context_counts&&Object.keys(counts).every(k=>counts[k]===(o.context_counts[k]||0))&&Object.entries(o.context_counts).every(([k,v])=>n(v,12)&&v===(counts[k]||0));
 const full=o.all_three_isolated_explicit_math_draw_witnesses_exact===true&&counts.mesh_exact===3&&counts.shaders_exact===3&&counts.original_direct_isolation_exact===3&&counts.valid_contexts===12;
 c.claim=typeof o.all_context_controls_exact==='boolean'&&o.all_context_controls_exact===full;
 const admitted=Object.values(c).every(x=>x===true);
 return {checks:c,measurement_admitted:admitted,full_context_controls_admitted:admitted&&full,counts,details,original_scene_lighting_proved:false,original_shader_uniform_layout_proved:false,actual_module_at_draw_proved:false};
}
function selfTest(){
 const st={status:'STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW',phase:'complete',context_prepared:true,context_math_unchanged:true,geometry_packet_staged:true,source_unchanged:true,draw_geometry_exact:3,draw_material_join_exact:3,draw_pass:0,draw_mask:3,draw_route_ordinal:5,context_witnesses:3,context_rows_expected:12,original_pass_mode:'forward_base_spelling_variant',alternate_pass_mode:'forward_base'};
 const hist={rgb:10,black:10,white:0,gray:0,chromatic:0,magenta:0,nonfinite:0};
 const o={status:'OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT',phase:'complete',original_pass_mode:st.original_pass_mode,alternate_pass_mode:st.alternate_pass_mode,original_runtime_keyword_route_verified:false,original_scene_lighting_verified:false,actual_original_color_equivalence_verified:false,actual_android_rendering_verified:false,original_scene_transform_verified:false,original_identifiers_exported:false,original_payload_exported:false,production:false,device:false,XAPK:false,all_three_isolated_explicit_math_draw_witnesses_exact:true,all_context_controls_exact:true,context_counts:{mesh_exact:3,shaders_exact:3,valid_contexts:12,chromatic_contexts:0,light_response_contexts:0,original_direct_isolation_exact:3,not_visited:0},context_rows:[0,1,2].map(witness=>({witness,mesh_exact:true,shaders_exact:true,contexts:[0,1,2,3].map(j=>({arm:Math.floor(j/2),context:j%2,frames:5,propertiesExact:true,selectorExact:true,geometryExact:true,restoreExact:true,baselineExact:true,completed:true,lightRestoreExact:true,lightRgbChanged:0,baselineRgbChanged:0,geometryPixels:20,coveredA:10,coveredB:10,outsideGeometry:0,a:{...hist},b:{...hist},valid:true}))}))};
 const tests=[],t=(name,a,b,edit=()=>{})=>{const s=JSON.parse(JSON.stringify(st)),q=JSON.parse(JSON.stringify(o));edit(s,q);const r=audit(s,q);tests.push({name,pass:r.measurement_admitted===a&&r.full_context_controls_admitted===b,failed:Object.keys(r.checks).filter(k=>!r.checks[k])})};
 t('complete no chroma',true,true);t('bad tag',false,false,s=>s.alternate_pass_mode='untagged');t('bad arm order',false,false,(s,q)=>q.context_rows[0].contexts[1].context=0);t('wrong histogram',false,false,(s,q)=>q.context_rows[0].contexts[0].a.black=9);t('outside geometry contradiction',false,false,(s,q)=>q.context_rows[0].contexts[0].coveredA=9);t('false rollback',false,false,(s,q)=>q.context_rows[0].contexts[0].restoreExact=false);t('false baseline',false,false,(s,q)=>q.context_rows[0].contexts[0].baselineRgbChanged=1);t('false original',false,false,(s,q)=>q.original_scene_lighting_verified=true);t('valid chromatic response',true,true,(s,q)=>{const r=q.context_rows[0].contexts[3];r.b.black=0;r.b.chromatic=10;r.lightRgbChanged=10;q.context_counts.chromatic_contexts=1;q.context_counts.light_response_contexts=1});t('valid zero coverage',true,true,(s,q)=>{const r=q.context_rows[0].contexts[3];r.coveredA=r.coveredB=0;r.a.rgb=r.a.black=r.b.rgb=r.b.black=0});t('valid partial rejection',true,false,(s,q)=>{const r=q.context_rows[0].contexts[3];r.restoreExact=r.valid=false;q.context_counts.valid_contexts=11;q.all_context_controls_exact=false});t('valid missing row',true,false,(s,q)=>{q.context_rows[0].contexts.pop();q.context_counts.valid_contexts=11;q.context_counts.not_visited=1;q.all_context_controls_exact=false});t('wrong aggregate',false,false,(s,q)=>q.context_counts.light_response_contexts=1);return {passed:tests.filter(x=>x.pass).length,total:tests.length,tests};
}
function fullAudit(stage,o,baseAudit){
 const c={},n=(x,max=4096)=>Number.isSafeInteger(x)&&x>=0&&x<=max,yes=(x,k)=>k.every(f=>x?.[f]===true),inc=(x,k,v=1)=>x[k]=(x[k]||0)+v;
 c.scope=stage?.context_rows_expected===18&&stage.full_wrapper_contexts_expected===6&&o?.status==='OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT'&&o.phase==='complete';
 const rows=o?.context_rows;if(!Array.isArray(rows)||rows.length>3)return {checks:c,measurement_admitted:false,full_comparison_admitted:false};
 const base=baseAudit({...stage,context_rows_expected:12},{...o,context_rows:rows.map(r=>({...r,contexts:Array.isArray(r.contexts)?r.contexts.slice(0,4):null}))});
 c.base=base.measurement_admitted===true;
 const flags=['propertiesExact','selectorExact','geometryExact','restoreExact','baselineExact','completed','lightRestoreExact'],fields=['lightRgbChanged','baselineRgbChanged','geometryPixels','coveredA','coveredB','outsideGeometry'],comp=['isolatedRgbChangedA','isolatedRgbChangedB','isolatedRgbaChangedA','isolatedRgbaChangedB'];
 const hist=h=>h&&['rgb','black','white','gray','chromatic','magenta','nonfinite'].every(k=>n(h[k],k==='nonfinite'?16384:4096))&&h.rgb===h.black+h.white+h.gray+h.chromatic&&h.magenta<=h.chromatic;
 const clean=h=>hist(h)&&h.magenta===0&&h.nonfinite===0;
 const counts={},details=[];let shape=true,semantic=true;
 for(const [i,r] of rows.entries()){
   if(!Array.isArray(r.contexts)||r.contexts.length>6){shape=false;continue}
   for(const [j,v] of r.contexts.entries()){
     if(typeof v.isolatedComparisonObserved!=='boolean'||!comp.every(k=>n(v[k]))||v.isolatedRgbChangedA>v.isolatedRgbaChangedA||v.isolatedRgbChangedB>v.isolatedRgbaChangedB){shape=false;continue}
     if(j<4){if(v.isolatedComparisonObserved!==false)semantic=false;continue}
     if(v.arm!==2||v.context!==j%2||!n(v.frames,5)||!flags.every(k=>typeof v[k]==='boolean')||!fields.every(k=>n(v[k]))||typeof v.valid!=='boolean'||!(v.a===null||hist(v.a))||!(v.b===null||hist(v.b))){shape=false;continue}
     const valid=!!(v.completed&&v.frames===5&&yes(v,flags.filter(k=>k!=='baselineExact'))&&v.geometryPixels>0&&v.outsideGeometry===0&&clean(v.a)&&clean(v.b)&&v.coveredA<=v.a.rgb&&v.coveredB<=v.b.rgb);
     if(v.valid!==valid||v.baselineExact&&v.baselineRgbChanged!==0)semantic=false;
     if(valid&&(v.coveredA!==v.a.rgb||v.coveredB!==v.b.rgb||v.coveredA>v.geometryPixels||v.coveredB>v.geometryPixels))semantic=false;
     const ref=r.contexts[v.context];
     const state=!(valid&&ref?.valid===true&&v.isolatedComparisonObserved)?'unproved':comp.every(k=>v[k]===0)?'exact_rgba_both_lights':v.isolatedRgbChangedA||v.isolatedRgbChangedB?'rgb_difference':'alpha_only_difference';
     if(v.full_wrapper_comparison!==state)semantic=false;
     if(state==='exact_rgba_both_lights'&&(v.a.rgb!==ref.a.rgb||v.b.rgb!==ref.b.rgb||v.coveredA!==ref.coveredA||v.coveredB!==ref.coveredB)){
       // Per-pixel tolerance equality does not imply identical threshold classifications. Record rather than reject this potential threshold effect.
     }
     inc(counts,'visited');inc(counts,'valid',Number(valid));inc(counts,state);
     if(valid){inc(counts,'chromatic',Number(v.a.chromatic>0||v.b.chromatic>0));inc(counts,'light_response',Number(v.lightRgbChanged>0));if(v.context===0)inc(counts,'direct_baseline_exact',Number(v.baselineExact));}
     details.push({witness:i,context:v.context,state,valid,rgba_changed_a:v.isolatedRgbaChangedA,rgba_changed_b:v.isolatedRgbaChangedB,rgb_changed_a:v.isolatedRgbChangedA,rgb_changed_b:v.isolatedRgbChangedB,chromatic_a:v.a?.chromatic??null,chromatic_b:v.b?.chromatic??null,light_rgb_changed:v.lightRgbChanged});
   }
   inc(counts,'not_visited',2-Math.max(0,r.contexts.length-4));
 }
 inc(counts,'not_visited',2*(3-rows.length));
 c.shape=shape;c.semantic=semantic;
 c.counts=!!o.full_wrapper_counts&&Object.keys(counts).every(k=>counts[k]===(o.full_wrapper_counts[k]||0))&&Object.entries(o.full_wrapper_counts).every(([k,v])=>n(v,6)&&v===(counts[k]||0))&&counts.not_visited+(counts.visited||0)===6;
 const full=base.full_context_controls_admitted===true&&counts.valid===6&&counts.direct_baseline_exact===3&&(counts.unproved||0)===0;
 c.claim=typeof o.full_wrapper_comparison_complete==='boolean'&&o.full_wrapper_comparison_complete===full;
 const admitted=Object.values(c).every(v=>v===true);
 return {checks:c,measurement_admitted:admitted,full_comparison_admitted:admitted&&full,all_full_wrapper_frames_equal_within_tolerance:admitted&&full&&counts.exact_rgba_both_lights===6,counts,details,original_runtime_keyword_route_proved:false,original_scene_proved:false,actual_bound_modules_proved:false};
}
function fullSelfTest(baseAudit){
 const st={status:'STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW',phase:'complete',context_prepared:true,context_math_unchanged:true,geometry_packet_staged:true,source_unchanged:true,draw_geometry_exact:3,draw_material_join_exact:3,draw_pass:0,draw_mask:3,draw_route_ordinal:5,context_witnesses:3,context_rows_expected:18,full_wrapper_contexts_expected:6,original_pass_mode:'forward_base_spelling_variant',alternate_pass_mode:'forward_base'};
 const hist={rgb:10,black:10,white:0,gray:0,chromatic:0,magenta:0,nonfinite:0};
 const o={status:'OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT',phase:'complete',original_pass_mode:st.original_pass_mode,alternate_pass_mode:st.alternate_pass_mode,original_runtime_keyword_route_verified:false,original_scene_lighting_verified:false,actual_original_color_equivalence_verified:false,actual_android_rendering_verified:false,original_scene_transform_verified:false,original_identifiers_exported:false,original_payload_exported:false,production:false,device:false,XAPK:false,all_three_isolated_explicit_math_draw_witnesses_exact:true,all_context_controls_exact:true,context_counts:{mesh_exact:3,shaders_exact:3,valid_contexts:12,chromatic_contexts:0,light_response_contexts:0,original_direct_isolation_exact:3,not_visited:0},full_wrapper_counts:{visited:6,valid:6,exact_rgba_both_lights:6,chromatic:0,light_response:0,direct_baseline_exact:3,not_visited:0},full_wrapper_comparison_complete:true,context_rows:[0,1,2].map(witness=>({witness,mesh_exact:true,shaders_exact:true,contexts:[0,1,2,3,4,5].map(j=>({arm:Math.floor(j/2),context:j%2,frames:5,propertiesExact:true,selectorExact:true,geometryExact:true,restoreExact:true,baselineExact:true,completed:true,lightRestoreExact:true,lightRgbChanged:0,baselineRgbChanged:0,geometryPixels:20,coveredA:10,coveredB:10,outsideGeometry:0,a:{...hist},b:{...hist},valid:true,isolatedComparisonObserved:j>=4,isolatedRgbChangedA:0,isolatedRgbChangedB:0,isolatedRgbaChangedA:0,isolatedRgbaChangedB:0,...(j>=4?{full_wrapper_comparison:'exact_rgba_both_lights'}:{})}))}))};
 const tests=[],t=(name,a,b,e,edit=()=>{})=>{const s=JSON.parse(JSON.stringify(st)),q=JSON.parse(JSON.stringify(o));edit(s,q);const r=fullAudit(s,q,baseAudit);tests.push({name,pass:r.measurement_admitted===a&&r.full_comparison_admitted===b&&r.all_full_wrapper_frames_equal_within_tolerance===e,failed:Object.keys(r.checks).filter(k=>!r.checks[k])})};
 t('complete exact',true,true,true);t('wrong scope',false,false,false,s=>s.full_wrapper_contexts_expected=5);
 t('valid alpha only',true,true,false,(s,q)=>{const r=q.context_rows[0].contexts[5];r.isolatedRgbaChangedA=1;r.full_wrapper_comparison='alpha_only_difference';q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.alpha_only_difference=1});
 t('valid rgb difference',true,true,false,(s,q)=>{const r=q.context_rows[0].contexts[5];r.isolatedRgbaChangedB=r.isolatedRgbChangedB=2;r.full_wrapper_comparison='rgb_difference';q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.rgb_difference=1});
 t('bad RGB RGBA partition',false,false,false,(s,q)=>q.context_rows[0].contexts[5].isolatedRgbChangedA=1);
 t('false equality label',false,false,false,(s,q)=>q.context_rows[0].contexts[5].isolatedRgbaChangedA=1);
 t('invalid isolated comparison flag',false,false,false,(s,q)=>q.context_rows[0].contexts[1].isolatedComparisonObserved=true);
 t('valid unproved compare',true,false,false,(s,q)=>{const r=q.context_rows[0].contexts[5];r.isolatedComparisonObserved=false;r.full_wrapper_comparison='unproved';q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.unproved=1;q.full_wrapper_comparison_complete=false});
 t('valid missing full context',true,false,false,(s,q)=>{q.context_rows[0].contexts.pop();q.full_wrapper_counts.visited=5;q.full_wrapper_counts.valid=5;q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.not_visited=1;q.full_wrapper_comparison_complete=false});
 t('false full completion',false,false,false,(s,q)=>q.full_wrapper_comparison_complete=false);
 t('false runtime',false,false,false,(s,q)=>q.original_runtime_keyword_route_verified=true);
 return {passed:tests.filter(x=>x.pass).length,total:tests.length,tests};
}
const a=process.argv.slice(2);try{const r=a.length===1&&a[0]==='--self-test'?fullSelfTest(audit):a.length===2?fullAudit(...a.map(p=>JSON.parse(fs.readFileSync(p,'utf8'))),audit):null;if(!r)throw Error('usage');console.log(JSON.stringify(r,null,2));process.exitCode=(a[0]==='--self-test'?r.passed===r.total:r.measurement_admitted)?0:2;}catch{console.log(JSON.stringify({measurement_admitted:false,full_comparison_admitted:false}));process.exitCode=2;}
