// Private original single-pass mesh draw. No image or source data leaves CI.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Side=96;
    const float Tol=0.00001f;
    [Serializable] sealed class Channel {public int attribute,stream,offset,format,dimension,rawDimension;}
    [Serializable] sealed class Geometry {public int vertices,stride,firstByte,indexStart,indexCount,baseVertex,firstVertex,subVertexCount,indexFormat,vertexBytes,indexBytes;public string vertexSha,indexSha;public Channel[] channels;}
    [Serializable] sealed class Tex {public int index,width,height,depth,mips,format,rawBytes,filter,aniso,wrapU,wrapV,wrapW;public bool srgb,isArray;public float bias;public string rawSha;}
    [Serializable] sealed class Slot {public string name;public int textureIndex;public float[] uv;}
    [Serializable] sealed class FloatRow {public string name;public float value;}
    [Serializable] sealed class ColorRow {public string name;public float[] value;public bool isColor;}
    [Serializable] sealed class Mat {public Slot[] slots;public FloatRow[] floats;public ColorRow[] colors;public int skippedSavedRows,renderQueue;}
    [Serializable] sealed class Case {public int ordinal;public Geometry mesh;public Mat material;}
    [Serializable] sealed class RendererPlan {public int mesh,material,castShadows;public bool enabled,receiveShadows;public float[] bakedScaleOffset,dynamicScaleOffset;}
    [Serializable] sealed class Node {public int ordinal,parent,layer;public bool activeSelf,activeInHierarchy,hasRenderer;public float[] position,rotation,scale,world;public RendererPlan renderer;}
    [Serializable] sealed class ScenePlan {public int ordinal;public Node[] nodes;}
    [Serializable] sealed class Plan {public int schema;public string shaderSha;public Geometry[] meshes;public Mat[] materials;public Tex[] textures;public ScenePlan[] scenes;}
    [Serializable] sealed class View {public int view,frames,geometryPixels,sourcePixels,rgbChangedPixels,chromaticChangedPixels,repeatDifferences,depthControlPixels,depthWitnessPixels,nonfiniteChannels;public bool complete;public float repeatMaxError;}
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard",drawStep="not_started",failureKind="none";
        public bool guardVerified,vulkan,cleanup,planUnchanged,shaderImported,markerExact,compileSuccess,meshExact,materialExact,sharedAliveBefore,sharedAliveAfter;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,textureCount,textureBytes,mipExtents,samplerExact,slotMatches,floatMatches,colorMatches,sourceDrawCalls,skippedSavedRows;
        public List<View> views=new List<View>();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_private_original_draw_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string path){var f=new FileInfo(path);Need(f.Exists&&f.Length<=256L*1024*1024);using(var sha=SHA256.Create())using(var s=File.OpenRead(path))return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
    static byte[] Input(string name,string pin,int size){var p=Path.Combine(Priv,name);Need(Regex.IsMatch(pin,@"^[0-9a-f]{64}$")&&Hash(p)==pin);var b=File.ReadAllBytes(p);Need(b.Length==size);return b;}
    static Dictionary<string,string> Snapshot(){var root=Path.Combine(Application.dataPath,"GTPrivateScene");var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories).Where(x=>!x.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.Ordinal)&&x!=root+".meta").ToArray();Need(files.Length<=128);return files.ToDictionary(x=>x,Hash,StringComparer.Ordinal);}
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static bool Equal(float a,float b){return Finite(a)&&Finite(b)&&Math.Abs(a-b)<=Tol;}
    static bool Equal(Vector4 a,Vector4 b){return Enumerable.Range(0,4).All(i=>Equal(a[i],b[i]));}
    static Mesh CreateMesh(Geometry g,int ordinal=-1){
        string name=ordinal<0?"mesh":"mesh-"+ordinal.ToString("D2");
        var vb=Input(name+"-v.bin",g.vertexSha,g.vertexBytes);var ib=Input(name+"-i.bin",g.indexSha,g.indexBytes);
        Need(g.vertices>0&&g.indexCount>0&&g.indexCount%3==0&&g.stride*g.vertices==vb.Length);
        if(ordinal>=0)Need(g.channels.Any(x=>x.rawDimension!=x.dimension)&&g.channels.All(x=>(x.rawDimension&15)==x.dimension));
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
    static Texture MakeTex(Tex a,Report r){
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);Texture tex=null;int cursor=0,ext=0;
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
    static string Check(Mesh m,Geometry g,byte[] vb,byte[] ib){
        if(m==null)return "import_missing";
        if(m.vertexCount!=g.vertices||m.vertexBufferCount!=1||m.GetVertexBufferStride(0)!=g.stride||m.subMeshCount!=1||m.indexFormat!=(g.indexFormat==0?IndexFormat.UInt16:IndexFormat.UInt32)||m.GetVertexAttributes().Length!=g.channels.Length)return "layout_mismatch";
        foreach(var c in g.channels){var a=(VertexAttribute)c.attribute;
            if(!m.HasVertexAttribute(a)||m.GetVertexAttributeDimension(a)!=c.dimension||m.GetVertexAttributeOffset(a)!=c.offset||m.GetVertexAttributeFormat(a)!=(VertexAttributeFormat)c.format||m.GetVertexAttributeStream(a)!=c.stream)return "layout_mismatch";}
        var sub=m.GetSubMesh(0);
        if(sub.indexStart!=g.indexStart||sub.indexCount!=g.indexCount||sub.baseVertex!=g.baseVertex||sub.firstVertex!=g.firstVertex||sub.vertexCount!=g.subVertexCount||sub.topology!=MeshTopology.Triangles)return "layout_mismatch";
        using(var data=Mesh.AcquireReadOnlyMeshData(m)){
            var v=data[0].GetVertexData<byte>(0);
            if(v.Length!=vb.Length)return "bytes_mismatch";
            for(int j=0;j<vb.Length;j++)if(v[j]!=vb[j])return "bytes_mismatch";
            if(g.indexFormat==0){var z=data[0].GetIndexData<ushort>();if(z.Length*2!=ib.Length)return "bytes_mismatch";for(int j=0;j<z.Length;j++)if(z[j]!=BitConverter.ToUInt16(ib,2*j))return "bytes_mismatch";}
            else{var z=data[0].GetIndexData<uint>();if(z.Length*4!=ib.Length)return "bytes_mismatch";for(int j=0;j<z.Length;j++)if(z[j]!=BitConverter.ToUInt32(ib,4*j))return "bytes_mismatch";}
        }
        return "exact";
    }
    static string Patch(string text,Geometry g){
        var table=Regex.Match(text,@"(?m)^[ \t]*m_Channels:[ \t]*\r?\n(?<rows>(?:[ \t]*-[ \t]+stream:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*offset:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*format:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*dimension:[ \t]*[0-9]+[ \t]*(?:\r?\n|$))+)");
        Need(table.Success);
        var rows=Regex.Matches(table.Groups["rows"].Value,@"(?m)^[ \t]*-[ \t]+stream:[ \t]*(?<stream>[0-9]+)[ \t]*\r?\n[ \t]*offset:[ \t]*(?<offset>[0-9]+)[ \t]*\r?\n[ \t]*format:[ \t]*(?<format>[0-9]+)[ \t]*\r?\n[ \t]*dimension:[ \t]*(?<dimension>[0-9]+)[ \t]*(?:\r?\n|$)");
        Need(rows.Count>g.channels.Max(c=>c.attribute)&&rows.Count<=14);
        var active=g.channels.ToDictionary(c=>c.attribute);var changes=new List<Tuple<int,int,string,string>>();
        for(int i=0;i<rows.Count;i++){
            var row=rows[i];var dim=row.Groups["dimension"];
            if(!active.ContainsKey(i)){Need(dim.Value=="0");continue;}
            var c=active[i];
            Need(row.Groups["stream"].Value==c.stream.ToString()&&row.Groups["offset"].Value==c.offset.ToString()&&row.Groups["format"].Value==c.format.ToString()&&dim.Value==c.dimension.ToString());
            if(c.rawDimension!=c.dimension)changes.Add(Tuple.Create(table.Groups["rows"].Index+dim.Index,dim.Length,dim.Value,c.rawDimension.ToString()));
        }
        Need(changes.Count==g.channels.Count(c=>c.rawDimension!=c.dimension)&&changes.Count>0);
        foreach(var c in changes.OrderByDescending(c=>c.Item1)){Need(text.Substring(c.Item1,c.Item2)==c.Item3);text=text.Substring(0,c.Item1)+c.Item4+text.Substring(c.Item1+c.Item2);}
        return text;
    }

    const string Folder="Assets/GTPrivateScene";
    [Serializable] sealed class SceneReceipt {
        public string runId,unityVersion,phase="guard",failureKind="none",materialStep="none";
        public bool guardVerified,vulkan,shaderImported,originalInputsUnchanged,preexistingAssetsUnchanged,complete;
        public int keywordBeforeClear=-1,keywordAfterClear=-1,keywordAfterSave=-1,keywordAfterReload=-1;
        public int meshAssets,meshReadbacks,meshFlagReadbacks,textureAssets,textureReadbacks,textureBytes,mipExtents,samplerReadbacks,materialAssets,materialReadbacks,slotMatches,floatMatches,colorMatches,skippedSavedRows,assetIdentityCount,sceneFiles,sceneReopens,nodes,localMatches,worldMatches,activationMatches,layerMatches,parentMatches,rendererSlots,meshReferences,materialReferences,rendererFlags,lightmapOffsets,activeRenderers,inactiveRenderers;
    }
    static string Asset(string prefix,int i,string ext){return Folder+"/"+prefix+"-"+i.ToString("D3")+ext;}
    static string Full(string asset){return Path.Combine(Application.dataPath,asset.Substring("Assets/".Length));}
    static string AssetId(UnityEngine.Object obj){string g;long id;Need(obj!=null);Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out g,out id));Need(Regex.IsMatch(g,@"^[0-9a-f]{32}$")&&id!=0);return g+":"+id;}
    static void Save(SceneReceipt r){File.WriteAllText(Path.Combine(Priv,"flagged-native-scene-result.json"),JsonUtility.ToJson(r,true));}
    static void Reload(string asset){AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);}
    static void VerifyTexture(Texture tex,Tex a,SceneReceipt r){
        Need(tex!=null&&tex.width==a.width&&tex.height==a.height&&(int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias));
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);int cursor=0,ext=0;
        if(a.isArray){var t=tex as Texture2DArray;Need(t!=null&&t.depth==a.depth&&t.mipmapCount==a.mips&&(int)t.graphicsFormat==a.format);for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m,l);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        else{var t=tex as Texture2D;Need(t!=null&&(int)t.format==a.format&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        Need(cursor==raw.Length);r.textureReadbacks++;r.textureBytes+=cursor;r.mipExtents+=ext;r.samplerReadbacks++;
    }
    static void VerifyMaterial(Material m,Mat cfg,Texture[] tex,Shader sh,SceneReceipt r){
        r.materialStep="loaded";Need(m!=null);
        r.materialStep="shader_reference";Need(m.shader==sh);
        r.materialStep="pass_count";Need(m.passCount==1);
        r.materialStep="keywords";r.keywordAfterReload=m.shaderKeywords.Length;Need(r.keywordAfterReload==0);
        r.materialStep="raw_queue";var q=new SerializedObject(m).FindProperty("m_CustomRenderQueue");Need(q!=null&&q.intValue==cfg.renderQueue);
        r.materialStep="effective_queue";Need(m.renderQueue==(cfg.renderQueue==-1?sh.renderQueue:cfg.renderQueue));
        foreach(var s in cfg.slots){
            r.materialStep="texture_declared";var v=Vec(s.uv);Need(m.HasProperty(s.name));
            r.materialStep="texture_reference";Need(m.GetTexture(s.name)==(s.textureIndex<0?null:tex[s.textureIndex]));
            r.materialStep="texture_scale";Need(Equal(m.GetTextureScale(s.name).x,v.x)&&Equal(m.GetTextureScale(s.name).y,v.y));
            r.materialStep="texture_offset";Need(Equal(m.GetTextureOffset(s.name).x,v.z)&&Equal(m.GetTextureOffset(s.name).y,v.w));r.slotMatches++;
        }
        foreach(var f in cfg.floats){r.materialStep="float_value";Need(m.HasProperty(f.name)&&Equal(m.GetFloat(f.name),f.value));r.floatMatches++;}
        foreach(var c in cfg.colors){r.materialStep="color_value";Need(m.HasProperty(c.name)&&Equal(c.isColor?(Vector4)m.GetColor(c.name):m.GetVector(c.name),Vec(c.value)));r.colorMatches++;}
        r.materialReadbacks++;r.skippedSavedRows+=cfg.skippedSavedRows;r.materialStep="complete";
    }
    static Vector3 V3(float[] a){Need(a!=null&&a.Length==3&&a.All(Finite));return new Vector3(a[0],a[1],a[2]);}
    static Quaternion Q4(float[] a){var v=Vec(a);return new Quaternion(v.x,v.y,v.z,v.w);}
    static bool Near(float a,float b){return Finite(a)&&Finite(b)&&Math.Abs(a-b)<=0.0002f+0.00002f*Math.Abs(b);}
    static bool Near3(Vector3 a,Vector3 b){return Near(a.x,b.x)&&Near(a.y,b.y)&&Near(a.z,b.z);}
    static bool Near4(Vector4 a,Vector4 b){return Near(a.x,b.x)&&Near(a.y,b.y)&&Near(a.z,b.z)&&Near(a.w,b.w);}
    static bool NearQ(Quaternion a,Quaternion b){return Near4(new Vector4(a.x,a.y,a.z,a.w),new Vector4(b.x,b.y,b.z,b.w))||Near4(new Vector4(a.x,a.y,a.z,a.w),new Vector4(-b.x,-b.y,-b.z,-b.w));}
    static bool World(Transform t,float[] expected){Need(expected!=null&&expected.Length==16);var m=t.localToWorldMatrix;for(int i=0;i<4;i++)for(int j=0;j<4;j++)if(!Near(m[i,j],expected[4*i+j]))return false;return true;}
    static string NodeName(int i){return "GTNode-"+i.ToString("D5");}
    static void BuildScene(ScenePlan p,Mesh[] meshes,Material[] mats,SceneReceipt r){
        Need(p.nodes.Length>0&&p.nodes.Select(n=>n.ordinal).SequenceEqual(Enumerable.Range(0,p.nodes.Length)));
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);var nodes=new GameObject[p.nodes.Length];
        foreach(var n in p.nodes){
            Need(n.parent>=-1&&n.parent<n.ordinal&&n.layer>=0&&n.layer<32);
            var go=new GameObject(NodeName(n.ordinal));nodes[n.ordinal]=go;go.layer=n.layer;
            if(n.parent>=0)go.transform.SetParent(nodes[n.parent].transform,false);
            go.transform.localPosition=V3(n.position);go.transform.localRotation=Q4(n.rotation);go.transform.localScale=V3(n.scale);go.SetActive(n.activeSelf);
            if(n.hasRenderer){
                var q=n.renderer;Need(q!=null&&q.mesh>=0&&q.mesh<meshes.Length&&q.material>=0&&q.material<mats.Length);
                var f=go.AddComponent<MeshFilter>();f.sharedMesh=meshes[q.mesh];var rr=go.AddComponent<MeshRenderer>();rr.sharedMaterial=mats[q.material];rr.enabled=q.enabled;rr.shadowCastingMode=(ShadowCastingMode)q.castShadows;rr.receiveShadows=q.receiveShadows;rr.lightmapIndex=-1;rr.realtimeLightmapIndex=-1;rr.lightmapScaleOffset=Vec(q.bakedScaleOffset);rr.realtimeLightmapScaleOffset=Vec(q.dynamicScaleOffset);
            }
        }
        Need(EditorSceneManager.SaveScene(scene,Asset("scene",p.ordinal,".unity")));r.sceneFiles++;
    }
    static void VerifyScene(ScenePlan p,string[] meshIds,string[] matIds,SceneReceipt r){
        var scene=EditorSceneManager.OpenScene(Asset("scene",p.ordinal,".unity"),OpenSceneMode.Single);Need(scene.IsValid()&&scene.isLoaded);r.sceneReopens++;
        var all=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<Transform>(true)).ToDictionary(t=>t.name,StringComparer.Ordinal);Need(all.Count==p.nodes.Length);
        foreach(var n in p.nodes){
            var t=all[NodeName(n.ordinal)];var go=t.gameObject;r.nodes++;
            if(n.parent<0?t.parent==null:t.parent==all[NodeName(n.parent)])r.parentMatches++;
            if(Near3(t.localPosition,V3(n.position))&&NearQ(t.localRotation,Q4(n.rotation))&&Near3(t.localScale,V3(n.scale)))r.localMatches++;
            if(World(t,n.world))r.worldMatches++;
            if(go.activeSelf==n.activeSelf&&go.activeInHierarchy==n.activeInHierarchy)r.activationMatches++;
            if(go.layer==n.layer)r.layerMatches++;
            var f=go.GetComponents<MeshFilter>();var rr=go.GetComponents<MeshRenderer>();
            if(!n.hasRenderer){Need(f.Length==0&&rr.Length==0);continue;}
            Need(f.Length==1&&rr.Length==1);var q=n.renderer;var m=rr[0];r.rendererSlots++;
            if(AssetId(f[0].sharedMesh)==meshIds[q.mesh])r.meshReferences++;
            if(m.sharedMaterials.Length==1&&AssetId(m.sharedMaterial)==matIds[q.material])r.materialReferences++;
            if(m.enabled==q.enabled&&(int)m.shadowCastingMode==q.castShadows&&m.receiveShadows==q.receiveShadows&&m.lightmapIndex==-1&&m.realtimeLightmapIndex==-1&&!m.isPartOfStaticBatch)r.rendererFlags++;
            if(Near4(m.lightmapScaleOffset,Vec(q.bakedScaleOffset))&&Near4(m.realtimeLightmapScaleOffset,Vec(q.dynamicScaleOffset)))r.lightmapOffsets++;
            if(go.activeInHierarchy&&m.enabled)r.activeRenderers++;else r.inactiveRenderers++;
        }
    }
    public static void Run(){
        var r=new SceneReceipt{unityVersion=Application.unityVersion};int rc=2;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            var before=Snapshot();var pp=Path.Combine(Priv,"flagged-draw-plan.json");var planHash=Hash(pp);var p=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(p!=null&&p.schema==4&&p.meshes.Length==130&&p.materials.Length==16&&p.textures.Length==49&&p.scenes.Length==4&&p.meshes.Sum(x=>x.vertexBytes)==4415200&&p.meshes.Sum(x=>x.indexBytes)==867894&&p.scenes.Sum(x=>x.nodes.Count(n=>n.hasRenderer))==630);
            r.phase="shader";var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/OriginalPrivateDraw.shader");Need(Hash(Path.Combine(Application.dataPath,"OriginalPrivateDraw.shader"))==p.shaderSha&&sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh));r.shaderImported=true;
            Need(!AssetDatabase.IsValidFolder(Folder)&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTPrivateScene")));EditorSettings.serializationMode=SerializationMode.ForceText;
            var meshes=new Mesh[130];var textures=new Texture[49];var mats=new Material[16];var meshIds=new string[130];var texIds=new string[49];var matIds=new string[16];
            r.phase="mesh_assets";
            for(int i=0;i<meshes.Length;i++){
                var q=p.meshes[i];var asset=Asset("mesh",i,".asset");var m=CreateMesh(q,i);m.name="GTMesh";AssetDatabase.CreateAsset(m,asset);AssetDatabase.SaveAssets();var identity=AssetId(m);r.meshAssets++;
                var text=File.ReadAllText(Full(asset));var patched=Patch(text,q);File.WriteAllText(Full(asset),patched);Reload(asset);
                var loaded=AssetDatabase.LoadAssetAtPath<Mesh>(asset);var vb=Input("mesh-"+i.ToString("D2")+"-v.bin",q.vertexSha,q.vertexBytes);var ib=Input("mesh-"+i.ToString("D2")+"-i.bin",q.indexSha,q.indexBytes);
                Need(File.ReadAllText(Full(asset))==patched&&Check(loaded,q,vb,ib)=="exact"&&AssetId(loaded)==identity);meshes[i]=loaded;meshIds[i]=identity;r.meshFlagReadbacks++;r.meshReadbacks++;Save(r);
            }
            r.phase="texture_assets";var upload=new Report();
            foreach(var q in p.textures){var asset=Asset("texture",q.index,".asset");var t=MakeTex(q,upload);t.name="GTTexture";AssetDatabase.CreateAsset(t,asset);AssetDatabase.SaveAssets();var id=AssetId(t);r.textureAssets++;Reload(asset);var loaded=AssetDatabase.LoadAssetAtPath<Texture>(asset);Need(AssetId(loaded)==id);VerifyTexture(loaded,q,r);textures[q.index]=loaded;texIds[q.index]=id;Save(r);}
            r.phase="material_assets";
            for(int i=0;i<mats.Length;i++){r.materialStep="bind";var asset=Asset("material",i,".mat");var m=new Material(sh);m.name="GTMaterial";Bind(m,p.materials[i],textures,new Report());
                // All 16 selected source materials were independently proved to have an empty saved keyword set.
                // Explicitly restore that set on the private diagnostic material, not the production shader or globals.
                r.materialStep="keyword_clear";r.keywordBeforeClear=m.shaderKeywords.Length;r.keywordAfterClear=-1;r.keywordAfterSave=-1;r.keywordAfterReload=-1;
                m.shaderKeywords=new string[0];r.keywordAfterClear=m.shaderKeywords.Length;Need(r.keywordAfterClear==0);
                r.materialStep="create_save";AssetDatabase.CreateAsset(m,asset);AssetDatabase.SaveAssets();r.keywordAfterSave=m.shaderKeywords.Length;var id=AssetId(m);r.materialAssets++;r.materialStep="reload";Reload(asset);var loaded=AssetDatabase.LoadAssetAtPath<Material>(asset);r.materialStep="asset_identity";Need(AssetId(loaded)==id);VerifyMaterial(loaded,p.materials[i],textures,sh,r);mats[i]=loaded;matIds[i]=id;Save(r);}
            var ids=meshIds.Concat(texIds).Concat(matIds).ToArray();r.assetIdentityCount=ids.Distinct().Count();Need(r.assetIdentityCount==195);
            r.phase="scene_save";foreach(var scene in p.scenes){BuildScene(scene,meshes,mats,r);Save(r);}
            r.phase="scene_reopen";foreach(var scene in p.scenes){VerifyScene(scene,meshIds,matIds,r);Save(r);}
            r.originalInputsUnchanged=Hash(pp)==planHash&&Hash(Path.Combine(Application.dataPath,"OriginalPrivateDraw.shader"))==p.shaderSha&&p.meshes.Select((q,i)=>Hash(Path.Combine(Priv,"mesh-"+i.ToString("D2")+"-v.bin"))==q.vertexSha&&Hash(Path.Combine(Priv,"mesh-"+i.ToString("D2")+"-i.bin"))==q.indexSha).All(x=>x)&&p.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha);
            var after=Snapshot();r.preexistingAssetsUnchanged=before.Count==after.Count&&before.All(kv=>after.ContainsKey(kv.Key)&&after[kv.Key]==kv.Value);
            Need(r.originalInputsUnchanged&&r.preexistingAssetsUnchanged&&r.nodes==p.scenes.Sum(x=>x.nodes.Length)&&r.rendererSlots==630);r.phase="complete";r.complete=true;rc=0;
        }catch(Exception ex){r.failureKind=ex is MissingReferenceException?"missing_reference":ex is ArgumentException?"argument":ex is InvalidOperationException?"invalid_operation":ex is UnityException?"unity_exception":ex is NullReferenceException?"null_reference":"other";}
        finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
