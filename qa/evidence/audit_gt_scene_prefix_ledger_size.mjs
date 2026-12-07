// Independent aggregate audit and non-writing lexical ledger size diagnostic.
// Usage: node qa/evidence/audit_gt_scene_prefix_ledger_size.mjs GT_LOG GT_PRIOR PLAN_JSON STATE_JSON
import {readFileSync} from 'node:fs';
function need(ok,label){if(!ok)throw Error(label)}

function marker(log,name){const a=log.split("\n").filter(x=>x.includes(name+" {"));need(a.length===1,"marker multiplicity");return JSON.parse(a[0].slice(a[0].indexOf(name+" {")+name.length+1))}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function audit(g,gp){
 need(gp.run===47685677616&&gp.job===146196539278&&gp.head==="a07f7b5136808a79ab23e41e53646426ae4a3b9a"&&gp.conclusion==="success"&&gp.controls_total===521,"prior identity");
 const {prefix_diagnostic:p,...base}=g;need(eq(base,gp.observed),"complete prior replay");
 need(g.owners_examined===82&&g.scene_owners_examined===40&&g.source_unchanged===true&&["XAPK","device","production","complete_reference_coverage","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"scope");
 need(eq(p.prefix_categories,["header_prefix_failed","prefix_no_typed_target","prefix_typed_target"])&&eq(p.declaration_categories,["absent_or_nonunique","unsupported_signature","exact_target_type","other_type"])&&p.partial_prefix_is_not_full_object_proof===true&&p.rows.length===82,"prefix categories");
 let refs=0,direct=0,decl=0,full=0,scenes=0;
 for(let i=0;i<p.rows.length;i++){
  const r=p.rows[i],c=g.generated_candidates.rows[i];need(r.scene_owner===c.scene_owner&&r.prefix_categories.reduce((a,b)=>a+b,0)===c.categories[5]&&r.prefix_declarations.reduce((a,b)=>a+b,0)===r.prefix_direct_fields&&r.full_declarations.reduce((a,b)=>a+b,0)===c.direct_fields,"row partition");
  const active=i===0||i===1;
  need(eq(r.prefix_categories,active?[0,0,1]:[0,0,0])&&r.prefix_fields===(active?[31,32][i]:0)&&r.prefix_bytes===(active?[4744,4972][i]:0)&&r.prefix_references===(active?[4,5][i]:0)&&r.prefix_direct_fields===(active?3:0)&&eq(r.prefix_declarations,active?[0,0,3,0]:[0,0,0,0])&&eq(r.full_declarations,i===41?[0,0,3,0]:[0,0,0,0]),"bounded prefix rows");
  refs+=r.prefix_references;direct+=r.prefix_direct_fields;decl+=r.prefix_declarations[2];full+=r.full_declarations[2];scenes+=r.prefix_categories[2];
 }
 need(refs===9&&direct===6&&decl===6&&full===3&&scenes===2,"totals");
 return {classification:"TWO_SCENE_PREFIX_OBJECTS_NINE_TYPED_POINTERS_SIX_EXACT_DIRECT_DECLARATIONS_NOT_RUNTIME",prefixSceneObjects:scenes,prefixPointerOccurrences:refs,prefixDirectExactDeclared:decl,fullNonSceneDirectExactDeclared:full,totalTypedPointerOccurrences:refs+full};
}

function bytes(s){return encodeURIComponent(s).replace(/%[0-9A-F]{2}/g,"x").length}

function stripJsonWhitespace(s){let out="",inString=false,escaped=false;for(const c of s){if(inString){out+=c;if(escaped)escaped=false;else if(c==="\\")escaped=true;else if(c==='"')inString=false}else if(c==='"'){inString=true;out+=c}else if(!" \r\n\t".includes(c)){out+=c}}need(!inString&&!escaped,"invalid JSON string boundary");return out}

function compactCheck(s){const v=JSON.parse(s),t=stripJsonWhitespace(s),w=JSON.parse(t);need(eq(v,w),"semantic projection");need(Array.isArray(v.ledger_parts)&&v.ledger_parts.length===32,"existing part cap");need(bytes(t)<=262144,"compacted size");return {originalBytes:bytes(s),compactBytes:bytes(t),partCount:v.ledger_parts.length,headroom:262144-bytes(t)}}
const [gl,gp,p,s]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify({prefix:audit(marker(gl,'GT_GRADIENT_PREFIX_CENSUS'),JSON.parse(gp)),plan:compactCheck(p),state:compactCheck(s)}));
