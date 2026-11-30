using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class Fire34LivePipeline
{
    [Serializable] sealed class Item {public string rel,guid,sha,metaSha;public long fileId;}
    [Serializable] sealed class Packet {
        public string runId,peerGuid,slot,rawSha;public long peerFileId;
        public Item[] items;public float[] uv;public string[] keywords;
        public int filterMode,aniso,biasBits,wrapU,wrapV,wrapW;public bool srgb,inferAlpha;
    }
    [Serializable] sealed class Result {
        public string runId,phase;
        public bool unityVersion,vulkan,exactCopy,shaderIdentity,materialIdentity,textureIdentity,shaderReference,
            textureReference,peerBuiltin,textureDescriptor,sampler,uv,keywords,rawReadable,rawMatched,shaderClean,
            controlMask,originalMask,repeatDraw,originalDrawFinite,inferAlpha,drawAttempted;
        public int changedRgbPixels,controlChangedRgbPixels,inferredPositiveAlphaPixels,metaAfterMatch;
    }
    [Serializable] sealed class Level {public int level;public float[] alpha;}
    [Serializable] sealed class Alpha {public string runId;public Level[] levels;}
    static void Need(bool b){if(!b)throw new InvalidOperationException("PrivateImportContract");}
    static string Sha(byte[] b){using(var s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static string ShaFile(string p){return Sha(File.ReadAllBytes(p));}
    static int Bits(float v){return BitConverter.ToInt32(BitConverter.GetBytes(v),0);}
    static void Write(string p,object data){
        string tmp=p+".tmp";Need(!File.Exists(p)&&!File.Exists(tmp));
        using(var s=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            var b=System.Text.Encoding.UTF8.GetBytes(JsonUtility.ToJson(data,true));s.Write(b,0,b.Length);s.Flush(true);}
        File.Move(tmp,p);
    }
    static void Check(string p,Result r,int n,string phase){r.phase=phase;Write(Path.Combine(p,"checkpoint-"+n.ToString("D2")+".json"),r);}
    static bool Ident(UnityEngine.Object obj,string guid,long id){
        return obj!=null && AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long i)
            && String.Equals(g,guid,StringComparison.OrdinalIgnoreCase)&&i==id;
    }
    static T Resolve<T>(Item i) where T:UnityEngine.Object{
        string path="Assets/Selected/"+i.rel;
        Need(AssetDatabase.GUIDToAssetPath(i.guid)==path);
        var found=AssetDatabase.LoadAllAssetsAtPath(path).OfType<T>().Where(x=>Ident(x,i.guid,i.fileId)).ToArray();
        Need(found.Length==1);return found[0];
    }
    static bool Peer(Packet p){
        if(p.items.Length==4){var m=Resolve<Material>(p.items[3]);return Ident(m.shader,p.peerGuid,p.peerFileId);}
        // Exact built-in ID only. Never fall back to Shader.Find or shader names.
        string path=AssetDatabase.GUIDToAssetPath(p.peerGuid);
        if(String.IsNullOrEmpty(path))return false;
        return AssetDatabase.LoadAllAssetsAtPath(path).OfType<Shader>().Count(x=>Ident(x,p.peerGuid,p.peerFileId))==1;
    }
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static bool Near(float a,float b){return Mathf.Abs(a-b)<=0.0005f;}
    static Color[] Capture(Material m,Mesh mesh,RenderTexture rt,Color background,int pass=0,string captureName=null){
        var old=RenderTexture.active;var cmd=new CommandBuffer();Texture2D read=null;string marker=null;
        try{
            cmd.SetRenderTarget(rt);cmd.ClearRenderTarget(true,true,background);
            cmd.SetViewProjectionMatrices(Matrix4x4.identity,GL.GetGPUProjectionMatrix(Matrix4x4.identity,true));
            cmd.DrawMesh(mesh,Matrix4x4.identity,m,0,pass);
            if(captureName!=null){
                string cap=Path.Combine(Directory.GetParent(Directory.GetParent(Application.dataPath).FullName).FullName,"gt-fire34-unity-private","live-api");
                marker=Path.Combine(cap,"marker");
                Need(Directory.Exists(cap)&&!File.Exists(marker)&&!File.Exists(marker+".tmp"));
                File.WriteAllText(marker+".tmp",captureName+"\n");File.Move(marker+".tmp",marker);
            }
            Graphics.ExecuteCommandBuffer(cmd);
            RenderTexture.active=rt;
            read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
            read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);read.Apply(false,false);
            return read.GetPixels();
        }finally{if(marker!=null&&File.Exists(marker))File.Delete(marker);RenderTexture.active=old;cmd.Release();if(read!=null)UnityEngine.Object.DestroyImmediate(read);}
    }
    static int Changed(Color[] pixels,Color bg){
        return pixels.Count(c=>!Near(c.r,bg.r)||!Near(c.g,bg.g)||!Near(c.b,bg.b));
    }
    static bool Clean(Shader s){return !ShaderUtil.ShaderHasError(s)&&
        !ShaderUtil.GetShaderMessages(s).Any(x=>x.severity.ToString()=="Error");}
    [Serializable] sealed class FrameSet {public float[] black,gray,repeat,control;[NonSerialized] public int authoredInputPixels;}
    [Serializable] sealed class Arm {public string runId,arm,shaderSha;public bool referencesAndFilesVerified,authoredInputReadbackVerified;public int authoredInputPixels;public FrameSet frames;}
    [Serializable] sealed class SplitArm {public string name,sha;}
    [Serializable] sealed class Lane {public int index,component;public string kind,name;public float expected;}
    [Serializable] sealed class LaneRead {public int index,rawBits,linearBits;public bool available;public float raw,linear;}
    [Serializable] sealed class PropertyRead {public string runId,arm,shaderSha;public LaneRead[] lanes;}
    [Serializable] sealed class Proof {public string runId,baselineSha;public SplitArm[] arms;public Lane[] lanes;}
    [Serializable] sealed class Completed {public string runId;public bool baselineRestored,allArmsVerified;}
    static float[] Flatten(Color[] v){return v.SelectMany(c=>new[]{c.r,c.g,c.b,c.a}).ToArray();}
    static int VerifyAuthoredStreams(Material control,Mesh mesh,RenderTexture rt,Color bg,Color[] coverage,Vector2 uv,Color c,string captureName){
        Need(control.passCount==3&&Clean(control.shader));
        var uvRg=Capture(control,mesh,rt,bg,1,captureName+"-canary");var ba=Capture(control,mesh,rt,bg,2);
        int covered=0;
        for(int i=0;i<coverage.Length;i++){
            bool inside=!Near(coverage[i].r,bg.r)||!Near(coverage[i].g,bg.g)||!Near(coverage[i].b,bg.b);
            var a=uvRg[i];var b=ba[i];
            if(inside){
                covered++;
                Need(Near(a.r,uv.x)&&Near(a.g,uv.y)&&Near(a.b,c.r)&&Near(a.a,c.g)
                     &&Near(b.r,c.b)&&Near(b.g,c.a)&&Near(b.b,.625f)&&Near(b.a,.25f));
            }else{
                Need(Near(a.r,bg.r)&&Near(a.g,bg.g)&&Near(a.b,bg.b)&&Near(a.a,bg.a)
                     &&Near(b.r,bg.r)&&Near(b.g,bg.g)&&Near(b.b,bg.b)&&Near(b.a,bg.a));
            }
        }
        Need(covered==484);return covered;
    }
    static FrameSet Draw(Material mat,Packet p,Result r,int stimulus=0,string captureName=null){
        if(!SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat))return null;
        Mesh mesh=null;RenderTexture rt=null;Material control=null;
        try{
            var c=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Control.shader");
            Need(c!=null&&c.isSupported);
            control=new Material(c);
            mesh=new Mesh();
            mesh.vertices=new[]{new Vector3(-.7f,-.7f,.2f),new Vector3(-.7f,.7f,.2f),new Vector3(.7f,.7f,.2f),new Vector3(.7f,-.7f,.2f)};
            Need(stimulus>=0&&stimulus<8);
            var uv=new Vector2(stimulus==1?.625f:.25f,stimulus==2?.125f:.75f);
            var col=new Color(stimulus==3?.25f:1f,stimulus==4?.5f:1f,stimulus==5?.625f:1f,stimulus==6?.125f:1f);
            mesh.uv=Enumerable.Repeat(uv,4).ToArray();
            mesh.colors=Enumerable.Repeat(col,4).ToArray();
            Need(mesh.uv.All(v=>v==uv)&&mesh.colors.All(v=>v==col));
            mesh.normals=Enumerable.Repeat(Vector3.forward,4).ToArray();
            mesh.tangents=Enumerable.Repeat(new Vector4(1,0,0,1),4).ToArray();
            mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateBounds();
            rt=new RenderTexture(32,32,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            rt.antiAliasing=1;Need(rt.Create());
            var a=new Color(0,0,0,.375f);var b=new Color(.5f,.5f,.5f,.375f);
            var canary=Capture(control,mesh,rt,a);
            r.controlChangedRgbPixels=Changed(canary,a);r.controlMask=canary.All(x=>Near(x.a,a.a));
            if(!r.controlMask||r.controlChangedRgbPixels==0||!Clean(c))return null;
            int inputPixels=VerifyAuthoredStreams(control,mesh,rt,a,canary,uv,col,captureName);
            r.drawAttempted=true;
            var x=Capture(mat,mesh,rt,a,0,captureName);var y=Capture(mat,mesh,rt,b);var z=Capture(mat,mesh,rt,a);
            r.originalDrawFinite=x.Concat(y).Concat(z).All(q=>Finite(q.r)&&Finite(q.g)&&Finite(q.b)&&Finite(q.a));
            r.originalMask=x.Concat(y).Concat(z).All(q=>Near(q.a,a.a));
            r.repeatDraw=x.Zip(z,(u,v)=>Near(u.r,v.r)&&Near(u.g,v.g)&&Near(u.b,v.b)&&Near(u.a,v.a)).All(k=>k);
            r.changedRgbPixels=Changed(x,a);
            // Only under authenticated SrcAlpha/OneMinusSrcAlpha + Add,
            // infer effective alpha from the background delta. Not a direct
            // unblended fragment read and not proof of original game geometry.
            if(p.inferAlpha&&r.originalDrawFinite&&r.originalMask&&r.repeatDraw){
                bool valid=true;int nonzero=0;
                for(int i=0;i<x.Length;i++){
                    float ar=1-2*(y[i].r-x[i].r),ag=1-2*(y[i].g-x[i].g),ab=1-2*(y[i].b-x[i].b);
                    if(ar<-.002f||ar>1.002f||!Near(ar,ag)||!Near(ar,ab)){valid=false;break;}
                    if(ar>.002f)nonzero++;
                }
                r.inferAlpha=valid;r.inferredPositiveAlphaPixels=valid?nonzero:0;
            }
            return new FrameSet{black=Flatten(x),gray=Flatten(y),repeat=Flatten(z),control=Flatten(canary),authoredInputPixels=inputPixels};
        }finally{
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);
            if(control!=null)UnityEngine.Object.DestroyImmediate(control);
        }
    }
    static Material CheckState(Packet p,string shaderSha){
        foreach(var item in p.items){
            string dst=Path.Combine(Application.dataPath,"Selected",item.rel);
            Need(ShaFile(dst)==(item==p.items[0]?shaderSha:item.sha)&&ShaFile(dst+".meta")==item.metaSha);
        }
        var shader=Resolve<Shader>(p.items[0]);var mat=Resolve<Material>(p.items[1]);var tex=Resolve<Texture2D>(p.items[2]);
        Need(mat.shader==shader&&mat.GetTexture(p.slot)==tex&&shader.isSupported&&mat.passCount==1&&Clean(shader)&&Peer(p));
        var scale=mat.GetTextureScale(p.slot);var offset=mat.GetTextureOffset(p.slot);
        Need(Bits(scale.x)==Bits(p.uv[0])&&Bits(scale.y)==Bits(p.uv[1])&&Bits(offset.x)==Bits(p.uv[2])&&Bits(offset.y)==Bits(p.uv[3]));
        Need(mat.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal).SequenceEqual(p.keywords.OrderBy(k=>k,StringComparer.Ordinal)));
        Need(tex.width==32&&tex.height==32&&tex.mipmapCount==6&&tex.format==TextureFormat.DXT5
            &&GraphicsFormatUtility.IsSRGBFormat(tex.graphicsFormat)==p.srgb&&(int)tex.filterMode==p.filterMode
            &&tex.anisoLevel==p.aniso&&Bits(tex.mipMapBias)==p.biasBits&&(int)tex.wrapModeU==p.wrapU
            &&(int)tex.wrapModeV==p.wrapV&&(int)tex.wrapModeW==p.wrapW);
        return mat;
    }
    static void RecordArm(string priv,Packet p,string name,string sha,FrameSet frames){
        Need(frames!=null);CheckState(p,sha);
        Write(Path.Combine(priv,"arm-"+name+".json"),new Arm{runId=p.runId,arm=name,shaderSha=sha,referencesAndFilesVerified=true,authoredInputReadbackVerified=frames.authoredInputPixels==484,authoredInputPixels=frames.authoredInputPixels,frames=frames});
    }
    static void ReadProperties(string priv,Packet p,Proof proof,string arm,string sha,Material mat){
        Need(proof.lanes!=null&&proof.lanes.Length==4);
        var values=new LaneRead[4];
        for(int i=0;i<4;i++){
            var lane=proof.lanes[i];Need(lane.index==i&&lane.component>=0&&lane.component<4&&Finite(lane.expected));
            var value=new LaneRead{index=i};
            if(lane.kind=="saved_color"||lane.kind=="saved_vector"||lane.kind=="saved_float"||lane.kind=="texture_transform"){
                Need(!String.IsNullOrEmpty(lane.name));
                value.available=mat.HasProperty(lane.name);
                if(value.available){
                    if(lane.kind=="saved_color"){
                        Color c=mat.GetColor(lane.name);value.raw=c[lane.component];value.linear=c.linear[lane.component];
                    }else if(lane.kind=="saved_vector"){
                        value.raw=mat.GetVector(lane.name)[lane.component];value.linear=value.raw;
                    }else if(lane.kind=="saved_float"){
                        Need(lane.component==0);value.raw=mat.GetFloat(lane.name);value.linear=value.raw;
                    }else{
                        Need(lane.name==p.slot);
                        Vector2 s=mat.GetTextureScale(lane.name),o=mat.GetTextureOffset(lane.name);
                        value.raw=new Vector4(s.x,s.y,o.x,o.y)[lane.component];value.linear=value.raw;
                    }
                }
            }else Need((lane.kind=="padding"||lane.kind=="unresolved_named")&&String.IsNullOrEmpty(lane.name));
            Need(Finite(value.raw)&&Finite(value.linear));value.rawBits=Bits(value.raw);value.linearBits=Bits(value.linear);values[i]=value;
        }
        CheckState(p,sha);
        Write(Path.Combine(priv,"props-"+arm+".json"),new PropertyRead{runId=p.runId,arm=arm,shaderSha=sha,lanes=values});
    }
    static void Experiment(string priv,Packet p,FrameSet baseline){
        var proof=JsonUtility.FromJson<Proof>(File.ReadAllText(Path.Combine(priv,"probe.json")));
        string[] names={"neutral_original","route","coord","sample1","color0","color1","neutral_source","literal_coord","literal_sample1","literal_color0","literal_color1","neutral_restored"};
        Need(proof!=null&&proof.runId==p.runId&&proof.baselineSha==p.items[0].sha
             &&proof.arms!=null&&proof.arms.Select(x=>x.name).SequenceEqual(names));
        string asset="Assets/Selected/"+p.items[0].rel;
        string dst=Path.Combine(Application.dataPath,"Selected",p.items[0].rel);
        var original=File.ReadAllBytes(Path.Combine(priv,p.items[0].rel));
        Need(Sha(original)==proof.baselineSha);
        RecordArm(priv,p,"baseline",proof.baselineSha,baseline);
        ReadProperties(priv,p,proof,"baseline",proof.baselineSha,CheckState(p,proof.baselineSha));
        string[] stimuli={"base","uv_x","uv_y","restore"};
        int done=0;bool rollback=false;
        try{
            foreach(var arm in proof.arms){
                var bytes=File.ReadAllBytes(Path.Combine(priv,"probe-"+arm.name+".shader"));
                Need(Sha(bytes)==arm.sha);
                File.WriteAllBytes(dst,bytes);
                AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var mat=CheckState(p,arm.sha);
                if(arm.name=="coord"||arm.name=="neutral_source"||arm.name=="literal_coord"||arm.name=="neutral_restored")
                    ReadProperties(priv,p,proof,arm.name,arm.sha,mat);
                int count=stimuli.Length;
                for(int i=0;i<count;i++){
                    RecordArm(priv,p,arm.name+"-"+stimuli[i],arm.sha,Draw(mat,p,new Result{runId=p.runId},i==3?7:i,arm.name+"-"+stimuli[i]));
                }
                done++;
            }
        }finally{
            File.WriteAllBytes(dst,original);
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var mat=CheckState(p,proof.baselineSha);
            RecordArm(priv,p,"rollback",proof.baselineSha,Draw(mat,p,new Result{runId=p.runId},0,"rollback"));
            ReadProperties(priv,p,proof,"rollback",proof.baselineSha,mat);
            rollback=true;
        }
        Need(done==12&&rollback);
        Write(Path.Combine(priv,"probe-complete.json"),new Completed{runId=p.runId,baselineRestored=true,allArmsVerified=true});
    }
    public static void Run(){
        string root=Directory.GetParent(Application.dataPath).FullName;
        string priv=Path.Combine(Directory.GetParent(root).FullName,"gt-fire34-unity-private");
        var r=new Result();int exit=2;
        try{
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtFireRunId");
            Need(i>=0&&i+1<args.Length);r.runId=args[i+1];
            Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            r.unityVersion=Application.unityVersion=="2021.3.45f2";
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.unityVersion&&r.vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            Check(priv,r,0,"entry");
            var p=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(priv,"packet.json")));
            Need(p.runId==r.runId&&(p.items.Length==3||p.items.Length==4));
            foreach(var item in p.items){
                string src=Path.Combine(priv,item.rel),dst=Path.Combine(Application.dataPath,"Selected",item.rel);
                Need(ShaFile(src)==item.sha&&ShaFile(src+".meta")==item.metaSha);
                Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(src,dst,false);File.Copy(src+".meta",dst+".meta",false);
                Need(ShaFile(dst)==item.sha&&ShaFile(dst+".meta")==item.metaSha);
            }
            r.exactCopy=true;Check(priv,r,1,"files_copied");
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var shader=Resolve<Shader>(p.items[0]);var mat=Resolve<Material>(p.items[1]);var tex=Resolve<Texture2D>(p.items[2]);
            r.shaderIdentity=Ident(shader,p.items[0].guid,p.items[0].fileId);
            r.materialIdentity=Ident(mat,p.items[1].guid,p.items[1].fileId);
            r.textureIdentity=Ident(tex,p.items[2].guid,p.items[2].fileId);
            Need(r.shaderIdentity&&r.materialIdentity&&r.textureIdentity);
            foreach(var item in p.items){
                string dst=Path.Combine(Application.dataPath,"Selected",item.rel);
                Need(ShaFile(dst)==item.sha);
                if(ShaFile(dst+".meta")==item.metaSha)r.metaAfterMatch++;
            }
            Check(priv,r,2,"imported");
            r.shaderReference=mat.shader==shader&&Ident(mat.shader,p.items[0].guid,p.items[0].fileId);
            r.textureReference=mat.GetTexture(p.slot)==tex&&Ident(mat.GetTexture(p.slot),p.items[2].guid,p.items[2].fileId);
            r.peerBuiltin=Peer(p);
            var scale=mat.GetTextureScale(p.slot);var offset=mat.GetTextureOffset(p.slot);
            r.uv=Bits(scale.x)==Bits(p.uv[0])&&Bits(scale.y)==Bits(p.uv[1])&&Bits(offset.x)==Bits(p.uv[2])&&Bits(offset.y)==Bits(p.uv[3]);
            r.keywords=mat.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal).SequenceEqual(p.keywords.OrderBy(k=>k,StringComparer.Ordinal));
            r.shaderClean=shader.isSupported&&mat.passCount==1&&Clean(shader);
            Check(priv,r,3,"references");
            Need(r.shaderReference&&r.textureReference&&r.peerBuiltin&&r.uv&&r.keywords&&r.shaderClean);
            r.textureDescriptor=tex.width==32&&tex.height==32&&tex.mipmapCount==6&&tex.format==TextureFormat.DXT5
                &&GraphicsFormatUtility.IsSRGBFormat(tex.graphicsFormat)==p.srgb;
            r.sampler=(int)tex.filterMode==p.filterMode&&tex.anisoLevel==p.aniso&&Bits(tex.mipMapBias)==p.biasBits
                &&(int)tex.wrapModeU==p.wrapU&&(int)tex.wrapModeV==p.wrapV&&(int)tex.wrapModeW==p.wrapW;
            r.rawReadable=tex.isReadable;
            if(r.rawReadable)r.rawMatched=Sha(tex.GetRawTextureData<byte>().ToArray())==p.rawSha;
            Check(priv,r,4,"texture");
            Need(r.textureDescriptor&&r.sampler&&(!r.rawReadable||r.rawMatched)&&SystemInfo.supportsComputeShaders);
            var probe=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/ReadFireAlpha.compute");
            Need(probe!=null);int kernel=probe.FindKernel("ReadAlpha");
            var levels=new Level[6];
            for(int mip=0;mip<6;mip++){
                int w=Math.Max(1,32>>mip),n=w*w;var buffer=new ComputeBuffer(n,4);
                try{
                    buffer.SetData(Enumerable.Repeat(-10f,n).ToArray());
                    probe.SetTexture(kernel,"_Input",tex);probe.SetBuffer(kernel,"_Output",buffer);
                    probe.SetInt("_Width",w);probe.SetInt("_Height",w);probe.SetInt("_Mip",mip);
                    probe.Dispatch(kernel,(n+63)/64,1,1);
                    var alpha=new float[n];buffer.GetData(alpha);levels[mip]=new Level{level=mip,alpha=alpha};
                }finally{buffer.Release();}
            }
            Write(Path.Combine(priv,"alpha.json"),new Alpha{runId=r.runId,levels=levels});
            Check(priv,r,5,"gpu_alpha");Check(priv,r,6,"before_draw");
            var baseline=Draw(mat,p,r,0,"baseline");r.shaderClean=Clean(shader);
            Need(mat.shader==shader&&mat.GetTexture(p.slot)==tex&&r.shaderClean);
            Check(priv,r,7,"draw");Check(priv,r,8,"complete");
            Need(r.metaAfterMatch==p.items.Length&&baseline!=null);Experiment(priv,p,baseline);exit=0;
        }catch(Exception){exit=2;}
        // The host always deletes the entire private project and all logs.
        EditorApplication.Exit(exit);
    }
}
