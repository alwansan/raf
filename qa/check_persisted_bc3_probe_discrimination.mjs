// Independent source-free analytical audit of GT authored BC3 compute probe.
// Pinned editor c7900d76e0c055ba9c02a075010f12a0ea6c4a59
// Pinned compute 4ebb8122127b5137ab27764274bc83209573db73
// No actual GPU, original resources or runtime shader proof.
function auditArrayProbe(){
  const expand=(v,bits)=>bits===5?((v<<3)|(v>>2))/255:((v<<2)|(v>>4))/255;
  const linear=v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4;
  const gamma=v=>v<=0.0031308?v*12.92:1.055*v**(1/2.4)-0.055;
  const dist=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])));
  const records=[];let bytes=0,points=0,minGamma=Infinity,maxEndpointAlt=0,minPair=Infinity,minPairByFormat=[Infinity,Infinity],minPairWithWrongFormat=Infinity,minAlpha=Infinity,maxAlpha=-Infinity;
  for(let l=0;l<2;l++)for(let m=0;m<4;m++){
    const d=8>>m,n=Math.ceil(d/4);bytes+=n*n*16;points+=d*d;
    for(let y=0;y<n;y++)for(let x=0;x<n;x++){
      const r=4+(l*11+m*3+x*5+y*7)%23,g=8+(l*17+m*7+x*9+y*11)%47,b=3+(l*13+m*5+x*7+y*3)%25,a=31+l*73+m*19+x*11+y*7;
      const word=r*2048+g*32+b;const block=new Uint8Array(16);block[0]=a;block[8]=word&255;block[9]=word>>8;
      const w=block[8]+256*block[9],rgb=[expand((w>>11)&31,5),expand((w>>5)&63,6),expand(w&31,5)],unorm=[...rgb,block[0]/255],srgb=[...rgb.map(linear),block[0]/255],alt=[r/31,g/63,b/31];
      minGamma=Math.min(minGamma,dist(unorm,srgb));
      maxEndpointAlt=Math.max(maxEndpointAlt,dist(unorm,[...alt,a/255]),dist(srgb,[...alt.map(linear),a/255]));
      minAlpha=Math.min(minAlpha,a);maxAlpha=Math.max(maxAlpha,a);
      records.push({l,m,x,y,unorm,srgb,visiblePixels:Math.min(4,d-4*x)*Math.min(4,d-4*y)});
    }
  }
  for(let i=0;i<records.length;i++)for(let j=i+1;j<records.length;j++){
    for(const [k,f] of ["unorm","srgb"].entries()){minPairByFormat[k]=Math.min(minPairByFormat[k],dist(records[i][f],records[j][f]));}
    minPairWithWrongFormat=Math.min(minPairWithWrongFormat,dist(records[i].unorm,records[j].srgb),dist(records[i].srgb,records[j].unorm));
  }
  minPair=Math.min(...minPairByFormat);
  const results={blocks_per_format:records.length,points_per_format:points,bytes_per_format:bytes,extents_per_format:8,channels_total:points*2*4,all_selectors_zero:true,min_correct_vs_opposite_gamma_max_channel:minGamma,max_endpoint_replication_vs_normalized:maxEndpointAlt,min_distinct_block_max_channel:minPair,min_distinct_block_by_format:minPairByFormat,min_wrong_block_wrong_format_distance:minPairWithWrongFormat,alpha_range:[minAlpha,maxAlpha],tolerance:0.006,within_block_pixel_permutation_detectable:false,interpolated_color_alpha_selectors_covered:false,actual_GPU:false,source_free:true};
  const checks={points:points===170&&records.reduce((s,r)=>s+r.visiblePixels,0)===170,bytes:bytes===224&&records.length===14,format_discrimination:minGamma>0.05+0.006,distinct_block_discrimination:minPair>2*0.006,alternative_endpoint_decoding_within_tolerance:maxEndpointAlt<0.006,alpha_bounds:minAlpha>=0&&maxAlpha<=255};
  return {results,checks};
}
const result=auditArrayProbe();
if(!Object.values(result.checks).every(Boolean))throw new Error("oracle gate failed");
console.log(JSON.stringify(result,null,2));
