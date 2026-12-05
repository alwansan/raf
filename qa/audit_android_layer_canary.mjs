// Independent aggregate-only log gate for the authored Android Vulkan observer.
// Authentication of run/job/head and uploaded digest is a separate requirement.
// This does not read private SPIR-V, establish original engine routes, or prove clean shutdown.
import fs from 'node:fs';
function audit(log,run){
  const lines=String(log).split(/\r?\n/).map(x=>x.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,''));
  const single=(tag)=>{const hits=lines.filter(x=>x.startsWith(tag+' '));if(hits.length!==1)return null;try{return JSON.parse(hits[0].slice(tag.length+1))}catch{return null}};
  const exact=s=>lines.filter(x=>x===s).length===1;
  const r=single('WM01_ANDROID_LAYER_CANARY'), guests=lines.filter(x=>x.startsWith('WM01_LAYER_GUEST ')).map(x=>{try{return JSON.parse(x.slice('WM01_LAYER_GUEST '.length))}catch{return null}});
  const a=guests[0], b=guests[1], int=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
  const checks={};
  checks.run=/^[0-9]+-[0-9]+$/.test(run)&&r?.run_id===run;
  checks.completed=r?.status==='OBSERVED_ANDROID_LAYER_CANARY';
  checks.guests=guests.length===2&&a?.mode==='baseline'&&b?.mode==='observed'&&guests.every(x=>x?.status==='OBSERVED'&&x.phase==='complete'&&x.capture_error===false&&x.original_assets_loaded===false);
  checks.files=a?.files===1&&r?.baseline_file_count===1&&r?.baseline_receipt_present===true&&r?.observed_receipt_present===true&&r?.capture_error_present===false&&int(b?.files,10,128)&&r?.observed_file_count===b.files;
  checks.configuration=exact('WM01_ANDROID_LAYER_BUILD=PASS')&&exact('WM01_LAYER_CONFIGURATION=PASS byte_readback_exact=true');
  checks.transport=exact('WM01_LAYER_GUEST_EXIT_OBSERVED mode=baseline')&&exact('WM01_LAYER_GUEST_EXIT_OBSERVED mode=observed')&&exact('WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0')&&!lines.some(x=>/^WM01_LAYER_GUEST_(?:EXIT_PENDING|FATAL) /.test(x));
  checks.frame_parity=r?.layer_baseline_frames_exact===true&&r.authored_a_b_a_exact===true&&int(r.baseline_observed_pixels,3,3072)&&r.baseline_observed_pixels%3===0;
  checks.draw_population=r?.matched_canary_draws===3&&int(r.all_observed_draws,3,40);
  checks.module_pair=r?.fragment_module_a_rollback_exact===true&&r.fragment_module_b_distinct===true&&r.unique_fragment_modules===2&&int(r.unique_vertex_modules,1,2)&&r.vertex_modules_equal_all===(r.unique_vertex_modules===1);
  checks.scope=['original_assets_loaded','original_engine_routes_verified','game_runtime','XAPK'].every(k=>r?.[k]===false);
  return {checks,pass:Object.values(checks).every(Boolean),scope:'Authored observer calibration only; aggregate guest/frame/module and transport evidence. No original engine-route, game, or clean-shutdown proof.'};
}
function selfTest(){
  const run='12345-1',r={run_id:run,status:'OBSERVED_ANDROID_LAYER_CANARY',baseline_file_count:1,observed_file_count:10,baseline_receipt_present:true,observed_receipt_present:true,capture_error_present:false,baseline_observed_pixels:768,layer_baseline_frames_exact:true,authored_a_b_a_exact:true,matched_canary_draws:3,all_observed_draws:3,fragment_module_a_rollback_exact:true,fragment_module_b_distinct:true,unique_fragment_modules:2,unique_vertex_modules:1,vertex_modules_equal_all:true,original_assets_loaded:false,original_engine_routes_verified:false,game_runtime:false,XAPK:false};
  const guest=(mode,files)=>'WM01_LAYER_GUEST '+JSON.stringify({mode,status:'OBSERVED',phase:'complete',files,capture_error:false,original_assets_loaded:false});
  const logs=['WM01_ANDROID_LAYER_BUILD=PASS',guest('baseline',1),'WM01_LAYER_GUEST_EXIT_OBSERVED mode=baseline','WM01_LAYER_CONFIGURATION=PASS byte_readback_exact=true',guest('observed',10),'WM01_LAYER_GUEST_EXIT_OBSERVED mode=observed','WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0'];
  const cases=[], test=(name,expect,patch={},change=x=>x,runId=run)=>{let x=change([...logs,'WM01_ANDROID_LAYER_CANARY '+JSON.stringify({...r,...patch})]);let result=audit(x.join('\n'),runId);cases.push({name,pass:result.pass===expect});};
  test('complete',true);
  test('timestamped',true,{},x=>x.map(y=>'2026-12-05T06:41:00.123Z '+y));
  test('two_vertex_modules_allowed',true,{unique_vertex_modules:2,vertex_modules_equal_all:false});
  test('wrong_run',false,{},x=>x,'54321-1');
  test('inconclusive',false,{status:'INCONCLUSIVE'});
  test('missing_observer_receipt',false,{},x=>x.filter(y=>!y.startsWith('WM01_ANDROID_LAYER_CANARY ')));
  test('duplicate_receipt',false,{},x=>[...x,x.at(-1)]);
  test('missing_layer_configuration',false,{},x=>x.filter(y=>!y.startsWith('WM01_LAYER_CONFIGURATION=')));
  test('missing_build',false,{},x=>x.slice(1));
  test('missing_guest',false,{},x=>x.filter(y=>y!==guest('observed',10)));
  test('guest_capture_error',false,{},x=>x.map(y=>y===guest('observed',10)?y.replace('"capture_error":false','"capture_error":true'):y));
  test('extra_baseline_files',false,{baseline_file_count:2});
  test('wrong_observed_file_count',false,{observed_file_count:11});
  test('missing_capture_error_field',false,{capture_error_present:undefined});
  test('guest_exit_pending',false,{},x=>[...x,'WM01_LAYER_GUEST_EXIT_PENDING mode=observed']);
  test('guest_fatal',false,{},x=>[...x,'WM01_LAYER_GUEST_FATAL mode=observed']);
  test('missing_exit',false,{},x=>x.filter(y=>y!=='WM01_LAYER_GUEST_EXIT_OBSERVED mode=observed'));
  test('transport_failure',false,{},x=>x.map(y=>y.replace('phase=complete rc=0','phase=complete rc=2')));
  test('frame_drift',false,{layer_baseline_frames_exact:false});
  test('rollback_drift',false,{authored_a_b_a_exact:false});
  test('bad_pixel_count',false,{baseline_observed_pixels:769});
  test('ambiguous_draw_count',false,{matched_canary_draws:4});
  test('draw_bound',false,{all_observed_draws:41});
  test('fragment_rollback_drift',false,{fragment_module_a_rollback_exact:false});
  test('fragment_not_distinct',false,{unique_fragment_modules:1});
  test('vertex_inconsistent',false,{unique_vertex_modules:2});
  test('false_original_route_promotion',false,{original_engine_routes_verified:true});
  test('missing_scope',false,{original_assets_loaded:undefined});
  return {synthetic_only:true,passed:cases.filter(x=>x.pass).length,total:cases.length,cases};
}

// Keep measurement and lifecycle admission distinct for the corrected two-arm transport.
// Fatal teardown never upgrades the strict audit; require observed exits before
// treating the arms as independent, even if color/module checks pass.
function auditSeparated(log,run){
  const strict=audit(log,run);
  const lines=String(log).split(/\r?\n/).map(x=>x.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,''));
  const exact=s=>lines.filter(x=>x===s).length===1;
  const records=lines.filter(x=>x.startsWith('WM01_LAYER_TEARDOWN ')).map(x=>{try{return JSON.parse(x.slice('WM01_LAYER_TEARDOWN '.length))}catch{return null}});
  const count=x=>Number.isSafeInteger(x)&&x>=0;
  const valid=records.length===2&&records.every((r,i)=>r?.mode===['baseline','observed'][i]&&r.process_exit_observed===true&&count(r.fatal_signal_count)&&count(r.java_fatal_count)&&Array.isArray(r.signal_numbers)&&r.signal_numbers.every(n=>Number.isSafeInteger(n)&&n>=1&&n<=64)&&new Set(r.signal_numbers).size===r.signal_numbers.length&&r.signal_numbers.length<=r.fatal_signal_count);
  const fatal=valid&&records.some(r=>r.fatal_signal_count>0||r.java_fatal_count>0);
  const consistent=valid&&records.every(r=>(r.fatal_signal_count>0||r.java_fatal_count>0)?exact('WM01_LAYER_GUEST_FATAL mode='+r.mode)&&!lines.includes('WM01_LAYER_GUEST_EXIT_OBSERVED mode='+r.mode):exact('WM01_LAYER_GUEST_EXIT_OBSERVED mode='+r.mode)&&!lines.includes('WM01_LAYER_GUEST_FATAL mode='+r.mode));
  const isolation=consistent&&!lines.some(x=>x.startsWith('WM01_LAYER_GUEST_EXIT_PENDING '));
  const complete=valid&&(fatal?exact('WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true')&&exact('WM01_LAYER_TRANSPORT_EXIT phase=teardown_gate rc=2')&&!lines.includes('WM01_LAYER_TEARDOWN_GATE=PASS'):exact('WM01_LAYER_TEARDOWN_GATE=PASS')&&exact('WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0')&&!lines.includes('WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true'));
  const measurement=Object.entries(strict.checks).filter(([k])=>k!=='transport').every(([,v])=>v)&&isolation&&complete;
  return {strict,teardown_records_valid:Boolean(valid),teardown_consistent:Boolean(consistent),teardown_fatal_observed:Boolean(fatal),measurement_pass:Boolean(measurement),full_admission:strict.pass&&Boolean(measurement)&&!fatal,scope:'Separated authored observer measurement only. Fatal teardown blocks full admission; original engine routes and clean shutdown remain unproved.'};
}
function separatedSelfTest(){
 const run='12345-1',r={run_id:run,status:'OBSERVED_ANDROID_LAYER_CANARY',baseline_file_count:1,observed_file_count:10,baseline_receipt_present:true,observed_receipt_present:true,capture_error_present:false,baseline_observed_pixels:768,layer_baseline_frames_exact:true,authored_a_b_a_exact:true,matched_canary_draws:3,all_observed_draws:3,fragment_module_a_rollback_exact:true,fragment_module_b_distinct:true,unique_fragment_modules:2,unique_vertex_modules:1,vertex_modules_equal_all:true,original_assets_loaded:false,original_engine_routes_verified:false,game_runtime:false,XAPK:false};
 const guest=(mode,files)=>'WM01_LAYER_GUEST '+JSON.stringify({mode,status:'OBSERVED',phase:'complete',files,capture_error:false,original_assets_loaded:false});
 const teardown=(mode,fatal)=>'WM01_LAYER_TEARDOWN '+JSON.stringify({mode,process_exit_observed:true,fatal_signal_count:fatal?1:0,signal_numbers:fatal?[11]:[],java_fatal_count:0});
 const log=(a,b)=>['WM01_ANDROID_LAYER_BUILD=PASS',guest('baseline',1),teardown('baseline',a),'WM01_LAYER_GUEST_'+(a?'FATAL':'EXIT_OBSERVED')+' mode=baseline','WM01_LAYER_CONFIGURATION=PASS byte_readback_exact=true',guest('observed',10),teardown('observed',b),'WM01_LAYER_GUEST_'+(b?'FATAL':'EXIT_OBSERVED')+' mode=observed',a||b?'WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true':'WM01_LAYER_TEARDOWN_GATE=PASS',a||b?'WM01_LAYER_TRANSPORT_EXIT phase=teardown_gate rc=2':'WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0','WM01_ANDROID_LAYER_CANARY '+JSON.stringify(r)];
 const cases=[],test=(name,m,f,x)=>{const q=auditSeparated(x.join('\n'),run);cases.push({name,pass:q.measurement_pass===m&&q.full_admission===f});};
 test('no_fatal',true,true,log(false,false));
 test('baseline_fatal_measurement_only',true,false,log(true,false));
 test('observer_fatal_measurement_only',true,false,log(false,true));
 test('both_fatal_measurement_only',true,false,log(true,true));
 test('missing_exit_record',false,false,log(true,false).filter(x=>x!==teardown('baseline',true)));
 test('missing_observed_guest',false,false,log(true,false).filter(x=>x!==guest('observed',10)));
 test('fatal_marker_inconsistent',false,false,log(true,false).filter(x=>x!=='WM01_LAYER_GUEST_FATAL mode=baseline'));
 test('false_green_teardown',false,false,log(true,false).map(x=>x.replace('phase=teardown_gate rc=2','phase=complete rc=0')));
 test('false_game_claim',false,false,log(true,false).map(x=>x.replace('"game_runtime":false','"game_runtime":true')));
 test('pending_process',false,false,[...log(true,false),'WM01_LAYER_GUEST_EXIT_PENDING mode=baseline']);
 test('missing_gate',false,false,log(false,false).filter(x=>!x.startsWith('WM01_LAYER_TEARDOWN_GATE=')));
 test('missing_configuration',false,false,log(true,false).filter(x=>!x.startsWith('WM01_LAYER_CONFIGURATION=')));
 return {synthetic_only:true,passed:cases.filter(x=>x.pass).length,total:cases.length,cases};
}

const args=process.argv.slice(2);
if(args.length===1&&args[0]==='--self-test'){const r=selfTest();console.log(JSON.stringify(r,null,2));process.exitCode=r.passed===r.total?0:2;}
else if(args.length===1&&args[0]==='--separated-self-test'){const r=separatedSelfTest();console.log(JSON.stringify(r,null,2));process.exitCode=r.passed===r.total?0:2;}
else if(args.length===3&&args[0]==='--separated'){try{const raw=fs.readFileSync(args[2],'utf8');if(raw.length>8000000)throw Error('log size');const r=auditSeparated(raw,args[1]);console.log(JSON.stringify(r,null,2));process.exitCode=r.full_admission?0:2;}catch{console.log(JSON.stringify({full_admission:false,error:'invalid input'}));process.exitCode=2;}}
else if(args.length===2){try{const raw=fs.readFileSync(args[1],'utf8');if(raw.length>8000000)throw Error('log size');const r=audit(raw,args[0]);console.log(JSON.stringify(r,null,2));process.exitCode=r.pass?0:2;}catch{console.log(JSON.stringify({pass:false,error:'invalid input'}));process.exitCode=2;}}
else{console.error('usage: --self-test or RUN_ID-ATTEMPT <job-log.txt>');process.exitCode=2;}
