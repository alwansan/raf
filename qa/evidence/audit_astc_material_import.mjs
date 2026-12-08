// Aggregate-only classifier; no original assets or ZIP reads. Pending/zero runtime exposure are not game draws.
import fs from 'node:fs';
function need(v,m){if(!v)throw Error(m)}
function equal(a,b){if(a===b)return true;if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;const ka=Object.keys(a).sort(),kb=Object.keys(b).sort();return ka.length===kb.length&&ka.every((k,i)=>k===kb[i]&&equal(a[k],b[k]));}
function audit(stage,actual,transfer){
 const bounds=["game_runtime","original_full_scene_import","full_game_fanout_verified","original_shader_body_restored_here","production_modified","physical_phone","original_payload_exported","XAPK"];
 need(transfer.status==="OBSERVED_BOUNDED_ORIGINAL_NORMAL_NATIVE_TRANSFER_ABA"&&transfer.phase==="complete"&&transfer.exact_rollback===true&&transfer.material_pointer_changes===4&&transfer.installed_payloads_exact===4&&transfer.native_assets_added===4&&transfer.original_normal_consumer_slots===5&&transfer.selected_missing_slots===0&&transfer.other_files_unchanged===true&&transfer.material_consumer_multiset_exact===true,"same-run transfer");
 need(stage.status==="PREPARED_ORIGINAL_ASTC_MATERIAL_IMPORT_ABA"&&stage.exact_transfer_replayed===true&&stage.source_export_unchanged===true&&stage.original_materials===4&&stage.original_textures===13&&stage.native_textures===4&&stage.private_payload_files===2*(stage.original_materials+stage.original_textures+stage.native_textures)&&bounds.every(k=>stage[k]===false),"packet");
 if(!actual||actual.status==="INCONCLUSIVE")return {prepared:true,editorImport:false,binaryBinding:false,runtimePropertyExposed:null,gameDraw:false,unselectedConsumerReimportVerified:false};
 need(actual.status==="OBSERVED_ORIGINAL_ASTC_MATERIAL_IMPORT_ANDROID_BUNDLE_ABA"&&actual.phase==="complete"&&actual.editor_status==="OBSERVED"&&actual.editor_phase==="complete"&&actual.editor_arms===3&&actual.editor_failure_category===""&&actual.android_bundles===3&&bounds.every(k=>actual[k]===false),"terminal");
 need(actual.rows.length===3&&equal(actual.rows.map(r=>r.name),["A","B","A_rollback"]),"arm population");
 let runtimeExposed=null;
 for(const r of actual.rows){need(["materials_exact","shader_exact","keywords_exact","native_exact"].every(k=>r[k]===4)&&r.slots_exact===36&&r.texture_identities_exact===13,"row identities");need(Number.isInteger(r.runtime_bump_exposed)&&r.runtime_bump_exposed>=0&&r.runtime_bump_exposed<=4&&r.runtime_bump_exact===r.runtime_bump_exposed,"runtime property count");if(runtimeExposed===null)runtimeExposed=r.runtime_bump_exposed;else need(runtimeExposed===r.runtime_bump_exposed,"same exposure");}
 const sum=k=>actual.rows.reduce((a,r)=>a+r[k],0);
 need(actual.actual_editor_material_observations===sum("materials_exact")&&actual.actual_editor_slots_exact===sum("slots_exact")&&actual.binary_slots_exact===108&&actual.binary_native_payloads_exact===sum("native_exact")&&actual.actual_editor_material_observations===12&&actual.actual_editor_slots_exact===108&&actual.binary_native_payloads_exact===12,"aggregate arithmetic");
 need(actual.all_17_texture_payloads_unchanged_across_arms===true&&actual.unchanged_shader_redirect===true&&actual.rollback_bytes_exact===true,"parity");
 return {prepared:true,editorImport:true,binaryBinding:true,runtimePropertyExposed:runtimeExposed,allFourRuntimePropertiesExposed:runtimeExposed===4,gameDraw:false,unselectedConsumerReimportVerified:false,originalShaderBodyVerified:false};
}
const x=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));console.log(JSON.stringify(audit(x.stage,x.actual,x.transfer),null,2));
