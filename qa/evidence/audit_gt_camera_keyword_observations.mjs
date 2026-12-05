import fs from 'node:fs';
// Independent source-free camera aggregate audit. GT run47514004379 pinned a34f6a19e458e40ce84f213d624f7d32b4dbbac2. No original/Android/game claim. Authenticate official job and artifact separately.
function audit(o){
 const cases=['clear','reference_0_31','reference_31_0','baseline','vertex_lights','baseline_after_vertex','shadows','baseline_after_shadows','probe_blend_request','baseline_after_probe','dual_baseline','dual_instancing_request','dual_baseline_return'];
 const expected=i=>i===0?[]:i>=10?[1,2]:[0];
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const checks={};
 checks.scope=o?.status==='OBSERVED_SOURCE_FREE_FORWARD_CAMERA_KEYWORDS'&&o.phase==='complete'&&o.source_free===true&&['actual_android_rendering_verified','original_runtime_keyword_route_verified','production','device','XAPK'].every(k=>o[k]===false)&&same(o.bit_order,['DIRECTIONAL','LIGHTPROBE_SH','SHADOWS_SCREEN','VERTEXLIGHT_ON','INSTANCING_ON']);
 const rows=o?.observations;
 checks.rows=Array.isArray(rows)&&rows.length===13&&rows.every((r,i)=>r.case===cases[i]&&['completed','forward','configuration_exact','coverage_exact','reference_exact','valid_observation'].every(k=>r[k]===true)&&r.exception===false&&Number.isSafeInteger(r.probe_count)&&r.probe_count>=0&&Array.isArray(r.regions)&&r.regions.length===4);
 if(!checks.rows)return {checks,measurement_admitted:false,strict_admission:false};
 const actual=rows.map((r,i)=>expected(i).map(j=>[r.regions[j].vertex_mask,r.regions[j].fragment_mask]));
 checks.pixels=rows.every((r,i)=>r.regions.every((g,j)=>expected(i).includes(j)?g.state==='marker'&&g.marker===64&&g.clear===0&&g.invalid===0&&[g.vertex_mask,g.fragment_mask].every(m=>Number.isInteger(m)&&m>=0&&m<=31):g.state==='clear'&&g.marker===0&&g.clear===64&&g.invalid===0&&g.vertex_mask===-1&&g.fragment_mask===-1)&&same(r.masks,actual[i]));
 checks.reference=same(actual[0],[])&&same(actual[1],[[0,31]])&&same(actual[2],[[31,0]])&&o.reference_controls_exact===true;
 const ret={after_vertex:same(actual[3],actual[5]),after_shadows:same(actual[3],actual[7]),after_probe:same(actual[3],actual[9]),dual_after_instancing:same(actual[10],actual[12])};
 checks.returns=Object.entries(ret).every(([k,v])=>o.baseline_return?.[k]===v);
 const delta=(i,j,b)=>actual[i].flatMap((r,k)=>r.map((m,s)=>[Boolean(m&b),Boolean(actual[j][k][s]&b)]));
 const bits={vertexlight:delta(3,4,8),shadows:delta(5,6,4),lightprobe:delta(7,8,2),instancing:delta(10,11,16)};
 checks.bitDeltas=Object.entries(bits).every(([k,v])=>same(o.engine_bit_before_after?.[k],v));
 checks.flags=['shader_imported','shader_import_has_error','settings_restored','public_keyword_state_unchanged','instancing_supported','synthetic_scope_complete'].every(k=>typeof o[k]==='boolean')&&o.valid_observations===13;
 const fields=['activeRtRestored','pixelLightCountRestored','shadowDistanceRestored','shadowQualityRestored','sunRestored'];
 const restore=o.restoration,detail=restore?.fields;
 const detailValid=!!detail&&Object.keys(detail).length===fields.length&&fields.every(k=>typeof detail[k]==='boolean')&&typeof restore.sun_matched_before_light_teardown==='boolean';
 checks.restoreDetails=restore===undefined?o.settings_restored===false:detailValid&&o.settings_restored===fields.every(k=>detail[k]===true);
 const strict=o.shader_imported===true&&o.shader_import_has_error===false&&o.settings_restored===true&&o.public_keyword_state_unchanged===true&&detailValid&&fields.every(k=>detail[k]===true);
 checks.admissionFlag=o.synthetic_scope_complete===strict;
 const admitted=Object.values(checks).every(v=>v===true);
 const engine=actual.slice(3).flat();
 return {checks,measurement_admitted:admitted,strict_admission:admitted&&strict,marker_pixels:rows.reduce((n,r)=>n+r.regions.reduce((s,g)=>s+g.marker,0),0),clear_pixels:rows.reduce((n,r)=>n+r.regions.reduce((s,g)=>s+g.clear,0),0),engine_pairs:engine.length,distinct_equal_engine_masks:[...new Set(engine.filter(([v,f])=>v===f).map(([v])=>v))].sort((a,b)=>a-b),engine_stage_disagreements:engine.filter(([v,f])=>v!==f).length,probe_blend_actual_probe_count:rows[8].probe_count,pre_teardown_sun_mismatch:restore?.sun_matched_before_light_teardown===false,setting_failure_identified:detailValid&&restore.sun_matched_before_light_teardown===false&&detail.sunRestored===true,original_runtime_route_proved:false};
}
try{if(process.argv.length!==3)throw Error('usage: aggregate.json');const r=audit(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));console.log(JSON.stringify(r,null,2));process.exitCode=r.measurement_admitted?0:2;}catch{console.log(JSON.stringify({measurement_admitted:false,strict_admission:false}));process.exitCode=2;}
