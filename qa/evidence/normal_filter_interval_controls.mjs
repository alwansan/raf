// Exact source-free interval model; callers must independently establish footprint, channel and factor bounds.
// No private asset acquisition or runtime/hardware precision claim.
function filterInterval(){
 const Q=65536n,D=255n*Q**3n,need=(x,m)=>{if(!x)throw Error(m)},int=(n,min,max)=>Number.isSafeInteger(n)&&n>=min&&n<=max,clip=(x,a,b)=>Math.max(a,Math.min(b,x));
 // Eight decoded texels: two 2x2 bilinear footprints, in row-major order.
 // Fraction order fx0,fy0,fx1,fy1,lod. No footprint selection, wrap or GPU assumption.
 function valid(t,f,e,byteError){
   need(Array.isArray(t)&&t.length===8&&t.every(p=>Array.isArray(p)&&p.length===4&&p.every(x=>int(x,0,255))),"footprint_rgba8");
   need(Array.isArray(f)&&f.length===5&&f.every(x=>int(x,0,65536))&&Array.isArray(e)&&e.length===5&&e.every(x=>int(x,0,65536)),"q16_fractions");
   need(f.every((x,i)=>x-e[i]>=0&&x+e[i]<=65536),"uncertainty_crosses_footprint");
   need(int(byteError,0,255),"byte_error");
 }
 function evalWeights(t,f){
   const [x,y,u,v,l]=f.map(BigInt),w=[(Q-x)*(Q-y)*(Q-l),x*(Q-y)*(Q-l),(Q-x)*y*(Q-l),x*y*(Q-l),(Q-u)*(Q-v)*l,u*(Q-v)*l,(Q-u)*v*l,u*v*l];
   need(w.reduce((a,b)=>a+b,0n)===Q**3n&&w.every(x=>x>=0n),"weight_sum");
   return [0,1,2,3].map(c=>t.reduce((a,p,i)=>a+BigInt(p[c])*w[i],0n));
 }
 function interval(t,f,e,byteError=0){
   valid(t,f,e,byteError);
   const low=t.map(p=>p.map(v=>clip(v-byteError,0,255))),high=t.map(p=>p.map(v=>clip(v+byteError,0,255)));
   const lo=Array(4).fill(D),hi=Array(4).fill(0n);
   // Each channel is multilinear in the five interpolation factors, so its
   // extrema over this rectangular parameter set occur at a corner.
   for(let mask=0;mask<32;mask++){
     const x=f.map((v,i)=>v+((mask>>i)&1?e[i]:-e[i])),a=evalWeights(low,x),b=evalWeights(high,x);
     for(let c=0;c<4;c++){if(a[c]<lo[c])lo[c]=a[c];if(b[c]>hi[c])hi[c]=b[c];}
   }
   return {lo,hi,den:D,productLo:lo[0]*lo[3],productHi:hi[0]*hi[3],productDen:D*D};
 }
 function contains(iv,observed){
   return observed.length===4&&observed.every((v,c)=>typeof v==="bigint"&&v>=iv.lo[c]&&v<=iv.hi[c]);
 }
 function difference(ref,cand,f){
   valid(ref,f,[0,0,0,0,0],0);valid(cand,f,[0,0,0,0,0],0);
   const a=evalWeights(ref,f),b=evalWeights(cand,f),abs=x=>x<0n?-x:x;
   return {channelNumerators:a.map((x,i)=>abs(x-b[i])),channelDenominator:D,productNumerator:abs(a[0]*a[3]-b[0]*b[3]),productDenominator:D*D};
 }
 // For externally established coordinate/decoder uncertainty only. The actual
 // measured float is represented as its exact supplied rational numerator over
 // denominator; optional readback tolerance is a separate rational, never fitted.
 function classify(iv,rgba,denominator,tolNumerator=0n,tolDenominator=1n){
   need(Array.isArray(rgba)&&rgba.length===4&&typeof denominator==="bigint"&&denominator>0n&&rgba.every(x=>typeof x==="bigint"&&x>=0n&&x<=denominator),"observation");
   need(typeof tolNumerator==="bigint"&&typeof tolDenominator==="bigint"&&tolNumerator>=0n&&tolDenominator>0n&&tolNumerator<=tolDenominator,"observation_tolerance");
   const outside=rgba.map((x,c)=>{const n=x*iv.den,low=iv.lo[c]*denominator,high=iv.hi[c]*denominator,delta=n<low?low-n:n>high?n-high:0n;return delta*tolDenominator>tolNumerator*denominator*iv.den;});
   return {channelsOutside:outside.filter(Boolean).length,withinModel:outside.every(x=>!x),actualGPUVerified:false,productionAdmitted:false};
 }
 function selftest(){
   const base=[[12,30,60,230],[45,180,90,130],[224,60,30,10],[77,210,90,80],[200,17,220,60],[175,42,12,100],[25,225,90,240],[180,160,55,90]],f=[16384,32768,49152,24576,16384],e=[128,128,128,128,128];
   const exact=interval(base,f,[0,0,0,0,0],0),sample=evalWeights(base,f);
   need(contains(exact,sample)&&exact.lo.every((v,i)=>v===exact.hi[i]),"zero uncertainty identity");
   const iv=interval(base,f,e,1);need(contains(iv,sample),"nominal sample");
   const clamp=t=>clip(t,0,255);
   let seed=0x4a121244;function rng(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;}
   let trials=0;
   for(let k=0;k<2048;k++){
     const t=base.map(p=>p.map(x=>clamp(x+rng(3)-1))),ff=f.map((x,i)=>x+rng(2*e[i]+1)-e[i]),a=evalWeights(t,ff);
     need(contains(iv,a)&&a[0]*a[3]>=iv.productLo&&a[0]*a[3]<=iv.productHi,"interior interval");trials++;
   }
   const cases=[
      ["wrong_mip",evalWeights(base,[...f.slice(0,4),65536])],
      ["point_instead_of_linear",evalWeights(base,[0,65536,65536,0,f[4]])],
      ["opaque_alpha",evalWeights(base.map(p=>[p[0],p[1],p[2],255]),f)],
      ["swap_rg",evalWeights(base.map(p=>[p[1],p[0],p[2],p[3]]),f)],
      ["preproduct",evalWeights(base.map(p=>[Math.round(p[0]*p[3]/255),p[1],p[2],255]),f)]];
   for(const [name,v] of cases)need(!classify(iv,v,D).withinModel,"negative "+name);
   const sw=base.map(p=>[p[3],p[1],255-p[2],p[0]]),x=difference(base,sw,f);
   need(x.productNumerator===0n&&x.channelNumerators[1]===0n&&x.channelNumerators[0]>0n,"swap product vs channel");
   const cand=base.map(p=>[Math.min(255,p[0]+6),p[1],p[2],p[3]]),codec=difference(base,cand,f);
   need(codec.productNumerator>0n&&classify(interval(cand,f,e,1),evalWeights(cand,f),D).withinModel,"separate codec and filter error");
   need(!classify(iv,evalWeights(cand,f),D).withinModel,"wrong reference conflates codec");
   const solid=Array.from({length:8},()=>[0,255,128,128]),s=interval(solid,f,e,1);
   need(s.lo[0]===0n&&s.hi[1]===D&&s.hi[0]===Q**3n&&s.lo[1]===254n*Q**3n,"clamp byte endpoints");
   let rejected=0;for(const run of [()=>interval(base,[0,...f.slice(1)],e,1),()=>interval(base.slice(1),f,e,1),()=>interval(base,f,e,-1),()=>interval(base,[...f.slice(0,4),NaN],e,0),()=>interval(base,f,[1,2],0),()=>classify(iv,sample,0n),()=>classify(iv,sample,D,-1n,1n)]){try{run()}catch{rejected++}}need(rejected===7,"reject malformed");
   return {status:"SOURCE_FREE_FILTER_INTERVAL_CONTROLS",fractionCorners:32,interiorTrials:trials,discriminatingNegatives:cases.map(([k])=>k),malformedRejected:rejected,codecAndFilterErrorsSeparated:true,globalRASwapProductIdentity:true,actualFootprintVerified:false,actualDecoderBoundVerified:false,actualFactorBoundVerified:false,actualGPUVerified:false,originalGameShaderVerified:false,productionAdmitted:false};
 }
 return {interval,evalWeights,difference,classify,selftest};
}
export const {interval,evalWeights,difference,classify,selftest}=filterInterval();
if(process.argv[2]==='--self-test')console.log('NORMAL_FILTER_INTERVAL_CONTROLS '+JSON.stringify(selftest()));
