// Verify official source-free logs, not original managed data. Separately authenticate official run/job/head and workflow source.
import {readFileSync} from 'node:fs';
export function audit(cfg,guard,sha,expected=20){
  const need=(x,m)=>{if(!x)throw Error(m)};
  const rows=x=>x.split(/\r?\n/).filter(l=>/^\d{4}-\d\d-\d\dT\S+Z /.test(l)).map(l=>l.slice(l.indexOf(" ")+1));
  const c=rows(cfg),g=rows(guard);
  function exact(ls,x){need(ls.filter(v=>v===x).length===1,"exact marker "+x)}
  need(typeof sha==="string"&&/^[a-f0-9]{40}$/.test(sha)&&[20,26].includes(expected),"scope");
  exact(c,sha);exact(g,sha);exact(c,"Build succeeded.");exact(c,"    0 Warning(s)");exact(c,"    0 Error(s)");
  exact(c,"GT_GRADIENT_CONSUMER_IL_SELFTEST_PASS=8");exact(c,"GT_GRADIENT_CONSUMER_OPERAND_SELFTEST_PASS=16");exact(c,"GT_GRADIENT_CFG_SOURCE_FREE_SELFTEST_PASS="+expected);exact(c,"GT_GRADIENT_CONSUMER_IL_INCONCLUSIVE");exact(c,"GT_GRADIENT_CFG_PRIVATE_SOURCE_ABSENT=true");
  need(c.indexOf("GT_GRADIENT_CONSUMER_IL_INCONCLUSIVE")>c.indexOf("GT_GRADIENT_CFG_SOURCE_FREE_SELFTEST_PASS="+expected)&&c.indexOf("GT_GRADIENT_CFG_PRIVATE_SOURCE_ABSENT=true")>c.indexOf("GT_GRADIENT_CONSUMER_IL_INCONCLUSIVE"),"gate order");
  need(c.filter(x=>/^GT_GRADIENT_CFG_SOURCE_FREE_SELFTEST_PASS=/.test(x)).length===1,"unique cfg");
  const marks=g.filter(x=>x.startsWith("GT_RESTORATION_PLAN_CHECK "));need(marks.length===1,"plan marker");
  const p=JSON.parse(marks[0].slice("GT_RESTORATION_PLAN_CHECK ".length));
  need(g.some(x=>/^Ran 11 tests in /.test(x))&&g.includes("OK"),"guard tests");
  need(p.status==="GT_SOURCE_BACKED_RESTORATION_LEDGER_VALID"&&p.workstreams===12&&p.milestones===6&&p.source_owner_count===82&&p.original_source_sha_pinned===true&&p.native_build_latest_result_unverified===true&&p.device_proof_workstreams===0,"plan guard");
  return {classification:"SOURCE_FREE_CFG_CONTROLS_ONLY",prior_controls:24,cfg_controls:expected,total:24+expected,plan_guard_tests:11,device_proof_workstreams:0,original_operand_census:false,runtime_proof:false};
}
if(process.argv[1]?.endsWith('audit_gt_cfg_source_free.mjs')){try{if(process.argv.length!==6)throw Error('Usage: node qa/evidence/audit_gt_cfg_source_free.mjs CFG.log PLAN.log HEAD_SHA 20|26');console.log(JSON.stringify(audit(readFileSync(process.argv[2],'utf8'),readFileSync(process.argv[3],'utf8'),process.argv[4],Number(process.argv[5])),null,2));}catch(e){console.error(String(e));process.exitCode=1;}}
