// Private native Mesh admission + explicit original Pass0 draw. No source bytes exported.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class PriorityNativeRendererContext {
    const string Priv="/github/workspace/gt-mip-import-private/priority-native-draw-private";
    const int Side=64;const float Tol=0.00001f;
    [Serializable] sealed class Channel {public int attribute,stream,offset,format,dimension;}
    [Serializable] sealed class Sub {public int firstByte,indexCount,topology,baseVertex,firstVertex,vertexCount;}
    [Serializable] sealed class ColorStats {public int rgb,black,white,gray,chromatic,nonfinite,magenta;}
    [Serializable] sealed class ProbeSlot {public int ordinal,format,rawBytes,sourceUsage;public string name,guid,rawSha;public long fileId;}
    [Serializable] sealed class Effect {public int slot,frames,bRgbChanged,cRgbChanged,bcRgbChanged,restoreDifferences,outsideGeometryRgbChanged;public bool inputIdentity,alternateExact,gpuControl,slotIsolation,restored;public string state="not_visited";public ColorStats a,b,c;}
    [Serializable] sealed class EngineArm {public string file,sha256;public bool engineRouted;}
    [Serializable] sealed class EngineRoute {public int ordinal,mask;public string partition;}
    [Serializable] sealed class EnginePlan {public int schema;public EngineArm[] arms;public EngineRoute[] routes;}
    [Serializable] sealed class EngineFrame {
        public int mask,covered,rgbDiff,rgbaDiff;
        public bool completed,geometryExact,propertiesExact,finite,repeatExact,noShaderError;
    }
    [Serializable] sealed class DualFrame {
        public int index,left,right,outside,invalid,vertexMask=-1,fragmentMask=-1;
        public bool repeatExact,finite,forward,configurationExact;
    }
    [Serializable] sealed class DualReceipt {
        public bool attempted,supported,markerImported,markerNoError,nativeNoError,propertiesExact,restored;
        public List<DualFrame> markerFrames=new List<DualFrame>(),nativeFrames=new List<DualFrame>();
        public int nativeRgbDelta,nativeRestoreDelta;
        public bool translatedImported,translatedPropertiesExact,translatedNoError,translatedArmsUnchanged;
        public List<DualFrame> translatedExplicit=new List<DualFrame>(),translatedAutomatic=new List<DualFrame>();
    }
    [Serializable] sealed class EngineComparison {
        public bool attempted,baselineRestoreExact,lightExact,armsUnchanged;
        public EngineFrame engine=new EngineFrame();
        public List<EngineFrame> candidates=new List<EngineFrame>();
    }
    [Serializable] sealed class ContextRow {
        public int arm,context,frames,lightRgbChanged,baselineRgbChanged,geometryPixels,coveredA,coveredB,outsideGeometry;
        public bool propertiesExact,selectorExact,geometryExact,restoreExact,baselineExact,completed,lightRestoreExact;
        public ColorStats a,b;
        public bool isolatedComparisonObserved;
        public int isolatedRgbChangedA,isolatedRgbChangedB,isolatedRgbaChangedA,isolatedRgbaChangedB;
    }
    [Serializable] sealed class Item {
        public int index,materialIndex,vertexCount,indexFormat,vertexBytes,indexBytes,selectedSubmesh,submeshCount;
        public long meshFileId,materialFileId;
        public string meshGuid,materialGuid,assetSha,metaSha,vertexSha,indexSha;
        public Channel[] channels;public Sub[] submeshes;public int effectView;public ProbeSlot[] probeSlots;
    }
    [Serializable] sealed class Plan {public int schema,mask,routeOrdinal,shaderIndex;public int[] pairedMasks;public long shaderFileId;public string shaderGuid;public Item[] meshes;public bool originalForwardBase;public string[] contextShaderShas;public string engineCameraPlanSha,translatedMarkerPlanSha;}
    [Serializable] sealed class View {public int view,frames,geometryPixels,sourcePixels,sourceCoveredPixels,rgbChangedPixels,chromaticPixels,repeatDifferences,magentaPixels,nonfiniteChannels;}
    [Serializable] sealed class Row {
        public int index;
        public bool meshIdentity,meshMeta,meshText,liveLayout,liveVertexBytes,liveIndexBytes,materialIdentity,materialPropertiesExact,selectorExact,shaderSupported,shaderNoErrors,assetUnchanged,exception;
        public List<View> views=new List<View>();public bool contextMeshExact,contextShadersExact;public List<ContextRow> contexts=new List<ContextRow>();public List<Effect> litEffects=new List<Effect>();public EngineComparison engineComparison=new EngineComparison();public DualReceipt dualInstancing=new DualReceipt();
    }
    [Serializable] sealed class Receipt {
        public string runId,phase="guard",planSha,enginePlanSha,translatedMarkerPlanSha;
        public int mask,routeOrdinal;
        public bool guardVerified,vulkan,settingsRestored,publicKeywordsUnchanged;
        public List<Row> rows=new List<Row>();
    }
    static readonly string[] Public={"DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON"};
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_priority_native_draw");}
    static string Hash(byte[] bytes){using(var s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
    static string HashFile(string path){var f=new FileInfo(path);Need(f.Exists&&f.Length<=64*1024*1024);return Hash(File.ReadAllBytes(path));}
    static string Full(string p){Need(p.StartsWith("Assets/"));return Path.Combine(Application.dataPath,p.Substring(7));}
    static bool Identity(UnityEngine.Object o,string g,long f){string a;long b;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out a,out b)&&a==g&&b==f;}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"../priority-native-draw-result.json"),JsonUtility.ToJson(r,true));}
    static bool Finite(float v){return !float.IsNaN(v)&&!float.IsInfinity(v);}
    static bool Eq(float a,float b){return Finite(a)&&Finite(b)&&Math.Abs(a-b)<=Tol;}
    static bool RGB(Color a,Color b){return !Eq(a.r,b.r)||!Eq(a.g,b.g)||!Eq(a.b,b.b);}
    static bool Diff(Color a,Color b){return RGB(a,b)||!Eq(a.a,b.a);}
    static bool Pass0Selector(string k){return Regex.IsMatch(k,@"^GT_ARRAY_DIAG_P0_V[0-9]+$");}
    static bool SameProperties(Material a,Material b,bool sameShader=true,string changedTexture=null,bool ignorePass0Selectors=false){
        if((sameShader&&a.shader!=b.shader)||a.shader.GetPropertyCount()!=b.shader.GetPropertyCount()||a.renderQueue!=b.renderQueue||a.enableInstancing!=b.enableInstancing||!new HashSet<string>(a.shaderKeywords.Where(k=>!ignorePass0Selectors||!Pass0Selector(k))).SetEquals(b.shaderKeywords.Where(k=>!ignorePass0Selectors||!Pass0Selector(k))))return false;
        var s=a.shader;
        for(int i=0;i<s.GetPropertyCount();i++){
            string n=s.GetPropertyName(i);var t=s.GetPropertyType(i);
            if(!a.HasProperty(n)||!b.HasProperty(n))return false;
            int idx=b.shader.FindPropertyIndex(n);if(idx<0||b.shader.GetPropertyType(idx)!=t)return false;
            if(t==ShaderPropertyType.Texture){if((n!=changedTexture&&a.GetTexture(n)!=b.GetTexture(n))||!a.GetTextureOffset(n).Equals(b.GetTextureOffset(n))||!a.GetTextureScale(n).Equals(b.GetTextureScale(n)))return false;}
            else if(t==ShaderPropertyType.Color){if(!a.GetColor(n).Equals(b.GetColor(n)))return false;}
            else if(t==ShaderPropertyType.Vector){if(!a.GetVector(n).Equals(b.GetVector(n)))return false;}
            else if(t==ShaderPropertyType.Float||t==ShaderPropertyType.Range){if(a.GetFloat(n)!=b.GetFloat(n))return false;}
            else return false;
        }
        return true;
    }
    static void Live(Mesh mesh,Item m,Row r){
        Need(m.channels!=null&&m.submeshes!=null&&m.submeshes.Length==m.submeshCount);
        bool exact=mesh.vertexCount==m.vertexCount&&mesh.subMeshCount==m.submeshCount&&(int)mesh.indexFormat==m.indexFormat;
        int unit=m.indexFormat==0?2:4;Need(m.indexFormat==0||m.indexFormat==1);
        foreach(var c in m.channels){
            int dim=c.dimension&15;if(dim==0)continue;
            var a=(VertexAttribute)c.attribute;
            exact&=mesh.HasVertexAttribute(a)&&mesh.GetVertexAttributeDimension(a)==dim&&(int)mesh.GetVertexAttributeFormat(a)==c.format&&mesh.GetVertexAttributeStream(a)==c.stream&&mesh.GetVertexAttributeOffset(a)==c.offset;
        }
        for(int j=0;j<m.submeshes.Length;j++){
            var a=mesh.GetSubMesh(j);var b=m.submeshes[j];
            exact&=b.firstByte%unit==0&&a.indexStart==b.firstByte/unit&&a.indexCount==b.indexCount&&(int)a.topology==b.topology&&a.baseVertex==b.baseVertex&&a.firstVertex==b.firstVertex&&a.vertexCount==b.vertexCount;
        }
        r.liveLayout=exact;
        using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
            var d=data[0];using(var stream=new MemoryStream()){
                for(int i=0;i<d.vertexBufferCount;i++){var bytes=d.GetVertexData<byte>(i).ToArray();stream.Write(bytes,0,bytes.Length);}
                var v=stream.ToArray();r.liveVertexBytes=v.Length==m.vertexBytes&&Hash(v)==m.vertexSha;
            }
            using(var stream=new MemoryStream()){
                if(unit==2){foreach(var x in d.GetIndexData<ushort>()){var b=BitConverter.GetBytes(x);stream.Write(b,0,2);}}
                else {foreach(var x in d.GetIndexData<uint>()){var b=BitConverter.GetBytes(x);stream.Write(b,0,4);}}
                var v=stream.ToArray();r.liveIndexBytes=v.Length==m.indexBytes&&Hash(v)==m.indexSha;
            }
        }
    }
    static Color[] Frame(Camera cam,Mesh mesh,int sub,Material mat,Texture2D read){
        var cb=new CommandBuffer{name="GT isolated explicit original draw"};var old=RenderTexture.active;
        try{
            if(mat!=null)cb.DrawMesh(mesh,Matrix4x4.identity,mat,sub,0);
            cam.AddCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);cam.Render();
            RenderTexture.active=cam.targetTexture;read.ReadPixels(new Rect(0,0,Side,Side),0,0,false);read.Apply(false,false);return read.GetPixels();
        }finally{cam.RemoveCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);cb.Release();RenderTexture.active=old;}
    }
    static ColorStats Measure(Color[] f,Color[] clear){
        var q=new ColorStats();Need(f.Length==Side*Side&&clear.Length==f.Length);
        for(int j=0;j<f.Length;j++){
            var v=f[j];bool finite=true;for(int k=0;k<4;k++)if(!Finite(v[k])||!Finite(clear[j][k])){q.nonfinite++;finite=false;}
            if(!finite||!RGB(v,clear[j]))continue;
            q.rgb++;
            float high=Math.Max(v.r,Math.Max(v.g,v.b)),low=Math.Min(v.r,Math.Min(v.g,v.b));
            if(high-low>Tol)q.chromatic++;
            else if(Math.Abs(v.r)<=.02f&&Math.Abs(v.g)<=.02f&&Math.Abs(v.b)<=.02f)q.black++;
            else if(Math.Abs(v.r-1)<=.02f&&Math.Abs(v.g-1)<=.02f&&Math.Abs(v.b-1)<=.02f)q.white++;
            else q.gray++;
            if(Eq(v.r,1)&&Eq(v.g,0)&&Eq(v.b,1))q.magenta++;
        }return q;
    }
    static int Delta(Color[] a,Color[] b,bool rgb){
        Need(a.Length==b.Length&&a.Length==Side*Side);
        return Enumerable.Range(0,a.Length).Count(i=>rgb?RGB(a[i],b[i]):Diff(a[i],b[i]));
    }
    static bool Selector(Material m,int ordinal){
        return Enumerable.Range(1,7).All(j=>m.IsKeywordEnabled("GT_ARRAY_DIAG_P0_V"+j)==(j==ordinal));
    }
    static bool SelectedExact(Mesh original,Mesh clone,int sub){
        var a=original.GetSubMesh(sub);var b=clone.GetSubMesh(sub);
        return a.indexStart==b.indexStart&&a.indexCount==b.indexCount&&a.topology==b.topology&&a.baseVertex==b.baseVertex&&a.firstVertex==b.firstVertex&&a.vertexCount==b.vertexCount&&a.bounds.Equals(b.bounds);
    }
    static Mesh SelectedMesh(Mesh original,Item item,Row row){
        var clone=UnityEngine.Object.Instantiate(original);
        try{
            for(int i=0;i<clone.subMeshCount;i++)if(i!=item.selectedSubmesh){
                var d=clone.GetSubMesh(i);d.indexCount=0;d.vertexCount=0;
                clone.SetSubMesh(i,d,MeshUpdateFlags.DontRecalculateBounds|MeshUpdateFlags.DontValidateIndices);
            }
            clone.bounds=original.bounds;
            var live=new Row();Live(clone,item,live);
            row.contextMeshExact=live.liveVertexBytes&&live.liveIndexBytes&&clone.vertexCount==original.vertexCount&&clone.indexFormat==original.indexFormat&&clone.subMeshCount==original.subMeshCount&&clone.bounds.Equals(original.bounds)&&SelectedExact(original,clone,item.selectedSubmesh)&&Enumerable.Range(0,clone.subMeshCount).All(i=>i==item.selectedSubmesh||clone.GetIndexCount(i)==0);
            // Live() checks original submesh descriptors; other empty descriptors
            // intentionally differ. Recheck every original vertex attribute here.
            foreach(var c in item.channels){
                int dim=c.dimension&15;if(dim==0)continue;var a=(VertexAttribute)c.attribute;
                row.contextMeshExact&=clone.HasVertexAttribute(a)&&clone.GetVertexAttributeDimension(a)==dim&&(int)clone.GetVertexAttributeFormat(a)==c.format&&clone.GetVertexAttributeStream(a)==c.stream&&clone.GetVertexAttributeOffset(a)==c.offset;
            }
            Need(row.contextMeshExact);return clone;
        }catch{UnityEngine.Object.DestroyImmediate(clone);throw;}
    }
    static Color[] ContextFrame(Camera cam,MeshRenderer renderer,Mesh original,int sub,Material mat,int context,Texture2D read){
        var old=RenderTexture.active;CommandBuffer cb=null;
        try{
            cam.cullingMask=context==1?1<<29:0;renderer.enabled=mat!=null&&context==1;
            if(renderer.enabled)renderer.sharedMaterials=Enumerable.Repeat(mat,original.subMeshCount).ToArray();
            if(mat!=null&&context==0){cb=new CommandBuffer{name="GT isolated original context"};cb.DrawMesh(original,Matrix4x4.identity,mat,sub,0);cam.AddCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);}
            cam.Render();RenderTexture.active=cam.targetTexture;read.ReadPixels(new Rect(0,0,Side,Side),0,0,false);read.Apply(false,false);
            var px=read.GetPixels();Need(px.Length==Side*Side);return px;
        }finally{if(cb!=null){cam.RemoveCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);cb.Release();}RenderTexture.active=old;}
    }
    static int Usage(Texture2D t){
        var p=new SerializedObject(t).FindProperty("m_LightmapFormat");Need(p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum));return p.intValue;
    }
    static Texture2D Alternate(Texture2D original,ProbeSlot slot,bool cyan){
        int unit=slot.format==10?8:16;
        Need((slot.format==10||slot.format==12)&&slot.rawBytes>0&&slot.rawBytes<=32*1024*1024&&slot.rawBytes%unit==0);
        var raw=new byte[slot.rawBytes];ushort endpoint=cyan?(ushort)0x07ff:(ushort)0xf800;
        for(int j=0;j<raw.Length;j+=unit){
            int at=j;if(unit==16){raw[j]=raw[j+1]=255;at+=8;}
            raw[at]=raw[at+2]=(byte)(endpoint&255);raw[at+1]=raw[at+3]=(byte)(endpoint>>8);
        }
        Texture2D t=null;
        try{
            bool srgb=GraphicsFormatUtility.IsSRGBFormat(original.graphicsFormat);
            t=new Texture2D(original.width,original.height,original.format,original.mipmapCount,!srgb);
            t.LoadRawTextureData(raw);t.Apply(false,false);
            t.filterMode=original.filterMode;t.anisoLevel=original.anisoLevel;t.wrapModeU=original.wrapModeU;t.wrapModeV=original.wrapModeV;t.wrapModeW=original.wrapModeW;t.mipMapBias=original.mipMapBias;
            var so=new SerializedObject(t);var p=so.FindProperty("m_LightmapFormat");Need(p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum));p.intValue=slot.sourceUsage;so.ApplyModifiedPropertiesWithoutUndo();
            Need(t.width==original.width&&t.height==original.height&&t.format==original.format&&t.graphicsFormat==original.graphicsFormat&&t.mipmapCount==original.mipmapCount&&Usage(t)==slot.sourceUsage&&t.filterMode==original.filterMode&&t.anisoLevel==original.anisoLevel&&t.wrapModeU==original.wrapModeU&&t.wrapModeV==original.wrapModeV&&t.wrapModeW==original.wrapModeW&&t.mipMapBias==original.mipMapBias&&Hash(t.GetRawTextureData<byte>().ToArray())==Hash(raw));
            return t;
        }catch{if(t!=null)UnityEngine.Object.DestroyImmediate(t);throw;}
    }
    static bool GPUControl(Texture2D b,Texture2D c){
        var old=RenderTexture.active;RenderTexture rt=null;Texture2D cpu=null;
        try{
            rt=new RenderTexture(4,4,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());cpu=new Texture2D(4,4,TextureFormat.RGBAFloat,false,true);
            var colors=new Color[2][];
            for(int i=0;i<2;i++){Graphics.Blit(i==0?b:c,rt);RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,4,4),0,0,false);cpu.Apply(false,false);colors[i]=cpu.GetPixels();}
            return colors.All(x=>x.Length==16&&x.All(y=>Enumerable.Range(0,4).All(k=>Finite(y[k]))))&&colors[0].All(x=>x.r>.9f&&x.g<.1f&&x.b<.1f)&&colors[1].All(x=>x.r<.1f&&x.g>.9f&&x.b>.9f);
        }finally{RenderTexture.active=old;if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}}
    }
    static void LitEffects(Camera cam,MeshRenderer renderer,Mesh mesh,Item item,Material mat,Texture2D read,Row row,Color[] clear,Color[] geometry,Color[] baseline){
        Need(item.probeSlots!=null&&item.probeSlots.Length<=5&&item.probeSlots.Select(x=>x.name).Distinct().Count()==item.probeSlots.Length&&mat.passCount==4);
        foreach(var slot in item.probeSlots){
            var q=new Effect{slot=slot.ordinal};row.litEffects.Add(q);Texture2D b=null,c=null;Material clone=null;
            try{
                var original=mat.GetTexture(slot.name) as Texture2D;
                q.inputIdentity=mat.HasProperty(slot.name)&&Identity(original,slot.guid,slot.fileId)&&original!=null&&(int)original.format==slot.format&&Usage(original)==slot.sourceUsage&&original.GetRawTextureData<byte>().Length==slot.rawBytes&&Hash(original.GetRawTextureData<byte>().ToArray())==slot.rawSha;
                if(!q.inputIdentity){q.state="original_input_unproved";continue;}
                if((slot.format!=10&&slot.format!=12)||slot.rawBytes>32*1024*1024){q.state="format_or_budget_unproved";continue;}
                b=Alternate(original,slot,false);c=Alternate(original,slot,true);q.alternateExact=true;q.gpuControl=GPUControl(b,c);
                clone=new Material(mat);Need(SameProperties(mat,clone));
                var f=new Color[4][];bool isolation=true;
                for(int k=0;k<4;k++){
                    var target=k==1?b:k==2?c:original;clone.SetTexture(slot.name,target);
                    isolation&=clone.GetTexture(slot.name)==target&&SameProperties(mat,clone,true,slot.name);
                    f[k]=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,clone,1,read);q.frames++;
                }
                q.slotIsolation=isolation;q.a=Measure(f[0],clear);q.b=Measure(f[1],clear);q.c=Measure(f[2],clear);
                q.bRgbChanged=Delta(f[0],f[1],true);q.cRgbChanged=Delta(f[0],f[2],true);q.bcRgbChanged=Delta(f[1],f[2],true);
                q.restoreDifferences=Delta(f[0],f[3],false);
                q.outsideGeometryRgbChanged=Enumerable.Range(0,Side*Side).Count(j=>!Diff(geometry[j],clear[j])&&(RGB(f[0][j],f[1][j])||RGB(f[0][j],f[2][j])||RGB(f[1][j],f[2][j])));
                q.restored=q.restoreDifferences==0&&SameProperties(mat,clone)&&Delta(baseline,f[0],false)==0&&Hash(original.GetRawTextureData<byte>().ToArray())==slot.rawSha&&!ShaderUtil.ShaderHasError(clone.shader);
                q.state="observed";
            }catch(Exception){q.state="effect_exception";}
            finally{renderer.enabled=false;if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);if(b!=null)UnityEngine.Object.DestroyImmediate(b);if(c!=null)UnityEngine.Object.DestroyImmediate(c);}
        }
    }
    static Shader[] LoadEngineArms(EnginePlan plan,bool translated=false){
        Need(plan!=null&&plan.schema==1&&plan.arms!=null&&plan.arms.Length==2&&plan.routes!=null&&plan.routes.Length==16);
        var paired=new HashSet<int>(new[]{1,3,5,7,17,19,21,23});
        Need(new HashSet<int>(plan.routes.Select(x=>x.mask)).SetEquals(Enumerable.Range(0,16).Select(i=>2*i+1)));
        for(int j=0;j<16;j++)Need(plan.routes[j].ordinal==j&&plan.routes[j].partition==(paired.Contains(plan.routes[j].mask)?"paired":"projected_candidate"));
        var shaders=new Shader[2];
        for(int i=0;i<2;i++){
            var arm=plan.arms[i];string name=translated?(i==0?"marker-explicit.shader":"marker-automatic.shader"):(i==0?"engine-explicit.shader":"engine-automatic.shader");
            Need(arm.file==name&&arm.engineRouted==(i==1)&&Regex.IsMatch(arm.sha256,@"^[0-9a-f]{64}$"));
            string src=Path.Combine(Priv,name),dst="Assets/"+name;
            Need(HashFile(src)==arm.sha256&&!File.Exists(Full(dst)));File.Copy(src,Full(dst),false);
            AssetDatabase.ImportAsset(dst,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            shaders[i]=AssetDatabase.LoadAssetAtPath<Shader>(dst);
            Need(shaders[i]!=null&&shaders[i].isSupported&&shaders[i].passCount==4&&!ShaderUtil.ShaderHasError(shaders[i])&&HashFile(Full(dst))==arm.sha256);
        }
        Need(shaders[0]!=shaders[1]);return shaders;
    }
    static bool EngineKeywordState(Material a,Material b,Shader s,int ordinal){
        var expected=new HashSet<string>(a.shaderKeywords.Where(k=>!Pass0Selector(k)));
        if(ordinal>0)expected.Add("GT_ARRAY_DIAG_P0_V"+ordinal);
        return b.shader==s&&b.passCount==4&&expected.SetEquals(b.shaderKeywords)&&Enumerable.Range(1,15).All(j=>b.IsKeywordEnabled("GT_ARRAY_DIAG_P0_V"+j)==(j==ordinal))&&SameProperties(a,b,false,null,true);
    }
    static Color[] EngineDraw(Camera cam,MeshRenderer renderer,Mesh mesh,Item item,Material mat,Shader shader,int ordinal,Texture2D read,Color[] clear,Color[] geometry,EngineFrame q,Color[] reference){
        Material clone=null;
        try{
            clone=new Material(mat);clone.shader=shader;clone.CopyPropertiesFromMaterial(mat);
            clone.renderQueue=mat.renderQueue;clone.enableInstancing=mat.enableInstancing;
            clone.shaderKeywords=mat.shaderKeywords.Where(k=>!Pass0Selector(k)).ToArray();
            if(ordinal>0)clone.EnableKeyword("GT_ARRAY_DIAG_P0_V"+ordinal);
            q.propertiesExact=EngineKeywordState(mat,clone,shader,ordinal);Need(q.propertiesExact);
            var f=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,clone,1,read);
            var repeat=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,clone,1,read);
            q.propertiesExact&=EngineKeywordState(mat,clone,shader,ordinal);
            q.repeatExact=Delta(f,repeat,false)==0;
            var stats=Measure(f,clear);var stats2=Measure(repeat,clear);
            q.finite=stats.nonfinite==0&&stats.magenta==0&&stats2.nonfinite==0&&stats2.magenta==0;
            q.geometryExact=true;
            for(int j=0;j<f.Length;j++){
                bool geo=Diff(geometry[j],clear[j]),a=RGB(f[j],clear[j]),b=RGB(repeat[j],clear[j]);
                if(!geo&&(a||b))q.geometryExact=false;if(geo&&a)q.covered++;
            }
            q.noShaderError=!ShaderUtil.ShaderHasError(shader);
            q.completed=cam.actualRenderingPath==RenderingPath.Forward&&renderer.sharedMaterials.All(x=>x==clone);
            if(reference!=null){q.rgbDiff=Delta(reference,f,true);q.rgbaDiff=Delta(reference,f,false);}
            return f;
        }catch(Exception){return null;}
        finally{renderer.enabled=false;if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);}
    }
    static void EngineCompare(Camera cam,MeshRenderer renderer,Mesh mesh,Item item,Material mat,Material control,Texture2D read,Row row,EnginePlan ep,Shader[] arms,Color[] clear,Color[] geometry,Color[] baseline){
        var q=row.engineComparison;q.attempted=true;var sun=RenderSettings.sun;
        var lc=sun.color;var li=sun.intensity;var lr=sun.transform.rotation;
        try{
            // Automatic arm: no injected public engine keywords and no Pass0 selector.
            var refPixels=EngineDraw(cam,renderer,mesh,item,mat,arms[1],-1,read,clear,geometry,q.engine,null);
            if(refPixels!=null)foreach(var route in ep.routes){
                var r=new EngineFrame{mask=route.mask};q.candidates.Add(r);
                EngineDraw(cam,renderer,mesh,item,mat,arms[0],route.ordinal,read,clear,geometry,r,refPixels);
            }
            var c=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,null,1,read);
            var g=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,control,1,read);
            var f=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,mat,1,read);
            q.baselineRestoreExact=Delta(c,clear,false)==0&&Delta(g,geometry,false)==0&&Delta(f,baseline,false)==0;
            q.lightExact=sun.color.Equals(lc)&&sun.intensity==li&&sun.transform.rotation.Equals(lr);
            q.armsUnchanged=ep.arms.All(x=>HashFile(Path.Combine(Priv,x.file))==x.sha256&&HashFile(Full("Assets/"+x.file))==x.sha256);
        }catch(Exception){}
        finally{renderer.enabled=false;sun.color=lc;sun.intensity=li;sun.transform.rotation=lr;}
    }
    static Color[] DualPixels(Camera cam,MeshRenderer a,MeshRenderer b,Material m,Texture2D read){
        var old=RenderTexture.active;
        try{
            cam.cullingMask=1<<29;a.enabled=b.enabled=m!=null;
            if(m!=null){a.sharedMaterials=Enumerable.Repeat(m,a.sharedMaterials.Length).ToArray();b.sharedMaterials=Enumerable.Repeat(m,b.sharedMaterials.Length).ToArray();}
            cam.Render();RenderTexture.active=cam.targetTexture;
            read.ReadPixels(new Rect(0,0,Side,Side),0,0,false);read.Apply(false,false);
            var px=read.GetPixels();Need(px.Length==Side*Side);return px;
        }finally{RenderTexture.active=old;}
    }
    static int DecodeDualMask(float v){
        for(int i=0;i<32;i++)if(Math.Abs(v-(8*i+4)/255f)<=.0002f)return i;
        return -1;
    }
    static DualFrame MeasureDual(Color[] p,Color[] repeat,Color[] clear,Color[] geometry,int index,bool marker,bool config,Camera cam){
        var q=new DualFrame{index=index,repeatExact=Delta(p,repeat,false)==0,finite=true,forward=cam.actualRenderingPath==RenderingPath.Forward,configurationExact=config};
        int vm=-1,fm=-1;
        for(int i=0;i<p.Length;i++){
            var col=p[i];if(!Finite(col.r)||!Finite(col.g)||!Finite(col.b)||!Finite(col.a)){q.finite=false;continue;}
            if(!Diff(col,clear[i]))continue;
            if(i%Side<Side/2)q.left++;else q.right++;
            if(geometry!=null&&!Diff(geometry[i],clear[i]))q.outside++;
            if(marker){
                int v=DecodeDualMask(col.r),f=DecodeDualMask(col.g);
                if(v<0||f<0||Math.Abs(col.b-173f/255f)>.0002f||Math.Abs(col.a-1)>.0002f){q.invalid++;continue;}
                if(vm<0){vm=v;fm=f;}else if(vm!=v||fm!=f)q.invalid++;
            }else if(Eq(col.r,1)&&Eq(col.g,0)&&Eq(col.b,1))q.invalid++;
        }
        if(marker&&q.invalid==0&&q.left>0&&q.right>0){q.vertexMask=vm;q.fragmentMask=fm;}
        return q;
    }
    // Marker-bearing translated shader, not the independent authored geometry
    // canary. Blue retains original fragment output contribution; R/G are
    // candidate-route IDs from the instrumented VS and FS entrypoints.
    static DualFrame TranslatedFrame(Camera cam,MeshRenderer a,MeshRenderer b,Material m,Material reference,Shader shader,int ordinal,int index,Texture2D read,Color[] clear,Color[] geometry){
        var p=DualPixels(cam,a,b,m,read);var repeat=DualPixels(cam,a,b,m,read);
        bool cfg=EngineKeywordState(reference,m,shader,ordinal)&&a.enabled&&b.enabled&&a.sharedMaterials.All(x=>x==m)&&b.sharedMaterials.All(x=>x==m);
        var q=MeasureDual(p,repeat,clear,geometry,index,false,cfg,cam);
        int vm=-1,fm=-1;
        for(int i=0;i<p.Length;i++){
            if(!Diff(p[i],clear[i]))continue;
            int v=DecodeDualMask(p[i].r),f=DecodeDualMask(p[i].g);
            if(v<1||v>31||(v&1)==0||f!=v||Math.Abs(p[i].a-1)>.0002f){q.invalid++;continue;}
            if(vm<0){vm=v;fm=f;}else if(vm!=v||fm!=f)q.invalid++;
        }
        if(q.invalid==0&&q.left>0&&q.right>0){q.vertexMask=vm;q.fragmentMask=fm;}
        return q;
    }
    static void TranslatedRoutes(Camera cam,MeshRenderer a,MeshRenderer b,Material mat,Shader[] arms,EnginePlan plan,Texture2D read,DualReceipt q,Color[] clear,Color[] geometry){
        Material reference=null,explicitMat=null,automaticMat=null;
        try{
            Need(arms.Length==4&&plan.routes.Length==16);
            q.translatedImported=arms[2]!=null&&arms[3]!=null&&arms[2].isSupported&&arms[3].isSupported;
            Need(q.translatedImported);
            reference=new Material(mat);
            explicitMat=new Material(mat);explicitMat.shader=arms[2];explicitMat.CopyPropertiesFromMaterial(mat);explicitMat.renderQueue=mat.renderQueue;
            automaticMat=new Material(mat);automaticMat.shader=arms[3];automaticMat.CopyPropertiesFromMaterial(mat);automaticMat.renderQueue=mat.renderQueue;
            var keywords=mat.shaderKeywords.Where(k=>!Pass0Selector(k)).ToArray();
            q.translatedPropertiesExact=true;
            foreach(var route in plan.routes){
                bool inst=(route.mask&16)!=0;
                reference.enableInstancing=explicitMat.enableInstancing=inst;
                explicitMat.shaderKeywords=keywords;
                if(route.ordinal>0)explicitMat.EnableKeyword("GT_ARRAY_DIAG_P0_V"+route.ordinal);
                bool exact=EngineKeywordState(reference,explicitMat,arms[2],route.ordinal);
                q.translatedPropertiesExact&=exact;
                if(!exact)break;
                q.translatedExplicit.Add(TranslatedFrame(cam,a,b,explicitMat,reference,arms[2],route.ordinal,route.ordinal,read,clear,geometry));
            }
            automaticMat.shaderKeywords=keywords;
            for(int i=0;i<3;i++){
                bool inst=i==1;reference.enableInstancing=automaticMat.enableInstancing=inst;
                bool exact=EngineKeywordState(reference,automaticMat,arms[3],-1);
                q.translatedPropertiesExact&=exact;
                if(!exact)break;
                q.translatedAutomatic.Add(TranslatedFrame(cam,a,b,automaticMat,reference,arms[3],-1,i,read,clear,geometry));
            }
            q.translatedNoError=!ShaderUtil.ShaderHasError(arms[2])&&!ShaderUtil.ShaderHasError(arms[3]);
            q.translatedArmsUnchanged=plan.arms.All(x=>HashFile(Path.Combine(Priv,x.file))==x.sha256&&HashFile(Full("Assets/"+x.file))==x.sha256);
        }catch(Exception){}
        finally{
            a.enabled=b.enabled=false;
            if(reference!=null)UnityEngine.Object.DestroyImmediate(reference);
            if(explicitMat!=null)UnityEngine.Object.DestroyImmediate(explicitMat);
            if(automaticMat!=null)UnityEngine.Object.DestroyImmediate(automaticMat);
        }
    }
    static void DualInstancing(Camera cam,MeshRenderer a,Mesh selected,Material mat,Shader[] arms,EnginePlan translatedPlan,Texture2D read,Row row){
        var automatic=arms[1];
        var q=row.dualInstancing;q.attempted=true;q.supported=SystemInfo.supportsInstancing;
        Material marker=null,native=null;MeshRenderer b=null;GameObject second=null;
        var oldPos=a.transform.position;var oldSize=cam.orthographicSize;var oldMask=cam.cullingMask;
        var oldMats=a.sharedMaterials;bool oldEnabled=a.enabled;
        try{
            Need(q.supported);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/ForwardBaseCameraKeywordCanary.shader");
            q.markerImported=sh!=null&&sh.isSupported;Need(q.markerImported);
            marker=new Material(sh);native=new Material(mat);native.shader=automatic;native.CopyPropertiesFromMaterial(mat);
            native.renderQueue=mat.renderQueue;native.enableInstancing=mat.enableInstancing;
            native.shaderKeywords=mat.shaderKeywords.Where(k=>!Pass0Selector(k)).ToArray();
            q.propertiesExact=EngineKeywordState(mat,native,automatic,-1);Need(q.propertiesExact);
            second=new GameObject("Authored second native submesh receiver");second.layer=29;
            second.AddComponent<MeshFilter>().sharedMesh=selected;b=second.AddComponent<MeshRenderer>();
            b.shadowCastingMode=a.shadowCastingMode;b.receiveShadows=a.receiveShadows;b.lightProbeUsage=a.lightProbeUsage;b.reflectionProbeUsage=a.reflectionProbeUsage;
            b.sharedMaterials=Enumerable.Repeat(marker,selected.subMeshCount).ToArray();
            a.sharedMaterials=Enumerable.Repeat(marker,selected.subMeshCount).ToArray();
            float radius=selected.bounds.extents.magnitude;Need(Finite(radius)&&radius>0);
            var shift=cam.transform.right*radius*1.25f;
            a.transform.position=oldPos-shift;b.transform.position=oldPos+shift;cam.orthographicSize=radius*2.6f;
            var clear=DualPixels(cam,a,b,null,read);Need(Delta(clear,DualPixels(cam,a,b,null,read),false)==0);
            var mf=new Color[3][];var nf=new Color[3][];
            for(int i=0;i<3;i++){
                bool inst=i==1;marker.enableInstancing=inst;
                mf[i]=DualPixels(cam,a,b,marker,read);var rr=DualPixels(cam,a,b,marker,read);
                bool cfg=marker.enableInstancing==inst&&a.sharedMaterials.All(x=>x==marker)&&b.sharedMaterials.All(x=>x==marker)&&a.enabled&&b.enabled;
                q.markerFrames.Add(MeasureDual(mf[i],rr,clear,i==0?null:mf[0],i,true,cfg,cam));
            }
            for(int i=0;i<3;i++){
                bool inst=i==1;native.enableInstancing=inst;
                nf[i]=DualPixels(cam,a,b,native,read);var rr=DualPixels(cam,a,b,native,read);
                bool cfg=native.enableInstancing==inst&&a.sharedMaterials.All(x=>x==native)&&b.sharedMaterials.All(x=>x==native)&&a.enabled&&b.enabled;
                q.nativeFrames.Add(MeasureDual(nf[i],rr,clear,mf[0],i,false,cfg,cam));
            }
            q.nativeRgbDelta=Delta(nf[0],nf[1],true);q.nativeRestoreDelta=Delta(nf[0],nf[2],false);
            native.enableInstancing=mat.enableInstancing;q.propertiesExact&=EngineKeywordState(mat,native,automatic,-1);
            q.markerNoError=!ShaderUtil.ShaderHasError(sh);q.nativeNoError=!ShaderUtil.ShaderHasError(automatic);
            TranslatedRoutes(cam,a,b,mat,arms,translatedPlan,read,q,clear,mf[0]);
        }catch(Exception){}
        finally{
            if(second!=null)UnityEngine.Object.DestroyImmediate(second);
            a.enabled=false;a.sharedMaterials=oldMats;a.transform.position=oldPos;a.enabled=oldEnabled;
            cam.orthographicSize=oldSize;cam.cullingMask=oldMask;
            q.restored=a.transform.position==oldPos&&cam.orthographicSize==oldSize&&cam.cullingMask==oldMask&&a.enabled==oldEnabled&&a.sharedMaterials.SequenceEqual(oldMats);
            if(marker!=null)UnityEngine.Object.DestroyImmediate(marker);if(native!=null)UnityEngine.Object.DestroyImmediate(native);
        }
    }
    static void Contexts(Camera cam,Mesh mesh,Item item,Material mat,Material control,Texture2D read,Row row,Plan plan,Shader[] wrappers,EnginePlan enginePlan,Shader[] engineArms,EnginePlan translatedPlan,Color[] baseline,Color[] geometry,Color[] clear){
        Mesh selected=null;MeshRenderer renderer=null;Material clone=null;
        var sun=RenderSettings.sun;Need(sun!=null&&sun.enabled&&sun.type==LightType.Directional);
        var oldColor=sun.color;var oldIntensity=sun.intensity;var oldRotation=sun.transform.rotation;var oldMask=cam.cullingMask;
        try{
            selected=SelectedMesh(mesh,item,row);
            var g=new GameObject("Authored selected native submesh receiver");g.layer=29;g.AddComponent<MeshFilter>().sharedMesh=selected;
            renderer=g.AddComponent<MeshRenderer>();renderer.enabled=false;renderer.receiveShadows=false;renderer.shadowCastingMode=ShadowCastingMode.Off;
            renderer.lightProbeUsage=LightProbeUsage.Off;renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
            row.contextShadersExact=wrappers.Length==2&&wrappers.All(x=>x!=null&&x.isSupported&&!ShaderUtil.ShaderHasError(x)&&x.passCount==1);
            Need(row.contextShadersExact);
            var isolated=new Color[2][][];
            for(int arm=0;arm<3;arm++){
                // Arm 2 keeps the full authenticated four-pass wrapper.
                clone=new Material(mat);
                if(arm<2)clone.shader=wrappers[arm];
                clone.CopyPropertiesFromMaterial(mat);
                // Change shader identity only on this temporary diagnostic clone.
                // Restore exactly the diagnostic selector and original queue.
                clone.renderQueue=mat.renderQueue;clone.enableInstancing=mat.enableInstancing;clone.shaderKeywords=mat.shaderKeywords;
                for(int context=0;context<2;context++){
                    var q=new ContextRow{arm=arm,context=context};row.contexts.Add(q);
                    try{
                        q.propertiesExact=SameProperties(mat,clone,false);q.selectorExact=Selector(clone,plan.routeOrdinal);
                        Need(q.propertiesExact&&q.selectorExact&&clone.passCount==(arm==2?4:1));
                        if(arm==2)Need(clone.shader==mat.shader);
                        sun.color=oldColor;sun.intensity=oldIntensity;sun.transform.rotation=oldRotation;
                        var f=new Color[5][];
                        f[0]=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,null,context,read);q.frames++;
                        f[1]=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,control,context,read);q.frames++;
                        f[2]=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,clone,context,read);q.frames++;
                        sun.color=new Color(.875f,.25f,.125f,1);sun.intensity=2;sun.transform.rotation=Quaternion.Euler(65,75,0);
                        f[3]=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,clone,context,read);q.frames++;
                        sun.color=oldColor;sun.intensity=oldIntensity;sun.transform.rotation=oldRotation;
                        f[4]=ContextFrame(cam,renderer,mesh,item.selectedSubmesh,clone,context,read);q.frames++;
                        q.lightRestoreExact=sun.color.Equals(oldColor)&&sun.intensity==oldIntensity&&sun.transform.rotation.Equals(oldRotation);
                        q.a=Measure(f[2],f[0]);q.b=Measure(f[3],f[0]);q.lightRgbChanged=Delta(f[2],f[3],true);q.baselineRgbChanged=Delta(baseline,f[2],true);
                        q.baselineExact=Delta(baseline,f[2],false)==0;q.restoreExact=Delta(f[2],f[4],false)==0;
                        q.geometryExact=Delta(clear,f[0],false)==0;
                        for(int k=0;k<Side*Side;k++){
                            bool x=Diff(geometry[k],clear[k]),y=Diff(f[1][k],f[0][k]);
                            q.geometryExact&=x==y;
                            bool a=RGB(f[2][k],f[0][k]),b=RGB(f[3][k],f[0][k]);
                            if(y)q.geometryPixels++;if(y&&a)q.coveredA++;if(y&&b)q.coveredB++;
                            if(!y&&(a||b))q.outsideGeometry++;
                        }
                        q.completed=cam.actualRenderingPath==RenderingPath.Forward&&!ShaderUtil.ShaderHasError(clone.shader);
                        if(arm==0&&q.completed&&q.geometryExact&&q.restoreExact&&q.lightRestoreExact)
                            isolated[context]=new[]{f[2],f[3]};
                        if(arm==2&&isolated[context]!=null){
                            q.isolatedComparisonObserved=true;
                            q.isolatedRgbChangedA=Delta(isolated[context][0],f[2],true);
                            q.isolatedRgbChangedB=Delta(isolated[context][1],f[3],true);
                            q.isolatedRgbaChangedA=Delta(isolated[context][0],f[2],false);
                            q.isolatedRgbaChangedB=Delta(isolated[context][1],f[3],false);
                        }
                        if(arm==2&&context==1&&q.completed&&q.geometryExact&&q.restoreExact&&q.lightRestoreExact&&q.isolatedComparisonObserved&&q.isolatedRgbaChangedA==0&&q.isolatedRgbaChangedB==0&&q.a.chromatic>0)
                        {
                            LitEffects(cam,renderer,mesh,item,clone,read,row,f[0],f[1],f[2]);
                            EngineCompare(cam,renderer,mesh,item,clone,control,read,row,enginePlan,engineArms,f[0],f[1],f[2]);
                            DualInstancing(cam,renderer,selected,clone,engineArms,translatedPlan,read,row);
                        }
                    }catch(Exception){}finally{sun.color=oldColor;sun.intensity=oldIntensity;sun.transform.rotation=oldRotation;renderer.enabled=false;}
                }
                UnityEngine.Object.DestroyImmediate(clone);clone=null;
            }
        }finally{
            if(renderer!=null)UnityEngine.Object.DestroyImmediate(renderer.gameObject);
            if(selected!=null)UnityEngine.Object.DestroyImmediate(selected);
            if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);
            sun.color=oldColor;sun.intensity=oldIntensity;sun.transform.rotation=oldRotation;cam.cullingMask=oldMask;
        }
    }
    static void Draw(Mesh mesh,Item item,Material mat,Material control,Row row,Plan plan,Shader[] wrappers,EnginePlan enginePlan,Shader[] engineArms,EnginePlan translatedPlan){
        Camera cam=null;RenderTexture rt=null;Texture2D read=null;
        try{
            cam=new GameObject("Authored isolated camera").AddComponent<Camera>();cam.enabled=false;cam.renderingPath=RenderingPath.Forward;cam.cullingMask=0;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.125f,.25f,.375f,.5f);cam.orthographic=true;cam.allowHDR=true;cam.allowMSAA=false;
            rt=new RenderTexture(Side,Side,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);rt.antiAliasing=1;Need(rt.Create());cam.targetTexture=rt;
            read=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            var b=mesh.bounds;float radius=b.extents.magnitude;Need(Finite(radius)&&radius>0&&radius<100000&&Finite(b.center.x)&&Finite(b.center.y)&&Finite(b.center.z));
            cam.orthographicSize=radius*1.2f;cam.aspect=1;cam.nearClipPlane=Math.Max(.001f,radius*.05f);cam.farClipPlane=radius*8+cam.nearClipPlane;
            var dirs=new[]{Vector3.forward,Vector3.back,Vector3.right,Vector3.left,Vector3.up,Vector3.down};
            for(int i=0;i<dirs.Length;i++){
                var d=dirs[i];cam.transform.position=b.center+d*radius*3;cam.transform.rotation=Quaternion.LookRotation(-d,Math.Abs(d.y)>.9f?Vector3.forward:Vector3.up);
                var q=new View{view=i};row.views.Add(q);
                var f=new Color[4][];
                for(int j=0;j<4;j++){f[j]=Frame(cam,mesh,item.selectedSubmesh,j==0?null:j==1?control:mat,read);Need(f[j].Length==Side*Side);q.frames++;}
                for(int j=0;j<Side*Side;j++){
                    bool finite=true;for(int a=0;a<4;a++)for(int c=0;c<4;c++)if(!Finite(f[a][j][c])){q.nonfiniteChannels++;finite=false;}
                    if(!finite)continue;
                    bool geo=Diff(f[1][j],f[0][j]),src=Diff(f[2][j],f[0][j]);var col=f[2][j];
                    if(geo)q.geometryPixels++;if(src)q.sourcePixels++;if(geo&&src)q.sourceCoveredPixels++;
                    if(RGB(col,f[0][j])){q.rgbChangedPixels++;if(Math.Max(col.r,Math.Max(col.g,col.b))-Math.Min(col.r,Math.Min(col.g,col.b))>Tol)q.chromaticPixels++;}
                    if(src&&Eq(col.r,1)&&Eq(col.g,0)&&Eq(col.b,1))q.magentaPixels++;
                    if(Diff(col,f[3][j]))q.repeatDifferences++;
                }
                if(i==item.effectView)Contexts(cam,mesh,item,mat,control,read,row,plan,wrappers,enginePlan,engineArms,translatedPlan,f[2],f[1],f[0]);
            }
        }finally{
            if(cam!=null){cam.targetTexture=null;UnityEngine.Object.DestroyImmediate(cam.gameObject);}
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
        }
    }
    public static void Run(string runId){
        var r=new Receipt{runId=runId};var oldRt=RenderTexture.active;var oldSun=RenderSettings.sun;
        int oldPixels=QualitySettings.pixelLightCount;var oldShadows=QualitySettings.shadows;var oldSerialization=EditorSettings.serializationMode;
        bool[] oldKeywords=Public.Select(k=>Shader.IsKeywordEnabled(k)).ToArray();
        Material control=null;Light sun=null;
        try{
            Need(Regex.IsMatch(runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"../editor-output-private")).Trim()==runId&&Application.unityVersion=="2021.3.45f2");
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)QualitySettings.activeColorSpace==1);
            var pp=Path.Combine(Priv,"draw-geometry-plan.json");r.planSha=HashFile(pp);var p=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(p.schema==1&&p.meshes!=null&&p.meshes.Length==3&&p.pairedMasks!=null&&p.pairedMasks.Length==8&&p.mask==3&&p.routeOrdinal>=0&&p.routeOrdinal<8&&p.pairedMasks[p.routeOrdinal]==3);
            r.mask=p.mask;r.routeOrdinal=p.routeOrdinal;
            Need(p.contextShaderShas!=null&&p.contextShaderShas.Length==2);
            var wrappers=new Shader[2];
            for(int k=0;k<2;k++){
                string name="context-"+k+".shader",src=Path.Combine(Priv,name),dst="Assets/"+name;
                Need(HashFile(src)==p.contextShaderShas[k]&&!File.Exists(Full(dst)));File.Copy(src,Full(dst),false);
                AssetDatabase.ImportAsset(dst,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                wrappers[k]=AssetDatabase.LoadAssetAtPath<Shader>(dst);Need(wrappers[k]!=null&&wrappers[k].isSupported&&wrappers[k].passCount==1&&!ShaderUtil.ShaderHasError(wrappers[k]));
            }
            var enginePath=Path.Combine(Priv,"engine-camera-plan.json");
            r.enginePlanSha=HashFile(enginePath);Need(r.enginePlanSha==p.engineCameraPlanSha);
            var enginePlan=JsonUtility.FromJson<EnginePlan>(File.ReadAllText(enginePath));
            var translatedPath=Path.Combine(Priv,"translated-marker-camera-plan.json");
            r.translatedMarkerPlanSha=HashFile(translatedPath);Need(r.translatedMarkerPlanSha==p.translatedMarkerPlanSha);
            var translatedPlan=JsonUtility.FromJson<EnginePlan>(File.ReadAllText(translatedPath));
            var engineArms=LoadEngineArms(enginePlan).Concat(LoadEngineArms(translatedPlan,true)).ToArray();
            Need(enginePlan.routes.Select(x=>x.mask).SequenceEqual(translatedPlan.routes.Select(x=>x.mask)));
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTNativeShaders/shader-"+p.shaderIndex.ToString("D3")+".shader");
            Need(Identity(shader,p.shaderGuid,p.shaderFileId)&&shader.isSupported&&!ShaderUtil.ShaderHasError(shader));
            var witness=AssetDatabase.LoadAssetAtPath<Shader>("Assets/OriginalDrawWitness.shader");Need(witness!=null&&witness.isSupported&&!ShaderUtil.ShaderHasError(witness));control=new Material(witness);
            Need(!AssetDatabase.IsValidFolder("Assets/GTNativeDrawMeshes")&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeDrawMeshes")));
            Directory.CreateDirectory(Path.Combine(Priv,"post-text"));EditorSettings.serializationMode=SerializationMode.ForceText;
            QualitySettings.pixelLightCount=1;QualitySettings.shadows=ShadowQuality.Disable;
            sun=new GameObject("Authored diagnostic directional").AddComponent<Light>();sun.type=LightType.Directional;sun.renderMode=LightRenderMode.ForcePixel;sun.shadows=LightShadows.None;sun.transform.rotation=Quaternion.Euler(35,25,0);RenderSettings.sun=sun;
            r.phase="native_mesh_draw";Save(r);
            foreach(var m in p.meshes){
                var q=new Row{index=m.index};r.rows.Add(q);Material clone=null;
                try{
                    Need(m.index==r.rows.Count-1&&m.vertexBytes>0&&m.indexBytes>0&&m.vertexBytes<=4*1024*1024&&m.indexBytes<=4*1024*1024&&m.selectedSubmesh>=0&&m.selectedSubmesh<m.submeshCount);
                    string name="mesh-"+m.index.ToString("D2")+".asset",src=Path.Combine(Priv,name),dst="Assets/GTNativeDrawMeshes/"+name;
                    Need(HashFile(src)==m.assetSha&&HashFile(src+".meta")==m.metaSha&&string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.meshGuid)));
                    File.Copy(src,Full(dst),false);File.Copy(src+".meta",Full(dst)+".meta",false);AssetDatabase.ImportAsset(dst,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(dst);Need(Identity(mesh,m.meshGuid,m.meshFileId));
                    AssetDatabase.ForceReserializeAssets(new[]{dst},ForceReserializeAssetsOptions.ReserializeAssets);AssetDatabase.ImportAsset(dst,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    mesh=AssetDatabase.LoadAssetAtPath<Mesh>(dst);q.meshIdentity=Identity(mesh,m.meshGuid,m.meshFileId);q.meshMeta=HashFile(Full(dst)+".meta")==m.metaSha;
                    string post=Path.Combine(Priv,"post-text",name);File.Copy(Full(dst),post,false);File.Copy(Full(dst)+".meta",post+".meta",false);q.meshText=File.ReadAllText(post).StartsWith("%YAML");
                    Need(q.meshIdentity&&q.meshMeta&&q.meshText);Live(mesh,m,q);
                    // A live layout or buffer mismatch remains a rejected admission,
                    // but the actual bounded draw is separately observed if viable.
                    Need(mesh.subMeshCount==m.submeshCount&&mesh.GetTopology(m.selectedSubmesh)==MeshTopology.Triangles&&mesh.GetIndexCount(m.selectedSubmesh)>0);
                    string mp="Assets/GTNativeMaterials/material-"+m.materialIndex.ToString("D3")+".mat";
                    var native=AssetDatabase.LoadAssetAtPath<Material>(mp);q.materialIdentity=Identity(native,m.materialGuid,m.materialFileId)&&native.shader==shader;
                    Need(q.materialIdentity);string materialBefore=HashFile(Full(mp)),metaBefore=HashFile(Full(mp)+".meta"),meshBefore=HashFile(Full(dst));
                    clone=new Material(native);q.materialPropertiesExact=SameProperties(native,clone);Need(q.materialPropertiesExact);
                    string selector=p.routeOrdinal==0?"":"GT_ARRAY_DIAG_P0_V"+p.routeOrdinal;
                    for(int j=1;j<8;j++)clone.DisableKeyword("GT_ARRAY_DIAG_P0_V"+j);
                    if(selector!="")clone.EnableKeyword(selector);
                    q.selectorExact=Enumerable.Range(1,7).All(j=>clone.IsKeywordEnabled("GT_ARRAY_DIAG_P0_V"+j)==(j==p.routeOrdinal));
                    q.shaderSupported=shader.isSupported&&clone.passCount==4;Need(q.selectorExact&&q.shaderSupported);
                    Draw(mesh,m,clone,control,q,p,wrappers,enginePlan,engineArms,translatedPlan);q.shaderNoErrors=!ShaderUtil.ShaderHasError(shader);
                    q.assetUnchanged=HashFile(Full(mp))==materialBefore&&HashFile(Full(mp)+".meta")==metaBefore&&HashFile(Full(dst))==meshBefore&&HashFile(src)==m.assetSha&&HashFile(src+".meta")==m.metaSha&&HashFile(pp)==r.planSha;
                }catch(Exception){q.exception=true;}finally{if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);Save(r);}
            }
            r.phase="complete";
        }catch(Exception){r.phase="blocked";}finally{
            if(control!=null)UnityEngine.Object.DestroyImmediate(control);
            if(sun!=null)UnityEngine.Object.DestroyImmediate(sun.gameObject);
            RenderSettings.sun=oldSun;RenderTexture.active=oldRt;QualitySettings.pixelLightCount=oldPixels;QualitySettings.shadows=oldShadows;EditorSettings.serializationMode=oldSerialization;
            r.settingsRestored=RenderSettings.sun==oldSun&&RenderTexture.active==oldRt&&QualitySettings.pixelLightCount==oldPixels&&QualitySettings.shadows==oldShadows&&EditorSettings.serializationMode==oldSerialization;
            r.publicKeywordsUnchanged=Public.Select(k=>Shader.IsKeywordEnabled(k)).SequenceEqual(oldKeywords);Save(r);
        }
    }
}
