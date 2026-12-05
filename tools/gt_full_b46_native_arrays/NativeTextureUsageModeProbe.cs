// Authored source-free BC3 texture metadata A/B. Never imports original game assets.
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const string Root="Assets/GTUsageProbe";
    const string Base=Root+"/baseline.asset", Candidate=Root+"/candidate.asset";
    const string ShaderPath="Assets/NativeTextureUsageModeProbe.shader";
    static readonly Regex ModeField=new Regex(@"(?m)^  m_LightmapFormat: ([0-9]+)(\r?)$");
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,syntheticOnly=true,baselineExact,initialModesObserved,propertyExposed,propertySetAttempted,propertyApplyObserved,propertyReloadExact,forceTextObserved,yamlPatchAttempted,yamlPatchOnlyUsageField,yamlReimportModeExact,finalModeExact,finalMipBytesExact,finalSamplerExact,finalIdentityExact,metadataUnchanged,gpuObserved,gpuFinite;
        public bool canaryObserved;
        public int canaryCreated,canaryImported,canaryLoadedImmediate,canaryGuidPathImmediate,canaryIdentityImmediate,canaryOriginalNameImmediate,canaryFilenameNameImmediate,canaryMipImmediate,canarySamplerImmediate,canaryLoadedRefreshed,canaryIdentityRefreshed,canaryOriginalNameRefreshed,canaryFilenameNameRefreshed,canaryMipRefreshed,canarySamplerRefreshed,canaryFailures;
        public bool initialBaselineOriginalName,initialCandidateOriginalName,finalBaselineOriginalName,finalCandidateOriginalName;
        public int baselineInitialMode=-1,candidateInitialMode=-1,candidateAfterProperty=-1,candidateAfterText=-1,baselineFinalMode=-1,candidateFinalMode=-1,baselineTextMode=-1,candidateTextMode=-1,rawBytesPerTexture=112,mipExtentsPerTexture=4,rawABDifferentCoordinates=-1,normalABDifferentCoordinates=-1,rawVsNormalBaselineDifferentCoordinates=-1,rawVsNormalCandidateDifferentCoordinates=-1;
    }
    static void Need(bool ok){if(!ok)throw new InvalidOperationException("GT_texture_usage_probe");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Full(string path){Need(path.StartsWith("Assets/"));return Path.Combine(Application.dataPath,path.Substring(7));}
    static string Sha(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"usage-mode-result.json"),JsonUtility.ToJson(r,true));}
    static byte[] Raw(){
        // Seven valid BC3 blocks: 4 for 8x8, then one each for 4x4, 2x2, 1x1.
        var b=new byte[112];
        for(int block=0;block<7;block++){
            int p=16*block;b[p]=(byte)(224-block*8);b[p+1]=(byte)(24+block*4);
            for(int i=2;i<8;i++)b[p+i]=(byte)(0x49+i+block);
            b[p+8]=0x00;b[p+9]=0xf8;b[p+10]=0xe0;b[p+11]=0x07;
            for(int i=12;i<16;i++)b[p+i]=(byte)(0xe4^block);
        }
        return b;
    }
    static Texture2D Make(string path,byte[] raw){
        var t=new Texture2D(8,8,TextureFormat.DXT5,4,true);
        t.name="GTAuthoredBC3";t.LoadRawTextureData(raw);t.Apply(false,false);
        t.filterMode=FilterMode.Point;t.anisoLevel=1;t.wrapModeU=TextureWrapMode.Clamp;t.wrapModeV=TextureWrapMode.Repeat;t.wrapModeW=TextureWrapMode.Clamp;t.mipMapBias=0.25f;
        AssetDatabase.CreateAsset(t,path);AssetDatabase.SaveAssets();return t;
    }
    static bool Mips(Texture2D t,byte[] raw){
        if(t==null||t.width!=8||t.height!=8||t.mipmapCount!=4||t.format!=TextureFormat.DXT5||GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)||!t.isReadable)return false;
        int at=0;
        for(int m=0;m<4;m++){
            var z=t.GetPixelData<byte>(m);int n=m==0?64:16;
            if(z.Length!=n||at+n>raw.Length)return false;
            for(int j=0;j<n;j++)if(z[j]!=raw[at+j])return false;
            at+=n;
        }
        return at==raw.Length;
    }
    static bool Sampler(Texture2D t){return t!=null&&t.filterMode==FilterMode.Point&&t.anisoLevel==1&&t.wrapModeU==TextureWrapMode.Clamp&&t.wrapModeV==TextureWrapMode.Repeat&&t.wrapModeW==TextureWrapMode.Clamp&&t.mipMapBias==0.25f;}
    static int Usage(Texture2D t){
        if(t==null)return -1;
        var so=new SerializedObject(t);var p=so.FindProperty("m_LightmapFormat");
        if(p==null||(p.propertyType!=SerializedPropertyType.Integer&&p.propertyType!=SerializedPropertyType.Enum))return -1;
        return p.intValue;
    }
    static bool SetUsage(Texture2D t,int n){
        var so=new SerializedObject(t);var p=so.FindProperty("m_LightmapFormat");
        if(p==null||(p.propertyType!=SerializedPropertyType.Integer&&p.propertyType!=SerializedPropertyType.Enum))return false;
        p.intValue=n;so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();
        return Usage(t)==n;
    }
    static Texture2D Reload(string path,Texture2D old){
        AssetDatabase.SaveAssets();
        if(old!=null)Resources.UnloadAsset(old);
        AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }
    static int TextUsage(string path){
        string text=new UTF8Encoding(false,true).GetString(File.ReadAllBytes(Full(path)));
        if(!text.StartsWith("%YAML")&&!text.StartsWith("\ufeff%YAML"))return -1;
        var m=ModeField.Matches(text);return m.Count==1?int.Parse(m[0].Groups[1].Value):-1;
    }
    static bool PatchUsage(string path,int n){
        string full=Full(path);var raw=File.ReadAllBytes(full);var utf8=new UTF8Encoding(false,true);
        string before=utf8.GetString(raw);var matches=ModeField.Matches(before);
        if(matches.Count!=1)return false;
        var m=matches[0];string changed=before.Substring(0,m.Groups[1].Index)+n+before.Substring(m.Groups[1].Index+m.Groups[1].Length);
        byte[] expected=utf8.GetBytes(changed);File.WriteAllBytes(full,expected);
        return File.ReadAllBytes(full).SequenceEqual(expected)&&TextUsage(path)==n&&ModeField.Replace(before,"  m_LightmapFormat: X$2")==ModeField.Replace(changed,"  m_LightmapFormat: X$2");
    }
    static bool Id(Texture2D t,string g,long id){
        string x;long y;return t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out x,out y)&&x==g&&y==id;
    }
    static Color[] Read(Texture2D t,Material mat,int pass){
        var target=RenderTexture.GetTemporary(8,8,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
        var old=RenderTexture.active;bool srgb=GL.sRGBWrite;Texture2D read=null;
        try{
            GL.sRGBWrite=false;target.filterMode=FilterMode.Point;
            Graphics.Blit(t,target,mat,pass);RenderTexture.active=target;
            read=new Texture2D(8,8,TextureFormat.RGBAFloat,false,true);
            read.ReadPixels(new Rect(0,0,8,8),0,0,false);read.Apply(false,false);return read.GetPixels();
        }finally{
            RenderTexture.active=old;GL.sRGBWrite=srgb;
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);RenderTexture.ReleaseTemporary(target);
        }
    }
    static bool Finite(Color[] data){return data!=null&&data.Length==64&&data.All(x=>Enumerable.Range(0,4).All(i=>!float.IsNaN(x[i])&&!float.IsInfinity(x[i])));}
    static int Different(Color[] a,Color[] b){
        Need(Finite(a)&&Finite(b));int n=0;
        for(int j=0;j<a.Length;j++)if(Enumerable.Range(0,4).Any(i=>Mathf.Abs(a[j][i]-b[j][i])>1e-6f))n++;
        return n;
    }
    static string RejoinMeta(string text,string guid,long fid){
        var rx=new Regex(@"(?m)^guid: [0-9a-f]{32}\r?$");
        Need(rx.Matches(text).Count==1&&Regex.IsMatch(guid,@"^[0-9a-f]{32}$")&&Regex.IsMatch(text,@"(?m)^NativeFormatImporter:\s*$"));
        var m=Regex.Matches(text,@"(?m)^  mainObjectFileID: ([0-9]+)\r?$");
        Need(m.Count==1&&long.Parse(m[0].Groups[1].Value)==fid);
        return rx.Replace(text,x=>"guid: "+guid+(x.Value.EndsWith("\r")?"\r":""),1);
    }
    static void SequentialCanaries(Receipt r,byte[] raw){
        // Two authored donor GUIDs. One final filename differs from the
        // authored texture name, the other matches. No real asset identities.
        for(int i=0;i<2;i++){
            string donor=Root+"/donor-"+i+".asset",temp=Root+"/temp-"+i+".asset";
            string final=Root+(i==0?"/different-filename.asset":"/GTAuthoredBC3.asset");
            string guid="";long fid=0;
            try{
                var d=Make(donor,raw);
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(d,out guid,out fid)&&fid==2800000);
                Need(AssetDatabase.DeleteAsset(donor));
                var t=Make(temp,raw);string tempGuid="";long tempId=0;
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out tempGuid,out tempId)&&tempId==fid&&tempGuid!=guid);
                byte[] bytes=File.ReadAllBytes(Full(temp));string meta=RejoinMeta(File.ReadAllText(Full(temp)+".meta"),guid,fid);
                Need(AssetDatabase.DeleteAsset(temp));r.canaryCreated++;
                File.WriteAllBytes(Full(final),bytes);File.WriteAllText(Full(final)+".meta",meta);
                AssetDatabase.ImportAsset(final,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);r.canaryImported++;
                var x=AssetDatabase.LoadAssetAtPath<Texture2D>(final);
                if(x!=null)r.canaryLoadedImmediate++;
                if(AssetDatabase.GUIDToAssetPath(guid)==final)r.canaryGuidPathImmediate++;
                if(Id(x,guid,fid))r.canaryIdentityImmediate++;
                if(x!=null&&x.name=="GTAuthoredBC3")r.canaryOriginalNameImmediate++;
                if(x!=null&&x.name==Path.GetFileNameWithoutExtension(final))r.canaryFilenameNameImmediate++;
                if(Mips(x,raw))r.canaryMipImmediate++;
                if(Sampler(x))r.canarySamplerImmediate++;
                if(x!=null)Resources.UnloadAsset(x);
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                AssetDatabase.ImportAsset(final,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                x=AssetDatabase.LoadAssetAtPath<Texture2D>(final);
                if(x!=null)r.canaryLoadedRefreshed++;
                if(Id(x,guid,fid))r.canaryIdentityRefreshed++;
                if(x!=null&&x.name=="GTAuthoredBC3")r.canaryOriginalNameRefreshed++;
                if(x!=null&&x.name==Path.GetFileNameWithoutExtension(final))r.canaryFilenameNameRefreshed++;
                if(Mips(x,raw))r.canaryMipRefreshed++;
                if(Sampler(x))r.canarySamplerRefreshed++;
            }catch(Exception){r.canaryFailures++;}
            Save(r);
        }
        r.canaryObserved=true;Save(r);
    }
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)QualitySettings.activeColorSpace==1);
            r.phase="create_baseline";Save(r);
            Need(!AssetDatabase.IsValidFolder(Root)&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTUsageProbe")));
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            var raw=Raw();SequentialCanaries(r,raw);var a=Make(Base,raw);var b=Make(Candidate,raw);r.initialBaselineOriginalName=a.name=="GTAuthoredBC3";r.initialCandidateOriginalName=b.name=="GTAuthoredBC3";
            string ag="",bg="";long ai=0,bi=0;bool ida=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(a,out ag,out ai);bool idb=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(b,out bg,out bi);Need(ida&&idb&&ag!=bg&&ai==2800000&&bi==2800000);
            string am=Sha(Full(Base)+".meta"),bm=Sha(Full(Candidate)+".meta");
            r.baselineExact=Mips(a,raw)&&Mips(b,raw)&&Sampler(a)&&Sampler(b);Need(r.baselineExact);
            r.baselineInitialMode=Usage(a);r.candidateInitialMode=Usage(b);r.initialModesObserved=r.baselineInitialMode>=0&&r.candidateInitialMode>=0;r.propertyExposed=r.initialModesObserved;
            if(r.propertyExposed){
                r.phase="serialized_property";r.propertySetAttempted=true;Save(r);
                try{
                    if(Usage(a)!=0)SetUsage(a,0);
                    r.propertyApplyObserved=SetUsage(b,3);
                    b=Reload(Candidate,b);r.candidateAfterProperty=Usage(b);
                    r.propertyReloadExact=r.candidateAfterProperty==3&&Mips(b,raw)&&Sampler(b);
                }catch(Exception){r.propertyReloadExact=false;}
            }
            r.phase="force_text";Save(r);
            EditorSettings.serializationMode=SerializationMode.ForceText;
            AssetDatabase.SaveAssets();
            AssetDatabase.ForceReserializeAssets(new[]{Base,Candidate},ForceReserializeAssetsOptions.ReserializeAssets);
            r.baselineTextMode=TextUsage(Base);r.candidateTextMode=TextUsage(Candidate);
            r.forceTextObserved=r.baselineTextMode>=0&&r.candidateTextMode>=0;
            if(r.forceTextObserved&&(r.baselineTextMode!=0||r.candidateTextMode!=3)){
                r.phase="yaml_usage_only";r.yamlPatchAttempted=true;Save(r);
                if(a!=null)Resources.UnloadAsset(a);if(b!=null)Resources.UnloadAsset(b);a=null;b=null;
                bool x=r.baselineTextMode==0||PatchUsage(Base,0);
                bool y=r.candidateTextMode==3||PatchUsage(Candidate,3);
                r.yamlPatchOnlyUsageField=x&&y;
                a=Reload(Base,null);b=Reload(Candidate,null);
                r.yamlReimportModeExact=(Usage(a)==0||Usage(a)<0)&&(Usage(b)==3||Usage(b)<0)&&TextUsage(Base)==0&&TextUsage(Candidate)==3;
            }else{a=Reload(Base,a);b=Reload(Candidate,b);}
            r.phase="persisted_readback";Save(r);
            AssetDatabase.ForceReserializeAssets(new[]{Base,Candidate},ForceReserializeAssetsOptions.ReserializeAssets);
            r.baselineFinalMode=Usage(a);r.candidateFinalMode=Usage(b);r.candidateAfterText=TextUsage(Candidate);
            r.finalModeExact=TextUsage(Base)==0&&r.candidateAfterText==3&&(r.baselineFinalMode<0||r.baselineFinalMode==0)&&(r.candidateFinalMode<0||r.candidateFinalMode==3);
            r.finalMipBytesExact=Mips(a,raw)&&Mips(b,raw);r.finalSamplerExact=Sampler(a)&&Sampler(b);
            r.finalBaselineOriginalName=a!=null&&a.name=="GTAuthoredBC3";r.finalCandidateOriginalName=b!=null&&b.name=="GTAuthoredBC3";r.finalIdentityExact=Id(a,ag,ai)&&Id(b,bg,bi);r.metadataUnchanged=Sha(Full(Base)+".meta")==am&&Sha(Full(Candidate)+".meta")==bm;
            r.phase="gpu_ab";Save(r);
            // GPU observations are diagnostic only. No original game shader is used.
            try{
                var sh=AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath);Need(sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh));
                var mat=new Material(sh);
                try{
                    Need(mat.passCount==2);
                    var ar=Read(a,mat,0);var br=Read(b,mat,0);var an=Read(a,mat,1);var bn=Read(b,mat,1);
                    r.gpuObserved=true;r.gpuFinite=Finite(ar)&&Finite(br)&&Finite(an)&&Finite(bn);
                    if(r.gpuFinite){r.rawABDifferentCoordinates=Different(ar,br);r.normalABDifferentCoordinates=Different(an,bn);r.rawVsNormalBaselineDifferentCoordinates=Different(ar,an);r.rawVsNormalCandidateDifferentCoordinates=Different(br,bn);}
                }finally{UnityEngine.Object.DestroyImmediate(mat);}
            }catch(Exception){r.gpuObserved=false;}
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
