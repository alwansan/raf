// Independent lab-only partial aggregate checks. Never admit full runtime.
function auditPartialRuntime(o, originalMips) {
  const rejected=[];
  const need=(v,k)=>{if(!v)rejected.push(k)};
  const n=(v,max)=>Number.isSafeInteger(v)&&v>=0&&v<=max;
  need(o?.observations_are_admission===false,"admission_flag");
  if(o?.receipt_commitment_exact!==true){
    need(o?.receipt_commitment_exact===false&&Object.keys(o||{}).every(k=>["receipt_commitment_exact","observations_are_admission"].includes(k)),"uncommitted_payload");
    return {status:rejected.length?"INVALID_PARTIAL_AGGREGATE":"NO_COMMITTED_PARTIAL_EVIDENCE",rejected,full_runtime_admitted:false};
  }
  const validMips=Array.isArray(originalMips)&&originalMips.length===12&&originalMips.every(v=>n(v,32)&&v>0)&&originalMips.reduce((a,b)=>a+b,0)===134;
  need(validMips,"mip_population");
  if(!validMips)return {status:"INVALID_PARTIAL_AGGREGATE",rejected,full_runtime_admitted:false};
  const sums=(g,limits,maxPoints,name)=>{
    if(!g||!Array.isArray(g.rows)||g.rows.length>limits.length){rejected.push(name+"_rows");return}
    const total={rows_observed:g.rows.length,identity_exact:0,levels_exact:0,points_compared:0,mismatch_channels:0,rows_complete_exact:0,invalid_levels:0};
    for(let i=0;i<g.rows.length;i++){
      const r=g.rows[i],m=limits[i],k=name+"_row_"+i;
      if(!r||r.ordinal!==i||typeof r.identity_exact!=="boolean"||typeof r.complete_exact!=="boolean"||!n(r.levels_observed,m)||!n(r.levels_exact,m)||!n(r.invalid_levels,m)||!n(r.points_compared,maxPoints)||!n(r.mismatch_channels,4*maxPoints)){rejected.push(k+"_schema");return}
      const compared=r.levels_observed-r.invalid_levels;
      need(compared>=0&&r.levels_exact<=compared&&r.points_compared>=compared&&r.points_compared<=64*compared&&r.mismatch_channels<=4*r.points_compared,k+"_bounds");
      need(r.identity_exact||(!r.complete_exact&&r.levels_observed===0&&r.points_compared===0&&r.levels_exact===0&&r.invalid_levels===0&&r.mismatch_channels===0),k+"_identity");
      need(r.complete_exact===(r.identity_exact&&r.levels_exact===m&&r.invalid_levels===0&&r.mismatch_channels===0),k+"_completion");
      need(r.mismatch_channels!==0||r.levels_exact===compared,k+"_zero_mismatch");
      if(r.mismatch_channels>0)need(r.levels_exact<compared,k+"_mismatch");
      total.identity_exact+=Number(r.identity_exact);
      total.rows_complete_exact+=Number(r.complete_exact);
      for(const x of ["levels_exact","points_compared","mismatch_channels","invalid_levels"])total[x]+=r[x];
    }
    for(const k of Object.keys(total))need(g[k]===total[k],name+"_sum_"+k);
    need(total.points_compared<=maxPoints,name+"_point_budget");
  };
  sums(o.calibration,[4,4],170,"calibration");
  sums(o.textures,originalMips,6524,"textures");
  const m=o.materials;
  if(!m||!Array.isArray(m.rows)||m.rows.length>5){rejected.push("material_rows")}
  else {
    need(m.rows.every((r,i)=>r?.ordinal===i&&typeof r.complete_exact==="boolean"),"material_ordinals");
    const exact=m.rows.filter(r=>r?.complete_exact===true).length;
    need(m.rows_observed===m.rows.length&&m.rows_exact===exact&&n(m.runtime_edges_exact,29),"material_counts");
    need(exact!==0||m.runtime_edges_exact===0,"material_empty");
    need(exact!==5||m.runtime_edges_exact===29,"material_complete");
  }
  return {status:rejected.length?"INVALID_PARTIAL_AGGREGATE":"CONSISTENT_PARTIAL_AGGREGATE_ONLY",rejected,full_runtime_admitted:false,private_samples_recomputed:false};
}

function selfTest(){
  const m=[11,11,11,12,12,11,11,11,11,11,11,11];
  const empty=()=>({rows_observed:0,identity_exact:0,levels_exact:0,points_compared:0,mismatch_channels:0,rows_complete_exact:0,invalid_levels:0,rows:[]});
  const fixture=()=>({receipt_commitment_exact:true,observations_are_admission:false,calibration:empty(),textures:{rows_observed:1,identity_exact:1,levels_exact:1,points_compared:16,mismatch_channels:0,rows_complete_exact:0,invalid_levels:0,rows:[{ordinal:0,identity_exact:true,levels_observed:1,levels_exact:1,points_compared:16,mismatch_channels:0,invalid_levels:0,complete_exact:false}]},materials:{rows_observed:0,rows_exact:0,runtime_edges_exact:0,rows:[]}});
  let tests=0;const assert=v=>{if(!v)throw Error("control "+(tests+1));tests++};
  assert(auditPartialRuntime(fixture(),m).status==="CONSISTENT_PARTIAL_AGGREGATE_ONLY");
  assert(auditPartialRuntime({receipt_commitment_exact:false,observations_are_admission:false},m).status==="NO_COMMITTED_PARTIAL_EVIDENCE");
  assert(auditPartialRuntime({receipt_commitment_exact:false,observations_are_admission:false,textures:empty()},m).status==="INVALID_PARTIAL_AGGREGATE");
  for(const mutate of [x=>x.observations_are_admission=true,x=>x.textures.points_compared++,x=>x.textures.rows[0].ordinal=2,x=>x.textures.rows[0].identity_exact=false,x=>x.textures.rows[0].complete_exact=true,x=>x.textures.rows[0].invalid_levels=2,x=>x.textures.rows[0].mismatch_channels=65,x=>x.textures.rows[0].points_compared=65,x=>x.textures.rows[0].levels_exact=0,x=>x.materials.runtime_edges_exact=1,x=>x.materials.rows_exact=1,x=>x.textures.rows[0].points_compared=NaN]){
    const x=fixture();mutate(x);assert(auditPartialRuntime(x,m).status==="INVALID_PARTIAL_AGGREGATE");
  }
  assert(auditPartialRuntime(fixture(),m.slice(1)).status==="INVALID_PARTIAL_AGGREGATE");
  return {tests,status:"PASS_AUTHORED_PARTIAL_AGGREGATE_CONTROLS",actual_guest_data:false};
}

export {auditPartialRuntime,selfTest};
