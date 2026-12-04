// Isolated explicit caller-pass draw, no player and no original runtime claim.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class GTDepthDrawProbe
{
    const int W=31,H=19;
    const string CanaryPath="Assets/GTDepthDrawCanary.shader";
    const string CanaryName="Hidden/GTDepthDrawCanary";
    const string ReadProperty="_GTAuthoredDepthRead";
    const float Eps=0.0001f;
    [Serializable] sealed class Pass { public int subshader,passIndex; public string[] textures; }
    [Serializable] sealed class Request { public string runId; public Pass[] passes; }
    [Serializable] sealed class Result
    {
        public string runId,phase;
        public int selectedPassCount,calibrationCases,calibrationPassed,drawCases,finiteCases;
        public int[] testedPasses,nonclearCases,textureResponseCases;
        public bool canaryRemoved,sourceRuntimeBindingVerified,androidSelectionVerified,allPassesRendered,device,XAPK;
    }
    sealed class Frame { public Color[] color,depth; }
    static void Need(bool b) { if(!b)throw new InvalidOperationException("GT_Depth_draw_gate"); }
    static bool Finite(float f) { return !float.IsNaN(f)&&!float.IsInfinity(f); }
    static bool Finite(Color c) { return Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a); }
    static bool Different(Color a,Color b) { return Mathf.Max(Mathf.Abs(a.r-b.r),Mathf.Abs(a.g-b.g),Mathf.Abs(a.b-b.b),Mathf.Abs(a.a-b.a))>Eps; }
    static bool FrameDiff(Frame a,Frame b)
    {
        Need(a.color.Length==b.color.Length&&a.depth.Length==b.depth.Length);
        for(int i=0;i<a.color.Length;i++)if(Different(a.color[i],b.color[i])||Mathf.Abs(a.depth[i].r-b.depth[i].r)>Eps)return true;
        return false;
    }
    static Color[] Read(RenderTexture rt,Texture2D scratch)
    {
        var old=RenderTexture.active;
        try { RenderTexture.active=rt;scratch.ReadPixels(new Rect(0,0,W,H),0,0,false);scratch.Apply(false,false);return scratch.GetPixels(); }
        finally { RenderTexture.active=old; }
    }
    static Texture2D Texture(int index,int variant)
    {
        var t=new Texture2D(W,H,TextureFormat.RGBAFloat,false,true);
        t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        var a=new Color[W*H];
        for(int y=0;y<H;y++)for(int x=0;x<W;x++)
        {
            float v=0.12f+0.72f*((x*13+y*17+index*29)%97)/96f;
            if(variant!=0)v=0.11f+0.73f*(1f-v);
            a[y*W+x]=new Color(v,0.1f+0.7f*v,0.8f-0.6f*v,0.2f+0.5f*v);
        }
        t.SetPixels(a);t.Apply(false,false);return t;
    }
    static RenderTexture RT(int depth)
    {
        var d=new RenderTextureDescriptor(W,H,RenderTextureFormat.ARGBFloat,depth);
        d.msaaSamples=1;d.sRGB=false;d.useMipMap=false;d.autoGenerateMips=false;
        var t=new RenderTexture(d);
        t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        Need(t.Create()&&t.IsCreated());return t;
    }
    static Mesh Triangle(bool full)
    {
        var m=new Mesh();
        m.vertices=full?new[]{new Vector3(-1,-1,0.5f),new Vector3(-1,3,0.5f),new Vector3(3,-1,0.5f)}:
            new[]{new Vector3(-0.82f,-0.76f,0.5f),new Vector3(-0.26f,0.79f,0.5f),new Vector3(0.87f,-0.31f,0.5f)};
        m.uv=new[]{new Vector2(0.07f,0.17f),new Vector2(0.31f,0.91f),new Vector2(0.89f,0.37f)};
        m.triangles=new[]{0,1,2};m.RecalculateBounds();return m;
    }
    static Frame Capture(RenderTexture target,RenderTexture read,Texture2D scratch,Material canary,Mesh full,Mesh triangle,
        Material draw,int pass,string[] names,Texture2D[] textures,float clear)
    {
        var cmd=new CommandBuffer();
        try
        {
            cmd.SetRenderTarget(target);
            cmd.ClearRenderTarget(true,true,new Color(0.013f,0.027f,0.041f,0.059f),clear);
            if(draw!=null)
            {
                if(names!=null)for(int i=0;i<names.Length;i++)cmd.SetGlobalTexture(Shader.PropertyToID(names[i]),textures[i]);
                cmd.DrawMesh(triangle,Matrix4x4.identity,draw,0,pass);
            }
            cmd.SetRenderTarget(read);
            cmd.ClearRenderTarget(false,true,new Color(-7,-7,-7,-7));
            cmd.SetGlobalTexture(Shader.PropertyToID(ReadProperty),new RenderTargetIdentifier(target),RenderTextureSubElement.Depth);
            cmd.DrawMesh(full,Matrix4x4.identity,canary,0,1);
            Graphics.ExecuteCommandBuffer(cmd);
            var f=new Frame{color=Read(target,scratch),depth=Read(read,scratch)};
            Need(f.color.Length==W*H&&f.depth.Length==W*H&&f.color.All(Finite)&&f.depth.All(Finite));
            // The readout shader writes replicated raw depth and alpha one.
            Need(f.depth.All(p=>p.r>=-Eps&&p.r<=1+Eps&&Mathf.Abs(p.r-p.g)<=Eps&&Mathf.Abs(p.r-p.b)<=Eps&&Mathf.Abs(p.a-1)<=Eps));
            return f;
        }
        finally { cmd.Release(); }
    }
    public static void Run(Shader original,string priv,string runId)
    {
        var r=new Result{runId=runId,phase="request",testedPasses=new int[2],nonclearCases=new int[2],textureResponseCases=new int[2]};
        var objects=new List<UnityEngine.Object>();
        var priorGlobals=new Dictionary<int,Texture>();
        bool imported=false,complete=false;
        string path=Path.Combine(Application.dataPath,"GTDepthDrawCanary.shader");
        try
        {
            var reqFile=new FileInfo(Path.Combine(priv,"draw-request.json"));
            Need(reqFile.Exists&&reqFile.Length>0&&reqFile.Length<=16384);
            var req=JsonUtility.FromJson<Request>(File.ReadAllText(reqFile.FullName));
            Need(req!=null&&req.runId==runId&&req.passes!=null&&req.passes.Length==3);
            Need(req.passes[0].subshader==0&&req.passes[0].passIndex==2&&req.passes[1].subshader==0&&req.passes[1].passIndex==5&&req.passes[2].subshader==1&&req.passes[2].passIndex==2);
            foreach(var p in req.passes)
            {
                Need(p.textures!=null&&p.textures.Length==2&&p.textures.Distinct().Count()==2&&
                    p.textures.All(n=>n!=null&&Regex.IsMatch(n,@"^[A-Za-z_][A-Za-z0-9_]{0,255}$")&&n!=ReadProperty));
                foreach(string name in p.textures)
                {
                    int id=Shader.PropertyToID(name);
                    if(!priorGlobals.ContainsKey(id))priorGlobals.Add(id,Shader.GetGlobalTexture(id));
                }
            }
            priorGlobals.Add(Shader.PropertyToID(ReadProperty),Shader.GetGlobalTexture(ReadProperty));
            Need(SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&
                SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&original!=null&&original.isSupported);
            r.selectedPassCount=original.passCount;
            // Only the six-pass selected route admits both caller pass indices.
            Need(r.selectedPassCount==6);
            r.phase="canary_import";
            string authored=Path.Combine(priv,"draw-canary.txt");
            Need(new FileInfo(authored).Exists&&!File.Exists(path)&&!File.Exists(path+".meta"));
            File.Copy(authored,path,false);imported=true;
            AssetDatabase.ImportAsset(CanaryPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>(CanaryPath);
            Need(sh!=null&&sh.name==CanaryName&&sh.passCount==2&&!ShaderUtil.ShaderHasError(sh)&&sh.isSupported);
            var canary=new Material(sh);objects.Add(canary);
            var draw=new Material(original);objects.Add(draw);
            var target=RT(24);objects.Add(target);
            var read=RT(0);objects.Add(read);
            var scratch=new Texture2D(W,H,TextureFormat.RGBAFloat,false,true);objects.Add(scratch);
            var full=Triangle(true);objects.Add(full);
            var tri=Triangle(false);objects.Add(tri);
            var a=Texture(0,0);objects.Add(a);var b=Texture(1,0);objects.Add(b);
            var altA=Texture(0,1);objects.Add(altA);var altB=Texture(1,1);objects.Add(altB);
            r.phase="depth_calibration";
            foreach(float clear in new[]{0f,1f})
            {
                var blank=Capture(target,read,scratch,canary,full,tri,null,0,null,null,clear);
                var positive=Capture(target,read,scratch,canary,full,tri,canary,0,null,null,clear);
                r.calibrationCases++;
                int known=0,unchanged=0;
                for(int i=0;i<W*H;i++)
                {
                    if(Mathf.Abs(positive.depth[i].r-0.25f)<=Eps&&Mathf.Abs(blank.depth[i].r-positive.depth[i].r)>Eps&&Different(blank.color[i],positive.color[i]))known++;
                    if(Mathf.Abs(blank.depth[i].r-positive.depth[i].r)<=Eps&&!Different(blank.color[i],positive.color[i]))unchanged++;
                }
                Need(known>0&&unchanged>0&&known+unchanged==W*H);
                r.calibrationPassed++;
            }
            r.phase="explicit_original_draw";
            for(int i=0;i<2;i++)
            {
                var p=req.passes[i];r.testedPasses[i]=p.passIndex;
                foreach(float clear in new[]{0f,1f})
                {
                    var blank=Capture(target,read,scratch,canary,full,tri,null,0,null,null,clear);
                    var baseline=Capture(target,read,scratch,canary,full,tri,draw,p.passIndex,p.textures,new[]{a,b},clear);
                    var changeA=Capture(target,read,scratch,canary,full,tri,draw,p.passIndex,p.textures,new[]{altA,b},clear);
                    var changeB=Capture(target,read,scratch,canary,full,tri,draw,p.passIndex,p.textures,new[]{a,altB},clear);
                    r.drawCases+=3;r.finiteCases+=3;
                    foreach(var f in new[]{baseline,changeA,changeB})if(FrameDiff(blank,f))r.nonclearCases[i]++;
                    if(FrameDiff(baseline,changeA))r.textureResponseCases[i]++;
                    if(FrameDiff(baseline,changeB))r.textureResponseCases[i]++;
                }
            }
            Need(!ShaderUtil.ShaderHasError(original)&&!ShaderUtil.ShaderHasError(sh));
            Need(r.calibrationPassed==2&&r.drawCases==12&&r.finiteCases==12);
            // Report response counts even if zero; independent verifier marks
            // nonresponse inconclusive, never equates clear=clear to a pass.
            complete=true;
        }
        catch(Exception) { /* private names/pixels/exceptions never logged */ }
        finally
        {
            try
            {
                foreach(var kv in priorGlobals)Shader.SetGlobalTexture(kv.Key,kv.Value);
                for(int i=objects.Count-1;i>=0;i--)
                {
                    if(objects[i] is RenderTexture rt)rt.Release();
                    UnityEngine.Object.DestroyImmediate(objects[i]);
                }
                if(imported){AssetDatabase.DisallowAutoRefresh();try{File.Delete(path);File.Delete(path+".meta");}finally{AssetDatabase.AllowAutoRefresh();}AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
                r.canaryRemoved=!File.Exists(path)&&!File.Exists(path+".meta");
                if(complete&&r.canaryRemoved)r.phase="complete";
                else if(complete)r.phase="cleanup";
            }
            catch(Exception){r.phase="cleanup";}
            File.WriteAllText(Path.Combine(priv,"draw-result.json"),JsonUtility.ToJson(r,true));
        }
        Need(r.phase=="complete");
    }
}
