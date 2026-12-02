// Reconcile retained receipts only; no original assets or new execution.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
const pins=[
  [
    "source",
    "clients/GT/sessions/20261128-original-light-hierarchy/evidence.json",
    "7da181590265b2fef0401c41f45cb75ef61deeb1",
    46091060299
  ],
  [
    "source",
    "clients/GT/sessions/20261202-next-light-hierarchy/actual-46817824183.json",
    "503eefb09c049bd11cdf382e24063deefa9da25c",
    46817824183
  ],
  [
    "source",
    "clients/GT/sessions/20261202-final-light-hierarchy/actual-46819000207.json",
    "94ce95dfbae8951d128ca3cd6d93db15b854a3e6",
    46819000207
  ],
  [
    "source",
    "clients/GT/sessions/20261202-early-light-hierarchy/actual-46820114597.json",
    "cfd7b7d15d9709361bd0f1e6c1bb6aae371b2cdb",
    46820114597
  ],
  [
    "extended",
    "clients/GT/sessions/20261128-original-light-hierarchy/actual-46404199871.json",
    "0ca39cc6622a58c5a193353bb3c05284d784bc43",
    46404199871
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-extended-export/actual-46836066982.json",
    "ebe21a7a14c0f576de390a77d6368de0f8944b9b",
    46836066982
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-level34-extended-export/actual-46837545696.json",
    "b906a13d72b5b414549b279cdde793125991ab3f",
    46837545696
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-thirteen-scene-extended-export/actual-46839007045.json",
    "11a55a07eecad23d111bb0eb36065f9e9277a7da",
    46839007045
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-early-scene-extended-export/actual-46840527518.json",
    "fc97bb65099dbcd4f30d0fe857afe803fa3616cb",
    46840527518
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-level6-extended-export/actual-46842073351.json",
    "be34e67ce6e70dca2cfbb642cabae3486115ef22",
    46842073351
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-level24-extended-export/actual-46845469227.json",
    "fc1845aae2a0e0887d2979bc89ff430d20b48e84",
    46845469227
  ],
  [
    "extended",
    "clients/GT/sessions/20261202-light-level38-extended-export/actual-46846875632.json",
    "67b9e6eebf07217fcdc32166f9ac7a14296a1a96",
    46846875632
  ]
];
const fieldNames=["bounce_intensity","color_temperature","cookie_size","culling_mask","inner_spot_angle","lightmap_bake_type","render_mode","shadow_bias","shadow_custom_resolution","shadow_near_plane","shadow_normal_bias","shadow_resolution","shadow_strength","shadow_type","spot_angle","use_color_temperature"];
const sourceCommit="15964ea8f246b6e076ce26b60931ee2e1a9a2385";
function require(x,msg){if(!x)throw Error(msg)}
function int(x){return Number.isSafeInteger(x)&&x>=0}
function sum(o){return Object.values(o).reduce((a,b)=>a+b,0)}
function canonical(x){return JSON.stringify(x,(_k,v)=>v&&typeof v==="object"&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v)}
function add(a,b){for(const [k,v] of Object.entries(b))a[k]=(a[k]??0)+v}
function keys(x,k){return canonical(Object.keys(x).sort())===canonical([...k].sort())}
function shadow(o){require(o&&Object.entries(o).every(([k,v])=>["0","1","2"].includes(k)&&int(v)),"shadow_schema");return sum(o)}
function stat(s,n,active){
 require(int(n)&&n>0&&int(active)&&active<=n,"counts");
 require(keys(s.fields,fieldNames)&&Object.values(s.fields).every(v=>keys(v,["equal"])&&v.equal===n),"field_population");
 require(s.required_source_export_equal===n*10&&s.required_source_export_expected===n*10&&s.optional_source_export_equal===n*6&&s.optional_source_export_unknown===0&&s.all_source_export_drift===0,"field_parity");
 require(keys(s.cookie_pointer_observations,["equal_null"])&&s.cookie_pointer_observations.equal_null===n,"cookie_parity");
 require(shadow(s.source_shadow_type_population)===n&&shadow(s.active_source_shadow_type_population)===active&&Object.entries(s.active_source_shadow_type_population).every(([k,v])=>v<=(s.source_shadow_type_population[k]??0)),"shadow_partition");
}
function audit(rows){
 require(rows.length===pins.length,"receipt_population");
 const src={},ext={},tot={},act={};let editor=0;
 for(let i=0;i<rows.length;i++){
  const [kind,path,blob,run]=pins[i],r=rows[i];
  require(r&&r.run===run,"run_identity");
  if(kind==="source"){
   const report=r.official_aggregate??r.actual_report;
   require(report&&report.levels,"source_report");
   for(const [k,v] of Object.entries(report.levels)){
    const c=v.counts,n=c.light_headers,active=c.serialized_light_and_hierarchy_active??0,inactive=c.serialized_light_and_hierarchy_inactive??0;
    require(/^(0|[1-9][0-9]?)$/.test(k)&&Number(k)<40&&!src[k]&&v.source_verified===true&&int(n)&&n>0&&int(active)&&int(inactive)&&active+inactive===n,"source_scene_partition");
    src[k]={lights:n,active,inactive};
   }
  }else{
   const legacy=run===46404199871;let levels,global;
   if(legacy){
    require(r.status==="PASS_LEVEL30_EXTENDED_LIGHT_SETTINGS"&&r.Unity_import_verified===true&&r.device_pixels_proven===false&&r.original_game_runtime_verified===false&&r.XAPK===false&&r.actual_source_backed_light_components===107&&r.actual_extended_field_observations===1712&&r.actual_required_editor_equal===1070&&r.actual_required_editor_expected===1070&&r.actual_editor_drift===0&&r.optional_editor_unknown===0,"legacy_editor_scope");
    require(keys(r.editor_fields,fieldNames)&&Object.values(r.editor_fields).every(v=>v.source_equal===107&&v.export_equal===107)&&r.editor_cookie_pointer_observations.source_export_editor_null_equal===107,"legacy_editor_parity");
    levels={level30:r.source_export};global=r.source_export;editor=107;
   }else{
    const e=r.official_extended;
    require(e&&r.status===e.status&&/^PASS_.*EXTENDED_LIGHT_REQUIRED_SOURCE_EXPORT$/.test(e.status)&&e.source_commit===sourceCommit&&e.source_export_mapping_proven===true&&e.source_unchanged===true&&e.Unity_import_verified===false&&e.Android_device===false&&e.XAPK===false&&e.actual_shadow_pixels_verified===false&&e.full_scene_provider_closure_proven===false&&e.original_identifiers_or_values_exported===false&&e.nonnull_cookie_identity_verified===false,"export_scope");
    require(r.official_source.source_commit===sourceCommit&&r.official_export.actual_export_completed===true&&r.official_export.exit_code===0&&r.official_export.private_trace_files_present===3,"export_receipt");
    levels=e.levels;global=e.extended;
    require(Object.keys(levels).length===1?e.single_scene_guid===true:e.distinct_scene_guids===true,"scene_guid");
   }
   let groupN=0,groupA=0,groupSh={},groupAct={};
   for(const [key,s] of Object.entries(levels)){
    const m=/^level(0|[1-9][0-9]?)$/.exec(key);require(m&&src[m[1]]&&!ext[m[1]],"duplicate_or_unexpected_scene");
    const k=m[1],{lights:n,active}=src[k];stat(s,n,active);
    ext[k]={...src[k],shadow_types:s.source_shadow_type_population,active_shadow_types:s.active_source_shadow_type_population,extended_editor_verified:legacy,receipt_run:run};
    groupN+=n;groupA+=active;add(groupSh,s.source_shadow_type_population);add(groupAct,s.active_source_shadow_type_population);
   }
   stat(global,groupN,groupA);require(canonical(global.source_shadow_type_population)===canonical(groupSh)&&canonical(global.active_source_shadow_type_population)===canonical(groupAct),"cohort_shadow_totals");
   if(!legacy)require(r.official_extended.lights===groupN&&r.official_extended.extended_field_observations===groupN*16&&r.official_extended.required_field_observations===groupN*10&&r.official_extended.optional_field_observations===groupN*6,"cohort_field_totals");
   add(tot,groupSh);add(act,groupAct);
  }
 }
 require(keys(ext,Object.keys(src))&&Object.keys(ext).length===22,"scene_coverage");
 const n=Object.values(ext).reduce((t,s)=>t+s.lights,0),active=Object.values(ext).reduce((t,s)=>t+s.active,0);
 require(n===199&&active===178&&editor===107,"historical_totals");
 return {status:"PASS_HISTORICAL_LIGHT_RECEIPT_PARTITION",source_commit:sourceCommit,light_bearing_scene_count:22,source_export_lights:n,required_equal:n*10,optional_equal:n*6,scalar_equal:n*16,null_cookie_equal:n,serialized_active:active,serialized_inactive:n-active,shadow_type_population:tot,active_shadow_type_population:act,serialized_active_nonzero_shadow_type:(act["1"]??0)+(act["2"]??0),historical_extended_editor_lights:editor,extended_editor_remaining:n-editor,levels:ext,full_scene_provider_closure_proven:false,original_game_runtime_verified:false,actual_shadow_pixels_for_this_population_verified:false,Android_device:false,XAPK:false};
}
function controls(rows){
 const mutations=[
  ["missing_receipt",x=>x.pop()],
  ["wrong_run",x=>x[0].run=0],
  ["source_duplicate_scene",x=>x[1].official_aggregate.levels["30"]=x[0].actual_report.levels["30"]],
  ["source_activity_contradiction",x=>x[0].actual_report.levels["30"].counts.serialized_light_and_hierarchy_active=107],
  ["missing_scene",x=>delete x[5].official_extended.levels.level36],
  ["duplicate_scene",x=>x[6].official_extended.levels.level35=x[5].official_extended.levels.level35],
  ["field_drift",x=>x[7].official_extended.levels.level10.fields.shadow_bias={drift:1}],
  ["unknown_cookie",x=>x[8].official_extended.levels.level0.cookie_pointer_observations={unknown:1}],
  ["incorrect_active_shadow",x=>x[9].official_extended.levels.level6.active_source_shadow_type_population={"2":7}],
  ["false_device",x=>x[10].official_extended.Android_device=true],
  ["false_editor",x=>x[11].official_extended.Unity_import_verified=true],
  ["wrong_source_commit",x=>x[11].official_extended.source_commit="wrong"],
  ["legacy_optional_unknown",x=>x[4].optional_editor_unknown=1],
  ["global_partition_drift",x=>x[5].official_extended.extended.source_shadow_type_population={"0":49}]];
 let passed=[];for(const [name,mutate] of mutations){const copy=JSON.parse(JSON.stringify(rows));mutate(copy);let rejected=false;try{audit(copy)}catch{rejected=true}require(rejected,"negative_control_"+name);passed.push(name)}return passed
}
const root=resolve(process.argv[2]||'.');
const rows=pins.map(([,path,sha])=>{const b=readFileSync(resolve(root,path));require(createHash('sha1').update(Buffer.from('blob '+b.length+String.fromCharCode(0))).update(b).digest('hex')===sha,'blob_pin');return JSON.parse(b.toString('utf8'))});
console.log(JSON.stringify({report:audit(rows),negative_controls:controls(rows)},null,2));
