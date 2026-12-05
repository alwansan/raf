import fs from 'node:fs';
// Strict aggregate-only admission for the pinned WM01 MT OFF Android Vulkan canary.
// Run/job/head/upload digest must be authenticated separately. No private archives read.
// A clean authored canary is not original game rendering or a production recommendation.
function auditMtOff(log,run){
  const lines=String(log).split(/\r?\n/).map(x=>x.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,''));
  const exact=s=>lines.filter(l=>l===s).length===1;
  const many=tag=>lines.filter(l=>l.startsWith(tag+' ')).map(l=>{try{return JSON.parse(l.slice(tag.length+1))}catch{return null}});
  const one=tag=>{const a=many(tag);return a.length===1?a[0]:null};
  const b=one('WM01_LAYER_MT_OFF_BUILD'),apk=one('WM01_AUTHORED_PLAYER_BUILD_DIAGNOSTIC'),r=one('WM01_ANDROID_LAYER_CANARY');
  const guests=many('WM01_LAYER_GUEST'),exit=many('WM01_LAYER_TEARDOWN'),crashes=many('WM01_LAYER_NATIVE_CRASH_CENSUS');
  const scope=o=>o?.original_assets_loaded===false&&o?.game_runtime===false&&o?.XAPK===false;
  const modes=['baseline','observed'];
  const checks={};
  checks.run=/^[0-9]+-[0-9]+$/.test(run)&&b?.run_id===run&&apk?.run_id===run&&apk?.build?.run_id===run&&r?.run_id===run;
  checks.stage=exact('WM01_LAYER_MT_OFF_STAGE=PASS exact_reference=true')&&exact('WM01_ANDROID_LAYER_ADAPTER=PASS fixed_lifecycle_blob_verified=true')&&exact('WM01_ANDROID_LAYER_BUILD=PASS');
  checks.build=apk?.status==='OBSERVED_AUTHORED_PLAYER_BUILD'&&apk.apk_present===true&&apk.build_receipt_present===true&&apk.child_exit===0&&apk.method_entered===true&&apk.wrapper_guard_exact===true&&apk.expected_graphics_api==='Vulkan'&&apk.expected_probe_mode==='boot'&&apk.original_assets_loaded===false&&apk.XAPK===false&&apk.build?.android_vulkan_only===true&&apk.build.android_gles3_only===false&&apk.build.graphics_api==='Vulkan'&&apk.build.unity_version==='2021.3.45f2'&&apk.build.x86_64_enum===true&&apk.build.linear===true&&apk.build.probe_mode==='boot'&&Number.isSafeInteger(apk.build.apk_bytes)&&apk.build.apk_bytes>0&&/^[0-9a-f]{64}$/.test(apk.build.apk_sha256||'');
  checks.threadingBuild=!!b&&Object.keys(b).sort().join(',')==='after,before,graphics_jobs,requested,run_id'&&typeof b.before==='boolean'&&b.requested===false&&b.after===false&&b.graphics_jobs===false;
  checks.threadingGuest=r?.status==='OBSERVED_ANDROID_LAYER_CANARY'&&r.graphics_multi_threaded===false&&r.threading_mode_exact===true;
  checks.guests=guests.length===2&&guests.every((g,i)=>g?.mode===modes[i]&&g.status==='OBSERVED'&&g.phase==='complete'&&g.capture_error===false&&g.original_assets_loaded===false&&g.files===[1,10][i]);
  const pulls=lines.filter(l=>/^WM01_LAYER_PULL .* status=EXACT_RECEIPT_ARCHIVE$/.test(l));
  checks.archives=pulls.length===2&&pulls.every((l,i)=>{const m=l.match(/^WM01_LAYER_PULL mode=(baseline|observed) attempt=([1-9][0-9]*) bytes=([1-9][0-9]*) status=EXACT_RECEIPT_ARCHIVE$/);return !!m&&m[1]===modes[i]&&Number(m[2])<=8&&Number(m[3])%512===0&&Number(m[3])<=1048576});
  checks.configuration=exact('WM01_LAYER_CONFIGURATION=PASS byte_readback_exact=true');
  checks.capture=r?.baseline_receipt_present===true&&r.observed_receipt_present===true&&r.capture_error_present===false&&r.baseline_file_count===1&&r.observed_file_count===10&&r.layer_baseline_frames_exact===true&&r.authored_a_b_a_exact===true&&r.baseline_observed_pixels===864&&r.all_observed_draws===3&&r.matched_canary_draws===3;
  checks.modules=r?.unique_vertex_modules===1&&r.unique_fragment_modules===2&&r.vertex_modules_equal_all===true&&r.fragment_module_a_rollback_exact===true&&r.fragment_module_b_distinct===true;
  checks.scope=scope(r)&&r.original_engine_routes_verified===false;
  checks.exitRecords=exit.length===2&&exit.every((e,i)=>e?.mode===modes[i]&&e.process_exit_observed===true&&e.fatal_signal_count===0&&e.java_fatal_count===0&&Array.isArray(e.signal_numbers)&&e.signal_numbers.length===0);
  checks.crashCensus=crashes.length===2&&crashes.every((e,i)=>e?.mode===modes[i]&&e.matched_process_records===0&&Array.isArray(e.records)&&e.records.length===0)&&!lines.some(l=>l.startsWith('WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE '));
  checks.exitMarkers=modes.every(m=>exact('WM01_LAYER_GUEST_EXIT_OBSERVED mode='+m))&&!lines.some(l=>/^WM01_LAYER_GUEST_(?:FATAL|EXIT_PENDING) /.test(l));
  checks.transport=exact('WM01_LAYER_TEARDOWN_GATE=PASS')&&exact('WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0')&&lines.filter(l=>l.startsWith('WM01_LAYER_TEARDOWN_GATE=')).length===1&&lines.filter(l=>l.startsWith('WM01_LAYER_TRANSPORT_EXIT ')).length===1;
  const measurement=Object.entries(checks).filter(([k])=>!['exitRecords','crashCensus','exitMarkers','transport'].includes(k)).every(([,v])=>v===true);
  return {checks,measurement_contract:measurement,aggregate_full_admission:Object.values(checks).every(v=>v===true),original_game_proved:false,root_cause_proved:false,production_setting_recommended:false};
}
function selfTest(){
  const run='12345-1',tag=(t,o)=>t+' '+JSON.stringify(o);
  const build={run_id:run,requested:false,before:true,after:false,graphics_jobs:false};
  const apk={run_id:run,status:'OBSERVED_AUTHORED_PLAYER_BUILD',apk_present:true,build_receipt_present:true,child_exit:0,method_entered:true,wrapper_guard_exact:true,expected_graphics_api:'Vulkan',expected_probe_mode:'boot',original_assets_loaded:false,XAPK:false,build:{run_id:run,android_vulkan_only:true,android_gles3_only:false,graphics_api:'Vulkan',unity_version:'2021.3.45f2',x86_64_enum:true,linear:true,probe_mode:'boot',apk_bytes:12300000,apk_sha256:'a'.repeat(64)}};
  const final={run_id:run,status:'OBSERVED_ANDROID_LAYER_CANARY',graphics_multi_threaded:false,threading_mode_exact:true,baseline_receipt_present:true,observed_receipt_present:true,capture_error_present:false,baseline_file_count:1,observed_file_count:10,layer_baseline_frames_exact:true,authored_a_b_a_exact:true,baseline_observed_pixels:864,all_observed_draws:3,matched_canary_draws:3,unique_vertex_modules:1,unique_fragment_modules:2,vertex_modules_equal_all:true,fragment_module_a_rollback_exact:true,fragment_module_b_distinct:true,original_assets_loaded:false,original_engine_routes_verified:false,game_runtime:false,XAPK:false};
  const mode=m=>[tag('WM01_LAYER_GUEST',{mode:m,status:'OBSERVED',phase:'complete',capture_error:false,original_assets_loaded:false,files:m==='baseline'?1:10}),tag('WM01_LAYER_TEARDOWN',{mode:m,process_exit_observed:true,fatal_signal_count:0,java_fatal_count:0,signal_numbers:[]}),tag('WM01_LAYER_NATIVE_CRASH_CENSUS',{mode:m,matched_process_records:0,records:[]}),'WM01_LAYER_GUEST_EXIT_OBSERVED mode='+m];
  const log=['WM01_LAYER_MT_OFF_STAGE=PASS exact_reference=true',tag('WM01_AUTHORED_PLAYER_BUILD_DIAGNOSTIC',apk),tag('WM01_LAYER_MT_OFF_BUILD',build),'WM01_ANDROID_LAYER_ADAPTER=PASS fixed_lifecycle_blob_verified=true','WM01_ANDROID_LAYER_BUILD=PASS','WM01_LAYER_PULL mode=baseline attempt=1 bytes=3072 status=EXACT_RECEIPT_ARCHIVE',...mode('baseline'),'WM01_LAYER_CONFIGURATION=PASS byte_readback_exact=true','WM01_LAYER_PULL mode=observed attempt=1 bytes=15360 status=EXACT_RECEIPT_ARCHIVE',...mode('observed'),'WM01_LAYER_TEARDOWN_GATE=PASS','WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0',tag('WM01_ANDROID_LAYER_CANARY',final)];
  const edit=(a,t,p)=>a.map(l=>l.startsWith(t+' ')?tag(t,{...JSON.parse(l.slice(t.length+1)),...p}):l);
  const drop=(a,t)=>a.filter(l=>!l.startsWith(t));
  const cases=[],test=(name,expected,change=a=>a,runId=run,expectedMeasurement=expected)=>{const r=auditMtOff(change([...log]).join('\n'),runId);cases.push({name,pass:r.aggregate_full_admission===expected&&r.measurement_contract===expectedMeasurement})};
  test('complete',true);
  test('timestamped',true,a=>a.map(l=>'2026-12-05T10:30:00.000Z '+l));
  test('wrong_run',false,a=>a,'12346-1');
  test('missing_stage',false,a=>drop(a,'WM01_LAYER_MT_OFF_STAGE='));
  test('wrong_build_mode',false,a=>edit(a,'WM01_LAYER_MT_OFF_BUILD',{after:true}));
  test('graphics_jobs_enabled',false,a=>edit(a,'WM01_LAYER_MT_OFF_BUILD',{graphics_jobs:true}));
  test('guest_mode_true',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{graphics_multi_threaded:true}));
  test('guest_mode_zero',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{graphics_multi_threaded:0}));
  test('guest_mode_null',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{graphics_multi_threaded:null}));
  test('guest_mode_missing',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{graphics_multi_threaded:undefined}));
  test('missing_receipt',false,a=>drop(a,'WM01_ANDROID_LAYER_CANARY '));
  test('duplicate_receipt',false,a=>[...a,a.at(-1)]);
  test('incomplete_archive',false,a=>a.filter(l=>!l.startsWith('WM01_LAYER_PULL mode=observed')));
  test('archive_wrong_size',false,a=>a.map(l=>l.replace('bytes=3072','bytes=3071')));
  test('capture_drift',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{layer_baseline_frames_exact:false}));
  test('wrong_module',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{unique_fragment_modules:1}));
  test('original_claim',false,a=>edit(a,'WM01_ANDROID_LAYER_CANARY',{original_engine_routes_verified:true}));
  test('missing_teardown',false,a=>drop(a,'WM01_LAYER_TEARDOWN '),run,true);
  test('fatal_teardown',false,a=>edit(a,'WM01_LAYER_TEARDOWN',{fatal_signal_count:1,signal_numbers:[11]}),run,true);
  test('missing_crash_census',false,a=>drop(a,'WM01_LAYER_NATIVE_CRASH_CENSUS '),run,true);
  test('unavailable_census',false,a=>[...a,'WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE mode=observed'],run,true);
  test('fatal_marker',false,a=>[...a,'WM01_LAYER_GUEST_FATAL mode=baseline'],run,true);
  test('pending_exit',false,a=>[...a,'WM01_LAYER_GUEST_EXIT_PENDING mode=observed'],run,true);
  test('false_green_gate',false,a=>[...a,'WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true'],run,true);
  test('nonzero_transport',false,a=>a.map(l=>l.replace('phase=complete rc=0','phase=teardown_gate rc=2')),run,true);
  return {synthetic_only:true,passed:cases.filter(c=>c.pass).length,total:cases.length,cases};
}

const args=process.argv.slice(2);
if(args.length===1&&args[0]==='--self-test'){const r=selfTest();console.log(JSON.stringify(r,null,2));process.exitCode=r.passed===r.total?0:2;}
else if(args.length===2){try{const raw=fs.readFileSync(args[1],'utf8');if(raw.length>8000000)throw Error('log size');const r=auditMtOff(raw,args[0]);console.log(JSON.stringify(r,null,2));process.exitCode=r.aggregate_full_admission?0:2;}catch{console.log(JSON.stringify({aggregate_full_admission:false,error:'invalid input'}));process.exitCode=2;}}
else{console.error('usage: --self-test or RUN_ID-ATTEMPT <job-log.txt>');process.exitCode=2;}
