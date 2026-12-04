// Proposed private handoff identity model; synthetic records only, not actual GT Python, Unity or original data.
function selectRepairedCohort(before,after,privateRepairs) {
  // Authored-only model of a proposed handoff contract. No production admission.
  const need=(ok,code)=>{if(!ok)throw Error(code)};
  const hash=s=>typeof s==="string"&&/^[0-9a-f]{64}$/.test(s);
  const ptr=x=>Array.isArray(x)&&x.length===3&&x[0]===18700000&&typeof x[1]==="string"&&/^[0-9a-f]{32}$/.test(x[1])&&(x[2]===2||x[2]===3);
  const key=x=>JSON.stringify(x);
  need(Array.isArray(before)&&Array.isArray(after)&&Array.isArray(privateRepairs),"schema");
  const B=new Map(before.map(x=>[key(x.ptr),x])),A=new Map(after.map(x=>[key(x.ptr),x]));
  need(B.size===before.length&&A.size===after.length&&B.size===A.size&&[...B.keys()].every(k=>A.has(k)),"typed_population");
  const rejected=before.filter(x=>x.reason!==null);
  need(after.every(x=>x.reason===null),"remaining_rejection");
  need(rejected.length===9&&privateRepairs.length===9,"repair_population");
  const R=new Map(privateRepairs.map(x=>[key(x.ptr),x]));
  need(R.size===9&&rejected.every(x=>R.has(key(x.ptr))),"repair_identity");
  const paths=new Set(),src=new Set(),tot={slots:0,layers:0,mips:0,bytes:0};
  for(const b of rejected){
    const k=key(b.ptr),a=A.get(k),r=R.get(k);
    need(ptr(b.ptr)&&b.reason==="target_type_rejected"&&b.sourceClass===187&&b.sourceKey===r.sourceKey&&typeof r.sourceKey==="string"&&!src.has(r.sourceKey),"source_identity");
    need(b.metaPath===r.metaPath&&a.metaPath===r.metaPath&&typeof r.metaPath==="string"&&!paths.has(r.metaPath)&&hash(b.metaSha)&&hash(a.metaSha)&&b.metaSha!==a.metaSha&&r.beforeMetaSha===b.metaSha&&r.afterMetaSha===a.metaSha,"meta_commitment");
    need(hash(b.pngSha)&&b.pngSha===a.pngSha&&r.pngSha===b.pngSha&&JSON.stringify(b.slots)===JSON.stringify(a.slots)&&Number.isSafeInteger(b.slots)&&b.slots>0,"unchanged_resource");
    need(["layers","mips","bytes"].every(q=>Number.isSafeInteger(r[q])&&r[q]>0)&&r.slots===b.slots,"extent");
    paths.add(r.metaPath);src.add(r.sourceKey);for(const q of Object.keys(tot))tot[q]+=r[q];
  }
  for(const b of before.filter(x=>x.reason===null)){const a=A.get(key(b.ptr));need(b.metaSha===a.metaSha&&b.pngSha===a.pngSha&&b.slots===a.slots,"unselected_drift")}
  need(tot.slots===28&&tot.layers===52&&tot.mips===572&&tot.bytes===72702656,"repair_totals");
  return {selected:R.size,excluded_already_valid:before.filter(x=>x.reason===null&&x.ptr[0]===18700000).length,totals:tot};
}
function fixture(extra=true){
  const b=[],a=[],r=[];for(let n=0;n<9;n++){const id=n.toString(16),p=[18700000,id.repeat(32),3],slots=n===8?4:3,layers=n===8?4:6,mips=layers*11,bytes=n===8?2702656:8750000,base={ptr:p,sourceKey:"authored"+n,sourceClass:187,metaPath:"Assets/a"+n+".png.meta",pngSha:"a".repeat(64),slots};b.push({...base,metaSha:"b".repeat(64),reason:"target_type_rejected"});a.push({...base,metaSha:"c".repeat(64),reason:null});r.push({ptr:p,sourceKey:base.sourceKey,metaPath:base.metaPath,pngSha:base.pngSha,beforeMetaSha:b[n].metaSha,afterMetaSha:a[n].metaSha,slots,layers,mips,bytes});}
  if(extra){const x={ptr:[18700000,"f".repeat(32),3],sourceClass:187,sourceKey:"already_valid",metaPath:"Assets/extra.png.meta",metaSha:"d".repeat(64),pngSha:"e".repeat(64),slots:1,reason:null};b.push(x);a.push({...x})}
  return {before:b,after:a,repairs:r};
}
function controls(){
 const tests=[["exact_nine",false,null,null],["extra_valid_array",true,null,null],["missing_repair",true,x=>x.repairs.pop(),"repair_population"],["duplicate_repair",true,x=>x.repairs[8]=x.repairs[0],"repair_identity"],["swap_valid_target",true,x=>x.repairs[8].ptr=x.before[9].ptr,"repair_identity"],["different_source_key",true,x=>x.repairs[0].sourceKey="unknown","source_identity"],["duplicate_source_key",true,x=>{x.before[1].sourceKey=x.repairs[0].sourceKey;x.repairs[1].sourceKey=x.repairs[0].sourceKey},"source_identity"],["bad_meta_commitment",true,x=>x.repairs[0].afterMetaSha="f".repeat(64),"meta_commitment"],["unselected_meta_changed",true,x=>x.after[9].metaSha="f".repeat(64),"unselected_drift"],["png_drift",true,x=>x.after[0].pngSha="f".repeat(64),"unchanged_resource"],["consumer_drift",true,x=>x.after[0].slots++,"unchanged_resource"],["remaining_reject",true,x=>x.after[0].reason="target_type_rejected","remaining_rejection"],["typed_target_removed",true,x=>x.after.pop(),"typed_population"],["wrong_total",true,x=>x.repairs[0].bytes++,"repair_totals"],["untyped_extent",true,x=>x.repairs[0].mips="66","extent"]];
 const results=tests.map(([name,extra,mutate,want])=>{const f=fixture(extra);if(mutate)mutate(f);let got=null,result=null;try{result=selectRepairedCohort(f.before,f.after,f.repairs)}catch(e){got=e.message}return {name,pass:got===want,got,result,expected:want}});
 if(!results.every(r=>r.pass))throw Error(JSON.stringify(results));
 return {tests:results.length,passed:results.length,legacy_all_array_selection:{without_extra:fixture(false).after.filter(x=>x.ptr[0]===18700000).length,with_extra:fixture(true).after.filter(x=>x.ptr[0]===18700000).length},results};
}
export {selectRepairedCohort,controls};
if(process.argv.includes('--selftest'))console.log(JSON.stringify(controls()));
