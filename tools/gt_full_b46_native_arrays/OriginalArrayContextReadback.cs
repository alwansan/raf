// Private exact original BC3 array upload, persistence and sampled GPU readback.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const string AssetPath="Assets/gt-private-array-readback.asset";
    const float Tol=0.006f;
    [Serializable] sealed class Sample {public int x,y,layer,mip;public float[] expected,alternate;}
    [Serializable] sealed class Item {public int index,width,height,depth,mips,format,rawBytes;public string rawSha;public Sample[] samples;}
    [Serializable] sealed class Plan {public int schema;public Item[] arrays;}
    [Serializable] sealed class Row {
        public int index,format,depth,mips,plannedSamples,uploadedExtents,uploadedBytes,reloadedExtents,reloadedBytes,loadedFormat,samples,finiteChannels,matchedChannels,rgbMismatches,alphaMismatches,coveredExtents,passedExtents,gammaDistinguishingSamples;
        public float maxError;
        public bool supported,identity,complete,inputUnchanged,assetRemoved;
        public string phase="not_entered";
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,computeSupported,planScope,cleanup,planUnchanged,serializationRestored,contextCalibrationComplete;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles;
        public List<Row> rows=new List<Row>();
    }
    struct Point {public int x,y,layer,mip;public Point(Sample s){x=s.x;y=s.y;layer=s.layer;mip=s.mip;}}
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_original_array_gpu_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length<=64L*1024*1024);using(var sha=SHA256.Create())using(var stream=File.OpenRead(p))return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();}
    static Dictionary<string,string> Snapshot(){var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);return files.ToDictionary(x=>x,Hash,StringComparer.Ordinal);}
    static bool Finite(float v){return !float.IsNaN(v)&&!float.IsInfinity(v);}
    static int Size(Item a,int mip){int w=Math.Max(1,a.width>>mip),h=Math.Max(1,a.height>>mip);return checked(((w+3)/4)*((h+3)/4)*16);}
    static bool Shape(Texture2DArray t,Item a,GraphicsFormat fmt){return t!=null&&t.width==a.width&&t.height==a.height&&t.depth==a.depth&&t.mipmapCount==a.mips&&t.graphicsFormat==fmt;}
    static void Verify(Texture2DArray t,Item a,byte[] raw,ref int extents,ref int bytes){
        int offset=0;
        for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){
            int n=Size(a,m);Need(offset+n<=raw.Length);var data=t.GetPixelData<byte>(m,l);Need(data.Length==n);
            bool exact=true;for(int j=0;j<n;j++)if(data[j]!=raw[offset+j]){exact=false;break;}
            if(exact){extents++;bytes+=n;}offset+=n;
        }
        Need(offset==raw.Length&&extents==a.depth*a.mips&&bytes==raw.Length);
    }
    static void Observe(Row r,Item a,ComputeShader shader){
        string input=Path.Combine(Priv,"array-"+a.index.ToString("D2")+".raw"),disk=Path.Combine(Application.dataPath,AssetPath.Substring(7));
        Texture2DArray t=null;
        r.format=a.format;r.depth=a.depth;r.mips=a.mips;r.plannedSamples=a.samples.Length;
        try{
            r.phase="input";Need(Regex.IsMatch(a.rawSha,@"^[0-9a-f]{64}$")&&Hash(input)==a.rawSha);
            byte[] raw=File.ReadAllBytes(input);Need(raw.Length==a.rawBytes);
            var fmt=a.format==100?GraphicsFormat.RGBA_DXT5_SRGB:GraphicsFormat.RGBA_DXT5_UNorm;
            Need((int)fmt==a.format&&!File.Exists(disk)&&!File.Exists(disk+".meta"));
            r.supported=SystemInfo.IsFormatSupported(fmt,FormatUsage.Sample);Need(r.supported);
            r.phase="upload";
            t=new Texture2DArray(a.width,a.height,a.depth,fmt,TextureCreationFlags.MipChain,a.mips);
            Need(Shape(t,a,fmt));int offset=0;
            for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){
                int n=Size(a,m);Need(offset+n<=raw.Length);t.SetPixelData<byte>(raw,m,l,offset);offset+=n;
            }
            Need(offset==raw.Length);t.Apply(false,false);Verify(t,a,raw,ref r.uploadedExtents,ref r.uploadedBytes);
            r.phase="persist";AssetDatabase.CreateAsset(t,AssetPath);AssetDatabase.SaveAssets();
            AssetDatabase.ForceReserializeAssets(new[]{AssetPath},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
            string guid=AssetDatabase.AssetPathToGUID(AssetPath);Need(Regex.IsMatch(guid,@"^[0-9a-f]{32}$"));
            Resources.UnloadAsset(t);t=null;AssetDatabase.ImportAsset(AssetPath,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
            t=AssetDatabase.LoadAssetAtPath<Texture2DArray>(AssetPath);string g;long id;
            r.identity=Shape(t,a,fmt)&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out g,out id)&&g==guid&&id==18700000;Need(r.identity);
            r.loadedFormat=(int)t.graphicsFormat;r.phase="reload";Verify(t,a,raw,ref r.reloadedExtents,ref r.reloadedBytes);
            r.phase="dispatch";
            var points=a.samples.Select(s=>new Point(s)).ToArray();var values=new Vector4[points.Length];
            using(var pos=new ComputeBuffer(points.Length,16))
            using(var dst=new ComputeBuffer(points.Length,16)){
                pos.SetData(points);dst.SetData(Enumerable.Repeat(new Vector4(-99,-99,-99,-99),points.Length).ToArray());
                int k=shader.FindKernel("ReadArray");shader.SetTexture(k,"_Input",t);shader.SetBuffer(k,"_Points",pos);shader.SetBuffer(k,"_Output",dst);shader.SetInt("_Count",points.Length);shader.Dispatch(k,(points.Length+63)/64,1,1);dst.GetData(values);
            }
            // Private numeric readback only; the runner never publishes these files.
            using(var stream=new FileStream(Path.Combine(Priv,"original-"+a.index.ToString("D2")+".bin"),FileMode.CreateNew,FileAccess.Write))
            using(var writer=new BinaryWriter(stream))foreach(var v in values){writer.Write(v.x);writer.Write(v.y);writer.Write(v.z);writer.Write(v.w);}
            var covered=new HashSet<int>();var failed=new HashSet<int>();
            for(int i=0;i<values.Length;i++){
                var s=a.samples[i];int key=s.layer*a.mips+s.mip;covered.Add(key);
                bool distinguish=false;
                for(int c=0;c<4;c++){
                    float actual=values[i][c];bool finite=Finite(actual);if(finite)r.finiteChannels++;
                    float err=finite?Math.Abs(actual-s.expected[c]):999f;r.maxError=Math.Max(r.maxError,err);
                    if(finite&&err<=Tol){r.matchedChannels++;if(c<3&&Math.Abs(actual-s.alternate[c])>0.05f)distinguish=true;}
                    else{failed.Add(key);if(c<3)r.rgbMismatches++;else r.alphaMismatches++;}
                }
                if(distinguish)r.gammaDistinguishingSamples++;r.samples++;
            }
            r.coveredExtents=covered.Count;r.passedExtents=covered.Count-failed.Count;Need(r.coveredExtents==a.depth*a.mips);
            r.inputUnchanged=Hash(input)==a.rawSha;Need(r.inputUnchanged);r.phase="complete";r.complete=true;
        }catch(Exception){}finally{
            if(t!=null&&!EditorUtility.IsPersistent(t))UnityEngine.Object.DestroyImmediate(t);
            if(File.Exists(disk))AssetDatabase.DeleteAsset(AssetPath);
            if(File.Exists(disk))File.Delete(disk);if(File.Exists(disk+".meta"))File.Delete(disk+".meta");
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);r.assetRemoved=!File.Exists(disk)&&!File.Exists(disk+".meta");
        }
    }
    static void Check(Plan p){
        Need(p!=null&&p.schema==1&&p.arrays!=null&&p.arrays.Length==9);
        Need(p.arrays.Sum(x=>x.depth)==52&&p.arrays.Sum(x=>x.depth*x.mips)==572&&p.arrays.Sum(x=>(long)x.rawBytes)==72702656&&p.arrays.Count(x=>x.format==100)==5&&p.arrays.Count(x=>x.format==101)==4);
        for(int i=0;i<9;i++){
            var a=p.arrays[i];Need(a.index==i&&a.width>0&&a.width<=4096&&a.height>0&&a.height<=4096&&a.depth>0&&a.depth<=52&&a.mips>0&&a.mips<=13&&a.rawBytes>0&&a.rawBytes<=32*1024*1024&&a.samples!=null&&a.samples.Length>=a.depth*a.mips&&a.samples.Length<=a.depth*a.mips*49);
            var seen=new HashSet<string>();var extents=new HashSet<int>();
            foreach(var s in a.samples){
                Need(s.layer>=0&&s.layer<a.depth&&s.mip>=0&&s.mip<a.mips&&s.x>=0&&s.x<Math.Max(1,a.width>>s.mip)&&s.y>=0&&s.y<Math.Max(1,a.height>>s.mip));
                Need(s.expected!=null&&s.alternate!=null&&s.expected.Length==4&&s.alternate.Length==4&&s.expected.Concat(s.alternate).All(x=>Finite(x)&&x>=0&&x<=1));
                Need(seen.Add(s.layer+":"+s.mip+":"+s.x+":"+s.y));extents.Add(s.layer*a.mips+s.mip);
            }
            Need(extents.Count==a.depth*a.mips);
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        var original=EditorSettings.serializationMode;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.computeSupported=SystemInfo.supportsComputeShaders&&SystemInfo.supports2DArrayTextures;
            Need(r.vulkan&&r.computeSupported&&r.projectColorSpace==1&&r.activeColorSpace==1);
            var planPath=Path.Combine(Priv,"array-gpu-plan.json");var hash=Hash(planPath);var p=JsonUtility.FromJson<Plan>(File.ReadAllText(planPath));Check(p);r.planScope=true;
            before=Snapshot();var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/ArrayRead.compute");Need(shader!=null);
            r.phase="observations";BC3ContextCalibration.Run(shader);r.contextCalibrationComplete=true;
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            foreach(var a in p.arrays){var row=new Row{index=a.index};r.rows.Add(row);Observe(row,a,shader);}
            r.planUnchanged=Hash(planPath)==hash;r.phase="complete";
        }catch(Exception){}finally{
            EditorSettings.serializationMode=original;r.serializationRestored=EditorSettings.serializationMode==original;
            if(before!=null)try{var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup&&r.serializationRestored&&r.planUnchanged?0:1);}
        }
    }
}
