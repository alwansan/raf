// Conditional exact weighted sampling identities on authored fixtures, not GPU or original-payload measurement.
import {readFileSync} from 'node:fs';
function samplingReference(){
 const need=(x,m)=>{if(!x)throw Error(m)},byte=x=>Number.isInteger(x)&&x>=0&&x<=255;
 function footprint(t,w){need(Array.isArray(t)&&Array.isArray(w)&&t.length===w.length&&t.length>0&&t.length<=64,"footprint");need(t.every(v=>Array.isArray(v)&&v.length===4&&v.every(byte)),"rgba");need(w.every(x=>Number.isSafeInteger(x)&&x>=0),"weight");const W=w.reduce((n,x)=>n+BigInt(x),0n);need(W>0n,"zero weight");const s=[0,1,2,3].map(k=>t.reduce((n,v,i)=>n+BigInt(v[k])*BigInt(w[i]),0n));return{s,W,product:s[0]*s[3],green:s[1]*255n*W,denominator:65025n*W*W};}
 const swap=t=>t.map(([r,g,b,a])=>[a,g,Math.trunc((Math.sqrt(65025-Math.min((2*a-255)**2+(2*g-255)**2,65025))+255)/2),r]);
 function compare(ref,cand,w){const x=footprint(ref,w),y=footprint(cand,w),abs=x=>x<0n?-x:x,err=[0,1,2,3].map(k=>ref.reduce((n,t,i)=>n+BigInt(Math.abs(t[k]-cand[i][k]))*BigInt(w[i]),0n));const productError=abs(x.product-y.product),greenError=abs(x.green-y.green),productBound=x.s[3]*err[0]+y.s[0]*err[3],greenBound=255n*x.W*err[1];need(productError<=productBound&&greenError<=greenBound,"error bound");return{productExact:productError===0n,greenExact:greenError===0n,blueExact:x.s[2]===y.s[2],productError,greenError,productBound,greenBound};}
 function verifySwap(t,w){const x=footprint(t,w),y=footprint(swap(t),w);return x.W===y.W&&x.s[0]===y.s[3]&&x.s[3]===y.s[0]&&x.s[1]===y.s[1]&&x.product===y.product&&x.green===y.green;}
 const fixtures=[{t:[[255,64,0,32]],w:[1]},{t:[[0,64,8,255],[255,192,30,0]],w:[1,1]},{t:[[15,40,100,240],[90,80,120,20],[255,128,0,0],[32,180,255,192]],w:[3,1,9,3]},{t:[[0,0,0,255],[255,255,255,0],[50,150,90,10],[240,50,12,100],[35,32,30,20],[100,200,255,12],[255,128,0,140],[64,200,128,50]],w:[9,3,27,9,3,1,9,3]},{t:[[0,0,0,255],[255,255,0,0]],w:[0,7]}];
 need(fixtures.every(x=>verifySwap(x.t,x.w)),"swap fixture");
 let count=0;const vals=[0,1,63,127,128,254,255];for(const r of vals)for(const a of vals)for(const s of vals)for(const b of vals)for(const w of [[1,1],[1,3],[3,1],[0,1]]){need(verifySwap([[r,42,91,a],[s,213,44,b]],w),"swap exhaustive");count++;}
 const t=fixtures[1].t,w=fixtures[1].w,x=footprint(t,w),b=footprint(t.map(([r,g,z,a])=>[Math.round(r*a/255),g,z,255]),w);
 need(x.product!==b.product,"preproduct negative");
 const q=compare(fixtures[2].t,fixtures[2].t.map(([r,g,b,a])=>[Math.min(255,r+7),Math.max(0,g-5),b,Math.max(0,a-3)]),fixtures[2].w);need(!q.productExact&&!q.greenExact,"lossy test");
 const z=compare(fixtures[0].t,swap(fixtures[0].t),fixtures[0].w);need(z.productExact&&z.greenExact&&!z.blueExact,"blue not guaranteed");
 let invalid=0;for(const [t,w] of [[[[256,0,0,0]],[1]],[[[1,2,3,4]],[0]],[[[1,2,3,4]],[-1]],[[[1,2,3,4]],[0.5]],[[[1,2,3,4]],[]]]){try{footprint(t,w)}catch{invalid++}}need(invalid===5,"invalid weights");
 return{status:"SOURCE_FREE_CONDITIONAL_LINEAR_FILTER_IDENTITY",weightedFixtures:fixtures.length,exhaustiveTwoTapFixtures:count,preproductCounterexample:true,blueEquivalenceNotAdmitted:true,lossyErrorBoundChecked:true,invalidRejected:invalid,actualGPUFilteringVerified:false,productionAdmitted:false};
}
function budgets(p){
 const need=(v,m)=>{if(!v)throw Error(m)},d=p.observation,shape=[[1024,1024,11],[256,256,9],[1024,1024,11],[512,512,10]];
 need(p.run_id===47592442469&&p.head_sha==="8a7863333a6ea5b1d47fe79699b41b18d09fd0a9"&&p.conclusion==="success"&&d.source_normal_mips===41&&d.cases.length===4&&d.texel_domain_only===true&&d.filtered_sample_equivalence_verified===false,"scope");
 const formats=[["ETC1",4,4,8],["ETC2_RGBA",4,4,16],["ASTC_4x4",4,4,16],["ASTC_5x5",5,5,16],["ASTC_6x6",6,6,16],["ASTC_8x8",8,8,16]];
 const rows=d.cases.map((x,i)=>{need(x.case_index===i&&JSON.stringify(x.shape)===JSON.stringify(shape[i]),"shape");const [w,h,m]=shape[i];let n=0;const b={};for(const [name,bw,bh,s] of formats){b[name]=0;for(let j=0;j<m;j++){const x=Math.max(1,w>>j),y=Math.max(1,h>>j);b[name]+=Math.ceil(x/bw)*Math.ceil(y/bh)*s;}}for(let j=0;j<m;j++)n+=Math.max(1,w>>j)*Math.max(1,h>>j);need(x.source_packed_vs_unpacked.total.texels===n&&x.source_packed_vs_unpacked.total.product_green_exact===n,"source exact");b.RGBA32=n*4;return{case_index:i,bytes:b}});
 const total=Object.fromEntries([...formats.map(x=>x[0]),"RGBA32"].map(k=>[k,rows.reduce((n,r)=>n+r.bytes[k],0)]));need(total.ETC1===1616608&&total.RGBA32===12932432,"known budget");
 return{status:"DERIVED_BLOCK_PAYLOAD_ONLY",rows,total,codecQualityMeasured:false,androidFormatSupportVerified:false,driverMemoryMeasured:false,productionAdmitted:false};
}
const [path]=process.argv.slice(2);if(!path)throw Error('Usage: node normal_sampling_reference.mjs product-mips.json');console.log(JSON.stringify({sampling:samplingReference(),budgets:budgets(JSON.parse(readFileSync(path,'utf8')))},null,2));
