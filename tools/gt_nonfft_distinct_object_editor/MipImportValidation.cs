// Isolated object assembly probe. No player or dispatch.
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
    [Serializable] sealed class Obj { public string file,sha; public Kernel[] kernels; public bool directive; public int collateral; }
    [Serializable] sealed class Query { public Obj[] objects; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,vulkan,controlPass,targetsRemoved;
        public int objects,importedObjects,importerMatches,entries,hasKernel,indexExact,workgroupReturned,workgroupExact,sourceUnchanged,singletonExact,multiExact;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_distinct_gate");}
    static string Arg(string key){var a=Environment.GetCommandLineArgs();var i=Enumerable.Range(0,a.Length).Where(n=>a[n]==key).ToArray();Need(i.Length==1&&i[0]+1<a.Length);return a[i[0]+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=2*1024*1024+2048);using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();}
    static bool Empty(string root)=>!Directory.Exists(root)&&!File.Exists(root+".meta")&&!Directory.GetFiles(Application.dataPath,"*.compute",SearchOption.AllDirectories).Any();
    public static void Run(){
        var r=new Result{unityVersion=Application.unityVersion,phase="guard"};var root=Path.Combine(Application.dataPath,"Probe");bool created=false,complete=false;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.supportsComputeShaders;Need(r.vulkan&&Empty(root));r.phase="admit";
            var objs=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).objects;Need(objs!=null&&objs.Length==7);
            for(int i=0;i<objs.Length;i++){var o=objs[i];Need(o.file==i+".compute"&&Hash(Path.Combine(Priv,o.file))==o.sha&&o.kernels!=null&&(o.kernels.Length==1||o.kernels.Length==2)&&o.kernels.Select(k=>k.name).Distinct().Count()==o.kernels.Length);
                foreach(var k in o.kernels){Need(Regex.IsMatch(k.name,@"^[A-Za-z_][A-Za-z0-9_]{0,127}$")&&k.x>0&&k.y>0&&k.z>0&&(ulong)k.x*k.y*k.z<=1024);r.entries++;}r.objects++;}
            Need(r.entries==10&&objs.Count(o=>o.kernels.Length==1)==4);r.phase="import";
            AssetDatabase.DisallowAutoRefresh();try{Directory.CreateDirectory(root);created=true;
                File.WriteAllText(Path.Combine(root,"control.compute"),"#pragma kernel GTControlA GT_SLOT_A\n#pragma kernel GTControlB GT_SLOT_B\n#pragma only_renderers vulkan\n#pragma target 5.0\n#if defined(GT_SLOT_A)\nRWStructuredBuffer<uint> gtData;\n[numthreads(2,1,1)] void GTControlA(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n#endif\n#if defined(GT_SLOT_B)\nRWStructuredBuffer<uint> gtData;\n[numthreads(3,1,1)] void GTControlB(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n#endif\n");
                foreach(var o in objs)File.Copy(Path.Combine(Priv,o.file),Path.Combine(root,o.file),false);
            }finally{AssetDatabase.AllowAutoRefresh();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var ctl=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/control.compute");Need(ctl!=null&&ctl.HasKernel("GTControlA")&&ctl.HasKernel("GTControlB")&&ctl.FindKernel("GTControlA")==0&&ctl.FindKernel("GTControlB")==1);
            ctl.GetKernelThreadGroupSizes(0,out uint ax,out uint ay,out uint az);ctl.GetKernelThreadGroupSizes(1,out uint bx,out uint by,out uint bz);
            r.controlPass=ax==2&&ay==1&&az==1&&bx==3&&by==1&&bz==1;Need(r.controlPass);r.phase="query";
            foreach(var o in objs){var path="Assets/Probe/"+o.file;var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
                if(shader!=null){r.importedObjects++;var imp=AssetImporter.GetAtPath(path);if(imp!=null&&imp.GetType().Name=="ComputeShaderImporter")r.importerMatches++;
                    for(int j=0;j<o.kernels.Length;j++){var k=o.kernels[j];try{if(!shader.HasKernel(k.name))continue;r.hasKernel++;if(shader.FindKernel(k.name)!=j)continue;r.indexExact++;
                        shader.GetKernelThreadGroupSizes(j,out uint x,out uint y,out uint z);if(x>0&&y>0&&z>0){r.workgroupReturned++;if(x==k.x&&y==k.y&&z==k.z){r.workgroupExact++;if(o.kernels.Length==1)r.singletonExact++;else r.multiExact++;}}}catch(Exception){}}
                }
                Need(Hash(Path.Combine(root,o.file))==o.sha&&Hash(Path.Combine(Priv,o.file))==o.sha);r.sourceUnchanged++;
            }complete=true;
        }catch(Exception){}
        finally{try{if(created){AssetDatabase.DisallowAutoRefresh();try{Directory.Delete(root,true);File.Delete(root+".meta");}finally{AssetDatabase.AllowAutoRefresh();}AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}r.targetsRemoved=Empty(root);if(complete&&r.targetsRemoved)r.phase="complete";}catch(Exception){}
            try{File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true));}finally{EditorApplication.Exit(r.phase=="complete"?0:1);}}
    }
}
