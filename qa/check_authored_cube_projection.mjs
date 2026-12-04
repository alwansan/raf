/* Source-free independent analytic geometry oracle. Run: node qa/check_authored_cube_projection.mjs */
function main() {
  // Independent authored-cube analytical oracle. No source assets or GPU input.
  // Reference: WM f2ea096ec027, Wm01OriginalAssetRaster.cs + Wm01AuthoredOriginalHelper.cs.
  const N=128, half=Math.sqrt(3)*1.25, dirs=[[1,1,-2],[-2,1,1]];
  const need=(v,m)=>{if(!v)throw Error(m)};
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const unit=a=>{const d=Math.hypot(...a);return a.map(x=>x/d)};
  const turn=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  function hull(points){
    const p=points.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]),lo=[],hi=[];
    for(const q of p){while(lo.length>1&&turn(lo.at(-2),lo.at(-1),q)<=1e-12)lo.pop();lo.push(q)}
    for(const q of p.slice().reverse()){while(hi.length>1&&turn(hi.at(-2),hi.at(-1),q)<=1e-12)hi.pop();hi.push(q)}
    return lo.slice(0,-1).concat(hi.slice(0,-1));
  }
  const at=(x,y)=>y*N+x;
  const count=m=>m.reduce((a,b)=>a+b,0);
  const mismatch=(a,b)=>a.reduce((s,v,i)=>s+Number(v!==b[i]),0);
  function project(d){
    const forward=unit(d.map(x=>-x)),right=unit(cross([0,1,0],forward)),up=cross(forward,right),p=[];
    for(const x of [-1,1])for(const y of [-1,1])for(const z of [-1,1]){
      p.push([dot([x,y,z],right),dot([x,y,z],up)].map(t=>N/2+N/2*t/half));
    }
    const h=hull(p),m=new Uint8Array(N*N),bands=[0,0,0],eps=[1/256,1/64,1/16];
    let min=Infinity;
    for(let y=0;y<N;y++)for(let x=0;x<N;x++){
      const ds=h.map((a,i)=>{const b=h[(i+1)%h.length];return turn(a,b,[x+.5,y+.5])/Math.hypot(b[0]-a[0],b[1]-a[1])});
      const signed=Math.min(...ds);
      m[at(x,y)]=Number(signed>0);
      min=Math.min(min,Math.abs(signed));
      eps.forEach((e,i)=>{if(Math.abs(signed)<=e)bands[i]++});
    }
    return {m,h,bands,min};
  }
  // Replicate only the documented binary coverage/color-position subgate,
  // not the receipt's provenance, transport, repeat, or rollback checks.
  function coarse(m){
    const n=count(m);
    if(n<Math.floor(N*N/20)||n>Math.floor(N*N*3/4))return false;
    for(let y=56;y<72;y++)for(let x=56;x<72;x++)if(!m[at(x,y)])return false;
    return [[0,0],[127,0],[0,127],[127,127]].every(([x,y])=>!m[at(x,y)]);
  }
  const [a,b]=dirs.map(project);
  for(const r of [a,b]){
    need(r.h.length===6,"six hull vertices");
    need(count(r.m)===5744,"authored ideal coverage differs from official aggregate");
    need(coarse(r.m),"ideal mask fails coarse check");
    need(r.min>0,"pixel center exactly on edge");
  }
  const mirror=new Uint8Array(N*N);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++)mirror[at(x,y)]=a.m[at(N-1-x,y)];
  const altered=a.m.slice();
  let inside=-1,outside=-1;
  for(let y=1;y<127;y++)for(let x=1;x<127;x++){
    if(x>=56&&x<72&&y>=56&&y<72)continue;
    const i=at(x,y);
    if(altered[i]&&inside<0)inside=i;
    if(!altered[i]&&outside<0)outside=i;
  }
  need(inside>=0&&outside>=0,"mutation indices");
  altered[inside]=0;altered[outside]=1;
  const comparisons=[["view substitution",b.m],["horizontal reflection",mirror],["one removed and one inserted pixel",altered]].map(([name,m])=>{
    const r={name,count:count(m),coarse_pass:coarse(m),different_pixels:mismatch(a.m,m)};
    need(r.count===5744&&r.coarse_pass&&r.different_pixels>0,name);
    return r;
  });
  return {status:"PASS_AUTHORED_ANALYTIC_ONLY",source_ref:"f2ea096ec027fa05f1cdc21b2a357aa2fba3c3fd",official_run:47369276012,ideal_counts:[count(a.m),count(b.m)],ideal_views:2,weighted_rows:8,edge_bands_pixel_units:[1/256,1/64,1/16],edge_band_centers:[a.bands,b.bands],min_absolute_signed_edge_distance:[a.min,b.min],comparisons,actual_capture_mask_available:false,actual_gpu_executed:false,original_geometry_verified:false};
}
console.log(JSON.stringify(main(),null,2));
