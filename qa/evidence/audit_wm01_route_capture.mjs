import fs from 'node:fs';
// Aggregate-only independent audit of WM01 integrated route capture. Authenticate official run/job/head, steps and artifact upload/API digest separately. No raw private archive access. Same fixed/integrated pair is allowed if exact attribution is unique; it does not show a changed shader or original engine route.
// Pinned reviewed WM worker head 14a3c49eef48160fa19091b47f3fe5321a8db7df. Lane counts 80,156,32,80,40,120,16 from wm01_multi_keyword_cover.py.
function audit(log,run){
 const lines=String(log).split(/\r?\n/).map(s=>s.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,''));
 const tags=t=>lines.filter(s=>s.startsWith(t+' ')).map(s=>{try{return JSON.parse(s.slice(t.length+1))}catch{return null}});
 const one=t=>{const a=tags(t);return a.length===1?a[0]:null};
 const count=s=>lines.filter(x=>x===s).length;
 const prefix=p=>lines.filter(x=>x.startsWith(p));
 const build=one('WM01_LAYER_MT_OFF_BUILD'),route=one('WM01_INTEGRATED_ROUTE_CAPTURE'),ras=tags('WM01_INTEGRATED_RASTER'),exits=tags('WM01_ROUTE_TEARDOWN');
 const scope=(o,keys)=>keys.every(k=>o?.[k]===false);
 const ints=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
 const laneCounts=[80,156,32,80,40,120,16];
 const checks={};
 checks.run=/^[1-9]\d*-[1-9]\d*$/.test(run)&&build?.run_id===run;
 checks.stage=count('WM01_INTEGRATED_ROUTE_STAGE=PASS exact_reference=true')===1&&count('WM01_ANDROID_LAYER_BUILD=PASS')===1;
 checks.build=typeof build?.before==='boolean'&&build.requested===false&&build.after===false&&build.graphics_jobs===false;
 checks.config=prefix('WM01_ROUTE_LAYER_CONFIG ').length===2&&count('WM01_ROUTE_LAYER_CONFIG arm=baseline exact=true')===1&&count('WM01_ROUTE_LAYER_CONFIG arm=observed exact=true')===1;
 checks.teardown=exits.length===2&&exits.every((e,i)=>e?.arm===['baseline','observed'][i]&&e.layer_configuration_exact===true&&e.process_exit_observed===true&&e.clean_exit===true&&e.fatal_signal_count===0&&e.java_fatal_count===0&&e.matched_process_records===0)&&prefix('WM01_ROUTE_EXIT_PENDING ').length===0;
 checks.transport=prefix('WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT ').length===2&&count('WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT phase=complete rc=0')===2;
 const rs=['game_runtime','physical_phone','XAPK','original_payload_exported','original_renderer_draw_verified','white_mesh_repair_verified','engine_routes_verified','original_scene_identity_verified'];
 const validRaster=o=>o?.status==='OBSERVED_INTEGRATED_ANDROID_RASTER'&&o.phase==='complete'&&o.android_api===30&&o.device_family==='lavapipe'&&o.measurement_only===true&&o.diagnostic_fixed_routes===true&&o.captures_compared===56&&o.slot0_unchanged===true&&o.baseline_visible_slots===3&&o.baseline_chromatic_slots===3&&scope(o,rs);
 checks.rasterPreparation=ras.length===3&&ras[0]?.status==='PREPARED_INTEGRATED_RASTER'&&ras[0].phase==='complete'&&ras[0].slots===3&&ras[0].expected_capture_frames===56&&scope(ras[0],rs);
 checks.rasters=ras.length===3&&validRaster(ras[1])&&validRaster(ras[2])&&ras[1].integrated_active_subshader_pass_count===ras[2].integrated_active_subshader_pass_count&&JSON.stringify(ras[1].rows)===JSON.stringify(ras[2].rows)&&Array.isArray(ras[1].rows)&&ras[1].rows.length===4;
 checks.routeStatus=route?.status==='OBSERVED_DIAGNOSTIC_MODULE_PAIR'&&route.phase==='complete'&&route.scope==='diagnostic_slot1_view0';
 checks.sameInputs=route?.both_clean_exit===true&&route.graphics_multi_threaded===false&&route.layer_off_on_frames_exact===56&&route.receipt_pair_exact===true;
 const d=route?.target_draw_counts;
 checks.draws=route?.target_index_count===96480&&route.all_markers_unique===true&&Object.keys(d||{}).sort().join(',')==='a0,a1,b0'&&d.a0===1&&d.b0===1&&d.a1===1&&ints(route.all_observed_draws,3,256);
 checks.catalog=route?.integrated_catalog_pairs===524&&ints(route.integrated_distinct_module_pairs,1,524)&&ints(route.integrated_exact_pair_candidates,1,525-route.integrated_distinct_module_pairs);
 checks.pairs=route?.fixed_pair_exact===true&&route.a_rollback_pair_exact===true&&route.integrated_pair_exact===true&&typeof route.integrated_pair_differs_from_fixed==='boolean';
 checks.unique=route?.active_subshader_candidates===1&&route.route_unique===true&&route.diagnostic_route_unique===true;
 const a=route?.active_subshader,l=route?.active_lane_ordinal,k=route?.active_key_ordinal;
 checks.ordinal=ints(a,0,1)&&ras[1]?.integrated_active_subshader_pass_count===(a===0?4:3)&&ints(l,a===0?0:4,a===0?3:6)&&ints(k,0,laneCounts[l]-1);
 checks.scope=scope(route,['original_game_runtime','physical_phone','white_mesh_repair_verified','original_scene_identity_verified','original_engine_routes_verified','original_payload_exported','XAPK']);
 return {checks,aggregate_admission:Object.values(checks).every(x=>x===true),original_game_proved:false,production_setting_recommended:false,private_archives_recomputed:false,authentication_required_separately:true};
}
function selfTest(){
 const run='47511502931-1',tag=(t,o)=>t+' '+JSON.stringify(o);
 const sc=Object.fromEntries(['game_runtime','physical_phone','XAPK','original_payload_exported','original_renderer_draw_verified','white_mesh_repair_verified','engine_routes_verified','original_scene_identity_verified'].map(k=>[k,false]));
 const raster={...sc,status:'OBSERVED_INTEGRATED_ANDROID_RASTER',phase:'complete',android_api:30,device_family:'lavapipe',measurement_only:true,diagnostic_fixed_routes:true,captures_compared:56,slot0_unchanged:true,baseline_visible_slots:3,baseline_chromatic_slots:3,integrated_active_subshader_pass_count:4,rows:[{a:1},{a:2},{a:3},{a:4}]};
 const route={status:'OBSERVED_DIAGNOSTIC_MODULE_PAIR',phase:'complete',scope:'diagnostic_slot1_view0',both_clean_exit:true,graphics_multi_threaded:false,layer_off_on_frames_exact:56,receipt_pair_exact:true,target_index_count:96480,all_markers_unique:true,target_draw_counts:{a0:1,b0:1,a1:1},all_observed_draws:3,integrated_catalog_pairs:524,integrated_distinct_module_pairs:520,integrated_exact_pair_candidates:2,fixed_pair_exact:true,a_rollback_pair_exact:true,integrated_pair_exact:true,integrated_pair_differs_from_fixed:false,active_subshader_candidates:1,route_unique:true,diagnostic_route_unique:true,active_subshader:0,active_lane_ordinal:1,active_key_ordinal:155,original_game_runtime:false,physical_phone:false,white_mesh_repair_verified:false,original_scene_identity_verified:false,original_engine_routes_verified:false,original_payload_exported:false,XAPK:false};
 const mode=arm=>['WM01_ROUTE_LAYER_CONFIG arm='+arm+' exact=true',tag('WM01_ROUTE_TEARDOWN',{arm,layer_configuration_exact:true,process_exit_observed:true,clean_exit:true,fatal_signal_count:0,java_fatal_count:0,matched_process_records:0}),'WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT phase=complete rc=0'];
 const log=['WM01_INTEGRATED_ROUTE_STAGE=PASS exact_reference=true',tag('WM01_LAYER_MT_OFF_BUILD',{run_id:run,before:true,requested:false,after:false,graphics_jobs:false}),'WM01_ANDROID_LAYER_BUILD=PASS',tag('WM01_INTEGRATED_RASTER',{...sc,status:'PREPARED_INTEGRATED_RASTER',phase:'complete',slots:3,expected_capture_frames:56}),...mode('baseline'),...mode('observed'),tag('WM01_INTEGRATED_RASTER',raster),tag('WM01_INTEGRATED_RASTER',raster),tag('WM01_INTEGRATED_ROUTE_CAPTURE',route)];
 const cases=[],test=(name,expected,change=a=>a,id=run)=>{const result=audit(change([...log]).join('\n'),id);cases.push({name,pass:result.aggregate_admission===expected})};
 const edit=(a,t,p)=>a.map(x=>x.startsWith(t+' ')?tag(t,{...JSON.parse(x.slice(t.length+1)),...p}):x);
 const rt=(p)=>a=>edit(a,'WM01_INTEGRATED_ROUTE_CAPTURE',p);
 test('valid_even_if_fixed_pair_identical',true);
 test('valid_distinct_fixed_pair',true,rt({integrated_pair_differs_from_fixed:true}));
 test('timestamped',true,a=>a.map(x=>'2026-12-05T10:59:00.000Z '+x));
 test('wrong_run',false,a=>a,'47511502932-1');
 test('duplicate_route',false,a=>[...a,a.at(-1)]);
 test('missing_route',false,a=>a.slice(0,-1));
 test('ambiguous_active',false,rt({active_subshader_candidates:2,route_unique:false,diagnostic_route_unique:false}));
 test('ambiguous_false_green',false,rt({active_subshader_candidates:2}));
 test('wrong_lane',false,rt({active_lane_ordinal:4}));
 test('wrong_key',false,rt({active_key_ordinal:156}));
 test('fractional_ordinal',false,rt({active_key_ordinal:1.5}));
 test('impossible_collision_count',false,rt({integrated_exact_pair_candidates:6}));
 test('missing_pair',false,rt({integrated_pair_exact:false}));
 test('rollback_drift',false,rt({a_rollback_pair_exact:false}));
 test('duplicate_target',false,rt({target_draw_counts:{a0:2,b0:1,a1:1}}));
 test('catalog_missing',false,rt({integrated_catalog_pairs:523}));
 test('frame_drift',false,rt({layer_off_on_frames_exact:55}));
 test('receipt_drift',false,rt({receipt_pair_exact:false}));
 test('threaded',false,rt({graphics_multi_threaded:true}));
 test('false_scope',false,rt({original_engine_routes_verified:true}));
 test('fatal',false,a=>edit(a,'WM01_ROUTE_TEARDOWN',{fatal_signal_count:1}));
 test('pending_exit',false,a=>[...a,'WM01_ROUTE_EXIT_PENDING arm=observed']);
 test('missing_teardown',false,a=>a.filter(x=>!x.startsWith('WM01_ROUTE_TEARDOWN ')));
 test('nonzero_exit',false,a=>a.map(x=>x.replace('phase=complete rc=0','phase=teardown rc=2')));
 test('missing_baseline',false,a=>a.filter(x=>x!=='WM01_ROUTE_LAYER_CONFIG arm=baseline exact=true'));
 test('raster_wrong_backend',false,a=>edit(a,'WM01_INTEGRATED_RASTER',{device_family:'SwiftShader'}));
 test('raster_drift',false,a=>a.map((x,i)=>i===a.length-2?tag('WM01_INTEGRATED_RASTER',{...raster,rows:[{a:9},{a:2},{a:3},{a:4}]}):x));
 test('incomplete_build',false,a=>edit(a,'WM01_LAYER_MT_OFF_BUILD',{graphics_jobs:true}));
 test('second_subshader_valid',true,a=>{let b=a.map(x=>x.startsWith('WM01_INTEGRATED_RASTER ')&&JSON.parse(x.slice('WM01_INTEGRATED_RASTER '.length)).status===raster.status?tag('WM01_INTEGRATED_RASTER',{...raster,integrated_active_subshader_pass_count:3}):x);return edit(b,'WM01_INTEGRATED_ROUTE_CAPTURE',{active_subshader:1,active_lane_ordinal:6,active_key_ordinal:15})});
 return {passed:cases.filter(x=>x.pass).length,total:cases.length,cases};
}
const args=process.argv.slice(2);if(args.length===1&&args[0]==='--self-test'){const r=selfTest();console.log(JSON.stringify(r,null,2));process.exitCode=r.passed===r.total?0:2;}else if(args.length===2){try{const s=fs.readFileSync(args[1],'utf8');if(s.length>16000000)throw Error('log size');const r=audit(s,args[0]);console.log(JSON.stringify(r,null,2));process.exitCode=r.aggregate_admission?0:2;}catch{console.log(JSON.stringify({aggregate_admission:false,error:'invalid input'}));process.exitCode=2;}}else{console.error('Usage: node audit_wm01_route_capture.mjs --self-test | RUN-ATTEMPT JOB_LOG');process.exitCode=2;}
