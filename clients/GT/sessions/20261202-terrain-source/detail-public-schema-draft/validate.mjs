function validate(r) {
  const fail=()=>{throw Error("invalid_public_detail_schema")};
  const isObject=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
  if(!isObject(r)||r.status!=="OBSERVED_PUBLIC_DETAIL_PROTOTYPE_SCHEMA"||r.version!=="2021.3.45f2"||r.native_class!==156||r.editor_sample_count!==1||r.release_sample_count!==1||r.public_synthetic_only!==true||r.original_source_read!==false||r.terrain_data_payload_verified!==false||r.production_integration!==false||r.Unity_import_verified!==false||r.XAPK!==false)fail();
  const kinds=new Set(["mapping","list","dictionary","byte_array","boolean","float_primitive","integer_primitive","other_primitive"]);
  const modes=["editor","release"];
  for(const mode of modes) {
    const fields=r[mode];
    if(!isObject(fields)||Object.keys(fields).length<2||Object.keys(fields).length>256)fail();
    let pointers=0,scalars=0;
    for(const [path,kind] of Object.entries(fields)) {
      if(!/^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){0,5}$/.test(path)||path.split(".").some(x=>["__proto__","constructor","prototype"].includes(x)&&x!=="prototype")||typeof kind!=="string")fail();
      if(!kinds.has(kind)&&!/^pointer:[A-Za-z_][A-Za-z0-9_.]{0,240}$/.test(kind))fail();
      if(kind.startsWith("pointer:"))pointers++;
      if(["boolean","float_primitive","integer_primitive"].includes(kind))scalars++;
      if(path.includes(".")&&(!Object.hasOwn(fields,path.slice(0,path.lastIndexOf(".")))||fields[path.slice(0,path.lastIndexOf(".") )]!=="mapping"))fail();
    }
    if(!pointers||!scalars)fail();
  }
  const a=r.editor,b=r.release;
  const keys=[...new Set([...Object.keys(a),...Object.keys(b)])].sort();
  const groups={shared_shape_equal:[],editor_only:[],release_only:[],shared_shape_drift:[]};
  for(const k of keys){
    if(!Object.hasOwn(a,k))groups.release_only.push(k);
    else if(!Object.hasOwn(b,k))groups.editor_only.push(k);
    else if(a[k]===b[k])groups.shared_shape_equal.push(k);
    else groups.shared_shape_drift.push(k);
  }
  return {status:"PUBLIC_SCHEMA_MATRIX_PARTITIONED_NOT_ORIGINAL_PARITY",editor_fields:Object.keys(a).length,release_fields:Object.keys(b).length,groups,original_schema_equivalence_proven:false};
}

function controls() {
  const fixture={status:"OBSERVED_PUBLIC_DETAIL_PROTOTYPE_SCHEMA",version:"2021.3.45f2",native_class:156,editor_sample_count:1,release_sample_count:1,public_synthetic_only:true,original_source_read:false,terrain_data_payload_verified:false,production_integration:false,Unity_import_verified:false,XAPK:false,editor:{fakeColor:"mapping","fakeColor.x":"float_primitive",fakeCount:"integer_primitive",fakePointer:"pointer:Example.IFakeTexture",fakeEditor:"boolean"},release:{fakeColor:"mapping","fakeColor.x":"float_primitive",fakeCount:"float_primitive",fakePointer:"pointer:Example.IFakeTexture",fakeRelease:"integer_primitive"}};
  const q=validate(fixture);
  if(JSON.stringify(q.groups)!==JSON.stringify({shared_shape_equal:["fakeColor","fakeColor.x","fakePointer"],editor_only:["fakeEditor"],release_only:["fakeRelease"],shared_shape_drift:["fakeCount"]}))throw Error("positive_control");
  const equal=JSON.parse(JSON.stringify(fixture));equal.release=JSON.parse(JSON.stringify(equal.editor));
  if(validate(equal).groups.shared_shape_equal.length!==5)throw Error("equal_control");
  const mutations=[
    x=>x.version="2021.3.45f1",x=>x.native_class=28,x=>x.public_synthetic_only=false,
    x=>x.original_source_read=true,x=>x.production_integration=true,x=>x.Unity_import_verified=true,x=>x.XAPK=true,
    x=>x.terrain_data_payload_verified=true,x=>x.editor_sample_count=0,x=>x.release_sample_count=2,
    x=>delete x.editor.fakePointer,x=>x.release.fakePointer="pointer:bad/type",x=>x.release.fakeCount="mystery",
    x=>delete x.editor.fakeColor,x=>x.editor.fakeColor="integer_primitive",x=>x.editor.fakeCount=true,
    x=>x.editor["bad/name"]="integer_primitive",x=>{x.editor={fakePointer:"pointer:Example.IFakeTexture",onlyMapping:"mapping"}},
    x=>x.release=[],x=>{for(let i=0;i<257;i++)x.editor["field"+i]="integer_primitive"}
  ];
  let rejected=0;
  for(const m of mutations){const x=JSON.parse(JSON.stringify(fixture));m(x);try{validate(x)}catch(e){if(e.message!=="invalid_public_detail_schema")throw e;rejected++;}}
  if(rejected!==mutations.length)throw Error("negative_control");
  return {positive_controls:2,negative_controls_rejected:rejected};
}

export { validate, controls };
