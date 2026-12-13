#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Diagnostic material only. No game shader, player or scene build.
public static class MipImportValidation {
    [Serializable] sealed class Row {
        public string guid,asset_path;
        public long native_file_id,source_payload_bytes;
        public int width,height,depth,mipmap_count,graphics_format;
    }
    [Serializable] sealed class Contract { public string schema; public Row[] arrays; }
    [Serializable] sealed class Safe {
        public string status="INCONCLUSIVE",phase="admission",unityVersion,graphicsBackend,failureType;
        public bool v2GuardPassed,linear,softwareVulkan,shaderSupported,assetSnapshotsExact,qualityUnchanged;
        public int arrays,layers,subresources,samplerIdentityChecks,draws,readbacks,bytesPerPixel;
        public long sourceBytes,privateReadbackBytes;
        public bool playerBuilt,gameRender,physicalDevice;
    }
    static void Need(bool b,string reason){if(!b)throw new InvalidOperationException(reason);}
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Path.Combine(Application.dataPath,"Arrays"),"*",SearchOption.TopDirectoryOnly);
        Need(files.Length==18,"AssetExtent");
        var d=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())foreach(var f in files){
            var size=new FileInfo(f).Length;Need(size>0&&size<=80L*1024*1024,"AssetSize");
            using(var stream=File.OpenRead(f))d.Add(f,Convert.ToBase64String(sha.ComputeHash(stream)));
        }
        return d;
    }
    static void Draw(Material m,Texture2DArray tex,RenderTexture target,Texture2D read,int mode,string path,Safe q){
        m.SetTexture("_GTArray",tex);m.SetInt("_GTMode",mode);
        Need(m.GetTexture("_GTArray")==tex&&m.GetInt("_GTMode")==mode,"MaterialIdentity");
        q.samplerIdentityChecks++;
        var old=RenderTexture.active;
        try {
            Graphics.Blit(null,target,m,0);
            q.draws++;
            RenderTexture.active=target;
            read.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
            read.Apply(false,false);
            byte[] data=read.GetRawTextureData<byte>().ToArray();
            Need(data.Length==target.width*target.height*16,"ReadbackExtent");
            using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))f.Write(data,0,data.Length);
            q.privateReadbackBytes+=data.Length;q.readbacks++;
        } finally {RenderTexture.active=old;}
    }
    static void Execute(Safe q,string root,string output){
        q.unityVersion=Application.unityVersion;
        q.graphicsBackend=SystemInfo.graphicsDeviceType.ToString();
        q.softwareVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&
            (SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||SystemInfo.graphicsDeviceName.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0);
        q.linear=PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear;
        Need(q.unityVersion=="2021.3.45f2"&&q.softwareVulkan&&q.linear&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.StandaloneLinux64,"Environment");
        Need(SystemInfo.supports2DArrayTextures&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat),"GraphicsCapabilities");
        q.phase="v2_guard";
        RaftAndroid.Editor.OriginalTextureArrayImportGuardV2.Validate();q.v2GuardPassed=true;
        var contract=JsonUtility.FromJson<Contract>(File.ReadAllText(Path.Combine(root,"private-array-probe-contract.json")));
        Need(contract!=null&&contract.schema=="GT_PRIVATE_UNITY_ARRAY_PROBE_V2"&&contract.arrays!=null&&contract.arrays.Length==9,"Contract");
        var before=Snapshot();var quality=QualitySettings.anisotropicFiltering;
        q.phase="shader";
        var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTOriginalArrayLoad.shader");
        q.shaderSupported=shader!=null&&shader.isSupported&&!ShaderUtil.ShaderHasError(shader);
        Need(q.shaderSupported,"Shader");
        Material mat=null;Texture2DArray sentinel=null;
        try{
            mat=new Material(shader);
            Need(mat.passCount==1&&mat.HasProperty("_GTArray")&&mat.HasProperty("_GTMode"),"ShaderProperties");
            sentinel=new Texture2DArray(1,1,1,TextureFormat.RGBAFloat,false,true);
            sentinel.SetPixels(new[]{new Color(.125f,.25f,.5f,.75f)},0,0);sentinel.Apply(false,false);
            Need(sentinel.depth==1&&sentinel.width==1&&sentinel.mipmapCount==1,"Sentinel");
            q.phase="draw";
            var guids=new HashSet<string>(StringComparer.Ordinal);
            for(int i=0;i<contract.arrays.Length;i++){
                var row=contract.arrays[i];
                Need(row.asset_path==String.Format("Assets/Arrays/array-{0:00}.asset",i)&&guids.Add(row.guid)&&row.native_file_id==18700000,"ContractRow");
                var tex=AssetDatabase.LoadAssetAtPath<Texture2DArray>(row.asset_path);
                Need(tex!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out string guid,out long id)&&guid==row.guid&&id==row.native_file_id,"AssetIdentity");
                Need(tex.width==1024&&tex.height==1024&&tex.depth==row.depth&&tex.mipmapCount==11&&(int)tex.graphicsFormat==row.graphics_format,"Shape");
                int h=row.depth*11;
                RenderTexture target=null;Texture2D read=null;
                try{
                    target=new RenderTexture(17,h,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
                    target.useMipMap=false;target.autoGenerateMips=false;target.antiAliasing=1;
                    Need(target.Create(),"Target");
                    read=new Texture2D(17,h,TextureFormat.RGBAFloat,false,true);
                    string p=Path.Combine(output,String.Format("array-{0:00}",i));
                    Draw(mat,tex,target,read,0,p+".a",q);
                    Draw(mat,sentinel,target,read,1,p+".b",q);
                    Draw(mat,tex,target,read,0,p+".a2",q);
                }finally{
                    if(read!=null)UnityEngine.Object.DestroyImmediate(read);
                    if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
                }
                q.arrays++;q.layers+=row.depth;q.subresources+=h;q.sourceBytes+=row.source_payload_bytes;
            }
        }finally{
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
            if(sentinel!=null)UnityEngine.Object.DestroyImmediate(sentinel);
        }
        q.phase="invariants";
        var after=Snapshot();q.assetSnapshotsExact=before.Count==after.Count&&before.All(k=>after.TryGetValue(k.Key,out string v)&&v==k.Value);
        q.qualityUnchanged=QualitySettings.anisotropicFiltering==quality;
        q.bytesPerPixel=16;
        Need(q.assetSnapshotsExact&&q.qualityUnchanged&&q.arrays==9&&q.layers==52&&q.subresources==572&&q.sourceBytes==72702656&&q.draws==27&&q.readbacks==27&&q.samplerIdentityChecks==27&&q.privateReadbackBytes==3L*17*572*16,"Population");
        q.phase="complete";q.status="OBSERVED_P03_UNITY_ORIGINAL_ARRAY_MATERIAL_LOAD";
    }
    public static void Run(){
        var q=new Safe();int exit=2;
        string root=Directory.GetParent(Application.dataPath).FullName;
        string output=Path.Combine(root,"ProbeResults");
        try{Execute(q,root,output);exit=0;}catch(Exception e){q.failureType=e.GetType().Name;}
        File.WriteAllText(Path.Combine(output,"gt-p03-material-load-report.json"),JsonUtility.ToJson(q,true));
        // Only aggregate or authored error labels; actual editor stdout is redirected.
        Debug.Log("GT_P03_MATERIAL_LOAD "+JsonUtility.ToJson(q));
        EditorApplication.Exit(exit);
    }
}
#endif
