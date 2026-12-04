// Source-free Unity probe: do serialized Material PPtr types 2 and 3 resolve
// to a saved binary Texture2DArray? No original game resource or Player.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation
{
    const string Priv="/github/workspace/gt-mip-import-private";
    const string ShaderPath="Assets/gt-array-binding.shader";
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false);
    [Serializable] sealed class Row
    {
        public int requestedFormat,loadedFormat,canonicalPointerType,bytesExact,mipsExact,variantFilesUnchanged;
        public bool nativeIdentity,canonicalBinding,type2Binding,type3Binding,type3Null,wrongLocalIdRejected,wrongGuidRejected;
        public string phase;
    }
    [Serializable] sealed class Report
    {
        public string runId,unityVersion,phase;
        public int activeColorSpace,projectColorSpace;
        public bool guardVerified,shaderImported,cleanup;
        public int baselineFiles,remainingFiles,addedFiles,missingFiles,changedFiles;
        public Row[] rows;
    }
    static void Need(bool condition) { if(!condition)throw new InvalidOperationException("GT_binding_gate"); }
    static string Arg(string k)
    {
        var a=Environment.GetCommandLineArgs();
        var hits=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(hits.Length==1&&hits[0]+1<a.Length);return a[hits[0]+1];
    }
    static string Disk(string path) {return Path.Combine(Path.GetDirectoryName(Application.dataPath),path);}
    static void Text(string path,string content)
    {
        Need(!File.Exists(Disk(path))&&!File.Exists(Disk(path)+".meta"));
        File.WriteAllText(Disk(path),content,Utf8);
        AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
    }
    static void Delete(string path)
    {
        if(File.Exists(Disk(path)))AssetDatabase.DeleteAsset(path);
        File.Delete(Disk(path));File.Delete(Disk(path)+".meta");
    }
    static int MipBytes(int m) {int d=Math.Max(1,8>>m);int blocks=(d+3)/4;return blocks*blocks*16;}
    static bool ExactTexture(Texture value,string guid,GraphicsFormat format)
    {
        var a=value as Texture2DArray;
        if(a==null||a.width!=8||a.height!=8||a.depth!=2||a.mipmapCount!=4||a.graphicsFormat!=format)return false;
        string g;long fid;
        return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(a,out g,out fid)&&g==guid&&fid==18700000;
    }
    static bool ExactMaterial(Material mat,string guid,GraphicsFormat format)
    {
        return mat!=null&&mat.HasProperty("_Array")&&ExactTexture(mat.GetTexture("_Array"),guid,format);
    }
    static Dictionary<string,string> Snapshot()
    {
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);
        Need(files.Length<=128);
        var result=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())
            foreach(string p in files)
            {
                Need(new FileInfo(p).Length<=1024*1024);
                result.Add(p,Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))));
            }
        return result;
    }
    static bool ObserveVariant(string path,string yaml,string guid,GraphicsFormat format,Row row,int mode=0)
    {
        Text(path,yaml);
        var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
        Need(mat!=null&&mat.HasProperty("_Array"));
        bool exact=ExactMaterial(mat,guid,format);
        bool missing=mat.GetTexture("_Array")==null;
        if(mode==2)row.type3Null=missing;
        if(File.ReadAllText(Disk(path),Utf8)==yaml)row.variantFilesUnchanged++;
        return mode==1?missing:exact;
    }
    static void Observe(int index,Shader shader,Row row)
    {
        var fmt=index==0?GraphicsFormat.RGBA_DXT5_UNorm:GraphicsFormat.RGBA_DXT5_SRGB;
        row.requestedFormat=(int)fmt;
        string stem="Assets/gt-array-"+index;
        string native=stem+".asset",canonical=stem+"-canonical.mat";
        string[] variants={stem+"-kind2.mat",stem+"-kind3.mat",stem+"-badid.mat",stem+"-badguid.mat"};
        Texture2DArray array=null;
        try
        {
            row.phase="native_create";
            Need(!File.Exists(Disk(native))&&!File.Exists(Disk(native)+".meta"));
            var raw=Enumerable.Range(0,224).Select(j=>(byte)((j*17+index*31)&255)).ToArray();
            array=new Texture2DArray(8,8,2,fmt,TextureCreationFlags.MipChain,4);
            Need(array.graphicsFormat==fmt&&array.mipmapCount==4);
            int cursor=0;
            for(int layer=0;layer<2;layer++)
                for(int mip=0;mip<4;mip++){array.SetPixelData<byte>(raw,mip,layer,cursor);cursor+=MipBytes(mip);}
            Need(cursor==raw.Length);array.Apply(false,false);
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            AssetDatabase.CreateAsset(array,native);AssetDatabase.SaveAssets();
            AssetDatabase.ForceReserializeAssets(new[]{native},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);
            AssetDatabase.SaveAssets();
            string guid=AssetDatabase.AssetPathToGUID(native);
            Need(Regex.IsMatch(guid,@"^[0-9a-f]{32}$")&&AssetDatabase.GUIDToAssetPath(guid)==native);
            Resources.UnloadAsset(array);array=null;
            AssetDatabase.ImportAsset(native,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            array=AssetDatabase.LoadAssetAtPath<Texture2DArray>(native);
            row.nativeIdentity=ExactTexture(array,guid,fmt);Need(row.nativeIdentity);
            row.loadedFormat=(int)array.graphicsFormat;
            cursor=0;
            for(int layer=0;layer<2;layer++)
                for(int mip=0;mip<4;mip++)
                {
                    var data=array.GetPixelData<byte>(mip,layer);int n=MipBytes(mip);
                    bool same=data.Length==n;
                    if(same)for(int j=0;j<n;j++)if(data[j]!=raw[cursor+j]){same=false;break;}
                    if(same){row.bytesExact+=n;row.mipsExact++;}cursor+=n;
                }
            Need(row.bytesExact==224&&row.mipsExact==8);
            row.phase="canonical_material";
            EditorSettings.serializationMode=SerializationMode.ForceText;
            var authored=new Material(shader);
            Need(authored.HasProperty("_Array"));authored.SetTexture("_Array",array);
            Need(!File.Exists(Disk(canonical))&&!File.Exists(Disk(canonical)+".meta"));
            AssetDatabase.CreateAsset(authored,canonical);AssetDatabase.SaveAssets();
            AssetDatabase.ForceReserializeAssets(new[]{canonical},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);
            AssetDatabase.SaveAssets();
            string yaml=File.ReadAllText(Disk(canonical),Utf8);
            var rx=new Regex(@"\{fileID: 18700000, guid: "+guid+@", type: ([23])\}");
            var matches=rx.Matches(yaml);Need(matches.Count==1);
            row.canonicalPointerType=int.Parse(matches[0].Groups[1].Value);
            AssetDatabase.ImportAsset(canonical,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            row.canonicalBinding=ExactMaterial(AssetDatabase.LoadAssetAtPath<Material>(canonical),guid,fmt);
            Need(row.canonicalBinding);
            row.phase="kind2";
            row.type2Binding=ObserveVariant(variants[0],rx.Replace(yaml,"{fileID: 18700000, guid: "+guid+", type: 2}",1),guid,fmt,row);
            row.phase="kind3";
            row.type3Binding=ObserveVariant(variants[1],rx.Replace(yaml,"{fileID: 18700000, guid: "+guid+", type: 3}",1),guid,fmt,row,2);
            row.phase="negative_controls";
            row.wrongLocalIdRejected=ObserveVariant(variants[2],rx.Replace(yaml,"{fileID: 2800000, guid: "+guid+", type: 2}",1),guid,fmt,row,1);
            string missing=Guid.NewGuid().ToString("N");Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(missing)));
            row.wrongGuidRejected=ObserveVariant(variants[3],rx.Replace(yaml,"{fileID: 18700000, guid: "+missing+", type: 2}",1),guid,fmt,row,1);
            row.phase="complete";
        }
        catch(Exception) { /* Report fixed phases and booleans only. */ }
        finally
        {
            foreach(string path in variants)Delete(path);
            Delete(canonical);Delete(native);
            if(array!=null&&!EditorUtility.IsPersistent(array))UnityEngine.Object.DestroyImmediate(array);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
    }
    public static void Run()
    {
        var r=new Report{unityVersion=Application.unityVersion,phase="guard",rows=new[]{new Row{phase="not_entered"},new Row{phase="not_entered"}}};
        Dictionary<string,string> baseline=null;
        string[] dirs=null;
        try
        {
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.phase="color_space";
            r.activeColorSpace=(int)QualitySettings.activeColorSpace;r.projectColorSpace=(int)PlayerSettings.colorSpace;
            Need(r.activeColorSpace==1&&r.projectColorSpace==1);
            baseline=Snapshot();r.baselineFiles=baseline.Count;
            dirs=Directory.GetDirectories(Application.dataPath,"*",SearchOption.AllDirectories).OrderBy(p=>p,StringComparer.Ordinal).ToArray();
            Need(baseline.Keys.All(p=>p==Disk("Assets/Editor.meta")||p==Disk("Assets/Editor/MipImportValidation.cs")||p==Disk("Assets/Editor/MipImportValidation.cs.meta")));
            r.phase="shader";
            Text(ShaderPath,@"Shader ""Hidden/GT/ArrayBindingProbe"" {
 Properties { _Array (""Array"", 2DArray) = """" {} }
 SubShader { Pass {
 CGPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #pragma target 3.5
 #pragma require 2darray
 #include ""UnityCG.cginc""
 UNITY_DECLARE_TEX2DARRAY(_Array);
 struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
 v2f vert(appdata_img v) { v2f o; o.pos=UnityObjectToClipPos(v.vertex); o.uv=v.texcoord; return o; }
 fixed4 frag(v2f i) : SV_Target { return UNITY_SAMPLE_TEX2DARRAY(_Array,float3(i.uv,0)); }
 ENDCG
 } }
 }");
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath);
            r.shaderImported=shader!=null&&!ShaderUtil.ShaderHasError(shader);Need(r.shaderImported);
            r.phase="observations";
            for(int i=0;i<2;i++)Observe(i,shader,r.rows[i]);
            r.phase="complete";
        }
        catch(Exception) { /* Never expose editor error contents. */ }
        finally
        {
            if(r.guardVerified)
            {
                Delete(ShaderPath);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                try
                {
                    var after=Snapshot();r.remainingFiles=after.Count;
                    if(baseline!=null)
                    {
                        r.addedFiles=after.Keys.Count(p=>!baseline.ContainsKey(p));
                        r.missingFiles=baseline.Keys.Count(p=>!after.ContainsKey(p));
                        r.changedFiles=baseline.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=baseline[p]);
                        r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0&&
                            Directory.GetDirectories(Application.dataPath,"*",SearchOption.AllDirectories).OrderBy(p=>p,StringComparer.Ordinal).SequenceEqual(dirs);
                    }
                }
                catch(Exception) {r.cleanup=false;}
            }
            try {File.WriteAllText(Path.Combine(Priv,"binding-result.json"),JsonUtility.ToJson(r,true));}
            finally {EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
}
