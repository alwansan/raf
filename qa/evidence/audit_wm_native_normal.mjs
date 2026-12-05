// Actual native normal bundle aggregate audit; GPU mode is an aggregate gate, not a new guest run.
import {readFileSync} from 'node:fs';
function auditNative(d,s,p,c){
 const sum=a=>a.reduce((x,y)=>x+y,0),eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),n=[11,9,11,10],side=[1024,256,1024,512],rows=d.rows,roles=s.cases.map(x=>x.source_texture_slots.filter(t=>t.nonnull&&t.texture?.normal_dxt5nm_declared===true)),old=p.cases.map(x=>x.textures.map(t=>t.arms[1]).filter(a=>a.semantic_cross_codec_reference==="SOURCE_DECLARED_DXT5NM_UNPACK")),pixels=side.map((w,i)=>sum(Array.from({length:n[i]},(_,l)=>Math.max(1,w>>l)**2)));
 const checks={
 scope:d.status==="OBSERVED_NATIVE_RGBA32_NORMAL_CHAIN_ANDROID_BUNDLE"&&d.phase==="complete"&&["XAPK","full_mip_runtime_parity","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"].every(k=>d[k]===false),
 source:s.status==="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN"&&s.phase==="complete"&&s.new_sample_input_rehashed===true&&s.new_sample_input_verified===true&&s.source_owners_rehashed===true&&s.historical_first_cohort_selection_reproduced===true&&s.production_modified===false&&s.original_payload_exported===false&&s.selected_new_textures===13&&s.selected_source_texture_mips===135&&s.selected_source_texture_bytes===10879256&&s.decoded_source_pixel_coordinates===11468800,
 historical:c.status==="OBSERVED_FIRST_COHORT_AUTHENTICATED_SOURCE_COLOR_CENSUS"&&c.cases.length===4&&s.cases.length===4&&eq(s.cases,c.cases),
 role:roles.length===4&&roles.every((r,i)=>r.length===1&&r[0].role_hint==="normal_hint"&&r[0].texture.source_format===12&&r[0].texture.source_color_space===0&&r[0].texture.source_usage===3&&r[0].texture.raw_source_payload_authenticated===true&&r[0].texture.decoded_top_pixels===side[i]**2)&&s.cases.every((x,i)=>x.case_index===i&&x.all_source_texture_roles_proven===false),
 cross:p.status==="OBSERVED_FIRST_COHORT_BC_TO_ETC_ALL_MIP_COLOR_CENSUS"&&old.length===4&&old.every((r,i)=>r.length===1&&r[0].source_mips===n[i]&&r[0].source_format===12&&r[0].compiled_format===34&&r[0].semantic_cross_codec_top.pixels===side[i]**2&&r[0].semantic_cross_codec_lower.pixels===pixels[i]-side[i]**2),
 rows:rows.length===8&&rows.every((r,i)=>r.case_index===Math.floor(i/2)&&r.mode===["packed","unpacked"][i%2]&&r.mips===n[r.case_index]&&r.levels_exact===r.mips&&["geometry_format_space_exact","payload_exact","sampler_exact"].every(k=>r[k]===true)),
 totals:s.normal_source_textures===4&&s.native_controls===8&&s.source_mips===sum(n)&&s.native_control_mips===2*sum(n)&&s.native_control_bytes===8*sum(pixels)&&s.native_control_bytes===25864864&&d.native_textures===8&&d.observed_levels===sum(rows.map(r=>r.mips))&&d.observed_levels===82&&d.levels_exact===sum(rows.map(r=>r.levels_exact))&&d.levels_exact===82&&["geometry_format_space_exact_textures","payload_exact_textures","sampler_exact_textures"].every(k=>d[k]===8)
 };return {checks,admitted:Object.values(checks).every(Boolean),runtimeAdmitted:false,sourceTextureIdentityAcrossRuns:false};
}
function auditGpu(d){
 const n=[11,9,11,10],points=n.map(v=>64*(v-3)+21),rows=d.rows??[];
 const checks={
 scope:d.status==="OBSERVED_NATIVE_NORMAL_EXPLICIT_GPU_LOAD"&&d.phase==="complete"&&d.explicit_gpu_texel_load_verified===true&&d.clean_exit===true&&["game_runtime","physical_phone","white_mesh_repair_verified","actual_game_shader_sampling_verified","original_payload_exported","XAPK"].every(k=>d[k]===false),
 calibration:d.calibration_points===16&&d.calibration_mismatch_channels===0,
 rows:rows.length===8&&rows.every((r,i)=>r.case_index===Math.floor(i/2)&&r.mode===["packed","unpacked"][i%2]&&r.levels===n[r.case_index]&&r.sample_points===points[r.case_index]&&r.mismatch_channels===0&&Number.isFinite(r.max_abs_normalized_error)&&r.max_abs_normalized_error>=0&&r.max_abs_normalized_error<=1e-5),
 totals:d.native_textures===8&&d.observed_levels===82&&d.observed_levels===rows.reduce((a,r)=>a+r.levels,0)&&d.sample_points===3880&&d.sample_points===rows.reduce((a,r)=>a+r.sample_points,0)&&d.mismatch_channels===0
 };return {checks,admitted:Object.values(checks).every(Boolean),gameShaderAdmitted:false,fullMipRuntimeParityAdmitted:false};
}
const [mode,...paths]=process.argv.slice(2);const a=paths.map(x=>JSON.parse(readFileSync(x,'utf8')));let r;if(mode==='bundle'&&a.length===4)r=auditNative(...a);else if(mode==='gpu'&&a.length===1)r=auditGpu(...a);else throw Error('Use bundle bundle.json stage.json prior-cross-codec.json source-color.json OR gpu gpu.json');console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
