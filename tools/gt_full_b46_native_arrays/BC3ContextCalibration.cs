// Source-free exhaustive BC3 endpoint/selector Vulkan compute calibration.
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
public static class BC3ContextCalibration {
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Side=1024, Samples=65536*8, Chunk=32768;
    [Serializable] sealed class Row {public int format,samples;public bool complete,formatExact,rawExact;}
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,computeSupported,cleanup,inputUnchanged;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles;
        public Row[] rows={new Row{format=101},new Row{format=100}};
    }
    struct Point {public int x,y,layer,mip;public Point(int i){int n=i/8,j=i%8;x=4*(n%256)+j%4;y=4*(n/256)+j/4;layer=0;mip=0;}}
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_authored_bc3_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length<=16L*1024*1024);using(var sha=SHA256.Create())using(var stream=File.OpenRead(p))return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();}
    static Dictionary<string,string> Snapshot(){var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);return files.ToDictionary(x=>x,Hash,StringComparer.Ordinal);}
    static void Observe(Row r,byte[] raw,ComputeShader shader,int context){
        Texture2DArray t=null;
        try{
            var fmt=r.format==100?GraphicsFormat.RGBA_DXT5_SRGB:GraphicsFormat.RGBA_DXT5_UNorm;
            Need((int)fmt==r.format&&SystemInfo.IsFormatSupported(fmt,FormatUsage.Sample));
            t=new Texture2DArray(Side,Side,1,fmt,TextureCreationFlags.None,1);
            r.formatExact=t.graphicsFormat==fmt&&t.width==Side&&t.height==Side&&t.depth==1&&t.mipmapCount==1;Need(r.formatExact);
            t.SetPixelData<byte>(raw,0,0);t.Apply(false,false);
            var data=t.GetPixelData<byte>(0,0);Need(data.Length==raw.Length);
            bool exact=true;for(int j=0;j<raw.Length;j++)if(data[j]!=raw[j]){exact=false;break;}r.rawExact=exact;Need(exact);
            int k=shader.FindKernel("ReadArray");
            using(var pos=new ComputeBuffer(Chunk,16))
            using(var dst=new ComputeBuffer(Chunk,16))
            using(var stream=new FileStream(Path.Combine(Priv,"context-"+context+"-"+r.format+".bin"),FileMode.CreateNew,FileAccess.Write))
            using(var writer=new BinaryWriter(stream)){
                shader.SetTexture(k,"_Input",t);shader.SetBuffer(k,"_Points",pos);shader.SetBuffer(k,"_Output",dst);shader.SetInt("_Count",Chunk);
                var points=new Point[Chunk];var values=new Vector4[Chunk];
                for(int start=0;start<Samples;start+=Chunk){
                    for(int i=0;i<Chunk;i++)points[i]=new Point(start+i);
                    pos.SetData(points);dst.SetData(Enumerable.Repeat(new Vector4(-99,-99,-99,-99),Chunk).ToArray());
                    shader.Dispatch(k,(Chunk+63)/64,1,1);dst.GetData(values);
                    foreach(var v in values){writer.Write(v.x);writer.Write(v.y);writer.Write(v.z);writer.Write(v.w);r.samples++;}
                }
            }
            Need(r.samples==Samples);r.complete=true;
        }finally{if(t!=null)UnityEngine.Object.DestroyImmediate(t);}
    }
    public static void Run(ComputeShader shader){
        for(int c=0;c<2;c++){
            var path=Path.Combine(Priv,"context-"+c+".raw");
            var pin=File.ReadAllText(Path.Combine(Priv,"context-"+c+".sha")).Trim();
            Need(Regex.IsMatch(pin,@"^[0-9a-f]{64}$")&&Hash(path)==pin);
            byte[] raw=File.ReadAllBytes(path);Need(raw.Length==1048576);
            foreach(int fmt in new[]{101,100}){
                var row=new Row{format=fmt};Observe(row,raw,shader,c);
                Need(row.complete&&row.formatExact&&row.rawExact&&row.samples==Samples);
            }
            Need(Hash(path)==pin);
        }
    }
}
