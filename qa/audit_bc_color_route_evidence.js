"use strict";
function audit(e){
 const ok=(v,m)=>{if(!v)throw Error(m)},r=e.records;
 ok(e.commit==="c16a06231366d054aae6268794e9288b54c40fe6"&&e.run===47013541877&&e.job===143937197742&&e.zip_opened===false,"scope");
 ok(e.host==="53b7d98aba6d052b8b5b48da28c92361fe67b69924a7184fc7858708466a983a"&&e.guest===e.host,"identity");
 const counts={CAP:4,RAW:2,LAYOUT:1,VIEW:4,BIND:8,CASE:16,BACKEND:1,PASS:1,JOB_PASS:1,JOB_EXIT:1};
 for(const [k,n] of Object.entries(counts))ok(r.filter(x=>x.startsWith("BCZ_"+k+" ")).length===n,"count "+k);
 ok(r.length===39,"total");
 const exact=x=>ok(r.filter(v=>v===x).length===1,x);
 const get=p=>{let a=r.filter(x=>x.startsWith(p));ok(a.length===1,p);return a[0].slice(p.length)};
 const fmt=["BC3_UNORM","BC3_SRGB"],ph=[["u_identity",0,0,0],["u_view_swap",0,1,0],["u_shader_swap",0,0,1],["s_identity",1,0,0],["s_view_swap",1,1,0],["s_shader_swap",1,0,1],["s_double_swap",1,1,1],["u_restored",0,0,0]];
 exact("BCZ_BACKEND device=llvmpipe (LLVM 21.1.8, 256 bits) api=1.3.0 max_invocations=1024");exact("BCZ_LAYOUT images=1 mutable_images=1 views=4");
 for(const f of fmt)for(let i=0;i<2;i++){exact(`BCZ_CAP format=${f} mutable=${i} feature=1 query=0 admitted=1`);exact(`BCZ_VIEW format=${f} swap=${i}`)}
 const hex="c040009024009024863179ce44444444";
 for(const p of ["initial","final"])exact(`BCZ_RAW image=shared phase=${p} bytes=16 guard_bytes=32 bad=0 guard_bad=0 input_bad=0 payload=${hex}`);
 const bytes=s=>s.match(/../g).map(x=>parseInt(x,16)),block=bytes(hex),le=(s,n)=>{let v=0n;for(let i=n-1;i>=0;i--)v=(v<<8n)|BigInt(block[s+i]);return v};
 const rgb=w=>{let r=(w>>11)&31,g=(w>>5)&63,b=w&31;return [(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2)]};
 const colors=[rgb(Number(le(8,2))),rgb(Number(le(10,2)))],ai=le(2,6),ci=le(12,4);
 const decode=(x,y)=>{let i=BigInt(y*4+x),a=Number((ai>>(3n*i))&7n),c=Number((ci>>(2n*i))&3n);ok(a<2&&c<2,"endpoint index");return [...colors[c],block[a]]};
 const lin=x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;
 const ideal=(f,m,i)=>{let v=[0,0,0,0];for(let y=0;y<=m;y++)for(let x=0;x<=m;x++){let p=decode(Math.min(i%4+x,3),Math.min(Math.floor(i/4)+y,3));for(let k=0;k<4;k++)v[k]+=(f&&k<3?lin(p[k]/255):p[k]/255)/((m+1)**2)}return v.map(x=>Math.floor(x*255+0.5))};
 const swap=p=>[p[3],p[1],p[2],p[0]],diff=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])));
 let cache={},bound=null,writes=0,cases=0,paired=0,restored=0,wrong=0,max=[0,0];
 for(const [p,f,v,s] of ph){let b=2*f+v,w=Number(b!==bound);bound=b;writes+=w;exact(`BCZ_BIND phase=${p} format=${fmt[f]} view_swap=${v} shader_swap=${s} writes=${w} total_writes=${writes}`);
 for(let m=0;m<2;m++){let reject=f&&(v^s)&&!m?16:0,match=get(`BCZ_CASE phase=${p} mode=${m} pixels=16 ideal_bad=0 exact_bad=0 alpha_route_bad=0 wrong_order=${reject} guard_bad=0 max_error=`).match(/^([0-2]) values=([0-9a-f]{128})$/);ok(match,"case");
 let a=bytes(match[2]),pix=[],err=0,rej=0;
 for(let i=0;i<16;i++){let got=a.slice(i*4,i*4+4),orig=ideal(f,m,i),want=v^s?swap(orig):orig;err=Math.max(err,diff(got,want));ok(got[v^s?0:3]===orig[3],"alpha");
 if(reject)rej+=Number(Math.abs(got[0]-Math.floor(255*lin(ideal(0,0,i)[3]/255)+0.5))>2);
 if(!p.endsWith("_identity")){let ref=cache[`${f?"s":"u"}_identity/${m}`][i];ok(diff(got,v^s?swap(ref):ref)===0,"route");paired++}
 pix.push(got)}
 ok(err===Number(match[1])&&err<=2&&rej===reject,"oracle");max[m]=Math.max(max[m],err);wrong+=rej;cases++;if(p==="u_restored")restored+=16;cache[`${p}/${m}`]=pix}}
 exact("BCZ_PASS images=1 views=4 cases=16 pixels=256 words=1024 exact_route_pixels=192 restored=32 wrong_order_rejected=32 raw_bytes=32 guard_bytes=64 image_writes=8 ideal_tolerance=2");exact("BCZ_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false");exact("BCZ_JOB_EXIT phase=passed rc=0");
 ok(cases===16&&paired===192&&restored===32&&wrong===32&&writes===8,"aggregate");
 let sweep=[];
 for(const [pair,a,b] of [["original_unorm_srgb","u_identity","s_identity"],["unorm_swap","u_identity","u_view_swap"],["srgb_swap","s_identity","s_view_swap"],["swapped_unorm_srgb","u_view_swap","s_view_swap"],["view_shader","s_view_swap","s_shader_swap"],["double_swap","s_identity","s_double_swap"],["restored","u_identity","u_restored"]])for(let m=0;m<2;m++){let A=cache[`${a}/${m}`],B=cache[`${b}/${m}`],d=Array.from({length:256},(_,t)=>A.reduce((n,p,i)=>n+Number((p[3]>=t)!==(B[i][3]>=t)),0));sweep.push({pair,mode:m,differing_thresholds:d.filter(x=>x>0).length,max_pixels:Math.max(...d),total:d.reduce((a,b)=>a+b,0)})}
 return {records:r.length,pixels:256,paired,restored,wrong,max,sweep};
}
function controls(e){let t=[["guest",x=>x.guest="0".repeat(64)],["raw",x=>x.records=x.records.map(v=>v.startsWith("BCZ_RAW")?v.replace("c0400090","c1400090"):v)],["pixel",x=>x.records=x.records.map(v=>v.startsWith("BCZ_CASE phase=s_view_swap mode=0 ")?v.replace("values=c0","values=c1"):v)],["duplicate",x=>x.records.push(x.records[0])],["missing_binding",x=>x.records=x.records.filter(v=>!v.startsWith("BCZ_BIND phase=s_double_swap "))],["zip",x=>x.zip_opened=true]];return t.map(([n,fn])=>{let x=JSON.parse(JSON.stringify(e));fn(x);try{audit(x)}catch{return n}throw Error("accepted "+n)})}
const e=JSON.parse(require("node:fs").readFileSync(require("node:path").join(__dirname,"evidence/bc_color_route_47013541877.json"),"utf8"));const result=audit(e),rejected=controls(e);if(JSON.stringify(result)!==JSON.stringify(e.result)||JSON.stringify(rejected)!==JSON.stringify(e.controls))throw Error("replay mismatch");console.log(JSON.stringify({result,rejected},null,2));
