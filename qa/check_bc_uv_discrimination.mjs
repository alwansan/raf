/* Authored BC fixture oracle; run: node qa/check_bc_uv_discrimination.mjs */
function main(){
  // Authored fixture, ideal UNORM arithmetic, not a device rounding oracle.
  const need=(ok,msg)=>{if(!ok)throw Error(msg)};
  const N=8, eps=.04;
  const rgb=w=>[(w>>11)/31,((w>>5)&63)/63,(w&31)/31,1];
  const mix=(a,b,t)=>a.map((x,i)=>x*(1-t)+b[i]*t);
  function colorPalette(c0,c1,bc3){
    const a=rgb(c0),b=rgb(c1);
    return bc3||c0>c1?[a,b,mix(a,b,1/3),mix(a,b,2/3)]:[a,b,mix(a,b,.5),[0,0,0,0]];
  }
  function alphaPalette(a,b){
    const p=[a/255,b/255];
    if(a>b){for(let j=1;j<=6;j++)p.push(((7-j)*a+j*b)/(7*255));}
    else{for(let j=1;j<=4;j++)p.push(((5-j)*a+j*b)/(5*255));p.push(0,1);}
    return p;
  }
  const specs=[
    {bc3:false,blocks:[[0xf800,0x07e0],[0xffff,0x001f],[0x001f,0xffe0],[0xf81f,0x07ff]]},
    {bc3:true,blocks:[[0xf800,0x07e0,230,20],[0x001f,0xffff,35,200],[0xffe0,0x001f,190,70],[0x07ff,0xf81f,0,255]]}
  ];
  function encode(spec){
    const bytes=[];
    for(let b=0;b<4;b++){
      const [c0,c1,a0,a1]=spec.blocks[b];
      if(spec.bc3){
        bytes.push(a0,a1);
        let bits=0n;
        for(let i=0;i<16;i++)bits|=BigInt((i%4+3*(i>>2)+2*b)%8)<<BigInt(i*3);
        for(let i=0;i<6;i++)bytes.push(Number((bits>>BigInt(i*8))&255n));
      }
      bytes.push(c0&255,c0>>8,c1&255,c1>>8);
      let bits=0n;
      for(let i=0;i<16;i++)bits|=BigInt((i%4+2*(i>>2)+b)%4)<<BigInt(i*2);
      for(let i=0;i<4;i++)bytes.push(Number((bits>>BigInt(i*8))&255n));
    }
    return bytes;
  }
  const raw=specs.map(encode);
  function readBits(a,start,bits){
    let n=0;for(let i=0;i<bits;i++)n+=((a[(start+i)>>3]>>((start+i)&7))&1)*(2**i);
    return n;
  }
  function decode(tex,x,y,reverse=false){
    const spec=specs[tex],stride=spec.bc3?16:8,b=(y>>2)*2+(x>>2),start=b*stride,cs=start+(spec.bc3?8:0);
    const i=(y&3)*4+(x&3),j=reverse?15-i:i;
    const a=raw[tex],c0=a[cs]+256*a[cs+1],c1=a[cs+2]+256*a[cs+3];
    const out=colorPalette(c0,c1,spec.bc3)[readBits(a,(cs+4)*8+j*2,2)].slice();
    if(spec.bc3)out[3]=alphaPalette(a[start],a[start+1])[readBits(a,(start+2)*8+j*3,3)];
    return out;
  }
  const dist=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])));
  let decoded=0,transparent=0,nonendpointAlpha=0;
  for(let tex=0;tex<2;tex++)for(let y=0;y<N;y++)for(let x=0;x<N;x++){
    const b=(y>>2)*2+(x>>2),lx=x&3,ly=y&3;
    const [c0,c1,a0,a1]=specs[tex].blocks[b];
    const expect=colorPalette(c0,c1,!!tex)[(lx+2*ly+b)%4].slice();
    if(tex)expect[3]=alphaPalette(a0,a1)[(lx+3*ly+2*b)%8];
    const got=decode(tex,x,y);
    need(dist(got,expect)<1e-12,"packed selector roundtrip");
    decoded++;
    if(!tex&&got[3]===0)transparent++;
    if(tex&&got[3]>0&&got[3]<1)nonendpointAlpha++;
  }
  need(raw[0].length===32&&raw[1].length===64&&transparent>0&&nonendpointAlpha>0,"fixture population");
  const address=(i,wrap)=>wrap?((i%N)+N)%N:Math.max(0,Math.min(N-1,i));
  function sample(tex,u,v,opts={}){
    const px=(x,y)=>decode(tex,address(x,opts.wrapX),address(y,opts.wrapY),opts.reverse);
    if(!opts.linear)return px(Math.floor(u*N),Math.floor(v*N));
    const x=u*N-.5,y=v*N-.5,i=Math.floor(x),j=Math.floor(y);
    return mix(mix(px(i,j),px(i+1,j),x-i),mix(px(i,j+1),px(i+1,j+1),x-i),y-j);
  }
  const mutants={
    linear:({t,u,v})=>sample(t,u,v,{linear:true}),
    repeatU:({t,u,v})=>sample(t,u,v,{wrapX:true}),
    repeatV:({t,u,v})=>sample(t,u,v,{wrapY:true}),
    flipU:({t,u,v})=>sample(t,1-u,v),
    flipV:({t,u,v})=>sample(t,u,1-v),
    swapUV:({t,u,v})=>sample(t,v,u),
    wrongTexture:({t,u,v})=>sample(1-t,u,v),
    omitScale:({t,s,v,k})=>sample(t,s+(k%2)*.5,v),
    omitOffset:({t,s,v})=>sample(t,s*.5,v),
    constant:({t,k})=>sample(t,.25+(k%2)*.5,.5),
    reverseBlockSelectors:({t,u,v})=>sample(t,u,v,{reverse:true}),
    opaqueAlpha:({t,u,v})=>{const a=sample(t,u,v);a[3]=1;return a}
  };
  // Coordinates are final texel-center-relative values; derive mesh UV by
  // inverting the intended .5 scale and material-specific .0/.5 offset.
  const xs=[-2.2,-.35,.2,1.4,2.7,3.25,3.75,4.25,5.3,6.6,7.4,9.1];
  const ys=[-1.7,.23,1.31,2.76,3.26,4.37,5.63,6.42,7.21,8.64];
  const probes=[];
  for(let k=0;k<4;k++)for(const x of xs)for(const y of ys){
    const u=(x+.5)/N,v=(y+.5)/N,s=2*(u-(k%2)*.5),t=k>>1;
    const row={k,t,s,u:s*.5+(k%2)*.5,v};
    const ref=sample(t,row.u,v);
    probes.push({row,ref,delta:Object.fromEntries(Object.entries(mutants).map(([name,f])=>[name,dist(ref,f(row))]))});
  }
  const counts=Object.fromEntries(Object.keys(mutants).map(n=>[n,probes.filter(p=>p.delta[n]>=eps).length]));
  const byTexture=[0,1].map(t=>Object.fromEntries(Object.keys(mutants).map(n=>[n,probes.filter(p=>p.row.t===t&&p.delta[n]>=eps).length])));
  // Find a compact witness across each texture and each material, requiring
  // >= threshold separation, rather than only a theoretically nonzero delta.
  const targets=new Set();
  for(let k=0;k<4;k++)for(const name of Object.keys(mutants)){
    if(name==="omitOffset"&&k%2===0)continue;
    need(probes.some(p=>p.row.k===k&&p.delta[name]>=eps),`undetected ${k}:${name}`);
    targets.add(`${k}:${name}`);
  }
  const selected=[];
  while(targets.size){
    let best=null,cover=[];
    for(const p of probes){
      const hit=Object.keys(mutants).filter(n=>p.delta[n]>=eps&&targets.has(`${p.row.k}:${n}`));
      if(hit.length>cover.length){best=p;cover=hit;}
    }
    need(best&&cover.length,"compact fixture coverage");
    selected.push({material:best.row.k,mesh_uv:[best.row.s,best.row.v],expected_rgba:best.ref,distinguishes:cover,minimum_delta:Math.min(...cover.map(n=>best.delta[n]))});
    for(const n of cover)targets.delete(`${best.row.k}:${n}`);
  }
  return {status:"PASS_AUTHORED_CPU_FIXTURE_ONLY",raw_hex:raw.map(a=>a.map(b=>b.toString(16).padStart(2,"0")).join("")),decoded_texels:decoded,bc1_transparent_texels:transparent,bc3_nonendpoint_alpha_texels:nonendpointAlpha,probe_count:probes.length,minimum_delta_threshold:eps,mutation_counts:counts,mutation_counts_by_texture:byTexture,selected_probe_count:selected.length,selected_probes:selected,actual_gpu_executed:false,original_assets_used:false,notes:"Ideal RGB565/BC palette and sampling arithmetic; device rounding/texture format capability and actual readback require separate validation. Omit-offset is equivalent for zero-offset material routes."};
}
console.log(JSON.stringify(main(),null,2));
