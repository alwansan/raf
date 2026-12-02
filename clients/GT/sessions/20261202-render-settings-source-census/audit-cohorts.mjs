// Source-free metadata audit; run from repository root with Node.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
function audit(o,p,h,c,base,prior){
  const req=(v,msg)=>{if(!v)throw Error(msg)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),keys=x=>Object.keys(x).sort();
  const levels=Array.from({length:34},(_,i)=>i+6).filter(i=>i!==24&&i!==38),source="15964ea8f246b6e076ce26b60931ee2e1a9a2385";
  const fields=["m_AmbientEquatorColor","m_AmbientGroundColor","m_AmbientIntensity","m_AmbientMode","m_AmbientSkyColor","m_DefaultReflectionMode","m_DefaultReflectionResolution","m_FlareFadeSpeed","m_FlareStrength","m_Fog","m_FogColor","m_FogDensity","m_FogMode","m_HaloStrength","m_LinearFogEnd","m_LinearFogStart","m_ReflectionBounces","m_ReflectionIntensity","m_SubtractiveShadowColor"].sort();
  req(o.status==="PASS_SELECTED_SOURCE_SETTINGS_SCHEMA_AND_PROVIDER_PLANNING"&&[o,p,h,c].every(x=>x.source_commit===source)&&h.run===46090251018&&p.manifest_git_blob===c.manifest_blob,"source");
  req(["external_material_identity_verified","same_export_mapping_proven","Unity_import_verified","device_pixels_proven","XAPK"].every(k=>o[k]===false),"promotion");
  req(eq(keys(o.scenes),levels.map(String).sort()),"scene_partition");
  const groups={"null":[],"sharedassets0.assets":[],"sharedassets9.assets":[]};let bytes=0,known=0;
  for(const n of levels){const x=o.scenes[n],pin=p.levels.find(v=>v.level===n),old=h.actual_report.scenes[n];
    req(old.source_verified===true&&pin.sha256===old.sha256&&pin.bytes===old.bytes&&old.counts.render_settings_headers===1&&old.counts.unique_decoded_render_settings===1&&old.counts.render_settings_sun_null===1,"historical_pin");
    req(x.source_verified===true&&x.source_unchanged===true&&x.status==="OBSERVED"&&x.sun==="null","source_state");
    req(eq(keys(x.fields),fields)&&Object.values(x.fields).every(v=>v==="schema_known")&&x.known_fields===19,"fields");
    const s=x.skybox;let k;
    if(s.status==="null"){req(eq(keys(s),["status"]),"null_schema");k="null"}
    else{req(s.status==="external_provider_identified_not_typed"&&eq(keys(s),["provider","status"])&&["sharedassets0.assets","sharedassets9.assets"].includes(s.provider)&&c.providers[s.provider],"provider");k=s.provider}
    groups[k].push(n);bytes+=pin.bytes;known+=x.known_fields;
  }
  req(bytes===224234368&&known===608&&o.known_fields===known&&o.expected_fields===known&&o.unknown_fields===0&&["selected_scenes","source_verified_scenes","source_unchanged_scenes","observed_scenes"].every(k=>o[k]===32),"aggregate");
  req(eq(groups.null,[7,10,12,13,14,15,16,17])&&eq(groups["sharedassets9.assets"],[9])&&groups["sharedassets0.assets"].length===23&&eq(o.skybox_states,{external_provider_identified_not_typed:24,null:8})&&eq(o.sun_states,{null:32})&&eq(o.external_provider_scene_counts,{"sharedassets0.assets":23,"sharedassets9.assets":1}),"group");
  const next=[8,9,10,12,25,26,27,28,31,32,33,37,39];
  req(prior.run===46829206776&&prior.status==="PASS_THIRTEEN_SCENE_LIGHT_SAME_EXPORT"&&prior.official_source.source_commit===source&&prior.official_source.manifest_blob===c.manifest_blob&&prior.official_source.full_scene_provider_closure_proven===false&&prior.official_same_export.source_unchanged===true&&prior.official_same_export.same_export_hierarchy_parity===true&&prior.official_same_export.distinct_scene_guids===true&&prior.official_export.actual_export_completed===true&&prior.official_export.exit_code===0&&eq(keys(prior.official_same_export.levels),next.map(n=>"level"+n).sort()),"prior");
  req(keys(base).length===34&&prior.official_source.verified_files===34&&prior.official_source.verified_bytes===159292836,"base_count");
  let b=0;for(const [k,v] of Object.entries(base)){req(Array.isArray(v)&&v.length===3&&Number.isSafeInteger(v[0])&&v[0]>0&&/^[0-9a-f]{64}$/.test(v[1])&&/^[0-9a-f]{40}$/.test(v[2]),"base_schema");b+=v[0];if(/^level\d+$/.test(k)){const n=Number(k.slice(5)),z=p.levels.find(x=>x.level===n);req(next.includes(n)&&eq(v,[z.bytes,z.sha256,z.git_object]),"scene_pin")}else if(k!=="globalgamemanagers"){const z=c.providers[k];req(z?.kind==="plain"&&eq(v,[z.bytes,z.sha256,z.git_object]),"catalog_pin")}}
  req(b===159292836&&next.every(n=>base["level"+n]),"base_bytes");
  const a=c.providers["sharedassets0.assets"];req(!base["sharedassets0.assets"]&&a.kind==="split"&&a.bytes===115978112&&a.parts.length===3&&a.parts.every((v,i)=>v.name==="part-"+String(i).padStart(5,"0")&&Number.isSafeInteger(v.bytes)&&v.bytes>0&&/^[0-9a-f]{40}$/.test(v.blob))&&a.parts.reduce((s,v)=>s+v.bytes,0)===a.bytes,"additional_pin");
  const ng=Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.filter(n=>next.includes(n))]));req(ng.null.length===2&&ng["sharedassets0.assets"].length===10&&ng["sharedassets9.assets"].length===1,"next_group");
  return {groups,verified_scene_bytes:bytes,known_schema_fields:known,next:{status:"PLANNED_ONLY_NO_NEW_EXPORT",levels:next,groups:ng,prior_run:46829206776,base_providers:34,base_bytes:b,additional_provider:"sharedassets0.assets",additional_bytes:a.bytes,additional_parts:3,planned_providers:35,planned_bytes:b+a.bytes,planned_fields:247,planned_null_sun:13,planned_null_skybox:2,planned_typed_material:11,full_scene_provider_closure_proven:false,actual_export:false,actual_fields_equal:0,actual_material_identity_verified:false,unity:false,device:false,XAPK:false},remaining_later:levels.filter(n=>!next.includes(n)),early_outside_scope:[0,1,2,3,4,5]};
}
function controls(d){const cases=[
["missing_scene",x=>delete x[0].scenes["7"]],["completed_scene",x=>x[0].scenes["24"]=x[0].scenes["7"]],["unknown_field",x=>x[0].scenes["7"].fields.m_Fog="schema_unknown"],["missing_field",x=>delete x[0].scenes["7"].fields.m_Fog],["unknown_provider",x=>x[0].scenes["9"].skybox.provider="sharedassets1.assets"],["null_with_provider",x=>x[0].scenes["7"].skybox.provider="sharedassets0.assets"],["aggregate_drift",x=>x[0].known_fields--],["no_rehash",x=>x[0].scenes["9"].source_unchanged=false],["false_promotion",x=>x[0].external_material_identity_verified=true],["historical_drift",x=>x[2].actual_report.scenes["9"].bytes++],["catalog_drift",x=>x[3].providers["sharedassets9.assets"].bytes++],["prior_export_false",x=>x[5].official_export.actual_export_completed=false],["missing_base",x=>delete x[4]["sharedassets9.assets"]],["part_drift",x=>x[3].providers["sharedassets0.assets"].parts[2].bytes++],["nonnull_sun",x=>x[0].scenes["7"].sun="nonnull"]];
return cases.map(([name,mutate])=>{const x=JSON.parse(JSON.stringify(d));mutate(x);let reject=false;try{audit(...x)}catch{reject=true}if(!reject)throw Error("control_accepted_"+name);return name})}
const paths=["clients/GT/sessions/20261202-render-settings-source-census/observed-46853716157.json","tools/gt_remaining_scene_lighting/pins.json","clients/GT/sessions/20261128-remaining-scene-lighting/evidence.json","tools/gt_skybox_exact_provider/provider-catalog.json","tools/gt_light_thirteen_scene_export/audit.py","clients/GT/sessions/20261202-light-thirteen-scene-export/actual-46829206776.json"];
const pins=["28fdbbab204c72717f22628b8332621f076609d1","5113b42905333c70e7ba2c1aa2cdfc4b0f7f39c1","80fef1b1eca80a7436aee268e2e8435c83e4b380","41bc2f997dc5c90ddfa43053c82915c5ad7cde7e","7df5fc31d1fc8d4331b69e6274a9cba00114a612","8188b16a607d13553e10fd17ea179a08cfd69262"];
const raws=paths.map((p,i)=>{const b=readFileSync(p);const h=createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");if(h!==pins[i])throw Error("input_pin_"+i);return b.toString("utf8");});
const base=JSON.parse(raws[4].match(/^PINS=(\{[\s\S]*?\})\nHISTORY=/m)[1]);
const data=[JSON.parse(raws[0]),JSON.parse(raws[1]),JSON.parse(raws[2]),JSON.parse(raws[3]),base,JSON.parse(raws[5])];
console.log(JSON.stringify({result:audit(...data),negative_controls:controls(data)},null,2));
