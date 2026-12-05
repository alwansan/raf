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

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Plan {
        public int schema;
        public Item[] shaders;
    }
    [Serializable] sealed class Item {
        public string asset,sha256;
        public int[] routes,subPassCounts,masks;
        public bool engineRouted;
        public int consumers;
    }
    [Serializable] sealed class Route {
        public int pass,ordinal,bytes,mask,vertexPreprocessLength,vertexMarkerCount,fragmentPreprocessLength,fragmentMarkerCount,compilerByteCount;
        public string sha256;
        public bool preprocessSuccess,markerExact,fragmentPreprocessSuccess,fragmentMarkerExact,fragmentPreprocessErrors,fragmentPreprocessException,compileSuccess,errors,exception;
    }
    static long totalBytes=0;
    static readonly string[] Public={"DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON"};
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
    static void ObservePair(ShaderData.Pass pass,string[] keywords,string marker,Row r,int p,int v,int mask){
        var q=new Route{pass=p,ordinal=v,mask=mask};r.routes.Add(q);
        try{
            // Actual API calibration proved that the Vertex request returns
            // the combined runtime snippet table and complete preprocessed code.
            var pp=pass.PreprocessVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,true);
            q.preprocessSuccess=pp.Success;
            var text=pp.PreprocessedCode??"";
            Need(text.Length<=64*1024*1024);q.vertexPreprocessLength=text.Length;
            var markers=Regex.Matches(text,@"\bgt_array_diag_marker_p\d+_v\d+\b").Cast<Match>().Select(m=>m.Value).Distinct().ToArray();
            q.vertexMarkerCount=markers.Length;q.markerExact=pp.Success&&markers.Length==1&&markers[0]==marker;
            q.errors=pp.Messages!=null&&pp.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
            // Calibration run 47380685020: Fragment preprocessing returns
            // empty even when its API result succeeds. Observe independently;
            // the combined Vertex request provides both validated binary stages.
            try {
                var fp=pass.PreprocessVariant(ShaderType.Fragment,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,true);
                q.fragmentPreprocessSuccess=fp.Success;
                var fragmentText=fp.PreprocessedCode??"";Need(fragmentText.Length<=64*1024*1024);
                q.fragmentPreprocessLength=fragmentText.Length;
                var fm=Regex.Matches(fragmentText,@"\bgt_array_diag_marker_p\d+_v\d+\b").Cast<Match>().Select(m=>m.Value).Distinct().ToArray();
                q.fragmentMarkerCount=fm.Length;q.fragmentMarkerExact=fp.Success&&fm.Length==1&&fm[0]==marker;
                q.fragmentPreprocessErrors=fp.Messages!=null&&fp.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
            }catch(Exception){q.fragmentPreprocessException=true;}
            var result=pass.CompileVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,false);
            q.compileSuccess=result.Success;
            q.errors|=result.Messages!=null&&result.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
            var raw=result.ShaderData??new byte[0];
            Need(raw.Length<=16*1024*1024);q.compilerByteCount=raw.Length;
            if(q.preprocessSuccess&&q.markerExact&&q.compileSuccess&&!q.errors&&raw.Length>0){
                Need(totalBytes+raw.Length<=512L*1024*1024);
                string file=Path.Combine(Priv,"combined-"+r.shaderIndex.ToString("D2")+"-"+p.ToString("D2")+"-"+v.ToString("D4")+".bin");
                Need(!File.Exists(file));
                File.WriteAllBytes(file,raw);q.sha256=Hash(file);q.bytes=raw.Length;totalBytes+=raw.Length;
            }
        }catch(Exception){q.exception=true;}
        r.visitedRoutes++;
    }
    static void Observe(Item item,Row r){
        r.expectedPasses=item.routes.Length;r.expectedRoutes=item.routes[0];r.consumers=item.consumers;
        try{
            r.phase="identity";
            string disk=Path.Combine(Application.dataPath,item.asset.Substring("Assets/".Length));
            r.identity=Hash(disk)==item.sha256;Need(r.identity);
            r.phase="import";
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(item.asset);
            r.imported=shader!=null;if(!r.imported)return;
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
            for(int p=0;p<1;p++){
                var pass=passes[p];
                for(int v=0;v<item.routes[p];v++){
                    int mask=item.masks[v];
                    string[] kw=item.engineRouted?Public.Where((k,i)=>(mask&(1<<i))!=0).ToArray():v==0?new string[0]:new[]{"GT_ARRAY_DIAG_P"+p+"_V"+v};
                    string marker="gt_array_diag_marker_p"+p+"_v"+v;
                    ObservePair(pass,kw,marker,r,p,v,mask);
                }
            }
            r.phase="complete";r.complete=true;
        }catch(Exception){}
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        try{
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(Priv,"compile-plan.json")));
            Need(plan!=null&&plan.schema==1&&plan.shaders!=null&&plan.shaders.Length==2);
            for(int i=0;i<plan.shaders.Length;i++){
                var item=plan.shaders[i];Need(item!=null&&item.asset=="Assets/GTPrivateArray/"+i.ToString("D2")+".shader"
                    &&Regex.IsMatch(item.sha256,@"^[0-9a-f]{64}$")&&item.routes!=null&&item.routes.Length>0&&item.routes.Length<=20
                    &&item.routes.Length==4&&item.routes[0]==16&&item.routes.Sum()==41&&item.masks!=null&&item.masks.Length==16&&item.masks.OrderBy(x=>x).SequenceEqual(Enumerable.Range(0,16).Select(x=>2*x+1))&&item.engineRouted==(i==1)&&item.routes.All(n=>n>0&&n<=1024)&&item.consumers>0&&item.consumers>=0&&item.consumers<=9090&&item.subPassCounts!=null&&item.subPassCounts.Length>0&&item.subPassCounts.All(n=>n>0)&&item.subPassCounts.Sum()==item.routes.Length);
            }
            Need(plan.shaders.All(x=>x.consumers==5883)&&plan.shaders[0].masks.SequenceEqual(plan.shaders[1].masks));
            r.rows=Enumerable.Range(0,plan.shaders.Length).Select(i=>new Row{shaderIndex=i}).ToArray();
            r.planScope=true;before=Snapshot();r.phase="observations";
            for(int i=0;i<plan.shaders.Length;i++)Observe(plan.shaders[i],r.rows[i]);
            r.phase="complete";
        }catch(Exception){}finally{
            if(before!=null)try{
                var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));
                r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));
                r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);
                r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;
            }catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
}
