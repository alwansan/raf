// Run against the exact 47313381368 aggregate, not a general asset-admission gate.
function validateB46PrivatePass(r) {
  const check=(ok,reason)=>{if(!ok)throw Error(reason)};
  const isN=x=>Number.isSafeInteger(x)&&x>=0;
  const eq=(v,n,reason)=>check(isN(v)&&v===n,reason);
  const keys=(v,arr)=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).sort().join("|")===arr.slice().sort().join("|");
  const empty=v=>keys(v,[]);
  const partition=(o,k,n)=>keys(o,[k])&&isN(o[k])&&o[k]===n;
  check(r&&r.status==="OBSERVED_B46_COMPLETE_TARGET_TRANSACTION"&&r.phase==="complete","status");
  for(const k of ["full_export_b46_pass","material_bytes_and_references_unchanged","known_four_resolved","rollback_verified","source_unchanged"])check(r[k]===true,k);
  for(const k of ["guard_relaxed","native_mip_install_verified","lower_mip_pixel_parity_verified","unity","device","production","XAPK","original_identifiers_exported","original_payload_exported"])check(r[k]===false,k);
  check(r.before_guard==="reference_target_not_verified_texture"&&r.after_guard==="PASS","guard_transition");
  const b=r.before,a=r.after;
  check(b&&a,"census");
  for(const [k,n] of [["material_documents",731],["all_slots",4263],["external_slots",2121],["external_typed_targets",1425]]){eq(b[k],n,"before_"+k);eq(a[k],n,"after_"+k)}
  eq(b.invalid_typed_targets,5,"before_targets");eq(b.invalid_slots,24,"before_slots");
  eq(a.invalid_typed_targets,0,"after_targets");eq(a.invalid_slots,0,"after_slots");
  check(partition(b.invalid_target_reasons,"target_type_rejected",5)&&partition(b.invalid_slot_reasons,"target_type_rejected",24),"before_partition");
  check(empty(a.invalid_target_reasons)&&empty(a.invalid_slot_reasons)&&empty(r.remaining_source_classes)&&empty(r.remaining_source_class_slots),"after_partition");
  for(const [k,n] of [["admitted_array_targets",5],["admitted_array_slots",24],["additional_admitted_array_targets",1],["additional_admitted_array_slots",20],["removed_invalid_targets",5],["retained_invalid_targets",0],["new_invalid_targets",0],["exact_source_joined_slots",24],["exact_top_layers",30],["mip_byte_extents",330],["source_payload_bytes",41943840],["b46_resolved_slots",2121]])eq(r[k],n,k);
  for(const [k,label,n] of [["source_classes","187",5],["source_class_slots","187",24],["source_join_targets","exact_source_join",5],["source_join_slots","exact_source_join",24],["repair_target_categories","source_grid_repair_admitted",5],["repair_slot_categories","source_grid_repair_admitted",24]])check(partition(r[k],label,n),k);
  return {status:"PASS_VERIFIED_PRIVATE_B46_AGGREGATE",scope:"private_export_reference_integrity_only",native_install_verified:false,game_runtime_verified:false};
}
function selfTest(base){
  const clone=x=>JSON.parse(JSON.stringify(x));
  const cases=[["valid",null,null]];
  const mutations=[
    ["missing_status",r=>delete r.status,"status"],["partial_phase",r=>r.phase="grid_transaction","status"],["truthy_pass",r=>r.full_export_b46_pass=1,"full_export_b46_pass"],["no_rollback",r=>r.rollback_verified=false,"rollback_verified"],["guard_relax",r=>r.guard_relaxed=true,"guard_relaxed"],["claimed_native",r=>r.native_mip_install_verified=true,"native_mip_install_verified"],["claimed_mip_parity",r=>r.lower_mip_pixel_parity_verified=true,"lower_mip_pixel_parity_verified"],["claimed_unity",r=>r.unity=true,"unity"],["claimed_device",r=>r.device=true,"device"],["claimed_prod",r=>r.production=true,"production"],["claimed_xapk",r=>r.XAPK=true,"XAPK"],["wrong_before_guard",r=>r.before_guard="PASS","guard_transition"],["after_failure",r=>r.after_guard="reference_target_not_verified_texture","guard_transition"],["lost_mat",r=>r.after.material_documents--,"after_material_documents"],["lost_external",r=>r.after.external_slots--,"after_external_slots"],["slot_string",r=>r.after.all_slots="4263","after_all_slots"],["one_bad",r=>r.after.invalid_slots=1,"after_slots"],["bad_reason",r=>r.before.invalid_slot_reasons={target_type_rejected:23,other:1},"before_partition"],["hidden_remaining",r=>r.remaining_source_classes={"187":1},"after_partition"],["extra_removed",r=>r.removed_invalid_targets=6,"removed_invalid_targets"],["wrong_added_slots",r=>r.additional_admitted_array_slots=19,"additional_admitted_array_slots"],["mip_overclaim",r=>r.mip_byte_extents=331,"mip_byte_extents"],["wrong_class",r=>r.source_classes={"28":5},"source_classes"],["join_short",r=>r.source_join_slots.exact_source_join=23,"source_join_slots"],["material_changed",r=>r.material_bytes_and_references_unchanged=false,"material_bytes_and_references_unchanged"],["array_alias",r=>r.admitted_array_targets=4,"admitted_array_targets"],["null_census",r=>r.after=null,"census"],["array_empty_reasons",r=>r.after.invalid_slot_reasons=[],"after_partition"]];
  cases.push(...mutations);
  return cases.map(([name,mutate,want])=>{const r=clone(base);if(mutate)mutate(r);let actual=null;try{validateB46PrivatePass(r)}catch(e){actual=e.message}return {name,expected:want,actual,pass:actual===want}});
}
export { validateB46PrivatePass, selfTest };
