// Lab-only bounded little-endian index oracle. Caller must authenticate mesh, topology and source/export identity. No draw proof.
function auditIndexPayload(plan,source,exported,vertexCount) {
  const reject=(reason)=>({status:"INCONCLUSIVE_INDEX_PAYLOAD",reason,renderer_draw_verified:false});
  const integer=Number.isSafeInteger;
  if(plan?.scope!=="WHOLE_RENDERER_ONLY"||!Array.isArray(plan.submesh_ranges)||plan.submesh_ranges.length!==plan.slot_count||!integer(plan.slot_count)||plan.slot_count<1||plan.slot_count>64||!integer(vertexCount)||vertexCount<=0||![0,1].includes(plan.index_format))return reject("descriptor");
  const width=plan.index_format===0?2:4;
  if(!(source instanceof Uint8Array)||!(exported instanceof Uint8Array)||source.length===0||source.length!==exported.length||source.length>32*1024*1024||source.length%width!==0)return reject("extent");
  for(let i=0;i<source.length;i++)if(source[i]!==exported[i])return reject("byte_drift");
  const v=new DataView(source.buffer,source.byteOffset,source.byteLength);
  let checked=0;
  const intervals=[];
  for(const row of plan.submesh_ranges){
    if(!Array.isArray(row)||row.length!==6||!row.every(integer))return reject("submesh_schema");
    const [first,count,topology,base,firstVertex,vertices]=row;
    if(first<0||first%width!==0||count<=0||count%3!==0||topology!==0||count>source.length/width||first+count*width>source.length||base<0||base>=vertexCount||firstVertex<0||firstVertex>=vertexCount||vertices<=0||vertices>vertexCount-firstVertex)return reject("submesh_extent");
    intervals.push([first,first+count*width]);
    for(let i=0;i<count;i++){
      const offset=first+i*width;
      const raw=width===2?v.getUint16(offset,true):v.getUint32(offset,true);
      if(raw>=vertexCount-base)return reject("effective_vertex_outside_mesh");
      const effective=raw+base;
      if(effective<firstVertex||effective-firstVertex>=vertices)return reject("effective_vertex_outside_declared_range");
      checked++;
    }
  }
  intervals.sort((a,b)=>a[0]-b[0]);for(let i=1;i<intervals.length;i++)if(intervals[i-1][1]>intervals[i][0])return reject("overlapping_index_ranges");
  return {status:"EXACT_BOUNDED_INDEX_PAYLOAD",submeshes:plan.slot_count,indices_checked:checked,byte_extent:source.length,renderer_draw_verified:false,original_game_runtime_verified:false};
}

function selfTest(){
  let tests=0;const check=v=>{if(!v)throw Error("control "+(tests+1));tests++};
  function fixture(format=0){
    const width=format?4:2;
    const a=new Uint8Array(6*width),v=new DataView(a.buffer);
    [0,1,2,0,1,2].forEach((n,i)=>format?v.setUint32(i*width,n,true):v.setUint16(i*width,n,true));
    return {p:{scope:"WHOLE_RENDERER_ONLY",slot_count:2,index_format:format,submesh_ranges:[[0,3,0,0,0,3],[3*width,3,0,3,3,3]]},a,b:a.slice(),vertices:6};
  }
  const run=x=>auditIndexPayload(x.p,x.a,x.b,x.vertices);
  check(run(fixture()).indices_checked===6);
  check(run(fixture(1)).status==="EXACT_BOUNDED_INDEX_PAYLOAD");
  const scenarios=[
    [x=>x.b[0]=1,"byte_drift"],
    [x=>{x.a[0]=x.b[0]=6},"effective_vertex_outside_mesh"],
    [x=>{x.a[0]=x.b[0]=3},"effective_vertex_outside_declared_range"],
    [x=>{x.p.submesh_ranges[1][3]=4},"effective_vertex_outside_mesh"],
    [x=>{x.p.submesh_ranges[1][0]=0},"overlapping_index_ranges"],
    [x=>{x.p.submesh_ranges[1][0]=1},"submesh_extent"],
    [x=>{x.p.submesh_ranges[0][2]=1},"submesh_extent"],
    [x=>{x.p.submesh_ranges[0][1]=4},"submesh_extent"],
    [x=>{x.p.submesh_ranges[0][4]=true},"submesh_schema"],
    [x=>{x.p.index_format=2},"descriptor"],
    [x=>{x.b=x.b.slice(1)},"extent"],
    [x=>{x.p.slot_count=3},"descriptor"]
  ];
  for(const [m,reason] of scenarios){const x=fixture();m(x);check(run(x).reason===reason)}
  const x=fixture(1);new DataView(x.a.buffer).setUint32(0,0xffffffff,true);x.b=x.a.slice();check(run(x).reason==="effective_vertex_outside_mesh");
  return {tests,status:"PASS_AUTHORED_INDEX_PAYLOAD_CONTROLS",actual_original_mesh_data:false};
}

export {auditIndexPayload,selfTest};
