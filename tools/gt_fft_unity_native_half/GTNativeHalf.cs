using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class GTNativeHalf {
    const int Size=512,Event=7615;
    const string Library="GTFFTNative";
    [DllImport(Library)] static extern IntPtr GTEvent();
    [DllImport(Library)] static extern IntPtr GTPrepare(IntPtr a,IntPtr b,IntPtr c,IntPtr ra,IntPtr rb,IntPtr rc,byte[] module,int len,int lanes,int pass,int useBuffers);
    [DllImport(Library)] static extern int GTObserve(IntPtr p,int role,int phase,[Out] int[] result,int count);
    [DllImport(Library)] static extern int GTStatus(IntPtr p);
    [DllImport(Library)] static extern int GTBarrier(IntPtr p,int role,[Out] int[] result,int count);
    [Serializable] sealed class Module {public int slot;public string sha256;}
    [Serializable] sealed class Case {public int first;public string mode,input_sha256,p0_sha256,p1_sha256;}
    [Serializable] sealed class Config {public string run_id,format,table_sha256;public int lanes;public Module[] modules;public Case[] cases;}
    [Serializable] sealed class Observation {public int role,phase,accessed,format,layout,usage,aspect,width,height,depth,type,samples,layers,mips,image_present,mismatch,route;}
    [Serializable] sealed class Barrier {public int role,found,old_layout,new_layout,dst_stage,dst_access,covers_color0,same_family,observer_valid,verified;}
    [Serializable] sealed class Row {public List<Barrier> p0_barriers=new List<Barrier>(),p1_barriers=new List<Barrier>();public int first,p0_status,p1_status;public List<Observation> p0_observations=new List<Observation>(),p1_observations=new List<Observation>();public string mode,p0_sha256="",p1_sha256="";public bool source_exact,table_exact,sentinel0_exact,sentinel1_exact,input_unchanged,table_unchanged,formats_exact,source_renderbuffer_copy_exact,table_renderbuffer_copy_exact;}
    [Serializable] sealed class Receipt {public string status="INCONCLUSIVE",run_id="",format="",failure_step="",exception_category="";public bool vulkan,plugin_event_available,source_modules_unchanged;public List<Row> rows=new List<Row>();}
    static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
    static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static byte[] Read(Texture texture){
        var req=AsyncGPUReadback.Request(texture,0);req.WaitForCompletion();Need(req.done&&!req.hasError);
        return req.GetData<byte>().ToArray();
    }
    static Texture2D Tex(int h,TextureFormat fmt,byte[] data){
        var t=new Texture2D(Size,h,fmt,false,true);t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        t.LoadRawTextureData(data);t.Apply(false,false);return t;
    }
    static RenderTexture Target(GraphicsFormat fmt,int height=Size,bool randomWrite=true){
        var d=new RenderTextureDescriptor(Size,height,fmt,0){enableRandomWrite=randomWrite,useMipMap=false,autoGenerateMips=false,msaaSamples=1};
        var t=new RenderTexture(d);Need(t.Create()&&t.graphicsFormat==fmt);return t;
    }
    static byte[] Sentinel(int lanes){var b=new byte[Size*Size*lanes*2];for(int i=1;i<b.Length;i+=2)b[i]=0x70;return b;}
    static void Save(string path,Receipt r){File.WriteAllText(Path.Combine(path,"editor-receipt.json"),JsonUtility.ToJson(r));}
    static byte[] Pass(RenderTexture input,RenderTexture table,RenderTexture output,byte[] program,int lanes,int index,IntPtr ev,Row row){
        var p=GTPrepare(input.GetNativeTexturePtr(),table.GetNativeTexturePtr(),output.GetNativeTexturePtr(),
            input.colorBuffer.GetNativeRenderBufferPtr(),table.colorBuffer.GetNativeRenderBufferPtr(),output.colorBuffer.GetNativeRenderBufferPtr(),
            program,program.Length,lanes,index,1);
        Need(p!=IntPtr.Zero);using(var cmd=new CommandBuffer()){cmd.IssuePluginEventAndData(ev,Event,p);Graphics.ExecuteCommandBuffer(cmd);}
        byte[] read=Read(output);int status=GTStatus(p);if(index==0)row.p0_status=status;else row.p1_status=status;
        var list=index==0?row.p0_observations:row.p1_observations;
        for(int role=0;role<3;role++)for(int phase=0;phase<3;phase++){
            int[] v=new int[15];if(GTObserve(p,role,phase,v,v.Length)==1)
                list.Add(new Observation{role=role,phase=phase,accessed=v[0],format=v[1],layout=v[2],usage=v[3],aspect=v[4],
                    width=v[5],height=v[6],depth=v[7],type=v[8],samples=v[9],layers=v[10],mips=v[11],image_present=v[12],mismatch=v[13],route=v[14]});
        }
        var barriers=index==0?row.p0_barriers:row.p1_barriers;
        for(int role=0;role<3;role++){
            int[] v=new int[9];if(GTBarrier(p,role,v,v.Length)==1)
                barriers.Add(new Barrier{role=role,found=v[0],old_layout=v[1],new_layout=v[2],dst_stage=v[3],dst_access=v[4],
                    covers_color0=v[5],same_family=v[6],observer_valid=v[7],verified=v[8]});
        }
        Need(status==2);return read;
    }
    public static void Run(){
        string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../gt-fft-native-private"));var r=new Receipt();
        var keep=new List<UnityEngine.Object>();
        try{
            r.run_id=Arg("-gtFftRunId");r.failure_step="configuration";
            var c=JsonUtility.FromJson<Config>(File.ReadAllText(Path.Combine(root,"config.json")));r.format=c.format;
            Need(Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&r.run_id==c.run_id&&(c.lanes==2||c.lanes==4)&&c.cases.Length==4&&c.modules.Length==4);
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&SystemInfo.supportsComputeShaders&&SystemInfo.supportsAsyncGPUReadback);
            r.failure_step="native_plugin";
            var ev=GTEvent();r.plugin_event_available=ev!=IntPtr.Zero;Need(r.plugin_event_available);
            var fmt=c.lanes==2?GraphicsFormat.R16G16_SFloat:GraphicsFormat.R16G16B16A16_SFloat;
            var tf=c.lanes==2?TextureFormat.RGHalf:TextureFormat.RGBAHalf;
            Need(SystemInfo.IsFormatSupported(fmt,FormatUsage.LoadStore));
            var modules=new Dictionary<int,byte[]>();foreach(var m in c.modules){var b=File.ReadAllBytes(Path.Combine(root,"module-"+m.slot+".spv"));Need(Sha(b)==m.sha256);modules.Add(m.slot,b);}
            var tableRaw=File.ReadAllBytes(Path.Combine(root,"table.raw"));Need(Sha(tableRaw)==c.table_sha256);
            var tableSeed=Tex(8,TextureFormat.RGBAHalf,tableRaw);keep.Add(tableSeed);
            var table=Target(GraphicsFormat.R16G16B16A16_SFloat,8,false);keep.Add(table);
            Graphics.CopyTexture(tableSeed,table);
            var sentinel=Sentinel(c.lanes);var sentinelTexture=Tex(Size,tf,sentinel);keep.Add(sentinelTexture);
            foreach(var ca in c.cases){
                r.failure_step="case_inputs";
                var row=new Row{first=ca.first,mode=ca.mode};r.rows.Add(row);Save(root,r);
                var srcRaw=File.ReadAllBytes(Path.Combine(root,"source-"+ca.mode+".raw"));Need(Sha(srcRaw)==ca.input_sha256);
                var srcSeed=Tex(Size,TextureFormat.RGBAFloat,srcRaw);keep.Add(srcSeed);
                var src=Target(GraphicsFormat.R32G32B32A32_SFloat,Size,false);keep.Add(src);
                Graphics.CopyTexture(srcSeed,src);
                var a=Target(fmt);var b=Target(fmt);keep.Add(a);keep.Add(b);
                row.formats_exact=a.graphicsFormat==fmt&&b.graphicsFormat==fmt&&src.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat&&table.graphicsFormat==GraphicsFormat.R16G16B16A16_SFloat&&sentinelTexture.graphicsFormat==fmt;
                row.source_exact=Read(srcSeed).SequenceEqual(srcRaw);row.table_exact=Read(tableSeed).SequenceEqual(tableRaw);
                row.source_renderbuffer_copy_exact=Read(src).SequenceEqual(srcRaw);row.table_renderbuffer_copy_exact=Read(table).SequenceEqual(tableRaw);
                Graphics.CopyTexture(sentinelTexture,a);Graphics.CopyTexture(sentinelTexture,b);
                row.sentinel0_exact=Read(a).SequenceEqual(sentinel);row.sentinel1_exact=Read(b).SequenceEqual(sentinel);Save(root,r);
                Need(row.formats_exact&&row.source_exact&&row.table_exact&&row.source_renderbuffer_copy_exact&&row.table_renderbuffer_copy_exact&&row.sentinel0_exact&&row.sentinel1_exact);
                r.failure_step="native_first_pass";byte[] p0=Pass(src,table,a,modules[ca.first],c.lanes,0,ev,row);
                row.p0_sha256=Sha(p0);File.WriteAllBytes(Path.Combine(root,ca.first+"-"+ca.mode+"-p0.raw"),p0);Save(root,r);
                Need(row.p0_sha256==ca.p0_sha256);
                r.failure_step="native_second_pass";byte[] p1=Pass(a,table,b,modules[ca.first+1],c.lanes,1,ev,row);
                row.p1_sha256=Sha(p1);File.WriteAllBytes(Path.Combine(root,ca.first+"-"+ca.mode+"-p1.raw"),p1);
                row.input_unchanged=Read(src).SequenceEqual(srcRaw)&&Read(a).SequenceEqual(p0);row.table_unchanged=Read(table).SequenceEqual(tableRaw);
                Save(root,r);Need(row.p1_sha256==ca.p1_sha256&&row.input_unchanged&&row.table_unchanged);
            }
            r.source_modules_unchanged=c.modules.All(m=>Sha(File.ReadAllBytes(Path.Combine(root,"module-"+m.slot+".spv")))==m.sha256);Need(r.source_modules_unchanged);
            r.failure_step="";r.status="PASS";
        }catch(Exception ex){r.exception_category=ex.GetType().Name;}
        // Native image views and texture owners stay alive until editor graphics shutdown.
        Save(root,r);EditorApplication.Exit(r.status=="PASS"?0:2);
    }
}
