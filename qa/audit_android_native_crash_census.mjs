// Independent count-only validation of the authored WM01 native crash census.
// No original assets, raw stack addresses, paths, symbols, or causal claims.
import fs from 'node:fs';
function auditCrashCensus(log,run){
 const lines=String(log).split(/\r?\n/).map(x=>x.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,''));
 const parse=tag=>lines.filter(x=>x.startsWith(tag+' ')).map(x=>{try{return JSON.parse(x.slice(tag.length+1))}catch{return null}});
 const exact=s=>lines.filter(x=>x===s).length===1;
 const hasKeys=(o,keys)=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===keys.slice().sort().join('|');
 const integer=(x,lo,hi)=>Number.isSafeInteger(x)&&x>=lo&&x<=hi;
 const modules=new Set(['unity','il2cpp','vulkan_loader','lavapipe','observer','libc','art','android_runtime','cxx','egl','gles','llvm','native_window','android_gui','other']);
 const threads=new Set(['unity_main','unity_gfx','main','other']);
 const modes=['baseline','observed'], final=parse('WM01_ANDROID_LAYER_CANARY'), build=parse('WM01_AUTHORED_PLAYER_BUILD_DIAGNOSTIC'), guest=parse('WM01_LAYER_GUEST'), tears=parse('WM01_LAYER_TEARDOWN'), census=parse('WM01_LAYER_NATIVE_CRASH_CENSUS'), unavailable=lines.filter(x=>x.startsWith('WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE '));
 const checks={};
 checks.run=/^[0-9]+-[0-9]+$/.test(run)&&final.length===1&&final[0]?.run_id===run&&final[0]?.status==='OBSERVED_ANDROID_LAYER_CANARY'&&build.length===1&&build[0]?.run_id===run&&build[0]?.status==='OBSERVED_AUTHORED_PLAYER_BUILD';
 checks.scope=final.length===1&&['original_assets_loaded','original_engine_routes_verified','game_runtime','XAPK'].every(k=>final[0]?.[k]===false)&&build.length===1&&build[0]?.original_assets_loaded===false&&build[0]?.XAPK===false;
 checks.guests=guest.length===2&&guest.every((r,i)=>r?.mode===modes[i]&&r.status==='OBSERVED'&&r.phase==='complete'&&r.capture_error===false&&r.original_assets_loaded===false);
 checks.teardowns=tears.length===2&&tears.every((r,i)=>hasKeys(r,['mode','process_exit_observed','fatal_signal_count','java_fatal_count','signal_numbers'])&&r.mode===modes[i]&&r.process_exit_observed===true&&integer(r.fatal_signal_count,0,100000)&&integer(r.java_fatal_count,0,100000)&&Array.isArray(r.signal_numbers)&&r.signal_numbers.every(x=>integer(x,1,64))&&new Set(r.signal_numbers).size===r.signal_numbers.length&&r.signal_numbers.length<=r.fatal_signal_count);
 const recordValid=r=>hasKeys(r,['signal','thread_class','frames'])&&(r.signal===null||integer(r.signal,1,64))&&threads.has(r.thread_class)&&Array.isArray(r.frames)&&r.frames.length<=16&&r.frames.every((f,i)=>hasKeys(f,['index','module'])&&integer(f.index,0,15)&&modules.has(f.module)&&(i===0||r.frames[i-1].index<f.index));
 checks.censusShape=census.every(c=>hasKeys(c,['mode','matched_process_records','records'])&&modes.includes(c.mode)&&integer(c.matched_process_records,0,2000)&&Array.isArray(c.records)&&c.records.length===Math.min(c.matched_process_records,4)&&c.records.every(recordValid));
 checks.availability=census.length+unavailable.length===2&&unavailable.every(x=>modes.some(m=>x==='WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE mode='+m))&&modes.every(m=>census.filter(c=>c?.mode===m).length+unavailable.filter(x=>x==='WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE mode='+m).length===1);
 const arms=modes.map(mode=>{const t=tears.find(x=>x?.mode===mode), c=census.find(x=>x?.mode===mode);const n=c?.matched_process_records;const fatal=Boolean(t&&(t.fatal_signal_count>0||t.java_fatal_count>0)||integer(n,1,2000));const r=n===1&&Array.isArray(c?.records)?c.records[0]:null;const signalAligned=Boolean(r&&integer(r.signal,1,64)&&Array.isArray(t?.signal_numbers)&&(t.signal_numbers.length===0||t.signal_numbers.includes(r.signal)));return {mode,census_available:Boolean(c),matched_process_records:integer(n,0,2000)?n:null,fatal,signal_aligned:signalAligned,signal:signalAligned?r.signal:null,thread_class:signalAligned&&threads.has(r.thread_class)?r.thread_class:null,leading_module:signalAligned&&r.frames?.[0]?.index===0&&modules.has(r.frames[0].module)&&r.frames[0].module!=='other'?r.frames[0].module:null}});
 checks.exitMarkers=arms.every(a=>a.fatal?exact('WM01_LAYER_GUEST_FATAL mode='+a.mode)&&!lines.includes('WM01_LAYER_GUEST_EXIT_OBSERVED mode='+a.mode):exact('WM01_LAYER_GUEST_EXIT_OBSERVED mode='+a.mode)&&!lines.includes('WM01_LAYER_GUEST_FATAL mode='+a.mode))&&!lines.some(x=>x.startsWith('WM01_LAYER_GUEST_EXIT_PENDING '));
 const fatal=arms.some(a=>a.fatal);
 checks.transport=fatal?exact('WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true')&&exact('WM01_LAYER_TRANSPORT_EXIT phase=teardown_gate rc=2')&&!lines.includes('WM01_LAYER_TEARDOWN_GATE=PASS'):exact('WM01_LAYER_TEARDOWN_GATE=PASS')&&exact('WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0')&&!lines.includes('WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true');
 const valid=Object.values(checks).every(Boolean);
 const comparable=valid&&arms.every(a=>a.fatal&&a.signal_aligned&&a.leading_module!==null);
 return {checks,valid,classification:!valid?'INVALID_RECEIPTS':comparable?'OBSERVED_BILATERAL_NATIVE_FAULT_CLASSES':'INCONCLUSIVE_FAULT_CLASS',arms:valid?arms:[],bilateral_signal_match:comparable?arms[0].signal===arms[1].signal:null,leading_module_class_match:comparable?arms[0].leading_module===arms[1].leading_module:null,thread_class_match:comparable?arms[0].thread_class===arms[1].thread_class:null,clean_shutdown_proved:false,root_cause_proved:false,scope:'Aggregate authored crash-census only. Run/head/job and artifact authentication separate; module class is not an exact fault site or causal attribution. No original game or production admission.'};
}
function selfTest(){
 const run='12345-2',tag=(t,o)=>t+' '+JSON.stringify(o);
 const base=tag('WM01_AUTHORED_PLAYER_BUILD_DIAGNOSTIC',{run_id:run,status:'OBSERVED_AUTHORED_PLAYER_BUILD',original_assets_loaded:false,XAPK:false});
 const end=tag('WM01_ANDROID_LAYER_CANARY',{run_id:run,status:'OBSERVED_ANDROID_LAYER_CANARY',original_assets_loaded:false,original_engine_routes_verified:false,game_runtime:false,XAPK:false});
 const arm=(mode,module='unity',signal=11,n=1,fatal=true)=>[
 tag('WM01_LAYER_GUEST',{mode,status:'OBSERVED',phase:'complete',capture_error:false,original_assets_loaded:false}),
 tag('WM01_LAYER_TEARDOWN',{mode,process_exit_observed:true,fatal_signal_count:fatal?1:0,java_fatal_count:0,signal_numbers:fatal?[11]:[]}),
 tag('WM01_LAYER_NATIVE_CRASH_CENSUS',{mode,matched_process_records:n,records:Array.from({length:Math.min(n,4)},()=>({signal,thread_class:'unity_main',frames:[{index:0,module},{index:1,module:'libc'}]}))}),
 'WM01_LAYER_GUEST_'+(fatal||n?'FATAL':'EXIT_OBSERVED')+' mode='+mode];
 const log=(a=arm('baseline'),b=arm('observed'),fatal=true)=>[base,...a,...b,fatal?'WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true':'WM01_LAYER_TEARDOWN_GATE=PASS',fatal?'WM01_LAYER_TRANSPORT_EXIT phase=teardown_gate rc=2':'WM01_LAYER_TRANSPORT_EXIT phase=complete rc=0',end];
 const cases=[], test=(name,ls,classification,match=null,id=run)=>{const r=auditCrashCensus(ls.join('\n'),id);cases.push({name,pass:r.classification===classification&&r.leading_module_class_match===match&&r.root_cause_proved===false&&r.clean_shutdown_proved===false})};
 const observed='OBSERVED_BILATERAL_NATIVE_FAULT_CLASSES',inconclusive='INCONCLUSIVE_FAULT_CLASS',invalid='INVALID_RECEIPTS';
 test('same_module',log(),observed,true);
 test('different_module',log(arm('baseline'),arm('observed','observer')),observed,false);
 test('unknown_class',log(arm('baseline','other')),inconclusive);
 test('no_matching_record',log(arm('baseline','unity',11,0)),inconclusive);
 test('multiple_matching_records',log(arm('baseline','unity',11,2)),inconclusive);
 test('truncated_records',log(arm('baseline','unity',11,5)),inconclusive);
 test('unavailable_census',log(arm('baseline').map(x=>x.startsWith('WM01_LAYER_NATIVE_CRASH_CENSUS ')?'WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE mode=baseline':x)),inconclusive);
 test('signal_mismatch',log(arm('baseline','unity',6)),inconclusive);
 test('signal_unknown',log(arm('baseline','unity',null)),inconclusive);
 test('debuggerd_only_fatal',log(arm('baseline','unity',11,1,false)),observed,true);
 test('no_fatal_markers_not_clean_proof',log(arm('baseline','unity',11,0,false),arm('observed','unity',11,0,false),false),inconclusive);
 test('wrong_run',log(),invalid,null,'67890-2');
 test('wrong_run_attempt',log(),invalid,null,'12345-1');
 test('missing_census',log().filter(x=>!x.startsWith('WM01_LAYER_NATIVE_CRASH_CENSUS ')),invalid);
 test('duplicate_census',log(arm('baseline'),[...arm('observed'),arm('observed')[2]]),invalid);
 test('unknown_module_raw_name',log(arm('baseline','/private/libsecret.so')),invalid);
 test('duplicate_frame_index',log().map(x=>x.replace('"index":1,"module":"libc"','"index":0,"module":"libc"')),invalid);
 test('unexpected_field',log().map(x=>x.replace('"thread_class":"unity_main"','"thread_class":"unity_main","address":"secret"')),invalid);
 test('missing_exit',log().filter(x=>x!=='WM01_LAYER_GUEST_FATAL mode=baseline'),invalid);
 test('false_green',log().map(x=>x.replace('phase=teardown_gate rc=2','phase=complete rc=0')),invalid);
 test('false_original_claim',log().map(x=>x.replace('"game_runtime":false','"game_runtime":true')),invalid);
 test('bad_record_count',log().map(x=>x.replace('"matched_process_records":1','"matched_process_records":2')),invalid);
 test('timestamped',log().map(x=>'2026-12-05T07:50:00.123Z '+x),observed,true);
 return {synthetic_only:true,passed:cases.filter(x=>x.pass).length,total:cases.length,cases};
}
const args=process.argv.slice(2);
if(args.length===1&&args[0]==='--self-test'){const r=selfTest();console.log(JSON.stringify(r,null,2));process.exitCode=r.passed===r.total?0:2;}
else if(args.length===2){try{const raw=fs.readFileSync(args[1],'utf8');if(raw.length>8000000)throw Error('log size');const r=auditCrashCensus(raw,args[0]);console.log(JSON.stringify(r,null,2));process.exitCode=r.valid?0:2;}catch{console.log(JSON.stringify({valid:false,error:'invalid input'}));process.exitCode=2;}}
else{console.error('usage: --self-test or RUN_ID-ATTEMPT <job-log.txt>');process.exitCode=2;}
