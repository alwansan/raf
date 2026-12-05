// Independent aggregate-only integrated Android raster receipt auditor.
// Authenticated GitHub run/job/head/digest and private raw frame verification are separate.
import fs from 'node:fs';
function audit(r){
 const checks={},n=(x,max=16384)=>Number.isSafeInteger(x)&&x>=0&&x<=max, rows=Array.isArray(r?.rows)?r.rows:[], views=rows.flatMap(x=>Array.isArray(x?.views)?x.views:[]);
 const metric=m=>m&&['alpha_only','chromatic','contribution','exact_white','magenta_like','near_white','near_white_per_mille','neutral_bright','neutral_dark','neutral_mid','rgb_unchanged'].every(k=>n(m[k]))&&m.contribution+m.rgb_unchanged===16384&&m.alpha_only<=m.rgb_unchanged&&m.chromatic+m.near_white+m.neutral_bright+m.neutral_dark+m.neutral_mid+m.magenta_like===m.contribution&&m.exact_white<=m.near_white&&m.near_white_per_mille===(m.contribution?Math.floor(1000*m.near_white/m.contribution):0);
 const count=(row,variant,k)=>row.views.filter(v=>v[variant][k]>0).length;
 checks.completed=r?.status==='OBSERVED_INTEGRATED_ANDROID_RASTER'&&r.phase==='complete'&&r.guest_phase==='complete'&&r.guest_failure_category===null;
 checks.device=r?.android_api===30&&r.device_family==='lavapipe';
 checks.scope=r?.measurement_only===true&&r.diagnostic_fixed_routes===true&&['engine_routes_verified','white_mesh_repair_verified','original_renderer_draw_verified','original_scene_identity_verified','game_runtime','XAPK','physical_phone','original_payload_exported'].every(k=>r[k]===false);
 checks.binding=r?.receipt_commitment_exact===true&&r.runtime_mesh_bytes_exact===true&&r.runtime_ordered_prefab_exact===true&&r.runtime_texture_rows===10&&r.runtime_material_rows===3&&r.runtime_uv_rows===27&&r.integrated_material_rows===2&&r.integrated_active_subshader_pass_count===4;
 checks.population=rows.length===4&&views.length===8&&r?.captures_compared===56&&rows.every((x,i)=>x?.ordinal===i&&x.scope===(i===3?'full_renderer':'isolated_slot')&&Array.isArray(x.views)&&x.views.length===2&&x.views.every((v,j)=>v?.view===j));
 checks.rollback=checks.population&&views.every(v=>v.baseline_repeat_rollback_exact===true&&v.integrated_repeat_exact===true&&v.empty_rollback_exact===true);
 checks.metric_partition=checks.population&&views.every(v=>metric(v.baseline)&&metric(v.integrated)&&n(v.changed_pixels));
 checks.row_totals=checks.metric_partition&&rows.every(x=>['baseline','integrated'].every(k=>x[k+'_visible_views']===count(x,k,'contribution')&&x[k+'_chromatic_views']===count(x,k,'chromatic')));
 checks.summary_totals=checks.row_totals&&['baseline','integrated'].every(k=>r[k+'_visible_slots']===rows.slice(0,3).filter(x=>x[k+'_visible_views']>0).length&&r[k+'_chromatic_slots']===rows.slice(0,3).filter(x=>x[k+'_chromatic_views']>0).length)&&r.full_integrated_visible_views===rows[3].integrated_visible_views&&r.full_integrated_chromatic_views===rows[3].integrated_chromatic_views;
 checks.control_slot=checks.metric_partition&&r.slot0_unchanged===true&&rows[0].views.every(v=>v.changed_pixels===0&&Object.keys(v.baseline).every(k=>v.baseline[k]===v.integrated[k]));
 checks.color=checks.summary_totals&&views.every(v=>v.baseline.chromatic>0&&v.integrated.chromatic>0&&v.baseline.magenta_like===0&&v.integrated.magenta_like===0);
 const totals=checks.metric_partition?Object.fromEntries(['baseline','integrated'].map(k=>[k,Object.fromEntries(['contribution','chromatic','near_white','exact_white','magenta_like'].map(m=>[m,views.reduce((n,v)=>n+v[k][m],0)]))])):null;
 return {checks,pass:Object.values(checks).every(Boolean),totals,scope:'Aggregate consistency of a private source-derived diagnostic raster. No raw pixel reinspection, original engine route or in-game repair claim.'};
}
function testActual(input){
 const cases=[], copy=()=>JSON.parse(JSON.stringify(input));
 const test=(name,expected,mutate)=>{const x=copy();if(mutate)mutate(x);const result=audit(x);cases.push({name,pass:result.pass===expected});};
 test('actual_positive',true);
 test('missing_frame',false,x=>x.captures_compared--);
 test('missing_scope',false,x=>delete x.game_runtime);
 test('false_game_promotion',false,x=>x.white_mesh_repair_verified=true);
 test('wrong_api',false,x=>x.android_api=31);
 test('mesh_drift',false,x=>x.runtime_mesh_bytes_exact=false);
 test('missing_material',false,x=>x.runtime_material_rows--);
 test('wrong_slot_order',false,x=>x.rows[1].ordinal=0);
 test('missing_view',false,x=>x.rows[0].views.pop());
 test('rollback_failed',false,x=>x.rows[0].views[0].empty_rollback_exact=false);
 test('repeat_failed',false,x=>x.rows[0].views[0].integrated_repeat_exact=false);
 test('negative_pixels',false,x=>x.rows[0].views[0].baseline.chromatic=-1);
 test('pixel_partition',false,x=>x.rows[0].views[0].baseline.rgb_unchanged--);
 test('category_partition',false,x=>x.rows[1].views[0].integrated.neutral_dark++);
 test('white_subset',false,x=>x.rows[1].views[0].integrated.exact_white=3);
 test('white_rate',false,x=>x.rows[1].views[0].integrated.near_white_per_mille++);
 test('slot0_changed',false,x=>x.rows[0].views[0].changed_pixels=1);
 test('row_summary',false,x=>x.rows[1].integrated_chromatic_views=1);
 test('aggregate_summary',false,x=>x.integrated_chromatic_slots=2);
 test('full_renderer_summary',false,x=>x.full_integrated_visible_views=1);
 test('route_promotion',false,x=>x.engine_routes_verified=true);
 return {passed:cases.filter(x=>x.pass).length,total:cases.length,cases};
}
const args=process.argv.slice(2);
try{
 const raw=fs.readFileSync(args.at(-1),'utf8');if(raw.length>1000000)throw Error('receipt size');
 const input=JSON.parse(raw),result=args.length===2&&args[0]==='--test-actual'?testActual(input):args.length===1?audit(input):null;
 if(!result)throw Error('arguments');console.log(JSON.stringify(result,null,2));process.exitCode=(result.pass??(result.passed===result.total))?0:2;
}catch{console.log(JSON.stringify({pass:false,error:'invalid input'}));process.exitCode=2;}
