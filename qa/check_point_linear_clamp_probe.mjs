// Source-free mathematical sampler oracle for the two observed state words.
function samplerProbeOracle(){
  const tex=[[13,41,103,197],[29,83,149,239],[67,127,181,211],[17,59,109,251]];
  const n=4,clamp=i=>Math.max(0,Math.min(n-1,i)),repeat=i=>((i%n)+n)%n;
  function sample(u,v,filter,wrap){
    const addr=wrap==="Clamp"?clamp:repeat;
    if(filter==="Point")return tex[addr(Math.floor(v*n))][addr(Math.floor(u*n))]/255;
    const x=u*n-.5,y=v*n-.5,i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j;
    return ((1-a)*(1-b)*tex[addr(j)][addr(i)]+a*(1-b)*tex[addr(j)][addr(i+1)]+(1-a)*b*tex[addr(j+1)][addr(i)]+a*b*tex[addr(j+1)][addr(i+1)])/255;
  }
  // Independent rational integer oracle on eighths of a texel; coordinates in 1/32 units.
  function rational(q,r,linear,wrap){
    const ix=i=>wrap?((i%4)+4)%4:Math.min(Math.max(i,0),3);
    if(!linear)return tex[ix(Math.floor(r/8))][ix(Math.floor(q/8))]*64;
    const x=q-4,y=r-4,i=Math.floor(x/8),j=Math.floor(y/8),a=x-8*i,b=y-8*j;
    return (8-a)*(8-b)*tex[ix(j)][ix(i)]+a*(8-b)*tex[ix(j)][ix(i+1)]+(8-a)*b*tex[ix(j+1)][ix(i)]+a*b*tex[ix(j+1)][ix(i+1)];
  }
  let cases=0,maxError=0;
  for(let q=-16;q<=48;q++)for(let r=-16;r<=48;r++)for(let linear of [false,true])for(let wrap of [false,true]){
    let actual=sample(q/32,r/32,linear?"Linear":"Point",wrap?"Repeat":"Clamp"),expected=rational(q,r,linear,wrap)/(64*255);
    maxError=Math.max(maxError,Math.abs(actual-expected));cases++;
    if(Math.abs(actual-expected)>1e-12)throw Error("oracle");
  }
  // Avoid nearest-sampling tie coordinates and distinguish filtering, wrap,
  // axis swaps and image flips. The four signatures need not differ at every point.
  const pts=[[-7,7],[39,13],[11,-9],[23,41],[7,11],[13,21],[19,27],[27,5]];
  const modes=[["Point","Clamp"],["Linear","Clamp"],["Point","Repeat"],["Linear","Repeat"]];
  const sig=modes.map(([f,w])=>pts.map(([x,y])=>sample(x/32,y/32,f,w)));
  let minModeDistance=Infinity;
  for(let i=0;i<sig.length;i++)for(let j=i+1;j<sig.length;j++)minModeDistance=Math.min(minModeDistance,Math.max(...sig[i].map((x,k)=>Math.abs(x-sig[j][k]))));
  let orientationMin=Infinity;
  for(let [f,w] of modes.slice(0,2)){
    const base=pts.map(([x,y])=>sample(x/32,y/32,f,w));
    for(let transform of [(x,y)=>[y,x],(x,y)=>[32-x,y],(x,y)=>[x,32-y]]){
      const wrong=pts.map(([x,y])=>{const [a,b]=transform(x,y);return sample(a/32,b/32,f,w)});
      orientationMin=Math.min(orientationMin,Math.max(...base.map((x,i)=>Math.abs(x-wrong[i]))));
    }
  }
  if(minModeDistance<=0.05||orientationMin<=0.05)throw Error("insufficient discrimination");
  return {cases,maxError,actual_state_words:{84:{filter:"Point",wrap:"Clamp",comparison:false},85:{filter:"Linear",wrap:"Clamp",comparison:false}},probes:pts.map(([x,y])=>[x/32,y/32]),modeSignatures:modes.map(([filter,wrap],i)=>({filter,wrap,values:sig[i]})),minModeDistance,orientationMin,source_free:true,unity:false,gpu:false,scope:"Ideal normalized-coordinate CPU sampler oracle on one authored mip, not actual Unity inline naming, sampler state, texture upload, GPU interpolation or game parity."};
}
console.log(JSON.stringify(samplerProbeOracle(),null,2));
