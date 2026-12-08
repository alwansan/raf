// Runner-private observation of existing original-derived Pass0 camera windows.
// No change to shader source, materials, coefficients, mesh or camera state.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;

public static partial class PriorityNativeRendererContext {
    [Serializable] sealed class SHLiveStaticRow {
        public int mask,target,ordinal,bytes;
        public bool preprocessed,markerExact,compiled,error,exception;
        public string sha256;
    }
    [Serializable] sealed class SHLiveStaticReport {
        public bool shaderExact,planExact,complete;
        public string shaderSha,planSha;
        public List<SHLiveStaticRow> rows=new List<SHLiveStaticRow>();
    }
    static bool shLiveStaticAttempted;
    static void SHLiveCompile(Shader native) {
        if(shLiveStaticAttempted)return;
        shLiveStaticAttempted=true;
        var r=new SHLiveStaticReport();
        string root=Path.Combine(Priv,"sh-live-static");
        try {
            Need(!Directory.Exists(root));Directory.CreateDirectory(root);
            var scope=JsonUtility.FromJson<SHScopePin>(File.ReadAllText(Path.Combine(Priv,"sh-pass0-scope-plan.json")));
            var geometry=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(Priv,"draw-geometry-plan.json")));
            string planPath=Path.Combine(Priv,"engine-camera-plan.json");
            r.shaderSha=HashFile(Path.Combine(Priv,"sh-pass0-native.shader"));
            r.planSha=HashFile(planPath);
            r.shaderExact=scope.schema==1&&r.shaderSha==scope.nativeSha&&HashFile(Full("Assets/sh-pass0-native.shader"))==r.shaderSha
                &&AssetDatabase.GetAssetPath(native)=="Assets/sh-pass0-native.shader"&&native.passCount==1&&!ShaderUtil.ShaderHasError(native);
            r.planExact=r.planSha==geometry.engineCameraPlanSha;
            Need(r.shaderExact&&r.planExact);
            var plan=JsonUtility.FromJson<EnginePlan>(File.ReadAllText(planPath));
            Need(plan.schema==1&&plan.routes.Length==16);
            var data=ShaderUtil.GetShaderData(native);
            Need(data.SerializedSubshaderCount==1);
            var sub=data.GetSerializedSubshader(0);Need(sub!=null&&sub.PassCount==1);
            var pass=sub.GetPass(0);Need(pass!=null);
            foreach(int mask in new[]{3,19})for(int target=0;target<2;target++){
                var route=plan.routes.Single(x=>x.mask==mask&&x.partition=="paired");
                var q=new SHLiveStaticRow{mask=mask,target=target,ordinal=route.ordinal};r.rows.Add(q);
                try{
                    var bt=target==0?BuildTarget.StandaloneLinux64:BuildTarget.Android;
                    string[] kw=Public.Where((k,i)=>(mask&(1<<i))!=0).ToArray();
                    var pp=pass.PreprocessVariant(ShaderType.Vertex,kw,ShaderCompilerPlatform.Vulkan,bt,true);
                    q.preprocessed=pp.Success;
                    var text=pp.PreprocessedCode??"";
                    Need(text.Length<=64*1024*1024);
                    var matches=System.Text.RegularExpressions.Regex.Matches(text,@"\bgt_array_diag_marker_p\d+_v\d+\b")
                        .Cast<System.Text.RegularExpressions.Match>().Select(x=>x.Value).Distinct().ToArray();
                    q.markerExact=matches.Length==1&&matches[0]=="gt_array_diag_marker_p0_v"+route.ordinal;
                    q.error=pp.Messages!=null&&pp.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
                    var result=pass.CompileVariant(ShaderType.Vertex,kw,ShaderCompilerPlatform.Vulkan,bt,false);
                    q.compiled=result.Success;
                    q.error|=result.Messages!=null&&result.Messages.Any(m=>m.severity==ShaderCompilerMessageSeverity.Error);
                    var raw=result.ShaderData??new byte[0];Need(raw.Length<=16*1024*1024);
                    if(q.preprocessed&&q.markerExact&&q.compiled&&!q.error&&raw.Length>0){
                        string f=Path.Combine(root,"candidate-"+mask+"-"+target+".bin");
                        using(var stream=new FileStream(f,FileMode.CreateNew,FileAccess.Write))stream.Write(raw,0,raw.Length);
                        q.bytes=raw.Length;q.sha256=HashFile(f);
                    }
                }catch(Exception){q.exception=true;}
            }
            r.complete=r.rows.Count==4&&HashFile(Path.Combine(Priv,"sh-pass0-native.shader"))==r.shaderSha
                &&HashFile(Full("Assets/sh-pass0-native.shader"))==r.shaderSha&&HashFile(planPath)==r.planSha;
        }catch(Exception){}
        finally{if(Directory.Exists(root))File.WriteAllText(Path.Combine(root,"report.json"),JsonUtility.ToJson(r,true));}
    }
    static Color[] SHLiveDraw(Camera cam,MeshRenderer a,MeshRenderer b,Material mat,Texture2D read,int band,int arm,int step,bool clear){
        // Six independent windows and matched clear controls, exactly one
        // band/step per arm. Other 30 original frames are unchanged.
        if(band!=1||step!=0)return DualPixels(cam,a,b,mat,read);
        Need(SHAttachWitness>=0&&SHAttachWitness<3&&(arm==0||arm==1)&&clear==(mat==null));
        var ma=a.GetComponent<MeshFilter>().sharedMesh;var mb=b.GetComponent<MeshFilter>().sharedMesh;
        Need(ma!=null&&ma==mb);
        var nonzero=Enumerable.Range(0,ma.subMeshCount).Where(i=>ma.GetIndexCount(i)>0).ToArray();
        Need(nonzero.Length==1&&ma.GetTopology(nonzero[0])==MeshTopology.Triangles);
        uint count=ma.GetIndexCount(nonzero[0]);Need(count>0&&count<=1000000);
        if(!clear)Need(mat.passCount==1&&AssetDatabase.GetAssetPath(mat.shader)=="Assets/sh-pass0-native.shader"&&mat.enableInstancing==(arm==1));
        string root=Path.Combine(Path.GetDirectoryName(Priv),"vktrace");
        string label="w"+SHAttachWitness+"-a"+arm+(clear?"-clear":"-draw");
        string marker=Path.Combine(root,"capture.marker"),done=Path.Combine(root,label+".done");
        Need(Directory.Exists(root)&&!File.Exists(marker)&&!File.Exists(marker+".tmp")&&!File.Exists(done));
        try {
            File.WriteAllText(marker+".tmp",label+"\n");File.Move(marker+".tmp",marker);
            var pixels=DualPixels(cam,a,b,mat,read);
            Need(cam.actualRenderingPath==RenderingPath.Forward&&a.enabled==!clear&&b.enabled==!clear);
            using(var f=new StreamWriter(new FileStream(done,FileMode.CreateNew,FileAccess.Write)))
                f.Write(count.ToString(System.Globalization.CultureInfo.InvariantCulture));
            return pixels;
        }finally{
            if(File.Exists(marker))File.Delete(marker);
            if(File.Exists(marker+".tmp"))File.Delete(marker+".tmp");
        }
    }
}
