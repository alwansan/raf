import fs from 'node:fs';
// Independent full original-derived diagnostic module attribution aggregate audit, pinned WM head 73bf4a1faa53c32da88739345ae424c594e30a75. Authentication of official job/head/steps/upload digest separate. A complete module-pair measurement need not establish unique variant keys. No game or private archive claim.
function audit(log,run){
 const lines=String(log).split(/\r?\n/).map(s=>s.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,''));
 const read=t=>lines.filter(x=>x.startsWith(t+' ')).map(x=>{try{return JSON.parse(x.slice(t.length+1))}catch{return null}});
 const one=t=>{const a=read(t);return a.length===1?a[0]:null},count=x=>lines.filter(s=>s===x).length;
 const int=(x,a=0,b=1e9)=>Number.isSafeInteger(x)&&x>=a&&x<=b;
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sum=x=>x.reduce((a,b)=>a+b,0);
 const no=(o,keys)=>keys.every(k=>o?.[k]===false);
 const build=one('WM01_LAYER_MT_OFF_BUILD'),q=one('WM01_FULL_ROUTE_CAPTURE'),ras=read('WM01_INTEGRATED_RASTER'),exit=read('WM01_ROUTE_TEARDOWN');
 const checks={};
 checks.stage=count('WM01_INTEGRATED_ROUTE_STAGE=PASS exact_reference=true')===1&&count('WM01_FULL_ROUTE_STAGE=PASS scopes=4 views=2 markers=24')===1&&count('WM01_ANDROID_LAYER_BUILD=PASS')===1;
 checks.build=/^[1-9]\d*-[1-9]\d*$/.test(run)&&build?.run_id===run&&typeof build.before==='boolean'&&build.requested===false&&build.after===false&&build.graphics_jobs===false;
 checks.transport=['baseline','observed'].every(arm=>count('WM01_ROUTE_LAYER_CONFIG arm='+arm+' exact=true')===1)&&count('WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT phase=complete rc=0')===2&&lines.filter(s=>s.startsWith('WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT ')).length===2&&!lines.some(s=>s.startsWith('WM01_ROUTE_EXIT_PENDING '))&&exit.length===2&&exit.every((e,i)=>e?.arm===['baseline','observed'][i]&&e.layer_configuration_exact===true&&e.process_exit_observed===true&&e.clean_exit===true&&e.fatal_signal_count===0&&e.java_fatal_count===0&&e.matched_process_records===0);
 const rscope=['game_runtime','physical_phone','XAPK','original_payload_exported','original_renderer_draw_verified','white_mesh_repair_verified','engine_routes_verified','original_scene_identity_verified'];
 const goodRaster=r=>r?.status==='OBSERVED_INTEGRATED_ANDROID_RASTER'&&r.phase==='complete'&&r.android_api===30&&r.device_family==='lavapipe'&&r.measurement_only===true&&r.diagnostic_fixed_routes===true&&r.captures_compared===56&&r.slot0_unchanged===true&&r.baseline_visible_slots===3&&r.baseline_chromatic_slots===3&&r.receipt_commitment_exact===true&&Array.isArray(r.rows)&&r.rows.length===4&&no(r,rscope);
 checks.raster=ras.length===3&&ras[0]?.status==='PREPARED_INTEGRATED_RASTER'&&ras[0].phase==='complete'&&ras[0].slots===3&&ras[0].expected_capture_frames===56&&no(ras[0],rscope)&&goodRaster(ras[1])&&goodRaster(ras[2])&&same(ras[1],ras[2]);
 checks.scope=q?.status==='OBSERVED_FULL_DIAGNOSTIC_MODULE_PAIRS'&&q.phase==='complete'&&q.scope==='all_diagnostic_slots_full_renderer_two_views'&&no(q,['original_game_runtime','physical_phone','white_mesh_repair_verified','original_scene_identity_verified','original_engine_routes_verified','original_payload_exported','XAPK']);
 checks.parity=q?.both_clean_exit===true&&q.graphics_multi_threaded===false&&q.layer_off_on_frames_exact===56&&q.receipt_pair_exact===true;
 checks.catalog=q?.integrated_catalog_pairs===524&&int(q.integrated_distinct_module_pairs,1,524)&&int(q.active_subshader,0,1)&&ras[1]?.integrated_active_subshader_pass_count===(q.active_subshader===0?4:3);
 const contexts=[];for(let s=0;s<4;s++)for(let v=0;v<2;v++)for(const i of s===3?[0,1,2]:[s])contexts.push([s,v,i]);
 const rows=q?.rows,idx=[6234,96480,4032],laneCounts=[80,156,32,80,40,120,16];
 checks.contexts=Array.isArray(rows)&&rows.length===12&&q.contexts===12&&q.expected_target_draws===36&&rows.every((r,i)=>same([r.scope,r.view,r.slot],contexts[i])&&r.target_index_count===idx[r.slot]&&same(r.target_draw_counts,[1,1,1])&&r.all_markers_unique===true&&r.fixed_pair_exact===true&&r.a_rollback_pair_exact===true&&typeof r.b_pair_differs_from_fixed==='boolean');
 if(!checks.contexts)return {checks,module_attribution_admitted:false,all_keys_unique:false};
 checks.draws=q.observed_target_draws===36&&q.markers_with_target_draws===24&&q.unexpected_target_draws===0&&int(q.all_observed_draws,36,256);
 const fixed=rows.filter(r=>r.slot===0),integrated=rows.filter(r=>r.slot!==0);
 checks.fixed=fixed.length===4&&fixed.every(r=>r.untouched_slot0_pair_exact===true&&r.b_pair_differs_from_fixed===false)&&q.untouched_slot0_exact_contexts===4&&q.complete_contexts===12&&q.fixed_exact_contexts===12&&q.rollback_exact_contexts===12;
 checks.integrated=integrated.length===8&&integrated.every(r=>int(r.integrated_exact_pair_candidates,1,525-q.integrated_distinct_module_pairs)&&int(r.active_subshader_candidates,1,r.integrated_exact_pair_candidates)&&r.integrated_pair_exact===true&&r.route_unique===(r.active_subshader_candidates===1)&&(r.route_unique?int(r.active_lane_ordinal,q.active_subshader===0?0:4,q.active_subshader===0?3:6)&&int(r.active_key_ordinal,0,laneCounts[r.active_lane_ordinal]-1):!Object.hasOwn(r,'active_lane_ordinal')&&!Object.hasOwn(r,'active_key_ordinal')))&&q.integrated_exact_contexts===8;
 const unique=integrated.filter(r=>r.route_unique===true).length;
 checks.unique=q.integrated_unique_contexts===unique&&q.diagnostic_routes_all_unique===(unique===8);
 const comps=q.isolated_full_comparisons;
 checks.crossScope=Array.isArray(comps)&&comps.length===6&&comps.every((c,i)=>{
  if(c.view!==Math.floor(i/3)||c.slot!==i%3||c.comparable!==true||typeof c.all_three_pairs_exact!=='boolean')return false;
  const a=rows.find(r=>r.scope===c.slot&&r.view===c.view&&r.slot===c.slot),b=rows.find(r=>r.scope===3&&r.view===c.view&&r.slot===c.slot);
  if(c.slot===0)return c.all_three_pairs_exact===true;
  if(c.all_three_pairs_exact&&(a.route_unique!==b.route_unique||a.active_subshader_candidates!==b.active_subshader_candidates||a.integrated_exact_pair_candidates!==b.integrated_exact_pair_candidates||a.b_pair_differs_from_fixed!==b.b_pair_differs_from_fixed))return false;
  if(a.route_unique&&b.route_unique)return c.all_three_pairs_exact===(a.active_lane_ordinal===b.active_lane_ordinal&&a.active_key_ordinal===b.active_key_ordinal);
  return true;
 })&&q.isolated_full_exact_contexts===comps.filter(c=>c.all_three_pairs_exact).length;
 const admitted=Object.values(checks).every(x=>x===true);
 return {checks,module_attribution_admitted:admitted,all_keys_unique:admitted&&unique===8,unique_integrated_contexts:unique,original_game_proved:false,private_archives_recomputed:false};
}
function selfTest(){
 const run='47515658915-1',tag=(t,o)=>t+' '+JSON.stringify(o);
 const scope=Object.fromEntries(['game_runtime','physical_phone','XAPK','original_payload_exported','original_renderer_draw_verified','white_mesh_repair_verified','engine_routes_verified','original_scene_identity_verified'].map(k=>[k,false]));
 const raster={...scope,status:'OBSERVED_INTEGRATED_ANDROID_RASTER',phase:'complete',android_api:30,device_family:'lavapipe',measurement_only:true,diagnostic_fixed_routes:true,captures_compared:56,slot0_unchanged:true,baseline_visible_slots:3,baseline_chromatic_slots:3,integrated_active_subshader_pass_count:4,receipt_commitment_exact:true,rows:[{a:1},{a:2},{a:3},{a:4}]};
 const rows=[];for(let s=0;s<4;s++)for(let v=0;v<2;v++)for(const i of s===3?[0,1,2]:[s])rows.push({scope:s,view:v,slot:i,target_index_count:[6234,96480,4032][i],target_draw_counts:[1,1,1],all_markers_unique:true,a_rollback_pair_exact:true,fixed_pair_exact:true,b_pair_differs_from_fixed:i!==0,...(i===0?{untouched_slot0_pair_exact:true}:{integrated_exact_pair_candidates:1,active_subshader_candidates:1,integrated_pair_exact:true,route_unique:true,active_lane_ordinal:0,active_key_ordinal:19+i})});
 const q={status:'OBSERVED_FULL_DIAGNOSTIC_MODULE_PAIRS',phase:'complete',scope:'all_diagnostic_slots_full_renderer_two_views',both_clean_exit:true,graphics_multi_threaded:false,layer_off_on_frames_exact:56,receipt_pair_exact:true,integrated_catalog_pairs:524,integrated_distinct_module_pairs:436,active_subshader:0,rows,contexts:12,expected_target_draws:36,observed_target_draws:36,markers_with_target_draws:24,unexpected_target_draws:0,all_observed_draws:72,untouched_slot0_exact_contexts:4,complete_contexts:12,fixed_exact_contexts:12,rollback_exact_contexts:12,integrated_exact_contexts:8,integrated_unique_contexts:8,diagnostic_routes_all_unique:true,isolated_full_exact_contexts:6,isolated_full_comparisons:Array.from({length:6},(_,i)=>({view:Math.floor(i/3),slot:i%3,comparable:true,all_three_pairs_exact:true}))};
 for(const k of ['original_game_runtime','physical_phone','white_mesh_repair_verified','original_scene_identity_verified','original_engine_routes_verified','original_payload_exported','XAPK'])q[k]=false;
 const mode=arm=>['WM01_ROUTE_LAYER_CONFIG arm='+arm+' exact=true',tag('WM01_ROUTE_TEARDOWN',{arm,layer_configuration_exact:true,process_exit_observed:true,clean_exit:true,fatal_signal_count:0,java_fatal_count:0,matched_process_records:0}),'WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT phase=complete rc=0'];
 const base=['WM01_INTEGRATED_ROUTE_STAGE=PASS exact_reference=true','WM01_FULL_ROUTE_STAGE=PASS scopes=4 views=2 markers=24','WM01_ANDROID_LAYER_BUILD=PASS',tag('WM01_LAYER_MT_OFF_BUILD',{run_id:run,before:true,requested:false,after:false,graphics_jobs:false}),tag('WM01_INTEGRATED_RASTER',{...scope,status:'PREPARED_INTEGRATED_RASTER',phase:'complete',slots:3,expected_capture_frames:56}),...mode('baseline'),...mode('observed'),tag('WM01_INTEGRATED_RASTER',raster),tag('WM01_INTEGRATED_RASTER',raster)];
 const tests=[],test=(name,ok,unique,edit=()=>{},editLog=a=>a)=>{const x=JSON.parse(JSON.stringify(q));edit(x);const r=audit(editLog([...base,tag('WM01_FULL_ROUTE_CAPTURE',x)]).join('\n'),run);tests.push({name,pass:r.module_attribution_admitted===ok&&r.all_keys_unique===unique,failed:Object.keys(r.checks).filter(k=>!r.checks[k])})};
 test('complete',true,true);
 test('ambiguous_consistent',true,false,x=>{for(const r of x.rows.filter(r=>r.slot===1)){r.integrated_exact_pair_candidates=2;r.active_subshader_candidates=2;r.route_unique=false;delete r.active_lane_ordinal;delete r.active_key_ordinal}x.integrated_unique_contexts=4;x.diagnostic_routes_all_unique=false});
 test('ambiguous_false_green',false,false,x=>{x.rows[2].route_unique=false});
 test('missing_draw',false,false,x=>x.rows[3].target_draw_counts[0]=0);
 test('wrong_index',false,false,x=>x.rows[0].target_index_count=96480);
 test('wrong_marker',false,false,x=>x.markers_with_target_draws=23);
 test('wrong_count',false,false,x=>x.observed_target_draws=35);
 test('unexpected',false,false,x=>x.unexpected_target_draws=1);
 test('wrong_active_lane',false,false,x=>x.rows[2].active_lane_ordinal=4);
 test('wrong_key',false,false,x=>x.rows[2].active_key_ordinal=80);
 test('rollback',false,false,x=>x.rows[2].a_rollback_pair_exact=false);
 test('control_changed',false,false,x=>x.rows[0].b_pair_differs_from_fixed=true);
 test('cross_scope_false_equal',false,false,x=>x.rows.find(r=>r.scope===3&&r.view===1&&r.slot===1).active_key_ordinal=22);
 test('cross_scope_valid_difference',true,true,x=>{x.rows.find(r=>r.scope===3&&r.view===1&&r.slot===1).active_key_ordinal=22;x.isolated_full_comparisons[4].all_three_pairs_exact=false;x.isolated_full_exact_contexts=5});
 test('collision_impossible',false,false,x=>x.rows[2].integrated_exact_pair_candidates=100);
 test('bad_catalog',false,false,x=>x.integrated_catalog_pairs=523);
 test('fatal',false,false,()=>{},a=>a.map(s=>s.replace('"fatal_signal_count":0','"fatal_signal_count":1')));
 test('parity',false,false,x=>x.layer_off_on_frames_exact=55);
 test('scope',false,false,x=>x.original_game_runtime=true);
 test('duplicate_receipt',false,false,()=>{},a=>[...a,a.at(-1)]);
 test('missing_stage',false,false,()=>{},a=>a.filter(s=>!s.startsWith('WM01_FULL_ROUTE_STAGE')));
 test('raster_drift',false,false,()=>{},a=>a.map((s,i)=>i===a.length-2?s.replace('"receipt_commitment_exact":true','"receipt_commitment_exact":false'):s));
 return {passed:tests.filter(x=>x.pass).length,total:tests.length,tests};
}
const a=process.argv.slice(2);try{const r=a.length===1&&a[0]==='--self-test'?selfTest():a.length===2?audit(fs.readFileSync(a[1],'utf8'),a[0]):null;if(!r)throw Error('usage');console.log(JSON.stringify(r,null,2));process.exitCode=(a[0]==='--self-test'?r.passed===r.total:r.module_attribution_admitted)?0:2;}catch{console.log(JSON.stringify({module_attribution_admitted:false,all_keys_unique:false,error:'invalid input'}));process.exitCode=2;}
