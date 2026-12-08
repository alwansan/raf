// Aggregate-only. Consumes exact safe lookup census; no original DLL or asset access.
import fs from 'node:fs';
function need(v,m){if(!v)throw Error(m)}
function classify(q){
 const t=q.target,rows=["allAssets","representations","runtimeIndex","editorIndex"],states=["allAssetsState","representationState","runtimeIndexState","editorIndexState"],keys=["objects","monoScripts","nullClasses","getClassErrors","fullNameMatches","assemblyMatches","scriptableMatches","exactByteMatches","validTupleMatches","exactPluginPathMatches"];
 const uint=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max;
 need(q.scope==="isolated_original_target_assembly_and_monoscript_lookup"&&q.original_21_dlls_exact===true&&q.exact_b_compile_and_meta_replay===true&&typeof q.candidate_is_target_assembly==="boolean"&&["actual_original_import_verified","production","device","XAPK"].every(k=>q[k]===false),"scope");
 need(t.version==="2021.3.45f2"&&t.completed===true&&t.failureStage===0&&t.pluginBytesExact===true,"terminal");
 need(["pluginImporterPresent","pluginEditorCompatible","pluginAnyPlatform","pluginAndroidCompatible","pluginNative","mainAssetPresent"].every(k=>typeof t[k]==="boolean"),"importer schema");
 need(["loadedAssemblyCount","closureLoadedNames","targetLoadedAssemblies","targetLoadedBytesExact","targetLoadedLocationsReadable","reflectionTypeMatches","reflectionScriptableMatches","reflectionAbstractMatches","reflectionGenericMatches","reflectionErrors"].every(k=>uint(t[k],4096)),"reflection schema");
 need(t.closureLoadedNames<=21&&t.targetLoadedBytesExact<=t.targetLoadedLocationsReadable&&t.targetLoadedLocationsReadable<=t.targetLoadedAssemblies&&t.targetLoadedAssemblies<=t.loadedAssemblyCount&&t.reflectionTypeMatches+t.reflectionErrors<=t.targetLoadedAssemblies&&["reflectionScriptableMatches","reflectionAbstractMatches","reflectionGenericMatches"].every(k=>t[k]<=t.reflectionTypeMatches),"assembly partition");
 for(let i=0;i<4;i++){
  const z=t[rows[i]],s=t[states[i]];
  need(uint(s,2)&&Object.keys(z).length===10&&keys.every(k=>uint(z[k],200000)),"route schema");
  need(z.monoScripts<=z.objects&&z.nullClasses+z.getClassErrors+z.fullNameMatches<=z.monoScripts&&z.scriptableMatches<=z.assemblyMatches&&z.assemblyMatches<=z.fullNameMatches&&["exactByteMatches","validTupleMatches","exactPluginPathMatches"].every(k=>z[k]<=z.scriptableMatches),"route partition");
  need(s===1||keys.every(k=>z[k]===0),"unobserved route");
 }
 const exactTarget=t.targetLoadedAssemblies===1&&t.targetLoadedBytesExact===1&&t.reflectionTypeMatches===1&&t.reflectionScriptableMatches===1&&t.reflectionAbstractMatches===0&&t.reflectionGenericMatches===0&&t.reflectionErrors===0;
 const pluginNull=t.allAssetsState===1&&t.representationState===1&&[t.allAssets,t.representations].every(z=>z.monoScripts>0&&z.nullClasses===z.monoScripts&&z.getClassErrors===0&&z.fullNameMatches===0);
 return {exactTarget,pluginNull,candidateIsTarget:q.candidate_is_target_assembly,editorCompatibility:t.pluginImporterPresent?t.pluginEditorCompatible:null,androidCompatibility:t.pluginImporterPresent?t.pluginAndroidCompatible:null,anyPlatform:t.pluginImporterPresent?t.pluginAnyPlatform:null,runtimeIndexTargetMatches:t.runtimeIndexState===1?t.runtimeIndex.scriptableMatches:null,editorIndexObserved:t.editorIndexState===1,assetImport:false,causalImporterFlagEffect:false};
}
console.log(JSON.stringify(classify(JSON.parse(fs.readFileSync(process.argv[2],'utf8'))),null,2));
