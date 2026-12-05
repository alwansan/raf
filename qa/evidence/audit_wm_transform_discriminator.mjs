// Prepared four-sample Transform discriminator aggregate audit, not raw geometry admission.
// Synthetic fixture uses previously observed population sizes, not actual discriminator values.
import {readFileSync} from "node:fs";
function auditTransform(rows,prior){
 const names=["m_LocalPosition","m_LocalRotation","m_LocalScale"],widths=[3,4,3],kinds=["bit_exact","signed_zero_only","numeric_difference"],scalarKinds=["bit_exact","signed_zero_only","one_ulp","two_to_four_ulp","five_to_sixteen_ulp","over_sixteen_ulp"],rotationKinds=["bit_exact","signed_zero_only","opposite_sign_exact_rotation","normalized_equivalent_rotation","rotation_delta_le_1e-6_rad","rotation_delta_le_1e-4_rad","rotation_delta_gt_1e-4_rad"];
 const sum=o=>Object.values(o).reduce((a,b)=>a+b,0),int=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max,partition=(o,keys,n)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.entries(o).every(([k,v])=>keys.includes(k)&&int(v,n))&&sum(o)===n;
 const obs=prior.sample_observations??[];
 const checks={
  prior:prior.status==="OBSERVED_NEW_SECOND_SHADER_SAMPLE_GRAPH_AND_PAYLOAD"&&prior.sample_payload_and_graph_exact===4&&obs.length===4,
  population:rows.length===4&&obs.length===4&&rows.every((r,i)=>{const o=obs[i];return r.source_depth===r.export_depth&&r.source_depth*3===o.hierarchy_local_vectors_expected&&r.local_vectors_expected===o.hierarchy_local_vectors_expected&&r.local_vectors_bit_exact===o.hierarchy_local_vectors_exact&&r.world_within_existing_tolerance===o.hierarchy_world_within_tolerance&&["depth_exact","active_hierarchy_exact","layer_exact","aligned_comparison_complete"].every(k=>r[k]===true)&&r.ancestor_source_id_trace_verified===false&&r.transform_repair_verified===false;}),
  fields:rows.every(r=>{const d=r.source_depth;return names.every((k,i)=>{const v=r.field_vectors?.[k],s=r.scalar_bit_difference_classes?.[k],w=widths[i];if(!partition(v,kinds,d)||!partition(s,scalarKinds,d*w))return false;const b=v.bit_exact??0,z=v.signed_zero_only??0,m=v.numeric_difference??0,bs=s.bit_exact??0,zs=s.signed_zero_only??0,ns=sum(s)-bs-zs;return bs>=b*w&&bs<=b*w+(z+m)*(w-1)&&zs>=z&&ns>=m&&ns<=m*w;})&&names.reduce((s,k)=>s+(r.field_vectors[k].bit_exact??0),0)===r.local_vectors_bit_exact;}),
  rotations:rows.every(r=>{const c=r.rotation_equivalence_classes,v=r.field_vectors?.m_LocalRotation;return partition(c,rotationKinds,r.source_depth)&&v&&(c.bit_exact??0)===(v.bit_exact??0)&&(c.signed_zero_only??0)===(v.signed_zero_only??0);}),
  matrix:rows.every(r=>int(r.local_matrices_within_existing_tolerance,r.source_depth)&&int(r.prefixes_within_existing_tolerance,r.source_depth)&&(!r.world_within_existing_tolerance||r.prefixes_within_existing_tolerance>=1))
 };
 const admitted=Object.values(checks).every(Boolean);
 return {checks,admitted,sourceLocalBitExact:rows.reduce((n,r)=>n+r.local_vectors_bit_exact,0),sourceLocalExpected:rows.reduce((n,r)=>n+r.local_vectors_expected,0),scope:"anonymous source/export ordinal discriminator; not source ancestor identity or runtime repair"};
}
function fixture(){
 const depths=[7,9,10,10],exact=[16,23,25,26];
 const prior={status:"OBSERVED_NEW_SECOND_SHADER_SAMPLE_GRAPH_AND_PAYLOAD",sample_payload_and_graph_exact:4,sample_observations:depths.map((d,i)=>({hierarchy_local_vectors_expected:d*3,hierarchy_local_vectors_exact:exact[i],hierarchy_world_within_tolerance:true}))};
 const rows=depths.map((d,i)=>{const drift=3*d-exact[i];return {source_depth:d,export_depth:d,local_vectors_expected:3*d,local_vectors_bit_exact:exact[i],world_within_existing_tolerance:true,depth_exact:true,active_hierarchy_exact:true,layer_exact:true,aligned_comparison_complete:true,ancestor_source_id_trace_verified:false,transform_repair_verified:false,field_vectors:{m_LocalPosition:{bit_exact:d-drift,numeric_difference:drift},m_LocalRotation:{bit_exact:d},m_LocalScale:{bit_exact:d}},scalar_bit_difference_classes:{m_LocalPosition:{bit_exact:3*d-drift,one_ulp:drift},m_LocalRotation:{bit_exact:4*d},m_LocalScale:{bit_exact:3*d}},rotation_equivalence_classes:{bit_exact:d},local_matrices_within_existing_tolerance:d,prefixes_within_existing_tolerance:d}});
 return {rows,prior};
}
function selfTest(){
 const x=fixture();const checks=[auditTransform(x.rows,x.prior).admitted];
 const bad=[x=>x.rows[0].transform_repair_verified=true,x=>x.rows[0].ancestor_source_id_trace_verified=true,x=>x.rows[1].local_vectors_bit_exact++,x=>x.rows[2].scalar_bit_difference_classes.m_LocalPosition.one_ulp--,x=>{x.rows[0].scalar_bit_difference_classes.m_LocalPosition={bit_exact:20,one_ulp:1}},x=>x.rows[1].rotation_equivalence_classes.bit_exact--,x=>x.rows[3].prefixes_within_existing_tolerance=0,x=>x.rows[2].active_hierarchy_exact=false];
 for(const f of bad){const y=fixture();f(y);checks.push(!auditTransform(y.rows,y.prior).admitted);}
 const y=fixture();y.rows[0].local_matrices_within_existing_tolerance=0;y.rows[0].prefixes_within_existing_tolerance=1;checks.push(auditTransform(y.rows,y.prior).admitted);
 return {passed:checks.filter(Boolean).length,total:checks.length,ok:checks.every(Boolean)};
}
const [mode,...paths]=process.argv.slice(2);let result;if(mode==="--self-test"&&!paths.length)result=selfTest();else if(mode==="audit"&&paths.length===2)result=auditTransform(...paths.map(p=>JSON.parse(readFileSync(p,"utf8"))));else throw Error("Use --self-test or audit rows.json prior.json");console.log(JSON.stringify(result,null,2));if(!(result.ok??result.admitted))process.exitCode=1;
