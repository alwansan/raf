// Authored synthetic BC7 mode 6 validation, no original source acquisition.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const string Root="Assets/GTBC7Probe";
    const int Size=1024, Mips=11, Total=1398128;
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,sourceFree=true,enumExact,formatSupported;
        public int expectedBytes=Total,expectedMips=Mips,created,loaded,identityExact,rawExact,rawBytes,rawMipExtents,samplerExact,nameAfterCreate,nameAfterSave,nameAfterReload,usageExact,usageTextExact,usageAttempted,failedItems,gpuDraws,gpuFinite,gpuExpectedColor,gpuDifferentPairs;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_bc7_probe");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Full(string p){Need(p.StartsWith("Assets/"));return Path.Combine(Application.dataPath,p.Substring(7));}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"bc7-result.json"),JsonUtility.ToJson(r,true));}
    static void Bits(byte[] block,ref int at,int value,int n){Need(n>=0&&at+n<=128);for(int i=0;i<n;i++,at++)if(((value>>i)&1)!=0)block[at>>3]|=(byte)(1<<(at&7));}
    static byte[] Block(bool red){
        // BC7 mode 6: prefix 0000001 (LSB first), two identical RGBA endpoints,
        // one p-bit per endpoint, anchor index has 3 bits, other indices 4.
        var b=new byte[16];int at=0;Bits(b,ref at,64,7);
        foreach(int v in new[]{red?127:0,0,red?0:127,127}){Bits(b,ref at,v,7);Bits(b,ref at,v,7);}
        Bits(b,ref at,1,1);Bits(b,ref at,1,1);Bits(b,ref at,0,3);
        for(int j=1;j<16;j++)Bits(b,ref at,0,4);
        Need(at==128);return b;
    }
    static int Extent(int m){int w=Math.Max(1,Size>>m);return checked(((w+3)/4)*((w+3)/4)*16);}
    static bool Red(int variant,int mip){return ((variant+mip)&1)==0;}
    static byte[] Raw(int variant){
        var raw=new byte[Total];int pos=0;
        for(int m=0;m<Mips;m++){var b=Block(Red(variant,m));int n=Extent(m);Need(pos+n<=raw.Length);for(int j=0;j<n;j+=16)Buffer.BlockCopy(b,0,raw,pos+j,16);pos+=n;}
        Need(pos==Total);return raw;
    }
    static bool RawExact(Texture2D t,byte[] raw){
        if(t==null||!t.isReadable||t.width!=Size||t.height!=Size||t.mipmapCount!=Mips||t.format!=TextureFormat.BC7||GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat))return false;
        int pos=0;
        for(int m=0;m<Mips;m++){var x=t.GetPixelData<byte>(m);int n=Extent(m);if(x.Length!=n||pos+n>raw.Length)return false;for(int j=0;j<n;j++)if(x[j]!=raw[pos+j])return false;pos+=n;}
        return pos==raw.Length;
    }
    static bool Sampler(Texture2D t){return t!=null&&t.filterMode==FilterMode.Point&&t.anisoLevel==1&&t.wrapModeU==TextureWrapMode.Clamp&&t.wrapModeV==TextureWrapMode.Repeat&&t.wrapModeW==TextureWrapMode.Clamp&&t.mipMapBias==0.25f;}
    static int Usage(Texture2D t){if(t==null)return -1;var p=new SerializedObject(t).FindProperty("m_LightmapFormat");return p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum)?p.intValue:-1;}
    static bool SetUsage(Texture2D t,int mode){var so=new SerializedObject(t);var p=so.FindProperty("m_LightmapFormat");if(p==null||(p.propertyType!=SerializedPropertyType.Integer&&p.propertyType!=SerializedPropertyType.Enum))return false;p.intValue=mode;so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();return Usage(t)==mode;}
    static int TextUsage(string path){var m=Regex.Matches(File.ReadAllText(Full(path)),@"(?m)^  m_LightmapFormat: ([0-9]+)\r?$");return m.Count==1?int.Parse(m[0].Groups[1].Value):-1;}
    static Color[] Read(Texture2D t,Material mat,int mip){
        var rt=RenderTexture.GetTemporary(8,8,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
        var old=RenderTexture.active;bool srgb=GL.sRGBWrite;Texture2D read=null;
        try{GL.sRGBWrite=false;mat.SetFloat("_ProbeLod",mip);Graphics.Blit(t,rt,mat,0);RenderTexture.active=rt;read=new Texture2D(8,8,TextureFormat.RGBAFloat,false,true);read.ReadPixels(new Rect(0,0,8,8),0,0,false);read.Apply(false,false);return read.GetPixels();}
        finally{RenderTexture.active=old;GL.sRGBWrite=srgb;if(read!=null)UnityEngine.Object.DestroyImmediate(read);RenderTexture.ReleaseTemporary(rt);}
    }
    static bool Finite(Color[] c){return c!=null&&c.Length==64&&c.All(x=>Enumerable.Range(0,4).All(i=>!float.IsNaN(x[i])&&!float.IsInfinity(x[i])));}
    static bool Expected(Color[] c,bool red){return Finite(c)&&c.All(x=>x.a>.98f&&x.g<.02f&&(red?x.r>.98f&&x.b<.02f:x.b>.98f&&x.r<.02f));}
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)QualitySettings.activeColorSpace==1);
            r.phase="format";r.enumExact=(int)TextureFormat.BC7==25;r.formatSupported=SystemInfo.SupportsTextureFormat(TextureFormat.BC7);Save(r);
            if(!r.enumExact||!r.formatSupported){r.phase="format_unsupported";rc=0;return;}
            Need(!AssetDatabase.IsValidFolder(Root)&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTBC7Probe")));
            var textures=new Texture2D[2];EditorSettings.serializationMode=SerializationMode.ForceText;
            r.phase="native_readback";Save(r);
            for(int v=0;v<2;v++){
                string path=Root+"/probe-"+v+".asset",name="GTAuthoredBC7-"+v;
                try{
                    var raw=Raw(v);var t=new Texture2D(Size,Size,TextureFormat.BC7,Mips,true);
                    t.name=name;t.LoadRawTextureData(raw);t.Apply(false,false);
                    t.filterMode=FilterMode.Point;t.anisoLevel=1;t.wrapModeU=TextureWrapMode.Clamp;t.wrapModeV=TextureWrapMode.Repeat;t.wrapModeW=TextureWrapMode.Clamp;t.mipMapBias=.25f;
                    Need(RawExact(t,raw)&&Sampler(t));AssetDatabase.CreateAsset(t,path);r.created++;
                    if(t.name==name)r.nameAfterCreate++;else{t.name=name;EditorUtility.SetDirty(t);}
                    AssetDatabase.SaveAssets();if(t.name==name)r.nameAfterSave++;
                    string guid="";long fileId=0;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out guid,out fileId)&&fileId==2800000);
                    r.usageAttempted++;SetUsage(t,v==0?0:3);
                    AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssets);
                    Resources.UnloadAsset(t);AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    t=AssetDatabase.LoadAssetAtPath<Texture2D>(path);textures[v]=t;if(t==null)continue;r.loaded++;
                    string g="";long fid=0;if(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out g,out fid)&&g==guid&&fid==fileId&&AssetDatabase.GUIDToAssetPath(guid)==path)r.identityExact++;
                    if(RawExact(t,raw)){r.rawExact++;r.rawBytes+=Total;r.rawMipExtents+=Mips;}
                    if(Sampler(t))r.samplerExact++;if(t.name==name)r.nameAfterReload++;
                    if(Usage(t)==(v==0?0:3))r.usageExact++;
                    if(TextUsage(path)==(v==0?0:3))r.usageTextExact++;
                }catch(Exception){r.failedItems++;}
                Save(r);
            }
            r.phase="gpu";Save(r);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/NativeBC7Format25Probe.shader");
            if(shader!=null&&shader.isSupported&&!ShaderUtil.ShaderHasError(shader)&&textures.All(t=>t!=null)){
                var mat=new Material(shader);
                try{
                    for(int m=0;m<Mips;m++){
                        Color[][] read=new Color[2][];
                        for(int v=0;v<2;v++){
                            try{read[v]=Read(textures[v],mat,m);r.gpuDraws++;if(Finite(read[v]))r.gpuFinite++;if(Expected(read[v],Red(v,m)))r.gpuExpectedColor++;}catch(Exception){}
                        }
                        if(Finite(read[0])&&Finite(read[1])&&Enumerable.Range(0,64).All(i=>Mathf.Abs(read[0][i].r-read[1][i].r)>.9f&&Mathf.Abs(read[0][i].b-read[1][i].b)>.9f))r.gpuDifferentPairs++;
                    }
                }finally{UnityEngine.Object.DestroyImmediate(mat);}
            }
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
