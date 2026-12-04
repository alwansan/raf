// Independent authored arithmetic checks; source formulas transcribed, not executing C#/Python or original assets.
function auditDxt5nmFormula(){
  // Independent integer oracle for floor((sqrt(n)+255)/2).
  // Models the published source formula, not a GPU or original texture decode.
  const isqrt=n=>{let lo=0,hi=256;while(hi-lo>1){const m=(lo+hi)>>1;if(m*m<=n)lo=m;else hi=m}return lo};
  let exact=0,clamped=0,min=255,max=0;
  for(let a=0;a<256;a++)for(let g=0;g<256;g++){
    const x=2*a-255,y=2*g-255,n=65025-Math.min(x*x+y*y,65025);
    const observed=Math.floor((Math.sqrt(n)+255)/2),oracle=Math.floor((isqrt(n)+255)/2);
    if(observed!==oracle)throw Error("dxt5nm_z_drift");
    if(n===0)clamped++;min=Math.min(min,oracle);max=Math.max(max,oracle);exact++;
  }
  const cases=[[17,0,99,0],[47,128,222,128],[255,255,0,255],[0,127,255,129],[128,200,33,88]];
  const output=cases.map(([r,g,b,a])=>{const n=65025-Math.min((2*a-255)**2+(2*g-255)**2,65025);return [a,g,Math.floor((isqrt(n)+255)/2),r]});
  if(output.some((v,i)=>v[0]!==cases[i][3]||v[1]!==cases[i][1]||v[3]!==cases[i][0]))throw Error("channel_route");
  return {z_pairs_exact:exact,clamped_pairs:clamped,z_min:min,z_max:max,authored_channel_cases:cases.length,authored_channel_cases_exact:output.length};
}
function auditBc3ExtentFormula(){
  // Independent block-ceil oracle vs the actual C# expression, authored sizes only.
  const sizes=[1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129,255,256,257,511,512,513,1023,1024,1025,2048,4096,8192,16384];
  let levels=0,chains=0;
  for(const w of sizes)for(const h of sizes){
    let mw=w,mh=h;
    for(let m=0;;m++){
      const csharp=Math.max(1,Math.floor((Math.max(1,w>>m)+3)/4))*Math.max(1,Math.floor((Math.max(1,h>>m)+3)/4))*16;
      const oracle=Math.ceil(mw/4)*Math.ceil(mh/4)*16;
      if(csharp!==oracle)throw Error("bc3_extent_drift");
      levels++;
      if(mw===1&&mh===1)break;
      mw=Math.max(1,Math.floor(mw/2));mh=Math.max(1,Math.floor(mh/2));
    }
    chains++;
  }
  return {authored_chains:chains,authored_mip_extents_exact:levels};
}
export { auditDxt5nmFormula, auditBc3ExtentFormula };
if(process.argv.includes('--selftest'))console.log(JSON.stringify({normal:auditDxt5nmFormula(),bc3:auditBc3ExtentFormula()}));
