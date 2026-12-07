// Independent aggregate-only GT same-export consumer audit. Verify official job/head/artifact metadata separately.
// Usage: node qa/evidence/audit_gt_consumer_export.mjs GT_LOG PRIOR_PREFIX_RECEIPT PRIOR_ASSET_RECEIPT
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function marker(log,n){const a=log.split("\n").filter(x=>x.includes(n+" {"));need(a.length===1,"marker "+n);return JSON.parse(a[0].slice(a[0].indexOf(n+" {")+n.length+1))}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function audit(g,p,prior,asset){
 need(prior.run===47875000879&&prior.job===146824197714&&prior.head==="da614577b73c8a19bee0cb8d236f3957fba42480"&&prior.controls_total===533&&prior.conclusion==="success"&&eq(p,prior.observed),"prior prefix full replay");
 need(asset.run===47683728172&&asset.job===146190442133&&asset.head==="5ad8c10c7efa9f4ac80f5232d7e990f4e55b17ac"&&asset.controls_total===497&&asset.conclusion==="success"&&eq(g.asset_replay,asset.observed)&&eq(g.asset_replay.key_categories,[[2,2,2],[2,2,2],[2,2,2]]),"prior asset exact replay");
 need(g.source_and_export_unchanged===true&&g.prefix_proof_not_full===true&&["unity_import_verified","runtime_reachability_verified","production","device","XAPK"].every(k=>g[k]===false),"scope");
 need(eq(g.object_categories,["trace_absent","trace_ambiguous","trace_not_exportable","tuple_invalid","meta_absent_or_ambiguous","document_unreadable","script_trace_unresolved","script_tuple_mismatch","exact_document_and_script"])&&eq(g.field_categories,["path_absent","pointer_shape","different_target","exact_target"]),"category vocabulary");
 const prefixes=p.prefix_diagnostic.rows.filter(x=>x.prefix_references>0),full=p.generated_candidates.rows.filter(x=>x.typed_references>0);
 need(prefixes.length===2&&full.length===1&&full[0].typed_references===3&&full[0].direct_fields===3&&g.rows.length===5,"population");
 for(let i=0;i<5;i++){let r=g.rows[i];const n=i<2?prefixes[i].prefix_references:1,d=i<2?prefixes[i].prefix_direct_fields:1;need(eq(r,{destination_kind:i<2?1:3,direct_field_categories:[0,0,0,d],field_categories:[0,0,0,n],object_category:8,source_direct_paths:d,source_mode:i<2?"prefix":"full",source_paths:n}),"row "+i)}
 return {classification:"FIVE_EXACT_EXPORTED_CONSUMER_DOCUMENTS_TWELVE_EXACT_POINTER_PATHS_NOT_RUNTIME",objects:5,sceneDocuments:2,assetDocuments:3,pointerPaths:12,directPaths:9,scenePointerPaths:9};
}
const [l,p,a]=process.argv.slice(2).map(x=>readFileSync(x,'utf8'));
console.log(JSON.stringify(audit(marker(l,'GT_GRADIENT_CONSUMER_EXPORT_CENSUS'),marker(l,'GT_GRADIENT_PREFIX_CENSUS'),JSON.parse(p),JSON.parse(a))));
