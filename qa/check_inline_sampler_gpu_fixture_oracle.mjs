// Independent ideal reference and discrimination census for the actual authored inline sampler GPU fixture.
function independentSamplerWitness(){
  const points=[[-.125,.375],[1.125,.625],[.375,-.125],[.625,1.125],[.23,.37],[.61,.71],[.125,.125],[.875,.875]];
  const texel=(x,y,l,m)=>[13+41*x+19*y+29*l+17*m,23+13*x+43*y+31*l+11*m,211-31*x-17*y-23*l-7*m,29+11*x+23*y+41*l+13*m];
  const addr=(p,n,wrap)=>wrap?((p%n)+n)%n:Math.max(0,Math.min(n-1,p));
  function weights(u,n,linear,wrap){
    let weights=Array(n).fill(0);
    if(!linear){weights[addr(Math.floor(u*n),n,wrap)]=1;return weights}
    // Enumerate the full tent support independently of nested Lerp.
    const x=u*n-.5;
    for(let k=Math.floor(x)-1;k<=Math.floor(x)+2;k++){
      let w=Math.max(0,1-Math.abs(x-k));
      weights[addr(k,n,wrap)]+=w;
    }
    return weights;
  }
  function sample(u,v,l,m,linear,wrap){
    const n=4>>m,x=weights(u,n,linear,wrap),y=weights(v,n,linear,wrap),out=[0,0,0,0];
    if(Math.abs(x.reduce((a,b)=>a+b,0)-1)>1e-12||Math.abs(y.reduce((a,b)=>a+b,0)-1)>1e-12)throw Error("weight");
    for(let j=0;j<n;j++)for(let i=0;i<n;i++){
      let t=texel(i,j,l,m);
      if(t.some(v=>v<0||v>255))throw Error("byte extent");
      for(let c=0;c<4;c++)out[c]+=x[i]*y[j]*t[c]/255;
    }
    return out;
  }
  const delta=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
  const rows=[];
  for(let word of [84,85]){
    const linear=word===85;
    let filter=0,wrap=0,slice=0,mip=0,swap=0,flipU=0,flipV=0,minSlice=Infinity,minMip=Infinity,minDiscriminatingFilter=Infinity,minDiscriminatingWrap=Infinity;
    for(let l=0;l<2;l++)for(let m=0;m<2;m++)for(let [u,v] of points){
      const x=sample(u,v,l,m,linear,false);
      const f=delta(x,sample(u,v,l,m,!linear,false)),w=delta(x,sample(u,v,l,m,linear,true)),sl=delta(x,sample(u,v,1-l,m,linear,false)),mp=delta(x,sample(u,v,l,1-m,linear,false));
      if(f>.03){filter++;minDiscriminatingFilter=Math.min(minDiscriminatingFilter,f)}
      if(w>.03){wrap++;minDiscriminatingWrap=Math.min(minDiscriminatingWrap,w)}
      slice+=Number(sl>.03);mip+=Number(mp>.03);minSlice=Math.min(minSlice,sl);minMip=Math.min(minMip,mp);
      swap+=Number(delta(x,sample(v,u,l,m,linear,false))>.03);
      flipU+=Number(delta(x,sample(1-u,v,l,m,linear,false))>.03);
      flipV+=Number(delta(x,sample(u,1-v,l,m,linear,false))>.03);
    }
    if(filter!==16||wrap!==(linear?20:16)||slice!==32||mip!==32)throw Error(JSON.stringify({word,filter,wrap,slice,mip}));
    rows.push({word,samples:32,filter_distinguishing:filter,wrap_distinguishing:wrap,wrong_slice_distinguishing:slice,wrong_integer_mip_distinguishing:mip,xy_swap_distinguishing:swap,u_flip_distinguishing:flipU,v_flip_distinguishing:flipV,min_slice_separation:minSlice,min_mip_separation:minMip,min_filter_separation:minDiscriminatingFilter,min_wrap_separation:minDiscriminatingWrap})
  }
  return {rows,distinct_reference_samples:64,weighted_filter_distinguishing:4*rows.reduce((s,r)=>s+r.filter_distinguishing,0),weighted_wrap_distinguishing:4*rows.reduce((s,r)=>s+r.wrap_distinguishing,0),weighted_wrong_slice_distinguishing:4*rows.reduce((s,r)=>s+r.wrong_slice_distinguishing,0),weighted_wrong_mip_distinguishing:4*rows.reduce((s,r)=>s+r.wrong_integer_mip_distinguishing,0),fixture_reference:"798c77c5a38a78a1d210eb422249ef3b0b7b9073",scope:"Independent ideal CPU tent-weight reconstruction of exact authored GPU fixture. Four weighted copies are two texture defaults and two shader stages, not independent original data. Integer mip only; no fractional LOD, implicit derivatives, anisotropy or original runtime."}
}
console.log(JSON.stringify(independentSamplerWitness(),null,2));
