// Independent route-image comparison receipt audit; no private source, frames, or runtime route inference.
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function audit(engine,rows,result){
 const masks=Array.from({length:16},(_,i)=>2*i+1);
 const paired=new Set([1,3,5,7,17,19,21,23]);
 const flags=["completed","geometryExact","propertiesExact","finite","repeatExact","noShaderError"];
 const uint=x=>Number.isInteger(x)&&x>=0&&x<=4096;
 const valid=x=>flags.every(k=>x[k]===true);
 const schema=x=>x&&uint(x.covered)&&flags.every(k=>typeof x[k]==="boolean");
 need(schema(engine)&&Array.isArray(rows)&&rows.length<=16,"population");
 let by=new Map();
 for(const r of rows){need(schema(r)&&masks.includes(r.mask)&&!by.has(r.mask)&&uint(r.rgbDiff)&&uint(r.rgbaDiff)&&r.rgbDiff<=r.rgbaDiff,"candidate schema");by.set(r.mask,r)}
 const engineValid=valid(engine)&&engine.covered>0;
 let missing=[],unproved=[],p=[],proj=[],alpha=[],validCount=0;
 for(const m of masks){
  const r=by.get(m);if(!r){missing.push(m);continue}
  if(!engineValid||!valid(r)){unproved.push(m);continue}
  validCount++;
  if(r.covered!==engine.covered)continue;
  if(r.rgbaDiff===0)(paired.has(m)?p:proj).push(m);
  else if(r.rgbDiff===0)alpha.push(m);
 }
 const complete=engineValid&&missing.length===0&&unproved.length===0&&validCount===16;
 const state=!complete?"comparison_unproved":p.length&&proj.length?"mixed_paired_projected_image_match":proj.length?"projected_only_image_match":p.length===1?"unique_paired_image_match":p.length>1?"ambiguous_paired_image_match":"no_exact_rgba_candidate";
 const expected={state,engine_valid:engineValid,valid_candidates:validCount,missing_masks:missing,unproved_masks:unproved,paired_image_matches:p,projected_image_matches:proj,rgb_only_matches:alpha,all_candidate_comparisons_complete:complete,original_runtime_keyword_route_verified:false,original_fragment_identity_proven:false};
 for(const [k,v] of Object.entries(expected))need(JSON.stringify(result[k])===JSON.stringify(v),"receipt "+k);
 return {...expected,uniquePairedOutputMatch:complete&&p.length===1&&!proj.length,actualRuntimeRouteIdentityProved:false};
}

function fixture(){
 const good={completed:true,geometryExact:true,propertiesExact:true,finite:true,repeatExact:true,noShaderError:true,covered:100};
 return {engine:{...good},rows:Array.from({length:16},(_,i)=>({mask:2*i+1,...good,rgbDiff:i===1?0:50,rgbaDiff:i===1?0:50})),result:{state:"unique_paired_image_match",engine_valid:true,valid_candidates:16,missing_masks:[],unproved_masks:[],paired_image_matches:[3],projected_image_matches:[],rgb_only_matches:[],all_candidate_comparisons_complete:true,original_runtime_keyword_route_verified:false,original_fragment_identity_proven:false}};
}

function selfTest(){
 const tests=[];function run(name,mut,accept){const f=fixture();mut(f);try{audit(f.engine,f.rows,f.result);tests.push({name,pass:accept})}catch(e){tests.push({name,pass:!accept,error:accept?e.message:undefined})}}
 run("unique paired output only",()=>{},true);
 run("mixed projected and paired",f=>{f.rows[5].rgbDiff=f.rows[5].rgbaDiff=0;f.result.projected_image_matches=[11];f.result.state="mixed_paired_projected_image_match"},true);
 run("ambiguous paired",f=>{f.rows[0].rgbDiff=f.rows[0].rgbaDiff=0;f.result.paired_image_matches=[1,3];f.result.state="ambiguous_paired_image_match"},true);
 run("projected only",f=>{f.rows[1].rgbDiff=f.rows[1].rgbaDiff=3;f.rows[5].rgbDiff=f.rows[5].rgbaDiff=0;f.result.paired_image_matches=[];f.result.projected_image_matches=[11];f.result.state="projected_only_image_match"},true);
 run("partial unique is unproved",f=>{f.rows.pop();f.result.missing_masks=[31];f.result.valid_candidates=15;f.result.state="comparison_unproved";f.result.all_candidate_comparisons_complete=false},true);
 run("invalid row is unproved",f=>{f.rows[15].repeatExact=false;f.result.unproved_masks=[31];f.result.valid_candidates=15;f.result.state="comparison_unproved";f.result.all_candidate_comparisons_complete=false},true);
 run("alpha-only does not prove RGBA match",f=>{f.rows[1].rgbaDiff=1;f.result.rgb_only_matches=[3];f.result.paired_image_matches=[];f.result.state="no_exact_rgba_candidate"},true);
 run("zero candidate coverage is valid nonmatch",f=>{f.rows[0].covered=0},true);
 run("coverage mismatch excludes image candidate",f=>{f.rows[1].covered=99;f.result.paired_image_matches=[];f.result.state="no_exact_rgba_candidate"},true);
 run("missing candidate hidden",f=>f.rows.pop(),false);
 run("duplicate candidate",f=>f.rows[15].mask=3,false);
 run("invalid RGB RGBA relation",f=>f.rows[1].rgbDiff=1,false);
 run("false route proof",f=>f.result.original_runtime_keyword_route_verified=true,false);
 run("projected mask mislabeled paired",f=>{f.rows[5].rgbDiff=f.rows[5].rgbaDiff=0;f.result.paired_image_matches=[3,11];f.result.state="ambiguous_paired_image_match"},false);
 run("zero engine coverage cannot be admitted",f=>f.engine.covered=0,false);
 run("hidden alpha difference",f=>f.rows[1].rgbaDiff=1,false);
 return tests;
}
const a=process.argv[2];if(a==='--self-test'){const t=selfTest();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}else{try{const q=JSON.parse(readFileSync(a,'utf8'));console.log(JSON.stringify(audit(q.engine,q.rows,q.result),null,2))}catch(e){console.error(e.message);process.exitCode=2;}}
