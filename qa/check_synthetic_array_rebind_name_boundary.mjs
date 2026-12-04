// Independent aggregate-only check of actual synthetic Unity observations.
function validate(r){
 const rows=r.cases,eq=(o,keys,v)=>keys.every(k=>o[k]===v);
 return {
 scope:r.status==="OBSERVED_SYNTHETIC_PERSISTENCE_PHASES"&&r.cleanup===true&&eq(r,["original_source","production","device","XAPK"],false),
 population:rows.length===6&&JSON.stringify(rows.map(x=>x.case))===JSON.stringify(["fresh_named","fresh_empty_name","strict_prior_named","strict_prior_empty_name","checked_prior_named","checked_prior_empty_name"]),
 memory:rows.every(x=>x.nativeArrays===1&&x.nativeAttempts===1&&x.nativeByteExactBytes===224&&x.nativeByteExactMips===8),
 strict_prior:rows.slice(2,4).every(x=>x.phase==="guid_before_create"&&x.exception==="invalid_operation"&&eq(x,["oldGuidMapped","oldPathAbsent","occupiedBeforePersist"],true)&&eq(x,["oldGuidLive","tempAssetExists","tempMetaExists","primaryIdMatches"],false)&&eq(x,["savedArrays","reloadArrays","reloadSamplerMatches"],0)),
 saved: [...rows.slice(0,2),...rows.slice(4)].every(x=>x.phase==="complete"&&x.exception===""&&eq(x,["savedArrays","reloadArrays","reloadGuidMatches","reloadFileIdMatches"],1)&&x.reloadByteExactBytes===224&&x.reloadByteExactMips===8&&eq(x,["primaryIdMatches","tempAssetExists","tempMetaExists"],true)&&x.tempSidecarExists===false&&x.formatAfterSet===101&&x.formatAfterReload===101),
 fresh_name_drift:rows.slice(0,2).every(x=>x.samplerAfterSetMask===127&&eq(x,["samplerAfterCreateMask","samplerAfterReserializeMask","samplerAfterReloadMask"],126)&&x.reloadSamplerMatches===0&&x.occupiedBeforePersist===false&&x.occupiedBeforeRebind===false),
 checked_rebind:rows.slice(4).every(x=>eq(x,["oldGuidMapped","oldPathAbsent","occupiedBeforePersist","occupiedBeforeRebind"],true)&&x.oldGuidLive===false),
 restored_name:rows.slice(4).every(x=>x.samplerAfterSetMask===127&&x.samplerAfterCreateMask===126&&x.samplerAfterReserializeMask===127&&x.samplerAfterReloadMask===127&&x.reloadSamplerMatches===1)
 };
}
export {validate};
