// Public synthetic element schema only. Never inspect original data.
const TEXTURE = "pointer:AssetRipper.SourceGenerated.Classes.ClassID_28.ITexture2D";
const KINDS = new Set(["mapping","list","dictionary","byte_array","boolean","float_primitive","integer_primitive","other_primitive"]);
const fail=()=>{throw Error("invalid_public_preload_schema")};
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);

function validate(r) {
  if(!obj(r)||r.status!=="OBSERVED_PUBLIC_DETAIL_PRELOAD_ELEMENT_SCHEMA"||
     r.version!=="2021.3.45f2"||r.native_class!==156||
     r.editor_sample_count!==1||r.release_sample_count!==1||
     r.public_synthetic_only!==true||r.original_source_read!==false||
     r.terrain_data_payload_verified!==false||r.production_integration!==false||
     r.Unity_import_verified!==false||r.XAPK!==false)fail();
  const paths={};
  for(const mode of ["editor","release"]){
    const fields=r[mode],version=r[mode+"_element_version"];
    if(!Number.isInteger(version)||version<0||version>65535||
       !obj(fields)||Object.keys(fields).length<1||Object.keys(fields).length>256)fail();
    if(Object.hasOwn(fields,"$")&&Object.keys(fields).length!==1)fail();
    for(const [path,kind] of Object.entries(fields)){
      if(path!=="$"&&!/^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){0,5}$/.test(path))fail();
      if(typeof kind!=="string"||(!KINDS.has(kind)&&!/^pointer:[A-Za-z_][A-Za-z0-9_.]{0,240}$/.test(kind)))fail();
      if(path.includes(".")&&(!Object.hasOwn(fields,path.slice(0,path.lastIndexOf(".")))||
          fields[path.slice(0,path.lastIndexOf("."))]!=="mapping"))fail();
    }
    paths[mode]=Object.keys(fields).filter(k=>fields[k]===TEXTURE).sort();
  }
  const admitted=paths.editor.length===1&&paths.release.length===1&&paths.editor[0]===paths.release[0];
  return {status:"PUBLIC_PRELOAD_ELEMENT_SCHEMA_PARTITIONED",public_list:"m_DetailDatabase.m_PreloadTextureAtlasData",
          editor_fields:Object.keys(r.editor).length,release_fields:Object.keys(r.release).length,
          editor_texture_pointer_fields:paths.editor.length,release_texture_pointer_fields:paths.release.length,
          shared_single_texture_pointer_candidate:admitted,
          public_candidate_path:admitted?paths.editor[0]:null,
          original_outside_field_identity_proven:false,original_semantic_equivalence_proven:false,
          production_integration:false,unity:false,XAPK:false};
}
function controls(){
  const base={status:"OBSERVED_PUBLIC_DETAIL_PRELOAD_ELEMENT_SCHEMA",version:"2021.3.45f2",native_class:156,
    editor_sample_count:1,release_sample_count:1,editor_element_version:0,release_element_version:0,
    public_synthetic_only:true,original_source_read:false,terrain_data_payload_verified:false,
    production_integration:false,Unity_import_verified:false,XAPK:false,editor:{"$":TEXTURE},release:{"$":TEXTURE}};
  const clone=()=>JSON.parse(JSON.stringify(base));
  if(validate(base).public_candidate_path!=="$")throw Error("root_control");
  const nested=clone();nested.editor=nested.release={slot:"mapping","slot.texture":TEXTURE,weight:"float_primitive"};
  if(validate(nested).public_candidate_path!=="slot.texture")throw Error("nested_control");
  const unknown=clone();unknown.editor=unknown.release={"$":"pointer:Example.Other"};
  if(validate(unknown).shared_single_texture_pointer_candidate)throw Error("other_type_control");
  const drift=clone();drift.release={texture:TEXTURE};
  if(validate(drift).shared_single_texture_pointer_candidate)throw Error("drift_control");
  const multi=clone();multi.editor=multi.release={a:TEXTURE,b:TEXTURE};
  if(validate(multi).shared_single_texture_pointer_candidate)throw Error("multi_control");
  const scalar=clone();scalar.editor=scalar.release={"$":"integer_primitive"};
  if(validate(scalar).shared_single_texture_pointer_candidate)throw Error("scalar_control");
  const mutations=[x=>x.version="2020.3.0f1",x=>x.native_class=28,x=>x.original_source_read=true,
    x=>x.Unity_import_verified=true,x=>x.production_integration=true,x=>x.XAPK=true,
    x=>x.editor_element_version=-1,x=>x.release_sample_count=0,x=>x.editor={"$":TEXTURE,a:"mapping"},
    x=>x.release={"a.b":TEXTURE},x=>x.editor={"bad/path":TEXTURE},x=>x.release={"$":"pointer:bad/type"},
    x=>x.editor=[],x=>x.release={},
    x=>{x.editor={};for(let i=0;i<257;i++)x.editor["x"+i]="integer_primitive"}];
  let rejected=0;
  for(const m of mutations){const x=clone();m(x);try{validate(x)}catch(e){if(e.message!=="invalid_public_preload_schema")throw e;rejected++;}}
  if(rejected!==mutations.length)throw Error("negative_control");
  return {positive_and_diagnostic_controls:6,negative_controls_rejected:rejected};
}
export {validate,controls};
