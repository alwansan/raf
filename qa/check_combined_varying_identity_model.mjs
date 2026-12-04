// Source-free authored model of dense independent interface allocation.
// Related producer blobs: 97c3f1134d7c1058a4799e4947ed20a0e4c347dc, 33d08da56c3e11fb18f4ce511e8bfc17279edf67, cfcfb698e0d5aca84dc622cd2d29b66ac2b767a4.
function varyingLocationBoundary(){
  // Authored model of dense independent stage location assignment.
  // It is not an assertion about a particular compiler's actual output.
  const N=8, types=["vec4","vec2","uint"];
  const regs=Array.from({length:N},(_,i)=>i);
  const subsets=Array.from({length:1<<N},(_,m)=>regs.filter(r=>m&(1<<r)));
  const locationMap=(ids,typ,dense)=>Object.fromEntries(ids.map((id,i)=>[dense?i:id,{identity:id,type:typ(id)}]));
  const gate=(v,f)=>Object.keys(f).every(k=>v[k]?.type===f[k].type);
  const exact=(v,f)=>Object.keys(f).every(k=>v[k]?.type===f[k].type&&v[k]?.identity===f[k].identity);
  const hist={cases:0,pinned_accepted:0,dense_gate_accepted:0,dense_gate_rejected:0,dense_identity_correct:0,dense_false_positive:0,uniform_type_false_positive:0,mixed_type_false_positive:0};
  for(const vs of subsets)for(const fs of subsets){
    if(!fs.every(id=>vs.includes(id)))continue;
    for(let scheme=0;scheme<4;scheme++){
      const typ=id=>scheme===0?"vec4":types[(id*scheme+Math.floor(id/3))%types.length];
      const vp=locationMap(vs,typ,false),fp=locationMap(fs,typ,false);
      const vd=locationMap(vs,typ,true),fd=locationMap(fs,typ,true);
      const p=gate(vp,fp),g=gate(vd,fd),e=exact(vd,fd);
      if(!p||!exact(vp,fp)||e&&!g)throw Error("invalid model");
      // Independent semantic identity condition for densely packed interfaces.
      const expected=fs.every((id,i)=>vs[i]===id);
      if(e!==expected)throw Error("identity oracle mismatch");
      hist.cases++;hist.pinned_accepted+=Number(p);hist.dense_gate_accepted+=Number(g);
      hist.dense_gate_rejected+=Number(!g);hist.dense_identity_correct+=Number(e);
      hist.dense_false_positive+=Number(g&&!e);
      if(g&&!e)hist[scheme===0?"uniform_type_false_positive":"mixed_type_false_positive"]++;
    }
  }
  const vs=[0,2,5],fs=[2,5],same=()=> "vec4",mixed=id=>id===0?"vec2":"vec4";
  const examples=[{name:"type_compatible_wrong_semantic",v:locationMap(vs,same,true),f:locationMap(fs,same,true)},{name:"type_mismatch_after_compaction",v:locationMap(vs,mixed,true),f:locationMap(fs,mixed,true)}].map(x=>({...x,type_gate:gate(x.v,x.f),exact_identity:exact(x.v,x.f)}));
  if(!examples[0].type_gate||examples[0].exact_identity||examples[1].type_gate||examples[1].exact_identity)throw Error("examples");
  if(hist.cases!==4*3**N||hist.dense_false_positive!==hist.dense_gate_accepted-hist.dense_identity_correct||hist.dense_gate_rejected+hist.dense_gate_accepted!==hist.cases)throw Error("partition");
  return {...hist,examples,model_only:true,real_compiler:false,original_shader:false,scope:"Independent authored dense allocation model; not the observed compiler allocation rule. Location/type-only checks can accept same-type but wrong original semantics. Pin or independently join each original varying identity, component mask, type and interpolation before accepting a combined route."};
}
console.log(JSON.stringify(varyingLocationBoundary(),null,2));
