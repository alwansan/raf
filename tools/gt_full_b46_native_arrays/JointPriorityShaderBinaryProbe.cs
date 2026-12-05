// Private compiler diagnostic only. Never export shader bytes or source messages.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

public static class JointPriorityShaderBinaryProbe {
    const string Priv="/github/workspace/gt-mip-import-private/native-join";
    [Serializable] sealed class Plan {
        public int schema;
        public Item[] shaders;
    }
    [Serializable] sealed class Item {
        public string asset,sha256,guid;public long fileId;
        public int[] routes,subPassCounts;
        public int consumers;
    }
    [Serializable] sealed class Route {
        public int pass,ordinal,bytes;
        public string sha256;
        public bool preprocessSuccess,markerExact,compileSuccess,errors,exception;
    }
    static long totalBytes=0;
    [Serializable] sealed class Row {
        public List<Route> routes=new List<Route>();
        public int shaderIndex,expectedPasses,actualPasses,expectedRoutes,consumers,visitedRoutes,preprocessSuccess,markerExact,
            compileAttempted,compileSuccess,nonemptyBytecode,errorStages,exceptionStages,fullyVerifiedStages,fullyVerifiedPairs;
        public bool identity,imported,serializedScope,importHasError,complete;
        public string phase="not_entered";
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,cleanup,planScope;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles;
        public Row[] rows;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_original_array_compile_gate");}
    static string Arg(string k){
        var a=Environment.GetCommandLineArgs();var h=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(h.Length==1&&h[0]+1<a.Length);return a[h[0]+1];
    }
    static string Hash(string path){
        var f=new FileInfo(path);Need(f.Exists&&f.Length>0&&f.Length<=64L*1024*1024);
        using(var sha=SHA256.Create())using(var stream=File.OpenRead(path))
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();
    }
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);
        var r=new Dictionary<string,string>(StringComparer.Ordinal);
        foreach(var p in files){
            var f=new FileInfo(p);Need(f.Length>=0&&f.Length<=64L*1024*1024);
            using(var sha=SHA256.Create())using(var stream=File.OpenRead(p))
                r.Add(p,Convert.ToBase64String(sha.ComputeHash(stream)));
        }
        return r;
    }
    static void ObservePair(ShaderData.Pass pass,string[] keywords,string marker,Row r,int p,int v){
        var q=new Route{pass=p,ordinal=v};r.routes.Add(q);
        try{
            // Actual API calibration proved that the Vertex request returns
            // the combined runtime snippet table and complete preprocessed code.
            var pp=pass.PreprocessVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,true);
            q.preprocessSuccess=pp.Success;
            var text=pp.PreprocessedCode??"";
            Need(text.Length<=64*1024*1024);
            var markers=Regex.Matches(text,@"\bgt_array_diag_marker_p\d+_v\d+\b").Cast<Match>().Select(m=>m.Value).Distinct().ToArray();
            q.markerExact=pp.Success&&markers.Length==1&&markers[0]==marker;
            q.errors=pp.Messages!=null&&pp.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
            var result=pass.CompileVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,false);
            q.compileSuccess=result.Success;
            q.errors|=result.Messages!=null&&result.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
            var raw=result.ShaderData??new byte[0];
            Need(raw.Length<=16*1024*1024);
            if(q.markerExact&&q.compileSuccess&&!q.errors&&raw.Length>0){
                Need(totalBytes+raw.Length<=512L*1024*1024);
                string file=Path.Combine(Priv,"combined-"+r.shaderIndex.ToString("D2")+"-"+p.ToString("D2")+"-"+v.ToString("D4")+".bin");
                Need(!File.Exists(file));
                File.WriteAllBytes(file,raw);q.sha256=Hash(file);q.bytes=raw.Length;totalBytes+=raw.Length;
            }
        }catch(Exception){q.exception=true;}
        r.visitedRoutes++;
    }
    static void Observe(Item item,Row r){
        r.expectedPasses=item.routes.Length;r.expectedRoutes=item.routes.Sum();r.consumers=item.consumers;
        try{
            r.phase="identity";
            string disk=Path.Combine(Application.dataPath,item.asset.Substring("Assets/".Length));
            r.identity=Hash(disk)==item.sha256;Need(r.identity);
            r.phase="import";
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(item.asset);
            r.imported=shader!=null;if(!r.imported)return;
            string g;long f;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(shader,out g,out f)&&g==item.guid&&f==item.fileId&&AssetDatabase.GUIDToAssetPath(g)==item.asset);
            r.importHasError=ShaderUtil.ShaderHasError(shader);
            var data=ShaderUtil.GetShaderData(shader);
            if(data.SerializedSubshaderCount!=item.subPassCounts.Length)return;
            var passes=new List<ShaderData.Pass>();
            for(int s=0;s<item.subPassCounts.Length;s++){
                var sub=data.GetSerializedSubshader(s);if(sub==null)return;
                r.actualPasses+=sub.PassCount;
                if(sub.PassCount!=item.subPassCounts[s])return;
                for(int p=0;p<sub.PassCount;p++){var pass=sub.GetPass(p);Need(pass!=null);passes.Add(pass);}
            }
            r.serializedScope=passes.Count==r.expectedPasses;if(!r.serializedScope)return;
            r.phase="variants";
            for(int p=0;p<item.routes.Length;p++){
                var pass=passes[p];
                for(int v=0;v<item.routes[p];v++){
                    string[] kw=v==0?new string[0]:new[]{"GT_ARRAY_DIAG_P"+p+"_V"+v};
                    string marker="gt_array_diag_marker_p"+p+"_v"+v;
                    ObservePair(pass,kw,marker,r,p,v);
                }
            }
            r.phase="complete";r.complete=true;
        }catch(Exception){}
    }
    public static void RunJoint(string runId){
        var r=new Report{runId=runId,unityVersion=Application.unityVersion};
        try{
            Need(Regex.IsMatch(runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")=="/github/workspace/gt-mip-import-private"&&r.unityVersion=="2021.3.45f2");
            // Priv is native-join, immediately below gt-mip-import-private.
            // Use the same authenticated run guard as the main material probe.
            string guard=Path.GetFullPath(Path.Combine(Priv,"../editor-output-private"));
            Need(guard=="/github/workspace/gt-mip-import-private/editor-output-private"&&File.ReadAllText(guard).Trim()==runId);r.guardVerified=true;
            r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(Priv,"joint-compile-plan.json")));
            Need(plan!=null&&plan.schema==1&&plan.shaders!=null&&plan.shaders.Length==1);
            var item=plan.shaders[0];Need(item!=null&&Regex.IsMatch(item.asset,@"^Assets/GTNativeShaders/shader-00[0-7]\.shader$")&&Regex.IsMatch(item.sha256,@"^[0-9a-f]{64}$")&&Regex.IsMatch(item.guid,@"^[0-9a-f]{32}$")&&item.fileId==4800000&&item.routes!=null&&item.routes.Length==4&&item.routes.All(n=>n>0&&n<=33)&&item.routes.Sum()==33&&item.consumers==5883&&item.subPassCounts!=null&&item.subPassCounts.SequenceEqual(new[]{4}));
            r.planScope=true;r.rows=new[]{new Row{shaderIndex=0}};r.phase="observations";
            Observe(item,r.rows[0]);r.phase="complete";
        }catch(Exception){}finally{
            File.WriteAllText(Path.Combine(Priv,"joint-compiler-result.json"),JsonUtility.ToJson(r,true));
        }
    }
}
