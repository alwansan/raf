// Synthetic BC3 persisted-array GPU sampling, no original source.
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

public static class MipImportValidation
{
    const string Priv="/github/workspace/gt-mip-import-private";
    const string PathName="Assets/gt-gpu-array.asset";
    [Serializable] sealed class Row {
        public int format,loadedFormat,extents,bytes,samples,channels,mismatchChannels,gammaDistinguishingSamples;
        public float maxError;
        public bool identity,finite,complete;
        public string phase="not_entered";
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,computeSupported,cleanup;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles;
        public Row[] rows={new Row(),new Row()};
    }
    struct Point { public int x,y,layer,mip; public Point(int X,int Y,int L,int M){x=X;y=Y;layer=L;mip=M;} }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_array_gpu_gate");}
    static string Arg(string k){
        var a=Environment.GetCommandLineArgs();var hits=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(hits.Length==1&&hits[0]+1<a.Length);return a[hits[0]+1];
    }
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);
        var r=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())foreach(var p in files){Need(new FileInfo(p).Length<=1024*1024);r.Add(p,Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))));}
        return r;
    }
    static float Linear(float v){return v<=0.04045f?v/12.92f:(float)Math.Pow((v+0.055)/1.055,2.4);}
    static Vector4 Color(int l,int m,int bx,int by,bool srgb){
        int r=4+(l*11+m*3+bx*5+by*7)%23;
        int g=8+(l*17+m*7+bx*9+by*11)%47;
        int b=3+(l*13+m*5+bx*7+by*3)%25;
        int a=31+l*73+m*19+bx*11+by*7;
        float R=((r<<3)|(r>>2))/255f,G=((g<<2)|(g>>4))/255f,B=((b<<3)|(b>>2))/255f;
        return new Vector4(srgb?Linear(R):R,srgb?Linear(G):G,srgb?Linear(B):B,a/255f);
    }
    static void Observe(Row row,bool srgb,ComputeShader shader){
        Texture2DArray t=null;
        string disk=System.IO.Path.Combine(Application.dataPath,"gt-gpu-array.asset");
        var raw=new List<byte>();var points=new List<Point>();var expected=new List<Vector4>();
        var other=new List<Vector4>();
        try{
            var fmt=srgb?GraphicsFormat.RGBA_DXT5_SRGB:GraphicsFormat.RGBA_DXT5_UNorm;row.format=(int)fmt;
            row.phase="create";
            t=new Texture2DArray(8,8,2,fmt,TextureCreationFlags.MipChain,4);
            Need(t.graphicsFormat==fmt&&t.mipmapCount==4&&!File.Exists(disk)&&!File.Exists(disk+".meta"));
            for(int l=0;l<2;l++)for(int m=0;m<4;m++){
                int d=Math.Max(1,8>>m),n=(d+3)/4;var bytes=new byte[n*n*16];int i=0;
                for(int by=0;by<n;by++)for(int bx=0;bx<n;bx++){
                    int r=4+(l*11+m*3+bx*5+by*7)%23,g=8+(l*17+m*7+bx*9+by*11)%47,b=3+(l*13+m*5+bx*7+by*3)%25;
                    int a=31+l*73+m*19+bx*11+by*7,word=(r<<11)|(g<<5)|b;
                    // Explicit alpha/color endpoint 0, all selectors zero.
                    bytes[i]=(byte)a;bytes[i+1]=0;
                    bytes[i+8]=(byte)(word&255);bytes[i+9]=(byte)(word>>8);i+=16;
                }
                t.SetPixelData<byte>(bytes,m,l);raw.AddRange(bytes);
                for(int y=0;y<d;y++)for(int x=0;x<d;x++){
                    points.Add(new Point(x,y,l,m));expected.Add(Color(l,m,x/4,y/4,srgb));other.Add(Color(l,m,x/4,y/4,!srgb));
                }
            }
            t.Apply(false,false);Need(raw.Count==224&&points.Count==170);
            row.phase="persist";
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            AssetDatabase.CreateAsset(t,PathName);AssetDatabase.SaveAssets();
            AssetDatabase.ForceReserializeAssets(new[]{PathName},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);
            AssetDatabase.SaveAssets();
            string guid=AssetDatabase.AssetPathToGUID(PathName);
            Resources.UnloadAsset(t);t=null;
            AssetDatabase.ImportAsset(PathName,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
            t=AssetDatabase.LoadAssetAtPath<Texture2DArray>(PathName);
            string g2;long fid;
            row.identity=t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out g2,out fid)&&g2==guid&&fid==18700000;
            Need(row.identity&&t.width==8&&t.height==8&&t.depth==2&&t.mipmapCount==4);
            row.loadedFormat=(int)t.graphicsFormat;Need(t.graphicsFormat==fmt);
            int cursor=0;
            for(int l=0;l<2;l++)for(int m=0;m<4;m++){
                var data=t.GetPixelData<byte>(m,l);int d=Math.Max(1,8>>m),n=(d+3)/4,sz=n*n*16;
                Need(data.Length==sz);
                bool exact=true;for(int j=0;j<sz;j++)if(data[j]!=raw[cursor+j])exact=false;
                if(exact){row.extents++;row.bytes+=sz;}cursor+=sz;
            }
            Need(row.extents==8&&row.bytes==224);
            row.phase="dispatch";
            using(var p=new ComputeBuffer(points.Count,16))
            using(var output=new ComputeBuffer(points.Count,16)){
                p.SetData(points.ToArray());output.SetData(Enumerable.Repeat(new Vector4(-99,-99,-99,-99),points.Count).ToArray());
                int k=shader.FindKernel("ReadArray");
                shader.SetTexture(k,"_Input",t);shader.SetBuffer(k,"_Points",p);shader.SetBuffer(k,"_Output",output);
                shader.SetInt("_Count",points.Count);shader.Dispatch(k,(points.Count+63)/64,1,1);
                var values=new Vector4[points.Count];output.GetData(values);
                row.finite=true;
                for(int i=0;i<values.Length;i++){
                    bool distinguish=false;
                    for(int c=0;c<4;c++){
                        float v=values[i][c];
                        if(float.IsNaN(v)||float.IsInfinity(v)){row.finite=false;row.mismatchChannels++;continue;}
                        float err=Math.Abs(v-expected[i][c]);row.maxError=Math.Max(row.maxError,err);
                        if(err>0.006f)row.mismatchChannels++;
                        if(c<3&&err<=0.006f&&Math.Abs(v-other[i][c])>0.05f)distinguish=true;
                        row.channels++;
                    }
                    if(distinguish)row.gammaDistinguishingSamples++;
                    row.samples++;
                }
            }
            row.phase="complete";row.complete=true;
        }catch(Exception){}finally{
            if(t!=null&&!EditorUtility.IsPersistent(t))UnityEngine.Object.DestroyImmediate(t);
            if(File.Exists(disk))AssetDatabase.DeleteAsset(PathName);
            File.Delete(disk);File.Delete(disk+".meta");AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(System.IO.Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.computeSupported=SystemInfo.supportsComputeShaders&&SystemInfo.supports2DArrayTextures;
            Need(r.projectColorSpace==1&&r.activeColorSpace==1&&r.vulkan&&r.computeSupported);
            before=Snapshot();
            var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/ArrayRead.compute");Need(shader!=null);
            r.phase="observations";Observe(r.rows[0],false,shader);Observe(r.rows[1],true,shader);r.phase="complete";
        }catch(Exception){}finally{
            if(before!=null)try{
                var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));
                r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;
            }catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(System.IO.Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
}
