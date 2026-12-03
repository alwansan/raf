// Run: node qa/audit_aniso_cross_backend.js qa/evidence/aniso_axis_47021526507.json qa/evidence/aniso_axis_47022855136.json
"use strict";
const fs=require("node:fs");
function audit(l,s){
 const req=(v,m)=>{if(!v)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),hex=a=>a.map(v=>v.toString(16).padStart(2,"0")).join("");
 const phases=["off","aniso2","aniso4","aniso2_repeat","aniso4_repeat","restored"],keys=phases.flatMap(p=>Array.from({length:8},(_,i)=>p+"/"+i));
 req(l.schema===1&&s.schema===1&&l.run===47021526507&&s.run===47022855136&&s.job===143968603656&&s.reference_run===l.run,"provenance");
 req(l.hashes.vax==="ceeff897718fb0bf56e70dea2c8ac9f09105ed86943107328acc464563821658"&&Object.keys(l.hashes).length===5&&eq(l.hashes,s.hashes),"pins");
 for(const t of ["host","guest"])req(s.identity.filter(x=>x===t+"="+l.hashes.vax).length===1,"identity");
 req(s.identity.includes("VAX_IDENTITY_PASS source=2 spirv=1 header=1 executable=1 reference_run=47021526507")&&s.identity.includes("VAX_BACKEND device=SwiftShader Device (Subzero) api=1.3.0 max_invocations=256")&&s.identity.includes("VAX_FEATURE samplerAnisotropy=1 max=16.000")&&s.identity.includes("VAX_JOB_EXIT phase=passed rc=0"),"backend");
 let payload="";for(let m=0;m<5;m++)for(let y=0;y<(16>>m);y++)for(let x=0;x<(16>>m);x++)payload+=hex([m?128:255*(x%2),m?128:255*(y%2),32+40*m,255]);
 req(s.raw.length===2,"raw population");for(const p of ["initial","final"])req(s.raw.includes("VAX_RAW phase="+p+" bytes=1364 guard_bytes=32 bad=0 guard_bad=0 input_bad=0 payload="+payload),"raw");
 for(const a of [l,s])req(Object.keys(a.rows).length===48&&keys.every(k=>/^[a-f0-9]{512}$/.test(a.rows[k]||"")),"row census");
 const read=(a,p,m,i)=>a.rows[p+"/"+m].slice(i*8,i*8+8).match(/../g).map(x=>parseInt(x,16));
 let tot=[0,0,0,0,0],max=[0,0,0,0],relations={};
 for(const p of phases)for(let m=0;m<8;m++){
  const d=[0,0,0,0,0],mx=[0,0,0,0],hist=[0,0,0,0,0,0],key=p+"/"+m;
  for(let i=0;i<64;i++){let a=read(l,p,m,i),b=read(s,p,m,i),ideal=[m?128:255*(i%8%2),m?128:255*((i>>3)%2),32+40*(m===0?0:m===3?1:2),255];
   for(const v of [a,b])req(v[3]===255&&v[2]>=32&&v[2]<=192,"range");
   if(p==="off"||p==="restored")req(eq(a,ideal)&&eq(b,ideal),"isotropic");
   if(p.endsWith("_repeat")||p==="restored"){let q=p==="restored"?"off":p.replace("_repeat","");req(eq(a,read(l,q,m,i))&&eq(b,read(s,q,m,i)),"repeat");}
   d[0]+=Number(!eq(a,b));for(let k=0;k<4;k++){d[k+1]+=Number(a[k]!==b[k]);mx[k]=Math.max(mx[k],Math.abs(a[k]-b[k]));}hist[(b[2]-32)%40===0?(b[2]-32)/40:5]++;
  }
  req(eq(d,s.reported.backend_deltas[key].pixel_channel_deltas)&&eq(mx,s.reported.backend_deltas[key].max_code_error)&&eq(hist,s.reported.swiftshader.mip_histograms[key]),"reported");
  for(let k=0;k<5;k++)tot[k]+=d[k];for(let k=0;k<4;k++)max[k]=Math.max(max[k],mx[k]);
 }
 for(const [label,data] of [["lavapipe",l],["swiftshader",s]]){let rel={};for(const p of phases.slice(0,3))for(const [name,a,b,t] of [["xy_transpose",1,2,true],["swapped_xy_transpose",4,5,true],["horizontal_slot",1,4,false],["vertical_slot",2,5,false],["horizontal_sign",1,6,false],["vertical_sign",2,7,false]]){
  let d=[0,0,0,0,0];for(let i=0;i<64;i++){let x=read(data,p,a,i),y=read(data,p,b,t?(i%8)*8+(i>>3):i);if(t)[y[0],y[1]]=[y[1],y[0]];d[0]+=Number(!eq(x,y));for(let k=0;k<4;k++)d[k+1]+=Number(x[k]!==y[k]);}
  const key=p+"/"+name;rel[key]=d;req(eq(d,label==="lavapipe"?l.relations[key]:s.reported.swiftshader.relations[key]),"relation");
 }relations[label]=rel;}
 req(s.reported.status==="MEASURED"&&s.reported.compared===3072&&tot[0]===768&&tot[3]===0&&tot[4]===0,"summary");
 return {compared:3072,pixel_channel_deltas:tot,max_code_error:max,relations};
}
console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(process.argv[2],"utf8")),JSON.parse(fs.readFileSync(process.argv[3],"utf8"))),null,2));
