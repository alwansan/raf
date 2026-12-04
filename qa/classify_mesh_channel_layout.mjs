// Diagnostic classification of an existing single-stream gate, not a multi-stream decoder or admission rule. Only aggregate counters are returned; callers must authenticate source data independently.
function classifySingleStreamLayout(vertexCount,vertexBytes,channels) {
  const integer=Number.isSafeInteger, widths=[4,2,1,1,2,2,1,1,2,2,4,4];
  const fail=(reason)=>({status:"INCONCLUSIVE_LAYOUT",reason,admission:false});
  if(!integer(vertexCount)||vertexCount<=0||!integer(vertexBytes)||vertexBytes<=0||vertexBytes>64*1024*1024||vertexBytes%vertexCount!==0)return fail("buffer_extent");
  const stride=vertexBytes/vertexCount;
  if(stride<1||stride>2048)return fail("buffer_extent");
  if(!Array.isArray(channels)||channels.length===0||channels.length>14)return fail("channel_population");
  const intervals=[],counts={inactive:0,active:0,nonzero_stream:0,offset_outside_stride:0,unsupported_format:0,invalid_dimension:0,attribute_overruns:0,missing_position:0,overlap:0};
  for(let i=0;i<channels.length;i++){
    const c=channels[i];
    if(!Array.isArray(c)||c.length!==4||!c.every(integer))return fail("channel_row_schema");
    const [stream,offset,format,dimension]=c;
    if(dimension===0){counts.inactive++;continue}
    counts.active++;
    if(stream!==0)counts.nonzero_stream++;
    if(offset<0||offset>=stride)counts.offset_outside_stride++;
    const f=format>=0&&format<widths.length,d=dimension>=1&&dimension<=4;
    if(!f)counts.unsupported_format++;
    if(!d)counts.invalid_dimension++;
    if(f&&d&&offset>=0&&offset+widths[format]*dimension>stride)counts.attribute_overruns++;
    if(stream===0&&f&&d&&offset>=0&&offset+widths[format]*dimension<=stride)intervals.push([offset,offset+widths[format]*dimension]);
  }
  counts.missing_position=Number(channels[0][3]===0);
  intervals.sort((a,b)=>a[0]-b[0]);for(let i=1;i<intervals.length;i++)if(intervals[i-1][1]>intervals[i][0])counts.overlap++;
  const problems=Object.keys(counts).filter(k=>!["active","inactive"].includes(k)&&counts[k]>0);
  return {status:problems.length?"INCONCLUSIVE_LAYOUT":"CONSISTENT_SINGLE_STREAM_LAYOUT_ONLY",counts,problems,admission:false,source_identity_verified:false,original_mesh_runtime_verified:false};
}

function selfTest(){
 const good=()=>[[0,0,0,3],[0,12,0,2]],run=(c,n=3,b=60)=>classifySingleStreamLayout(n,b,c);
 let tests=0;const check=(v)=>{if(!v)throw Error("control "+(tests+1));tests++};
 check(run(good()).status==="CONSISTENT_SINGLE_STREAM_LAYOUT_ONLY");
 check(run([[0,0,0,3],[99,999,999,0],[0,12,0,2]]).counts.inactive===1);
 for(const [mut,key] of [[x=>x[1][0]=1,"nonzero_stream"],[x=>x[1][1]=20,"offset_outside_stride"],[x=>x[1][2]=12,"unsupported_format"],[x=>x[1][3]=5,"invalid_dimension"],[x=>x[1][1]=16,"attribute_overruns"],[x=>x[0][3]=0,"missing_position"],[x=>x[1][1]=8,"overlap"]]){
  const c=good();mut(c);check(run(c).problems.includes(key));
 }
 check(run(good(),3,61).reason==="buffer_extent");
 check(run([]).reason==="channel_population");
 const c=good();c[1][0]=true;check(run(c).reason==="channel_row_schema");
 check(run(good()).admission===false);
 return {tests,status:"PASS_AUTHORED_LAYOUT_CLASSIFICATION",actual_original_mesh_data:false};
}

export {classifySingleStreamLayout,selfTest};
