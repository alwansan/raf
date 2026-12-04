// Private original single-pass mesh draw. No image or source data leaves CI.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Side=96;
    const float Tol=0.00001f;
    [Serializable] sealed class Channel {public int attribute,stream,offset,format,dimension;}
    [Serializable] sealed class Geometry {public int vertices,stride,firstByte,indexCount,baseVertex,firstVertex,subVertexCount,indexFormat,vertexBytes,indexBytes;public string vertexSha,indexSha;public Channel[] channels;}
    [Serializable] sealed class Tex {public int index,width,height,depth,mips,format,rawBytes,filter,aniso,wrapU,wrapV,wrapW;public bool srgb,isArray;public float bias;public string rawSha;}
    [Serializable] sealed class Slot {public string name;public int textureIndex;public float[] uv;}
    [Serializable] sealed class FloatRow {public string name;public float value;}
    [Serializable] sealed class ColorRow {public string name;public float[] value;public bool isColor;}
    [Serializable] sealed class Mat {public Slot[] slots;public FloatRow[] floats;public ColorRow[] colors;public int skippedSavedRows,renderQueue;}
    [Serializable] sealed class Plan {public int schema;public string shaderSha;public Geometry mesh;public Mat material;public Tex[] textures;}
    [Serializable] sealed class View {public int view,frames,geometryPixels,sourcePixels,repeatDifferences,depthControlPixels,depthWitnessPixels,nonfiniteChannels;public bool complete;public float repeatMaxError;}
    [Serializable] sealed class EffectRow {
        public int view,textureIndex,frames,sourcePixels,sourceRgbPixels,chromaticPixels,whitePixels,blackPixels,otherPixels;
        public int bChanged,cChanged,bcChanged,bRgbChanged,cRgbChanged,bcRgbChanged,restoreDifferences,nonfiniteChannels;
        public bool complete,slotIsolation;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,cleanup,planUnchanged,shaderImported,markerExact,compileSuccess,meshExact,materialExact;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,textureCount,textureBytes,mipExtents,samplerExact,slotMatches,floatMatches,colorMatches,sourceDrawCalls,skippedSavedRows;
        public List<View> views=new List<View>();
        public List<EffectRow> effects=new List<EffectRow>();
        public int counterfactualTextures,textureEffectDrawCalls;
        public bool effectsComplete;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_private_original_draw_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string path){var f=new FileInfo(path);Need(f.Exists&&f.Length<=64L*1024*1024);using(var sha=SHA256.Create())using(var s=File.OpenRead(path))return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
    static byte[] Input(string name,string pin,int size){var p=Path.Combine(Priv,name);Need(Regex.IsMatch(pin,@"^[0-9a-f]{64}$")&&Hash(p)==pin);var b=File.ReadAllBytes(p);Need(b.Length==size);return b;}
    static Dictionary<string,string> Snapshot(){var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);return files.ToDictionary(x=>x,Hash,StringComparer.Ordinal);}
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static bool Equal(float a,float b){return Finite(a)&&Finite(b)&&Math.Abs(a-b)<=Tol;}
    static bool Equal(Vector4 a,Vector4 b){return Enumerable.Range(0,4).All(i=>Equal(a[i],b[i]));}
    static Mesh CreateMesh(Geometry g){
        var vb=Input("mesh-v.bin",g.vertexSha,g.vertexBytes);var ib=Input("mesh-i.bin",g.indexSha,g.indexBytes);
        Need(g.vertices==33&&g.vertexBytes==1584&&g.indexBytes==216&&g.indexCount==108&&g.stride*g.vertices==vb.Length);
        Need(g.channels.Length>0&&g.channels.All(c=>c.stream==0&&c.attribute>=0&&c.attribute<14&&c.format>=0&&c.format<=11&&c.dimension>=1&&c.dimension<=4));
        var m=new Mesh();try{
            m.SetVertexBufferParams(g.vertices,g.channels.Select(c=>new VertexAttributeDescriptor((VertexAttribute)c.attribute,(VertexAttributeFormat)c.format,c.dimension,c.stream)).ToArray());
            Need(m.vertexBufferCount==1&&m.GetVertexBufferStride(0)==g.stride);
            foreach(var c in g.channels)Need(m.GetVertexAttributeOffset((VertexAttribute)c.attribute)==c.offset&&m.GetVertexAttributeFormat((VertexAttribute)c.attribute)==(VertexAttributeFormat)c.format&&m.GetVertexAttributeDimension((VertexAttribute)c.attribute)==c.dimension);
            var flags=MeshUpdateFlags.DontRecalculateBounds|MeshUpdateFlags.DontValidateIndices;
            m.SetVertexBufferData(vb,0,0,vb.Length,0,flags);
            int unit=g.indexFormat==0?2:4;Need(g.indexFormat==0||g.indexFormat==1);
            m.SetIndexBufferParams(ib.Length/unit,g.indexFormat==0?IndexFormat.UInt16:IndexFormat.UInt32);
            if(unit==2){
                var data=new ushort[ib.Length/2];Buffer.BlockCopy(ib,0,data,0,ib.Length);
                m.SetIndexBufferData(data,0,0,data.Length,flags);
            }else{
                var data=new uint[ib.Length/4];Buffer.BlockCopy(ib,0,data,0,ib.Length);
                m.SetIndexBufferData(data,0,0,data.Length,flags);
            }
            m.subMeshCount=1;
            var sub=new SubMeshDescriptor(g.firstByte/unit,g.indexCount,MeshTopology.Triangles){baseVertex=g.baseVertex,firstVertex=g.firstVertex,vertexCount=g.subVertexCount};
            m.SetSubMesh(0,sub,flags);m.RecalculateBounds();
            using(var data=Mesh.AcquireReadOnlyMeshData(m)){
                var v=data[0].GetVertexData<byte>(0);Need(v.Length==vb.Length);
                for(int i=0;i<vb.Length;i++)Need(v[i]==vb[i]);
                if(unit==2){var b=data[0].GetIndexData<ushort>();Need(b.Length*2==ib.Length);for(int i=0;i<b.Length;i++)Need(b[i]==BitConverter.ToUInt16(ib,2*i));}
                else{var b=data[0].GetIndexData<uint>();Need(b.Length*4==ib.Length);for(int i=0;i<b.Length;i++)Need(b[i]==BitConverter.ToUInt32(ib,4*i));}
            }
            var actual=m.GetSubMesh(0);Need(actual.indexStart==sub.indexStart&&actual.indexCount==sub.indexCount&&actual.baseVertex==sub.baseVertex&&actual.firstVertex==sub.firstVertex&&actual.vertexCount==sub.vertexCount);
            Need(Finite(m.bounds.center.x)&&Finite(m.bounds.center.y)&&Finite(m.bounds.center.z)&&Finite(m.bounds.extents.magnitude)&&m.bounds.extents.magnitude>0);
            return m;
        }catch{UnityEngine.Object.DestroyImmediate(m);throw;}
    }
    static int Bytes(Tex a,int mip){int w=Math.Max(1,a.width>>mip),h=Math.Max(1,a.height>>mip);return checked(((w+3)/4)*((h+3)/4)*(a.format==10?8:16));}
    static Texture MakeTex(Tex a,Report r,byte[] authored=null){
        var raw=authored??Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);Need(raw.Length==a.rawBytes);Texture tex=null;int cursor=0,ext=0;
        try{
            if(a.isArray){
                var fmt=a.srgb?GraphicsFormat.RGBA_DXT5_SRGB:GraphicsFormat.RGBA_DXT5_UNorm;Need((int)fmt==a.format);
                var t=new Texture2DArray(a.width,a.height,a.depth,fmt,TextureCreationFlags.MipChain,a.mips);tex=t;
                Need(t.graphicsFormat==fmt&&t.depth==a.depth&&t.mipmapCount==a.mips);
                for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){int n=Bytes(a,m);Need(cursor+n<=raw.Length);t.SetPixelData(raw,m,l,cursor);cursor+=n;}
                Need(cursor==raw.Length);t.Apply(false,false);cursor=0;
                for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){int n=Bytes(a,m);var z=t.GetPixelData<byte>(m,l);Need(z.Length==n);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}
            }else{
                Need(a.depth==1&&(a.format==10||a.format==12));var fmt=a.format==10?TextureFormat.DXT1:TextureFormat.DXT5;
                var t=new Texture2D(a.width,a.height,fmt,a.mips,!a.srgb);tex=t;Need(t.format==fmt&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);
                t.LoadRawTextureData(raw);t.Apply(false,false);
                for(int m=0;m<a.mips;m++){int n=Bytes(a,m);var z=t.GetPixelData<byte>(m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}
            }
            Need(cursor==raw.Length&&tex.width==a.width&&tex.height==a.height);
            tex.filterMode=(FilterMode)a.filter;tex.anisoLevel=a.aniso;tex.wrapModeU=(TextureWrapMode)a.wrapU;tex.wrapModeV=(TextureWrapMode)a.wrapV;tex.wrapModeW=(TextureWrapMode)a.wrapW;tex.mipMapBias=a.bias;
            Need((int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias));
            r.textureCount++;r.textureBytes+=raw.Length;r.mipExtents+=ext;r.samplerExact++;return tex;
        }catch{if(tex!=null)UnityEngine.Object.DestroyImmediate(tex);throw;}
    }
    static Vector4 Vec(float[] v){Need(v!=null&&v.Length==4&&v.All(Finite));return new Vector4(v[0],v[1],v[2],v[3]);}
    static void CheckQueue(Material m,int value){
        m.renderQueue=value;
        // Unity 2021.3 rawRenderQueue is internal. The public editor
        // SerializedObject observes the actual saved override, not just the
        // effective queue returned by Material.renderQueue.
        var serialized=new SerializedObject(m);serialized.Update();
        var q=serialized.FindProperty("m_CustomRenderQueue");
        Need(q!=null&&q.propertyType==SerializedPropertyType.Integer&&q.intValue==value);
        Need(m.renderQueue==(value==-1?m.shader.renderQueue:value));
    }
    static void Bind(Material m,Mat cfg,Texture[] tex,Report r){
        CheckQueue(m,cfg.renderQueue);
        foreach(var s in cfg.slots){
            Need(m.HasProperty(s.name)&&s.textureIndex>=-1&&s.textureIndex<tex.Length);var target=s.textureIndex<0?null:tex[s.textureIndex];var v=Vec(s.uv);
            m.SetTexture(s.name,target);m.SetTextureScale(s.name,new Vector2(v.x,v.y));m.SetTextureOffset(s.name,new Vector2(v.z,v.w));
            Need(m.GetTexture(s.name)==target&&Equal(m.GetTextureScale(s.name).x,v.x)&&Equal(m.GetTextureScale(s.name).y,v.y)&&Equal(m.GetTextureOffset(s.name).x,v.z)&&Equal(m.GetTextureOffset(s.name).y,v.w));r.slotMatches++;
        }
        foreach(var f in cfg.floats){Need(m.HasProperty(f.name)&&Finite(f.value));m.SetFloat(f.name,f.value);Need(Equal(m.GetFloat(f.name),f.value));r.floatMatches++;}
        foreach(var c in cfg.colors){Need(m.HasProperty(c.name));var v=Vec(c.value);if(c.isColor){m.SetColor(c.name,(Color)v);Need(Equal((Vector4)m.GetColor(c.name),v));}else{m.SetVector(c.name,v);Need(Equal(m.GetVector(c.name),v));}r.colorMatches++;}
        r.skippedSavedRows=cfg.skippedSavedRows;r.materialExact=true;
    }
    static Color[] Frame(Camera camera,Mesh mesh,Material original,Material control,int mode,Texture2D read,Report r){
        var cb=new CommandBuffer{name="GT private diagnostic draw"};
        var old=RenderTexture.active;
        try{
            if(mode==1)cb.DrawMesh(mesh,Matrix4x4.identity,control,0,0);
            if(mode==2||mode==3||mode==5){cb.DrawMesh(mesh,Matrix4x4.identity,original,0,0);r.sourceDrawCalls++;}
            if(mode==4||mode==5)cb.DrawMesh(mesh,Matrix4x4.identity,control,0,1);
            camera.AddCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);camera.Render();RenderTexture.active=camera.targetTexture;
            read.ReadPixels(new Rect(0,0,Side,Side),0,0,false);read.Apply(false,false);return read.GetPixels();
        }finally{camera.RemoveCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);cb.Release();RenderTexture.active=old;}
    }
    static bool Diff(Color a,Color b){return !Equal((Vector4)a,(Vector4)b);}
    static void Draw(Report r,Mesh mesh,Material m,Material control){
        GameObject go=null;RenderTexture rt=null;Texture2D read=null;
        try{
            go=new GameObject("GT private diagnostic camera");var cam=go.AddComponent<Camera>();cam.enabled=false;cam.renderingPath=RenderingPath.Forward;cam.cullingMask=0;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.125f,.25f,.375f,.5f);cam.orthographic=true;cam.allowHDR=true;cam.allowMSAA=false;
            rt=new RenderTexture(Side,Side,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());cam.targetTexture=rt;read=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            var b=mesh.bounds;float radius=b.extents.magnitude;cam.orthographicSize=radius*1.2f;cam.nearClipPlane=Math.Max(.001f,radius*.05f);cam.farClipPlane=radius*8+cam.nearClipPlane;
            var dirs=new[]{Vector3.forward,Vector3.back,Vector3.right,Vector3.left,Vector3.up,Vector3.down};
            for(int i=0;i<dirs.Length;i++){
                var dir=dirs[i];cam.transform.position=b.center+dir*radius*3;cam.transform.rotation=Quaternion.LookRotation(-dir,Math.Abs(dir.y)>.9f?Vector3.forward:Vector3.up);
                var q=new View{view=i};r.views.Add(q);var f=new Color[6][];
                for(int j=0;j<6;j++){f[j]=Frame(cam,mesh,m,control,j,read,r);Need(f[j].Length==Side*Side);q.frames++;}
                for(int j=0;j<Side*Side;j++){
                    bool finite=true;for(int a=0;a<6;a++)for(int c=0;c<4;c++)if(!Finite(f[a][j][c])){q.nonfiniteChannels++;finite=false;}
                    if(!finite)continue;
                    if(Diff(f[1][j],f[0][j]))q.geometryPixels++;
                    if(Diff(f[2][j],f[0][j]))q.sourcePixels++;
                    if(Diff(f[2][j],f[3][j]))q.repeatDifferences++;
                    for(int c=0;c<4;c++)q.repeatMaxError=Math.Max(q.repeatMaxError,Math.Abs(f[2][j][c]-f[3][j][c]));
                    if(Diff(f[4][j],f[0][j]))q.depthControlPixels++;
                    if(!Diff(f[4][j],f[0][j])&&Diff(f[5][j],f[2][j]))q.depthWitnessPixels++;
                }q.complete=true;
            }
        }finally{if(go!=null)UnityEngine.Object.DestroyImmediate(go);if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}if(read!=null)UnityEngine.Object.DestroyImmediate(read);}
    }
    static byte[] Counterfactual(Tex a,int mode){
        Need(mode==0||mode==1);
        int block=a.format==10?8:16;Need(a.rawBytes>0&&a.rawBytes%block==0);
        var raw=new byte[a.rawBytes];
        // Legal constant BC1/BC3 blocks, unchanged format/extent/sampler.
        // Two deliberately different authored RGBA endpoint values, all
        // selectors zero. Neither input contains original texture pixels.
        ushort color=mode==0?(ushort)0xf800:(ushort)0x07ff;
        for(int i=0;i<raw.Length;i+=block){
            int c=i;
            if(block==16){raw[i]=raw[i+1]=(byte)(mode==0?255:64);c+=8;}
            raw[c]=raw[c+2]=(byte)(color&255);raw[c+1]=raw[c+3]=(byte)(color>>8);
        }
        return raw;
    }
    static bool RgbDiff(Color a,Color b){return !Equal(a.r,b.r)||!Equal(a.g,b.g)||!Equal(a.b,b.b);}
    static bool FiniteColor(Color c){return Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a);}
    static void SetSlots(Material m,Mat cfg,Texture[] originals,int target,Texture replacement){
        Need(target>=0&&target<originals.Length&&cfg.slots.Any(s=>s.textureIndex==target));
        foreach(var s in cfg.slots)if(s.textureIndex==target)m.SetTexture(s.name,replacement);
        foreach(var s in cfg.slots){
            var expected=s.textureIndex==target?replacement:s.textureIndex<0?null:originals[s.textureIndex];
            var uv=Vec(s.uv);
            Need(m.GetTexture(s.name)==expected&&Equal(m.GetTextureScale(s.name).x,uv.x)&&Equal(m.GetTextureScale(s.name).y,uv.y)&&Equal(m.GetTextureOffset(s.name).x,uv.z)&&Equal(m.GetTextureOffset(s.name).y,uv.w));
        }
        foreach(var f in cfg.floats)Need(Equal(m.GetFloat(f.name),f.value));
        foreach(var c in cfg.colors)Need(Equal(c.isColor?(Vector4)m.GetColor(c.name):m.GetVector(c.name),Vec(c.value)));
    }
    static void TextureEffects(Report r,Plan p,Mesh mesh,Material m,Material control,Texture[] originals){
        var alternatives=new Texture[4,2];GameObject go=null;RenderTexture rt=null;Texture2D read=null;
        try{
            for(int i=0;i<4;i++)for(int k=0;k<2;k++){
                var q=new Report();alternatives[i,k]=MakeTex(p.textures[i],q,Counterfactual(p.textures[i],k));
                Need(q.textureCount==1&&q.samplerExact==1&&q.mipExtents==p.textures[i].mips*p.textures[i].depth);
                r.counterfactualTextures++;
            }
            go=new GameObject("GT private texture effect camera");var cam=go.AddComponent<Camera>();cam.enabled=false;cam.renderingPath=RenderingPath.Forward;cam.cullingMask=0;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.125f,.25f,.375f,.5f);cam.orthographic=true;cam.allowHDR=true;cam.allowMSAA=false;
            rt=new RenderTexture(Side,Side,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());cam.targetTexture=rt;read=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            var bounds=mesh.bounds;float radius=bounds.extents.magnitude;cam.orthographicSize=radius*1.2f;cam.nearClipPlane=Math.Max(.001f,radius*.05f);cam.farClipPlane=radius*8+cam.nearClipPlane;
            var dirs=new[]{Vector3.forward,Vector3.back,Vector3.right,Vector3.left,Vector3.up,Vector3.down};
            var calls=new Report();
            for(int v=0;v<6;v++){
                var dir=dirs[v];cam.transform.position=bounds.center+dir*radius*3;cam.transform.rotation=Quaternion.LookRotation(-dir,Math.Abs(dir.y)>.9f?Vector3.forward:Vector3.up);
                var clear=Frame(cam,mesh,m,control,0,read,calls);
                for(int i=0;i<4;i++){
                    var q=new EffectRow{view=v,textureIndex=i};r.effects.Add(q);
                    var f=new Color[4][];
                    // A/B/C/A, every non-target slot/value/UV checked before draw.
                    for(int k=0;k<4;k++){
                        SetSlots(m,p.material,originals,i,k==0||k==3?originals[i]:alternatives[i,k-1]);
                        f[k]=Frame(cam,mesh,m,control,2,read,calls);Need(f[k].Length==Side*Side);q.frames++;
                    }
                    q.slotIsolation=true;
                    for(int j=0;j<Side*Side;j++){
                        bool finite=FiniteColor(clear[j]);for(int k=0;k<4;k++)if(!FiniteColor(f[k][j])){q.nonfiniteChannels++;finite=false;}
                        if(!finite)continue;
                        Color a=f[0][j],b=f[1][j],c=f[2][j],restored=f[3][j];
                        if(Diff(a,clear[j])){
                            q.sourcePixels++;if(RgbDiff(a,clear[j]))q.sourceRgbPixels++;
                            float hi=Math.Max(a.r,Math.Max(a.g,a.b)),lo=Math.Min(a.r,Math.Min(a.g,a.b));
                            if(hi-lo>.02f)q.chromaticPixels++;
                            else if(Math.Abs(a.r-1)<=.02f&&Math.Abs(a.g-1)<=.02f&&Math.Abs(a.b-1)<=.02f)q.whitePixels++;
                            else if(Math.Abs(a.r)<=.02f&&Math.Abs(a.g)<=.02f&&Math.Abs(a.b)<=.02f)q.blackPixels++;
                            else q.otherPixels++;
                        }
                        if(Diff(a,b))q.bChanged++;if(Diff(a,c))q.cChanged++;if(Diff(b,c))q.bcChanged++;
                        if(RgbDiff(a,b))q.bRgbChanged++;if(RgbDiff(a,c))q.cRgbChanged++;if(RgbDiff(b,c))q.bcRgbChanged++;
                        if(Diff(a,restored))q.restoreDifferences++;
                    }
                    q.complete=true;
                }
            }
            r.textureEffectDrawCalls=calls.sourceDrawCalls;r.effectsComplete=r.effects.Count==24&&r.textureEffectDrawCalls==96;
        }finally{
            for(int i=0;i<4;i++){foreach(var s in p.material.slots)if(s.textureIndex==i)m.SetTexture(s.name,originals[i]);for(int k=0;k<2;k++)if(alternatives[i,k]!=null)UnityEngine.Object.DestroyImmediate(alternatives[i,k]);}
            if(go!=null)UnityEngine.Object.DestroyImmediate(go);if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}if(read!=null)UnityEngine.Object.DestroyImmediate(read);
        }
    }
    [Serializable] sealed class Preflight {
        public string runId,phase="entry",unityVersion;
        public bool guardVerified,vulkan,queueExact,meshExact,drawExact,cleanup;
        public int frames,sourceDrawCalls,geometryViews,colorViews;
    }
    static void RunPreflight(){
        var r=new Preflight{unityVersion=Application.unityVersion};
        Dictionary<string,string> before=null;Material m=null;Mesh mesh=null;
        string vp=Path.Combine(Priv,"mesh-v.bin"),ip=Path.Combine(Priv,"mesh-i.bin");
        try{
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId&&File.ReadAllText(Path.Combine(Priv,"preflight-request")).Trim()==r.runId);
            r.guardVerified=true;r.phase="environment";
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.vulkan&&PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            before=Snapshot();r.phase="queue";
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/OriginalDrawWitness.shader");
            Need(sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh));m=new Material(sh);Need(m.passCount==2);
            CheckQueue(m,-1);CheckQueue(m,2417);CheckQueue(m,-1);r.queueExact=true;
            r.phase="mesh";
            // Fully authored triangle coordinates; same byte count and one
            // stream stride as the selected original, no original data read.
            var raw=new float[33*12];var tri=new[]{new Vector3(-.75f,-.5f,0),new Vector3(.75f,-.5f,0),new Vector3(0,.75f,0)};
            for(int i=0;i<33;i++){var v=tri[i%3];raw[i*12]=v.x;raw[i*12+1]=v.y;raw[i*12+2]=v.z;raw[i*12+5]=1;raw[i*12+6]=1;raw[i*12+9]=1;}
            var vb=new byte[1584];Buffer.BlockCopy(raw,0,vb,0,vb.Length);
            var ix=Enumerable.Range(0,108).Select(i=>(ushort)(i%33)).ToArray();var ib=new byte[216];Buffer.BlockCopy(ix,0,ib,0,ib.Length);
            File.WriteAllBytes(vp,vb);File.WriteAllBytes(ip,ib);
            var g=new Geometry{vertices=33,stride=48,vertexBytes=1584,indexBytes=216,indexCount=108,firstByte=0,indexFormat=0,firstVertex=0,subVertexCount=33,baseVertex=0,vertexSha=Hash(vp),indexSha=Hash(ip),
                channels=new[]{new Channel{attribute=0,stream=0,offset=0,format=0,dimension=3},new Channel{attribute=1,stream=0,offset=12,format=0,dimension=3},new Channel{attribute=2,stream=0,offset=24,format=0,dimension=4},new Channel{attribute=4,stream=0,offset=40,format=0,dimension=2}}};
            mesh=CreateMesh(g);r.meshExact=true;
            r.phase="draw";var report=new Report();Draw(report,mesh,m,m);
            r.frames=report.views.Sum(v=>v.frames);r.sourceDrawCalls=report.sourceDrawCalls;
            r.geometryViews=report.views.Count(v=>v.geometryPixels>=8);
            r.colorViews=report.views.Count(v=>v.sourcePixels>=8);
            r.drawExact=report.views.Count==6&&r.frames==36&&r.sourceDrawCalls==18&&r.geometryViews>0&&r.colorViews>0&&report.views.All(v=>v.complete&&v.repeatDifferences==0&&v.nonfiniteChannels==0&&v.repeatMaxError<=Tol);
            Need(r.drawExact);r.phase="complete";
        }catch(Exception){}finally{
            if(m!=null)UnityEngine.Object.DestroyImmediate(m);if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);
            if(File.Exists(vp))File.Delete(vp);if(File.Exists(ip))File.Delete(ip);
            if(before!=null)try{var after=Snapshot();r.cleanup=before.Count==after.Count&&before.All(kv=>after.ContainsKey(kv.Key)&&after[kv.Key]==kv.Value);}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"preflight-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
    public static void Run(){
        if(File.Exists(Path.Combine(Priv,"preflight-request"))){RunPreflight();return;}
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;Mesh mesh=null;Material m=null,control=null;var textures=new Texture[4];
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            before=Snapshot();var pp=Path.Combine(Priv,"original-draw-plan.json");var planHash=Hash(pp);var p=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));Need(p!=null&&p.schema==1&&p.textures.Length==4&&p.textures.Select(x=>x.index).SequenceEqual(Enumerable.Range(0,4))&&p.textures.Count(x=>x.isArray)==1&&p.textures.Sum(x=>x.rawBytes)==6291576&&p.textures.Sum(x=>x.depth*x.mips)==55);
            r.phase="shader";Need(Hash(Path.Combine(Application.dataPath,"OriginalPrivateDraw.shader"))==p.shaderSha);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/OriginalPrivateDraw.shader");Need(sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh));r.shaderImported=true;
            var data=ShaderUtil.GetShaderData(sh);Need(data!=null&&data.SerializedSubshaderCount==1);var sub=data.GetSerializedSubshader(0);Need(sub.PassCount==1);var pass=sub.GetPass(0);
            var pre=pass.PreprocessVariant(ShaderType.Vertex,new string[0],ShaderCompilerPlatform.Vulkan,BuildTarget.StandaloneLinux64,true);
            var markers=Regex.Matches(pre.PreprocessedCode??"",@"\bgt_array_diag_marker_p\d+_v\d+\b").Cast<Match>().Select(x=>x.Value).Distinct().ToArray();
            r.markerExact=pre.Success&&markers.Length==1&&markers[0]=="gt_array_diag_marker_p0_v0";Need(r.markerExact);
            var compiled=pass.CompileVariant(ShaderType.Vertex,new string[0],ShaderCompilerPlatform.Vulkan,BuildTarget.StandaloneLinux64,false);r.compileSuccess=compiled.Success&&compiled.ShaderData!=null&&compiled.ShaderData.Length>0&&(compiled.Messages==null||!compiled.Messages.Any(x=>x.severity==ShaderCompilerMessageSeverity.Error));Need(r.compileSuccess);
            r.phase="mesh";mesh=CreateMesh(p.mesh);r.meshExact=true;
            r.phase="textures";foreach(var t in p.textures)textures[t.index]=MakeTex(t,r);
            r.phase="material";m=new Material(sh);Need(m.passCount==1);Bind(m,p.material,textures,r);
            var witness=AssetDatabase.LoadAssetAtPath<Shader>("Assets/OriginalDrawWitness.shader");Need(witness!=null&&witness.isSupported&&!ShaderUtil.ShaderHasError(witness));control=new Material(witness);Need(control.passCount==2);
            r.phase="draw";Draw(r,mesh,m,control);TextureEffects(r,p,mesh,m,control,textures);Need(r.effectsComplete&&!ShaderUtil.ShaderHasError(sh)&&!ShaderUtil.ShaderHasError(witness));
            r.planUnchanged=Hash(pp)==planHash&&Hash(Path.Combine(Priv,"mesh-v.bin"))==p.mesh.vertexSha&&Hash(Path.Combine(Priv,"mesh-i.bin"))==p.mesh.indexSha&&p.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha);Need(r.planUnchanged);r.phase="complete";
        }catch(Exception){}finally{
            if(m!=null)UnityEngine.Object.DestroyImmediate(m);if(control!=null)UnityEngine.Object.DestroyImmediate(control);if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);foreach(var t in textures)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            if(before!=null)try{var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup&&r.planUnchanged?0:1);}
        }
    }
}
