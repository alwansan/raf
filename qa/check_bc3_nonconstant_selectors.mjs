// Independent authored BC3 selector oracle, ideal mathematical decode only.
// Tests both alpha modes and both RGB565 endpoint orders; not actual Vulkan.
function selectorOracle(){
  // Independent ideal normalized reference for authored BC3 blocks. No GPU.
  const need=(ok,label)=>{if(!ok)throw Error(label)};
  const lin=v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4;
  const encode=(f)=>{
    const b=new Uint8Array(16);b[0]=f.a0;b[1]=f.a1;
    let a=0n,c=0;
    for(let i=0;i<16;i++){a|=BigInt(f.as[i])<<BigInt(i*3);c=(c|(f.cs[i]<<(2*i)))>>>0;}
    for(let i=0;i<6;i++)b[2+i]=Number((a>>BigInt(i*8))&255n);
    b[8]=f.c0&255;b[9]=f.c0>>>8;b[10]=f.c1&255;b[11]=f.c1>>>8;
    for(let i=0;i<4;i++)b[12+i]=(c>>>(8*i))&255;
    return b;
  };
  const decode=(b,i,srgb)=>{
    const bits=(start,n)=>{let result=0;for(let k=0;k<n;k++){const pos=start+k;result|=((b[pos>>3]>>(pos&7))&1)<<k}return result};
    const a0=b[0]/255,a1=b[1]/255,j=bits(16+3*i,3);
    let alpha=j===0?a0:j===1?a1:a0>a1?((8-j)*a0+(j-1)*a1)/7:j<=5?((6-j)*a0+(j-1)*a1)/5:j===6?0:1;
    const rgb565=w=>[((w>>11)&31)/31,((w>>5)&63)/63,(w&31)/31];
    const c0=rgb565(bits(64,16)),c1=rgb565(bits(80,16)),k=bits(96+2*i,2);
    const rgb=c0.map((v,h)=>k===0?v:k===1?c1[h]:k===2?(2*v+c1[h])/3:(v+2*c1[h])/3);
    return [...(srgb?rgb.map(lin):rgb),alpha];
  };
  // Explicit palette tables, independently specified rather than decoded.
  const apal=[
    [250,5,215,180,145,110,75,40].map(v=>v/255),
    [10,240,56,102,148,194,0,255].map(v=>v/255)
  ];
  const cpal=[
    [[1,0,0],[0,0,1],[2/3,0,1/3],[1/3,0,2/3]],
    [[0,0,1],[1,0,0],[1/3,0,2/3],[2/3,0,1/3]]
  ];
  let blocks=0,pixels=0,channels=0,selectorMutations=0,flipChecks=0,minSeparation=Infinity,maxExactError=0;
  const maxDist=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
  for(let a=0;a<2;a++)for(let c=0;c<2;c++)for(let pattern=0;pattern<4;pattern++){
    const f={a0:a?10:250,a1:a?240:5,c0:c?0x001f:0xf800,c1:c?0xf800:0x001f,as:[],cs:[]};
    for(let i=0;i<16;i++){
      f.as.push((i+pattern*2)%8);f.cs.push((i+(i>>3)+pattern)%4);
    }
    const b=encode(f);blocks++;
    for(const srgb of [false,true]){
      const want=f.cs.map((s,i)=>[...(srgb?cpal[c][s].map(lin):cpal[c][s]),apal[a][f.as[i]]]);
      need(new Set(want.map(v=>v.join(","))).size===16,"unique pixel pairs");
      for(let i=0;i<16;i++){
        const diff=maxDist(decode(b,i,srgb),want[i]);
        maxExactError=Math.max(maxExactError,diff);need(diff<1e-12,"independent palette");
        pixels++;channels+=4;
        for(const [field,count] of [["as",8],["cs",4]]){
          for(let k=0;k<count;k++){
            if(k===f[field][i])continue;
            const mut={...f,[field]:f[field].slice()};mut[field][i]=k;
            const mb=encode(mut),distance=maxDist(decode(mb,i,srgb),want[i]);
            minSeparation=Math.min(minSeparation,distance);need(distance>0.012,"mutation separated");
            // The altered selector must not change other pixels.
            for(let j=0;j<16;j++)if(i!==j)need(maxDist(decode(mb,j,srgb),want[j])<1e-12,"mutation isolation");
            selectorMutations++;
          }
        }
      }
      for(const perm of [i=>((i>>2)*4+3-i%4),i=>((3-(i>>2))*4+i%4),i=>((i%4)*4+(i>>2))]){
        need(want.some((v,i)=>maxDist(v,decode(b,perm(i),srgb))>0.012),"orientation mutation");flipChecks++;
      }
    }
  }
  return {blocks,formats:2,pixels,channels,selectorMutations,flipChecks,minSeparation,maxExactError,allAlphaModes:true,bothColorEndpointOrders:true,allSelectorValues:true,actual_GPU:false,source_free:true,interpolation_reference:"ideal normalized endpoints; implementation precision/tolerance must be measured on actual backend"};
}
console.log(JSON.stringify(selectorOracle(),null,2));
