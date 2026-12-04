// Isolated projected Resources key and same-export GUID/importer probe. No player or dispatch.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Kernel { public string name; public uint x,y,z; }
    [Serializable] sealed class Obj { public string file,sha,guid,metaSha,target,originalName,sourceKey,exportedKey; public bool keyJoined; public Kernel[] kernels; public bool directive; public int collateral; }
    [Serializable] sealed class Query { public Obj[] objects; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,vulkan,controlPass,targetsRemoved;
        public int objects,importedObjects,importerMatches,entries,hasKernel,indexExact,workgroupReturned,workgroupExact,sourceUnchanged,singletonExact,multiExact,guidMatches,localFileIdMatches,metaByteMatches,originalNameMatches,joinedObjects,baselineSourceNull,baselineExportNull,sourceKeyLoads,exportKeyLoads,sameImportedObject;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_distinct_gate");}
    static string Arg(string key){var a=Environment.GetCommandLineArgs();var i=Enumerable.Range(0,a.Length).Where(n=>a[n]==key).ToArray();Need(i.Length==1&&i[0]+1<a.Length);return a[i[0]+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=2*1024*1024+2048);using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();}
    static bool Empty(string root)=>!Directory.Exists(root)&&!File.Exists(root+".meta")&&!Directory.Exists(Path.Combine(Application.dataPath,"Resources"))&&!File.Exists(Path.Combine(Application.dataPath,"Resources.meta"))&&!Directory.GetFiles(Application.dataPath,"*.compute",SearchOption.AllDirectories).Any();
    static bool Key(string k){return k!=null&&k.Length>0&&k.Length<=512&&k.Split('/').All(p=>Regex.IsMatch(p,@"^[A-Za-z0-9_. ()+-]+$")&&p!="."&&p!=".."&&p==p.Trim()&&!p.EndsWith(".")&&!string.Equals(p,"Resources",StringComparison.OrdinalIgnoreCase)&&!Regex.IsMatch(p.Split('.')[0],@"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$",RegexOptions.IgnoreCase));}
    static bool KeyShape(Obj o)=>o.keyJoined ? Key(o.sourceKey)&&Key(o.exportedKey)&&o.sourceKey!=o.exportedKey&&string.Equals(o.sourceKey,o.exportedKey,StringComparison.OrdinalIgnoreCase)&&Path.GetFileName(o.exportedKey)+".compute"==o.target : string.IsNullOrEmpty(o.sourceKey)&&string.IsNullOrEmpty(o.exportedKey);
    static string Relative(Obj o)=>o.keyJoined?"Assets/Resources/"+o.exportedKey+".compute":"Assets/Probe/"+Path.GetFileNameWithoutExtension(o.file)+"/"+o.target;
    static string Absolute(Obj o)=>Path.Combine(Application.dataPath,Relative(o).Substring("Assets/".Length));
    [Serializable] sealed class RestartResult {
        public string runId,unityVersion,phase;
        public bool guardVerified,targetsAbsent;
        public int guidMissing,existingGuidMissing,assetDatabaseNull,sourceKeyNull,exportKeyNull;
    }
    static void Restart(){
        var r=new RestartResult{unityVersion=Application.unityVersion,phase="guard"};
        try{
            r.runId=Arg("-gtMipRunId");
            Need(Arg("-gtCleanupCheck")=="true"&&Arg("-gtMipPrivate")==Priv&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&r.unityVersion=="2021.3.45f2"&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            var first=JsonUtility.FromJson<Result>(File.ReadAllText(Path.Combine(Priv,"result.json")));
            Need(first.runId==r.runId&&first.phase=="complete"&&first.targetsRemoved&&first.joinedObjects==5&&first.sourceKeyLoads==5&&first.exportKeyLoads==5&&first.sameImportedObject==5);
            var objs=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).objects;
            Need(objs!=null&&objs.Length==7&&objs.Count(o=>o.keyJoined)==5&&objs.All(KeyShape)&&Empty(Path.Combine(Application.dataPath,"Probe")));
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            foreach(var o in objs){
                var p=Relative(o);
                if(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(o.guid)))r.guidMissing++;
                if(string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(p,AssetPathToGUIDOptions.OnlyExistingAssets)))r.existingGuidMissing++;
                if(AssetDatabase.LoadAssetAtPath<ComputeShader>(p)==null)r.assetDatabaseNull++;
                if(o.keyJoined){
                    if(Resources.Load<ComputeShader>(o.sourceKey)==null)r.sourceKeyNull++;
                    if(Resources.Load<ComputeShader>(o.exportedKey)==null)r.exportKeyNull++;
                }
            }
            r.targetsAbsent=Empty(Path.Combine(Application.dataPath,"Probe"));
            Need(r.targetsAbsent&&r.guidMissing==7&&r.existingGuidMissing==7&&r.assetDatabaseNull==7&&r.sourceKeyNull==5&&r.exportKeyNull==5);
            r.phase="complete";
        }catch(Exception){}
        finally{try{File.WriteAllText(Path.Combine(Priv,"cleanup-result.json"),JsonUtility.ToJson(r,true));}finally{EditorApplication.Exit(r.phase=="complete"?0:1);}}
    }
    public static void Run(){
        if(Environment.GetCommandLineArgs().Contains("-gtCleanupCheck")){Restart();return;}
        var r=new Result{unityVersion=Application.unityVersion,phase="guard"};var root=Path.Combine(Application.dataPath,"Probe");bool created=false,complete=false;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.supportsComputeShaders;Need(r.vulkan&&Empty(root));r.phase="admit";
            var objs=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).objects;Need(objs!=null&&objs.Length==7&&objs.Select(o=>o.guid).Distinct().Count()==7&&objs.Count(o=>o.keyJoined)==5&&objs.All(KeyShape)&&objs.Where(o=>o.keyJoined).Select(o=>o.sourceKey).Distinct(StringComparer.OrdinalIgnoreCase).Count()==5&&objs.Select(Relative).Distinct(StringComparer.OrdinalIgnoreCase).Count()==7);
            for(int i=0;i<objs.Length;i++){var o=objs[i];Need(o.file==i+".compute"&&Hash(Path.Combine(Priv,o.file))==o.sha&&o.kernels!=null&&(o.kernels.Length==1||o.kernels.Length==2)&&o.kernels.Select(k=>k.name).Distinct().Count()==o.kernels.Length&&Regex.IsMatch(o.guid,@"^[0-9a-f]{32}$")&&
                    Regex.IsMatch(o.target,@"^[A-Za-z0-9_ .()+-]{1,200}\.compute$")&&Path.GetFileName(o.target)==o.target&&o.originalName!=null&&o.originalName.Length>0&&o.originalName.Length<=256&&
                    Hash(Path.Combine(Priv,o.file+".meta"))==o.metaSha&&string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(o.guid)));
                if(o.keyJoined){r.joinedObjects++;if(Resources.Load<ComputeShader>(o.sourceKey)==null)r.baselineSourceNull++;if(Resources.Load<ComputeShader>(o.exportedKey)==null)r.baselineExportNull++;} 
                foreach(var k in o.kernels){Need(Regex.IsMatch(k.name,@"^[A-Za-z_][A-Za-z0-9_]{0,127}$")&&k.x>0&&k.y>0&&k.z>0&&(ulong)k.x*k.y*k.z<=1024);r.entries++;}r.objects++;}
            Need(r.entries==10&&objs.Count(o=>o.kernels.Length==1)==4&&r.joinedObjects==5&&r.baselineSourceNull==5&&r.baselineExportNull==5);r.phase="import";
            AssetDatabase.DisallowAutoRefresh();try{Directory.CreateDirectory(root);created=true;
                File.WriteAllText(Path.Combine(root,"control.compute"),"#pragma kernel GTControlA GT_SLOT_A\n#pragma kernel GTControlB GT_SLOT_B\n#pragma only_renderers vulkan\n#pragma target 5.0\n#if defined(GT_SLOT_A)\nRWStructuredBuffer<uint> gtData;\n[numthreads(2,1,1)] void GTControlA(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n#endif\n#if defined(GT_SLOT_B)\nRWStructuredBuffer<uint> gtData;\n[numthreads(3,1,1)] void GTControlB(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n#endif\n");
                foreach(var o in objs){var dst=Absolute(o);Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(Path.Combine(Priv,o.file),dst,false);File.Copy(Path.Combine(Priv,o.file+".meta"),dst+".meta",false);}
            }finally{AssetDatabase.AllowAutoRefresh();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var ctl=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/control.compute");Need(ctl!=null&&ctl.HasKernel("GTControlA")&&ctl.HasKernel("GTControlB")&&ctl.FindKernel("GTControlA")==0&&ctl.FindKernel("GTControlB")==1);
            ctl.GetKernelThreadGroupSizes(0,out uint ax,out uint ay,out uint az);ctl.GetKernelThreadGroupSizes(1,out uint bx,out uint by,out uint bz);
            r.controlPass=ax==2&&ay==1&&az==1&&bx==3&&by==1&&bz==1;Need(r.controlPass);r.phase="query";
            foreach(var o in objs){var path=Relative(o);var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
                if(shader!=null){r.importedObjects++;
                    if(AssetDatabase.AssetPathToGUID(path)==o.guid&&AssetDatabase.GUIDToAssetPath(o.guid)==path){r.guidMatches++;if(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(shader,out string g,out long local)&&g==o.guid&&local==7200000)r.localFileIdMatches++;}
                    if(shader.name==o.originalName)r.originalNameMatches++;
                    if(o.keyJoined){var source=Resources.Load<ComputeShader>(o.sourceKey);var exported=Resources.Load<ComputeShader>(o.exportedKey);if(source!=null)r.sourceKeyLoads++;if(exported!=null)r.exportKeyLoads++;if(source==shader&&exported==shader)r.sameImportedObject++;}
                    var imp=AssetImporter.GetAtPath(path);if(imp!=null&&imp.GetType().Name=="ComputeShaderImporter")r.importerMatches++;
                    for(int j=0;j<o.kernels.Length;j++){var k=o.kernels[j];try{if(!shader.HasKernel(k.name))continue;r.hasKernel++;if(shader.FindKernel(k.name)!=j)continue;r.indexExact++;
                        shader.GetKernelThreadGroupSizes(j,out uint x,out uint y,out uint z);if(x>0&&y>0&&z>0){r.workgroupReturned++;if(x==k.x&&y==k.y&&z==k.z){r.workgroupExact++;if(o.kernels.Length==1)r.singletonExact++;else r.multiExact++;}}}catch(Exception){}}
                }
                var abs=Absolute(o);
                Need(Hash(abs)==o.sha&&Hash(Path.Combine(Priv,o.file))==o.sha&&Hash(Path.Combine(Priv,o.file+".meta"))==o.metaSha);
                if(Hash(abs+".meta")==o.metaSha)r.metaByteMatches++;r.sourceUnchanged++;
            }Need(r.importedObjects==7&&r.importerMatches==7&&r.guidMatches==7&&r.localFileIdMatches==7&&r.originalNameMatches==7&&r.metaByteMatches==7&&r.sourceUnchanged==7&&r.hasKernel==10&&r.indexExact==10&&r.workgroupExact==10&&r.sourceKeyLoads==5&&r.exportKeyLoads==5&&r.sameImportedObject==5);complete=true;
        }catch(Exception){}
        finally{try{if(created){AssetDatabase.DisallowAutoRefresh();try{Directory.Delete(root,true);File.Delete(root+".meta");var resources=Path.Combine(Application.dataPath,"Resources");if(Directory.Exists(resources))Directory.Delete(resources,true);File.Delete(resources+".meta");}finally{AssetDatabase.AllowAutoRefresh();}AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}r.targetsRemoved=Empty(root);if(complete&&r.targetsRemoved)r.phase="complete";}catch(Exception){}
            try{File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true));}finally{EditorApplication.Exit(r.phase=="complete"?0:1);}}
    }
}
