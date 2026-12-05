// Private source-texture identity join; no payload or identity emitted.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private/native-join";
    const string Root="Assets/GTNativeJoin";
    [Serializable] sealed class Tex {public int index,width,height,depth,mips,format,rawBytes,filter,aniso,wrapU,wrapV,wrapW;public bool srgb,isArray;public int sourceUsage;public float bias;public string rawSha,guid,name;public long fileId;}
    [Serializable] sealed class Slot {public string name;public int textureIndex,pointerType;public float[] uv;}
    [Serializable] sealed class NativeFile {public int index;public string guid,assetSha,metaSha;public long fileId;}
    [Serializable] sealed class MatFile {public int index;public string guid,assetSha,metaSha;public long fileId;public bool exportSlotsExact;public string shaderGuid;public long shaderFileId;public Slot[] slots;}
    [Serializable] sealed class Plan {public int schema,rawBytes,mipExtents,sourceMaterialCount,materialSlotCount,jointShaderIndex,jointMaterialCount,jointSlotCount,jointNonNullCount;public Tex[] textures;public NativeFile[] shaders;public MatFile[] materials;}
    [Serializable] sealed class Report {public int textureCount,textureBytes,mipExtents,samplerExact;}
    [Serializable] sealed class SceneReceipt {
        public string runId,unityVersion,phase="guard",planSha;
        public bool guardVerified,vulkan;
        public int attempted,textureAssets,textureReadbacks,textureBytes,mipExtents,samplerReadbacks,textureIdentityReadbacks,nameReadbacks,createFailures,importFailures,readbackFailures;
        public int nameAfterCreate,nameRepairAttempted,nameAfterSave,loadedReadbacks,guidPathReadbacks,payloadReadbacks,payloadBytes,payloadMipExtents,independentSamplerReadbacks,usageSetAttempted,usageAfterSave,usageReadbacks;
        public bool formatSupported,enumExact;
        public int shaderFilesImported,shaderFileFailures,materialAttempted,materialLoaded,materialIdentityExact,materialAllSlotsExact,materialAllSlotsAndIdentityExact,materialExportSlotsExact,materialFailed,materialSlotsExpected,materialSlotsObserved,materialSlotsMissing,materialSlotsExtra,materialSlotsDuplicate,materialPointerExact,materialUvExact,materialBothExact,materialNonNullExpected,materialNonNullExact,materialNullExpected,materialNullExact,materialNonNullAdmittedTargetExact;
        public bool materialPacketUnchanged,repairInputOnlyTypeChanged;
        public int jointShaderImported,jointShaderNoErrors,jointMaterialsAttempted,jointMaterialIdentityExact,jointMaterialShaderExact,jointMaterialAllSlotsExact,jointDeclaredTextureSlots,jointDeclaredTextureLinksExact,jointDeclaredUvExact,jointUndeclaredSavedTextureSlots;
        public int canonicalTextures,canonicalType2,canonicalType3,canonicalFailures,sourceType2,sourceType3,repairPatchedSlots,repairInputsWritten,repairFreshPaths,materialMetaExact,materialShaderExact,materialPostTextDocuments;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_native_texture_join");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length<=256L*1024*1024);using(var sha=SHA256.Create())using(var s=File.OpenRead(p))return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
    static byte[] Input(string name,string pin,int size){var p=Path.Combine(Priv,name);Need(Regex.IsMatch(pin,@"^[0-9a-f]{64}$")&&Hash(p)==pin);var b=File.ReadAllBytes(p);Need(b.Length==size);return b;}
    static bool Equal(float a,float b){return !float.IsNaN(a)&&!float.IsInfinity(a)&&a==b;}
    static int Bytes(Tex a,int mip){int w=Math.Max(1,a.width>>mip),h=Math.Max(1,a.height>>mip);return checked(((w+3)/4)*((h+3)/4)*(a.format==10?8:16));}
    static string Full(string p){Need(p.StartsWith("Assets/"));return Path.Combine(Application.dataPath,p.Substring(7));}
    static string TexturePath(int i){return Root+"/texture-"+i.ToString("D2")+".asset";}
    static string MaterialPath(int i){return Root+"/material-"+i.ToString("D2")+".mat";}
    static bool Identity(UnityEngine.Object o,string guid,long fid){string g;long id;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out id)&&g==guid&&id==fid;}
    static void Save(SceneReceipt r){File.WriteAllText(Path.Combine(Priv,"../expanded-native-result.json"),JsonUtility.ToJson(r,true));}
    static string RejoinMeta(string text,string guid,long fid){
        var rx=new Regex(@"(?m)^guid: [0-9a-f]{32}\r?$");Need(rx.Matches(text).Count==1&&Regex.IsMatch(guid,@"^[0-9a-f]{32}$"));
        Need(Regex.IsMatch(text,@"(?m)^NativeFormatImporter:\s*$"));
        var m=Regex.Matches(text,@"(?m)^  mainObjectFileID: ([0-9]+)\r?$");
        Need(m.Count==1&&long.Parse(m[0].Groups[1].Value)==fid);
        return rx.Replace(text,x=>"guid: "+guid+(x.Value.EndsWith("\r")?"\r":""),1);
    }
    static int Usage(Texture2D t){
        if(t==null)return -1;var p=new SerializedObject(t).FindProperty("m_LightmapFormat");
        return p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum)?p.intValue:-1;
    }
    static void SetUsage(Texture2D t,int n){
        var so=new SerializedObject(t);var p=so.FindProperty("m_LightmapFormat");
        Need(p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum));
        p.intValue=n;so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(t);
    }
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
                Need(a.depth==1&&(a.format==10||a.format==12||a.format==25));var fmt=(TextureFormat)a.format;
                var t=new Texture2D(a.width,a.height,fmt,a.mips,!a.srgb);tex=t;Need(t.format==fmt&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);
                t.LoadRawTextureData(raw);t.Apply(false,false);
                for(int m=0;m<a.mips;m++){int n=Bytes(a,m);var z=t.GetPixelData<byte>(m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}
            }
            Need(cursor==raw.Length&&tex.width==a.width&&tex.height==a.height);
            tex.name=a.name;tex.filterMode=(FilterMode)a.filter;tex.anisoLevel=a.aniso;tex.wrapModeU=(TextureWrapMode)a.wrapU;tex.wrapModeV=(TextureWrapMode)a.wrapV;tex.wrapModeW=(TextureWrapMode)a.wrapW;tex.mipMapBias=a.bias;
            Need((int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias));
            r.textureCount++;r.textureBytes+=raw.Length;r.mipExtents+=ext;r.samplerExact++;return tex;
        }catch{if(tex!=null)UnityEngine.Object.DestroyImmediate(tex);throw;}
    }
    static bool SamplerExact(Texture tex,Tex a){return tex!=null&&tex.width==a.width&&tex.height==a.height&&(int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias);}
    static void VerifyTexture(Texture tex,Tex a,SceneReceipt r){
        Need(tex!=null&&tex.width==a.width&&tex.height==a.height);
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);int cursor=0,ext=0;
        if(a.isArray){var t=tex as Texture2DArray;Need(t!=null&&t.depth==a.depth&&t.mipmapCount==a.mips&&(int)t.graphicsFormat==a.format);for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m,l);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        else{var t=tex as Texture2D;Need(t!=null&&(int)t.format==a.format&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        Need(cursor==raw.Length);r.textureReadbacks++;r.textureBytes+=cursor;r.mipExtents+=ext;r.samplerReadbacks++;
    }



    static string PacketFile(string kind,int i,string suffix){return Path.Combine(Priv,kind+"-"+i.ToString("D3")+suffix);}
    static bool CopyPinned(string kind,int i,string suffix,string assetSha,string metaSha,string dest){
        string f=PacketFile(kind,i,suffix),m=PacketFile(kind,i,suffix+".meta");
        Need(Hash(f)==assetSha&&Hash(m)==metaSha&&!File.Exists(Full(dest))&&!File.Exists(Full(dest)+".meta"));
        File.Copy(f,Full(dest),false);File.Copy(m,Full(dest)+".meta",false);
        AssetDatabase.ImportAsset(dest,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        return true;
    }
    static bool MaterialPacket(Plan p){
        return p.shaders.All(x=>Hash(PacketFile("shader",x.index,".shader"))==x.assetSha&&Hash(PacketFile("shader",x.index,".shader.meta"))==x.metaSha)
            &&p.materials.All(x=>Hash(PacketFile("material",x.index,".mat"))==x.assetSha&&Hash(PacketFile("material",x.index,".mat.meta"))==x.metaSha);
    }
    static readonly Regex TexturePointer=new Regex(@"(?m)^[ \t]*m_Texture:[ \t]*\{fileID: ([0-9]+), guid: ([0-9a-f]{32}), type: ([23])\}[ \t]*\r?$");
    static string Key(string guid,long fid){return guid+":"+fid;}
    static string Key(Tex t){return Key(t.guid,t.fileId);}
    static void Add(Dictionary<string,int> d,string k){int n;d.TryGetValue(k,out n);d[k]=n+1;}
    static bool SameCounts(Dictionary<string,int> a,Dictionary<string,int> b){return a.Count==b.Count&&a.All(x=>b.ContainsKey(x.Key)&&b[x.Key]==x.Value);}
    static int[] CanonicalTypes(Plan plan,SceneReceipt r,HashSet<int> admitted){
        // Source-free property on an authored shader, one canary for each
        // authenticated native target. No source shader route inference.
        Need(admitted.Count==507&&r.usageReadbacks==507);
        Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTReferenceCanaries")));
        string shaderPath="Assets/GTReferenceCanaries/Reference.shader";
        File.WriteAllText(Full(shaderPath),"Shader \"Hidden/GT/NativeReferenceCanary\" { Properties { _MainTex (\"Texture\", 2D) = \"white\" {} } SubShader { Pass {} } }");
        AssetDatabase.ImportAsset(shaderPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        var sh=AssetDatabase.LoadAssetAtPath<Shader>(shaderPath);Need(sh!=null&&!ShaderUtil.ShaderHasError(sh));
        var kinds=new int[plan.textures.Length];EditorSettings.serializationMode=SerializationMode.ForceText;
        string path="Assets/GTReferenceCanaries/Reference.mat";var m=new Material(sh);
        AssetDatabase.CreateAsset(m,path);
        foreach(var t in plan.textures){
            try{
                var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(TexturePath(t.index));Need(Identity(tex,t.guid,t.fileId));
                m.SetTexture("_MainTex",tex);EditorUtility.SetDirty(m);AssetDatabase.SaveAssets();
                AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssets);
                var hits=TexturePointer.Matches(File.ReadAllText(Full(path)));Need(hits.Count==1);
                var hit=hits[0];Need(Key(hit.Groups[2].Value,long.Parse(hit.Groups[1].Value))==Key(t));
                var so=new SerializedObject(m);Need(m.GetTexture("_MainTex")!=null&&Identity(m.GetTexture("_MainTex"),t.guid,t.fileId));
                int kind=int.Parse(hit.Groups[3].Value);Need(kind==2||kind==3);kinds[t.index]=kind;
                r.canonicalTextures++;if(kind==2)r.canonicalType2++;else r.canonicalType3++;
                m.SetTexture("_MainTex",null);EditorUtility.SetDirty(m);AssetDatabase.SaveAssets();
                Resources.UnloadAsset(tex);
            }catch(Exception){r.canonicalFailures++;}finally{Save(r);}
        }
        Need(AssetDatabase.DeleteAsset("Assets/GTReferenceCanaries"));
        Need(r.canonicalTextures==507&&r.canonicalFailures==0);
        return kinds;
    }
    static void StageRepair(Plan plan,SceneReceipt r,int[] kinds){
        var encoding=new UTF8Encoding(false,true);
        var targets=plan.textures.ToDictionary(Key,t=>t.index);var patched=new byte[plan.materials.Length][];
        foreach(var m in plan.materials){
            string source=PacketFile("material",m.index,".mat");
            byte[] raw=File.ReadAllBytes(source);Need(Hash(source)==m.assetSha&&Hash(source+".meta")==m.metaSha);
            string original=encoding.GetString(raw);Need(encoding.GetBytes(original).SequenceEqual(raw));
            var expected=new Dictionary<string,int>();var observed=new Dictionary<string,int>();
            foreach(var s in m.slots)if(s.textureIndex>=0){
                Need(s.pointerType==2||s.pointerType==3);Add(expected,s.textureIndex+":"+s.pointerType);
                if(s.pointerType==2)r.sourceType2++;else r.sourceType3++;
            }else Need(s.pointerType==0);
            var changed=new StringBuilder(original);
            foreach(Match x in TexturePointer.Matches(original)){
                string key=Key(x.Groups[2].Value,long.Parse(x.Groups[1].Value));Need(targets.ContainsKey(key));
                int index=targets[key],kind=int.Parse(x.Groups[3].Value),next=kinds[index];
                Add(observed,index+":"+kind);Need(next==2||next==3);
                if(next!=kind){Need(x.Groups[3].Length==1);changed[x.Groups[3].Index]=(char)('0'+next);r.repairPatchedSlots++;}
            }
            Need(SameCounts(expected,observed));patched[m.index]=encoding.GetBytes(changed.ToString());Need(patched[m.index].Length==raw.Length);
        }
        Need(r.sourceType2+r.sourceType3==602);r.repairInputOnlyTypeChanged=true;
        string folder=Path.Combine(Priv,"repaired-input");Directory.CreateDirectory(folder);
        foreach(var m in plan.materials){
            string dest="Assets/GTNativeMaterials/material-"+m.index.ToString("D3")+".mat";
            Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid))&&!File.Exists(Full(dest))&&!File.Exists(Full(dest)+".meta"));r.repairFreshPaths++;
            File.WriteAllBytes(Path.Combine(folder,"material-"+m.index.ToString("D3")+".mat"),patched[m.index]);
        }
        AssetDatabase.StartAssetEditing();
        try{
            foreach(var m in plan.materials){
                string dest="Assets/GTNativeMaterials/material-"+m.index.ToString("D3")+".mat";
                File.WriteAllBytes(Full(dest),patched[m.index]);File.Copy(PacketFile("material",m.index,".mat.meta"),Full(dest)+".meta",false);
                Need(File.ReadAllBytes(Full(dest)).SequenceEqual(patched[m.index])&&Hash(Full(dest)+".meta")==m.metaSha);r.repairInputsWritten++;Save(r);
            }
        }finally{AssetDatabase.StopAssetEditing();}
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
    }
    static void ReadMaterials(Plan plan,SceneReceipt r,HashSet<int> admitted){
        Need(plan.sourceMaterialCount==203&&plan.materials!=null&&plan.materials.Length==201&&plan.shaders!=null&&plan.shaders.Length<=8&&plan.materialSlotCount==plan.materials.Sum(m=>m.slots.Length));
        Need(plan.materials.Select((x,i)=>x.index==i&&x.fileId==2100000&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")&&x.slots!=null&&x.slots.Select(y=>y.name).Distinct().Count()==x.slots.Length&&x.slots.All(y=>!string.IsNullOrEmpty(y.name)&&y.uv!=null&&y.uv.Length==4&&y.textureIndex>=-1&&y.textureIndex<plan.textures.Length)).All(x=>x));
        Need(plan.shaders.Select((x,i)=>x.index==i&&x.fileId==4800000&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")).All(x=>x));
        Need(plan.textures.Select(x=>x.guid).Concat(plan.materials.Select(x=>x.guid)).Concat(plan.shaders.Select(x=>x.guid)).Distinct().Count()==plan.textures.Length+plan.materials.Length+plan.shaders.Length);
        Need(MaterialPacket(plan));
        Need(plan.jointShaderIndex>=0&&plan.jointShaderIndex<plan.shaders.Length&&plan.jointMaterialCount>0&&plan.jointMaterialCount<=53);
        var joint=plan.shaders[plan.jointShaderIndex];
        var bound=plan.materials.Where(m=>m.shaderGuid==joint.guid&&m.shaderFileId==joint.fileId).ToArray();
        Need(bound.Length==plan.jointMaterialCount&&bound.Sum(m=>m.slots.Length)==plan.jointSlotCount&&bound.Sum(m=>m.slots.Count(s=>s.textureIndex>=0))==plan.jointNonNullCount);
        Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeShaders"))&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeMaterials")));
        r.phase="material_shader_identity_import";Save(r);
        foreach(var s in plan.shaders){
            string dest="Assets/GTNativeShaders/shader-"+s.index.ToString("D3")+".shader";
            try{
                Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(s.guid)));CopyPinned("shader",s.index,".shader",s.assetSha,s.metaSha,dest);
                var sh=AssetDatabase.LoadAssetAtPath<Shader>(dest);Need(Identity(sh,s.guid,s.fileId)&&AssetDatabase.GUIDToAssetPath(s.guid)==dest);r.shaderFilesImported++;
                if(s.index==plan.jointShaderIndex){r.jointShaderImported++;if(!ShaderUtil.ShaderHasError(sh))r.jointShaderNoErrors++;}
            }catch(Exception){r.shaderFileFailures++;}
        }
        r.phase="native_pointer_canaries";Save(r);
        var kinds=CanonicalTypes(plan,r,admitted);
        r.phase="fresh_material_type_repair";Save(r);StageRepair(plan,r,kinds);
        r.phase="material_texture_reference_readback";Save(r);
        string snapshots=Path.Combine(Priv,"post-text");Directory.CreateDirectory(snapshots);
        foreach(var m in plan.materials){
            bool isJoint=m.shaderGuid==joint.guid&&m.shaderFileId==joint.fileId;
            if(isJoint)r.jointMaterialsAttempted++;
            r.materialAttempted++;r.materialSlotsExpected+=m.slots.Length;r.materialNonNullExpected+=m.slots.Count(x=>x.textureIndex>=0);r.materialNullExpected+=m.slots.Count(x=>x.textureIndex<0);
            if(m.exportSlotsExact)r.materialExportSlotsExact++;
            string dest="Assets/GTNativeMaterials/material-"+m.index.ToString("D3")+".mat";Material mat=null;
            try{
                Need(AssetDatabase.GUIDToAssetPath(m.guid)==dest);
                mat=AssetDatabase.LoadAssetAtPath<Material>(dest);Need(mat!=null);r.materialLoaded++;
                bool id=Identity(mat,m.guid,m.fileId)&&AssetDatabase.GUIDToAssetPath(m.guid)==dest;if(id)r.materialIdentityExact++;
                bool meta=Hash(Full(dest)+".meta")==m.metaSha;if(meta)r.materialMetaExact++;
                bool shader=Identity(mat.shader,m.shaderGuid,m.shaderFileId);if(shader)r.materialShaderExact++;
                if(isJoint){if(id)r.jointMaterialIdentityExact++;if(shader)r.jointMaterialShaderExact++;}
                var so=new SerializedObject(mat);var list=so.FindProperty("m_SavedProperties.m_TexEnvs");Need(list!=null&&list.isArray);
                var got=new Dictionary<string,SerializedProperty>();bool duplicate=false;
                r.materialSlotsObserved+=list.arraySize;
                for(int i=0;i<list.arraySize;i++){
                    var e=list.GetArrayElementAtIndex(i);var first=e.FindPropertyRelative("first");var second=e.FindPropertyRelative("second");
                    Need(first!=null&&second!=null&&first.propertyType==SerializedPropertyType.String);
                    if(got.ContainsKey(first.stringValue)){duplicate=true;r.materialSlotsDuplicate++;}else got.Add(first.stringValue,second.Copy());
                }
                var expected=new HashSet<string>(m.slots.Select(x=>x.name));
                int extra=got.Keys.Count(x=>!expected.Contains(x));r.materialSlotsExtra+=extra;
                bool all=!duplicate&&extra==0;
                foreach(var s in m.slots){
                    SerializedProperty e;if(!got.TryGetValue(s.name,out e)){r.materialSlotsMissing++;all=false;continue;}
                    var tp=e.FindPropertyRelative("m_Texture");var sc=e.FindPropertyRelative("m_Scale");var of=e.FindPropertyRelative("m_Offset");
                    bool ptr=false,uv=false;
                    if(tp!=null&&tp.propertyType==SerializedPropertyType.ObjectReference){
                        if(s.textureIndex<0){ptr=tp.objectReferenceValue==null&&tp.objectReferenceInstanceIDValue==0;if(ptr)r.materialNullExact++;}
                        else{var t=plan.textures[s.textureIndex];ptr=tp.objectReferenceValue is Texture2D&&Identity(tp.objectReferenceValue,t.guid,t.fileId);if(ptr){r.materialNonNullExact++;if(admitted.Contains(s.textureIndex))r.materialNonNullAdmittedTargetExact++;}}
                    }
                    if(sc!=null&&of!=null&&sc.propertyType==SerializedPropertyType.Vector2&&of.propertyType==SerializedPropertyType.Vector2){
                        var a=sc.vector2Value;var b=of.vector2Value;uv=Equal(a.x,s.uv[0])&&Equal(a.y,s.uv[1])&&Equal(b.x,s.uv[2])&&Equal(b.y,s.uv[3]);
                    }
                    if(isJoint){
                        if(mat.HasProperty(s.name)&&mat.shader!=null&&mat.shader.GetPropertyType(mat.shader.FindPropertyIndex(s.name))==ShaderPropertyType.Texture){
                            r.jointDeclaredTextureSlots++;
                            var tex=mat.GetTexture(s.name);bool exact=s.textureIndex<0?tex==null:Identity(tex,plan.textures[s.textureIndex].guid,plan.textures[s.textureIndex].fileId);
                            if(exact)r.jointDeclaredTextureLinksExact++;
                            var ms=mat.GetTextureScale(s.name);var mo=mat.GetTextureOffset(s.name);
                            if(Equal(ms.x,s.uv[0])&&Equal(ms.y,s.uv[1])&&Equal(mo.x,s.uv[2])&&Equal(mo.y,s.uv[3]))r.jointDeclaredUvExact++;
                        }else r.jointUndeclaredSavedTextureSlots++;
                    }
                    if(ptr)r.materialPointerExact++;if(uv)r.materialUvExact++;if(ptr&&uv)r.materialBothExact++;
                    all&=ptr&&uv&&(s.textureIndex<0||admitted.Contains(s.textureIndex));
                }
                if(all){r.materialAllSlotsExact++;if(id&&meta&&m.exportSlotsExact)r.materialAllSlotsAndIdentityExact++;if(isJoint&&id&&meta&&shader)r.jointMaterialAllSlotsExact++;}
                AssetDatabase.ForceReserializeAssets(new[]{dest},ForceReserializeAssetsOptions.ReserializeAssets);
                string snap=Path.Combine(snapshots,"material-"+m.index.ToString("D3")+".mat");
                File.Copy(Full(dest),snap,false);r.materialPostTextDocuments++;
            }catch(Exception){r.materialFailed++;}
            finally{
                if(mat!=null)Resources.UnloadAsset(mat);
                if(r.materialAttempted%8==0){EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();}
                Save(r);
            }
        }
        r.materialPacketUnchanged=MaterialPacket(plan);Need(r.materialPacketUnchanged);
    }
    public static void Run(){
        var r=new SceneReceipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")=="/github/workspace/gt-mip-import-private"&&r.unityVersion=="2021.3.45f2");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"../editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1);
            string pp=Path.Combine(Priv,"texture-join-plan.json");r.planSha=Hash(pp);var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(plan!=null&&plan.schema==1&&plan.textures!=null&&plan.textures.Length==507&&plan.textures.Sum(x=>(long)x.rawBytes)==plan.rawBytes&&plan.rawBytes==699028728&&plan.textures.Sum(x=>x.mips)==plan.mipExtents&&plan.mipExtents==5479);
            Need(plan.textures.Select((x,i)=>x.index==i&&!x.isArray&&x.depth==1&&(x.format==10||x.format==12||x.format==25)&&x.sourceUsage>=0&&x.sourceUsage<=255&&x.fileId==2800000&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")).All(x=>x)&&plan.textures.Select(x=>x.guid).Distinct().Count()==plan.textures.Length);
            Need(!AssetDatabase.IsValidFolder(Root)&&!AssetDatabase.IsValidFolder("Assets/GTNativeStaging"));
            Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeJoin"))&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeStaging")));
            r.enumExact=(int)TextureFormat.BC7==25;r.formatSupported=SystemInfo.SupportsTextureFormat(TextureFormat.BC7);Need(r.enumExact&&r.formatSupported);
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            string saved=Path.Combine(Priv,"native-saved");Directory.CreateDirectory(saved);
            r.phase="sequential_native_admission";Save(r);
            var admitted=new HashSet<int>();
            foreach(var t in plan.textures){
                string temp="Assets/GTNativeStaging/texture-"+t.index.ToString("D2")+".asset";
                string final=TexturePath(t.index);
                string staged=Path.Combine(saved,"texture-"+t.index.ToString("D2")+".asset");
                int phase=0;Texture tex=null;bool ok=false;
                r.attempted++;
                try{
                    Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(t.guid)));
                    tex=MakeTex(t,new Report());AssetDatabase.CreateAsset(tex,temp);
                    if(tex.name==t.name)r.nameAfterCreate++;
                    else{r.nameRepairAttempted++;tex.name=t.name;EditorUtility.SetDirty(tex);}
                    r.usageSetAttempted++;try{SetUsage((Texture2D)tex,t.sourceUsage);}catch(Exception){}
                    AssetDatabase.SaveAssets();if(tex.name==t.name)r.nameAfterSave++;
                    if(Usage((Texture2D)tex)==t.sourceUsage)r.usageAfterSave++;
                    string generated;long local;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out generated,out local)&&local==t.fileId);
                    File.Copy(Full(temp),staged,false);File.WriteAllText(staged+".meta",RejoinMeta(File.ReadAllText(Full(temp)+".meta"),t.guid,t.fileId));
                    Need(AssetDatabase.DeleteAsset(temp));tex=null;r.textureAssets++;phase=1;
                    File.Copy(staged,Full(final),false);File.Copy(staged+".meta",Full(final)+".meta",false);
                    AssetDatabase.ImportAsset(final,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    phase=2;tex=AssetDatabase.LoadAssetAtPath<Texture2D>(final);
                    bool loaded=tex!=null, pathExact=false, identity=false, name=false, sampler=false, payload=false;
                    if(loaded)r.loadedReadbacks++;
                    // Separate checks: name mismatch must never suppress identity, sampler or full raw mip readback.
                    try{pathExact=AssetDatabase.GUIDToAssetPath(t.guid)==final;}catch(Exception){}
                    try{identity=Identity(tex,t.guid,t.fileId);}catch(Exception){}
                    try{name=loaded&&tex.name==t.name;}catch(Exception){}
                    try{sampler=SamplerExact(tex,t);}catch(Exception){}
                    var one=new SceneReceipt();try{VerifyTexture(tex,t,one);payload=true;}catch(Exception){}
                    if(pathExact)r.guidPathReadbacks++;
                    if(identity)r.textureIdentityReadbacks++;
                    if(name)r.nameReadbacks++;
                    if(sampler)r.independentSamplerReadbacks++;
                    if(payload){r.payloadReadbacks++;r.payloadBytes+=one.textureBytes;r.payloadMipExtents+=one.mipExtents;}
                    bool usage=false;try{usage=Usage(tex as Texture2D)==t.sourceUsage;}catch(Exception){}
                    if(usage)r.usageReadbacks++;
                    Need(loaded&&pathExact&&identity&&name&&sampler&&payload);
                    r.textureReadbacks++;r.samplerReadbacks++;
                    r.textureBytes+=one.textureBytes;r.mipExtents+=one.mipExtents;ok=true;admitted.Add(t.index);
                }catch(Exception){
                    if(phase==0)r.createFailures++;else if(phase==1)r.importFailures++;else r.readbackFailures++;
                }finally{
                    if(tex!=null){if(EditorUtility.IsPersistent(tex))Resources.UnloadAsset(tex);else UnityEngine.Object.DestroyImmediate(tex);}
                    if(!ok){if(File.Exists(Full(temp)))AssetDatabase.DeleteAsset(temp);if(File.Exists(Full(final)))AssetDatabase.DeleteAsset(final);}
                    if(File.Exists(staged))File.Delete(staged);
                    if(File.Exists(staged+".meta"))File.Delete(staged+".meta");
                    Save(r);
                    if(r.attempted%16==0){EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();}
                }
            }
            Need(r.attempted==plan.textures.Length&&r.attempted==r.textureReadbacks+r.createFailures+r.importFailures+r.readbackFailures);
            Need(Hash(pp)==r.planSha&&plan.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha));
            ReadMaterials(plan,r,admitted);
            r.phase="native_mesh_explicit_draw";Save(r);PriorityNativeRendererContext.Run(r.runId);
            Need(Hash(pp)==r.planSha&&plan.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha));
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
