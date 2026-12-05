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
    [Serializable] sealed class Tex {public int index,width,height,depth,mips,format,rawBytes,filter,aniso,wrapU,wrapV,wrapW;public bool srgb,isArray;public float bias;public string rawSha,guid,name;public long fileId;}
    [Serializable] sealed class ShaderItem {public string asset,guid,sha256,metaSha256;public long fileId;}
    [Serializable] sealed class Slot {public string name;public int textureIndex,pointerType;public float[] uv;}
    [Serializable] sealed class Mat {public int index;public long fileId;public string guid,sha256,metaSha256;public Slot[] slots;public string[] valid,invalid;}
    [Serializable] sealed class MeshItem {public int index;public long fileId;public string guid,sha256,metaSha256;}
    [Serializable] sealed class LinkItem {public int meshIndex,materialIndex;}
    [Serializable] sealed class Plan {public int schema;public ShaderItem shader;public Tex[] textures;public Mat[] materials;public MeshItem[] meshes;public LinkItem[] links;}
    [Serializable] sealed class Report {public int textureCount,textureBytes,mipExtents,samplerExact;}
    [Serializable] sealed class SceneReceipt {
        public string runId,unityVersion,phase="guard",planSha;
        public bool guardVerified,vulkan,shaderIdentity,sourcePacketUnchanged;
        public int textureAssets,textureReadbacks,textureBytes,mipExtents,samplerReadbacks,textureIdentityReadbacks,materialAssets,materialIdentityReadbacks,materialShaderMatches,materialNonnullMatches,materialNullMatches,materialUvMatches,materialSerializedUnchanged,materialMetaUnchanged;
        public int sourceType2,sourceType3,canonicalType2,canonicalType3,canonicalTypeDrift,canaryExact,baselineNull,baselineWrong,baselineSerializedExact,baselineSerializedNull,baselineSerializedWrong,baselineSerializedUnavailable,repairPatchedSlots,repairMaterialAssets,repairMaterialIdentity,repairShaderMatches,repairNonnullMatches,repairNullMatches,repairUvMatches,repairMetaMatches;
        public bool canaryComplete,repairAttempted,repairInputOnlyTypeChanged;
        public int freshPathsVerified,repairInputsWritten,repairImportsObserved;public bool nativeReadbackCompleted,candidateLinked,postTextComplete;public string failureCategory="none";
        public int postTextDocuments,postTextIdentity,postTextShader,postTextMeta,postTextNonnull,postTextNull,postTextUv;
        public bool keywordProbeBefore,keywordProbeAfter,keywordRepairAttempted,keywordRepairComplete;
        public int keywordRepairEligible,keywordRepairWrites,keywordRepairDocuments,keywordRepairIdentity,keywordRepairShader,keywordRepairMeta,keywordRepairNonnull,keywordRepairNull,keywordRepairUv;
        public int meshInputsWritten,meshIdentityReadbacks,meshMetaMatches,meshTextDocuments,meshTextIdentity,meshTextMeta,linkCanaryCreated,linkCanaryReopened,linkCanaryMeshExact,linkCanaryMaterialExact,linkCanaryShaderExact,finalMaterialIdentity,finalMaterialShader,finalMaterialMeta,finalMaterialNonnull,finalMaterialNull,finalMaterialUv;
        public bool meshAdmissionComplete,linkCanaryComplete,finalMaterialComplete;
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
    static void Save(SceneReceipt r){File.WriteAllText(Path.Combine(Priv,"../native-texture-join-result.json"),JsonUtility.ToJson(r,true));}
    static string RejoinMeta(string text,string guid,long fid){
        var rx=new Regex(@"(?m)^guid: [0-9a-f]{32}\r?$");Need(rx.Matches(text).Count==1&&Regex.IsMatch(guid,@"^[0-9a-f]{32}$"));
        Need(Regex.IsMatch(text,@"(?m)^NativeFormatImporter:\s*$"));
        var m=Regex.Matches(text,@"(?m)^  mainObjectFileID: ([0-9]+)\r?$");
        Need(m.Count==1&&long.Parse(m[0].Groups[1].Value)==fid);
        return rx.Replace(text,x=>"guid: "+guid+(x.Value.EndsWith("\r")?"\r":""),1);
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
                Need(a.depth==1&&(a.format==10||a.format==12));var fmt=a.format==10?TextureFormat.DXT1:TextureFormat.DXT5;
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
    static void VerifyTexture(Texture tex,Tex a,SceneReceipt r){
        Need(tex!=null&&tex.width==a.width&&tex.height==a.height&&(int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias));
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);int cursor=0,ext=0;
        if(a.isArray){var t=tex as Texture2DArray;Need(t!=null&&t.depth==a.depth&&t.mipmapCount==a.mips&&(int)t.graphicsFormat==a.format);for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m,l);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        else{var t=tex as Texture2D;Need(t!=null&&(int)t.format==a.format&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        Need(cursor==raw.Length);r.textureReadbacks++;r.textureBytes+=cursor;r.mipExtents+=ext;r.samplerReadbacks++;
    }


    // Only explicit m_Texture PPtrs are eligible. No modification of source or other material fields.
    static readonly Regex TexturePointer=new Regex(@"(?m)^[ \t]*m_Texture:[ \t]*\{fileID: ([0-9]+), guid: ([0-9a-f]{32}), type: ([23])\}[ \t]*\r?$");
    static string Key(string guid,long fid){return guid+":"+fid;}
    static string Key(Tex t){return Key(t.guid,t.fileId);}
    static void Add(Dictionary<string,int> d,string k){int n;d.TryGetValue(k,out n);d[k]=n+1;}
    static bool SameCounts(Dictionary<string,int> a,Dictionary<string,int> b){return a.Count==b.Count&&a.All(x=>b.ContainsKey(x.Key)&&b[x.Key]==x.Value);}
    static bool SameTexture(Texture t,Tex expected){return Identity(t,expected.guid,expected.fileId);}
    static int[] Canonical(Plan plan,Shader sh,Texture[] textures,SceneReceipt r){
        var map=new Dictionary<string,int>();var expected=new HashSet<string>(plan.textures.Select(Key));
        Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTReferenceCanaries")));
        EditorSettings.serializationMode=SerializationMode.ForceText;
        try{
            foreach(var m in plan.materials){
                string path="Assets/GTReferenceCanaries/control-"+m.index.ToString("D2")+".mat";
                var mat=new Material(sh);
                foreach(var s in m.slots){
                    Need(mat.HasProperty(s.name)&&s.textureIndex>=-1&&s.textureIndex<49&&s.uv.Length==4);
                    mat.SetTexture(s.name,s.textureIndex<0?null:textures[s.textureIndex]);
                }
                AssetDatabase.CreateAsset(mat,path);AssetDatabase.SaveAssets();
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var loaded=AssetDatabase.LoadAssetAtPath<Material>(path);Need(loaded!=null&&loaded.shader==sh);
                var counts=new Dictionary<string,int>();var observed=new Dictionary<string,int>();
                foreach(var s in m.slots){
                    if(s.textureIndex<0){Need(loaded.GetTexture(s.name)==null);continue;}
                    var t=plan.textures[s.textureIndex];Need(SameTexture(loaded.GetTexture(s.name),t));r.canaryExact++;
                    Add(counts,Key(t));
                }
                foreach(Match x in TexturePointer.Matches(File.ReadAllText(Full(path)))){
                    string k=Key(x.Groups[2].Value,long.Parse(x.Groups[1].Value));int kind=int.Parse(x.Groups[3].Value);
                    Need(expected.Contains(k));Add(observed,k);
                    if(map.ContainsKey(k))Need(map[k]==kind);else map.Add(k,kind);
                }
                Need(SameCounts(counts,observed));Save(r);
            }
            Need(map.Count==49&&r.canaryExact==64);
            var types=plan.textures.Select(t=>map[Key(t)]).ToArray();
            foreach(var m in plan.materials)foreach(var s in m.slots){
                if(s.textureIndex<0){Need(s.pointerType==0);continue;}
                Need(s.pointerType==2||s.pointerType==3);
                if(s.pointerType==2)r.sourceType2++;else r.sourceType3++;
                int k=types[s.textureIndex];if(k==2)r.canonicalType2++;else r.canonicalType3++;
                if(k!=s.pointerType)r.canonicalTypeDrift++;
            }
            Need(r.sourceType2+r.sourceType3==64&&r.canonicalType2+r.canonicalType3==64);
            r.canaryComplete=true;return types;
        }finally{
            Need(AssetDatabase.DeleteAsset("Assets/GTReferenceCanaries"));
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
        }
    }
    static void ClassifySerialized(Material mat,Slot s,Tex target,SceneReceipt r){
        var so=new SerializedObject(mat);var p=so.FindProperty("m_SavedProperties.m_TexEnvs");
        if(p==null||!p.isArray){r.baselineSerializedUnavailable++;return;}
        SerializedProperty hit=null;int n=0;
        for(int i=0;i<p.arraySize;i++){
            var row=p.GetArrayElementAtIndex(i);var first=row.FindPropertyRelative("first");var second=row.FindPropertyRelative("second");
            if(first==null||first.propertyType!=SerializedPropertyType.String||first.stringValue!=s.name)continue;
            n++;hit=second==null?null:second.FindPropertyRelative("m_Texture");
        }
        if(n!=1||hit==null||hit.propertyType!=SerializedPropertyType.ObjectReference){r.baselineSerializedUnavailable++;return;}
        var value=hit.objectReferenceValue as Texture;
        if(value==null)r.baselineSerializedNull++;else if(SameTexture(value,target))r.baselineSerializedExact++;else r.baselineSerializedWrong++;
    }
    static void Candidate(Plan plan,Shader sh,int[] canonical,SceneReceipt r){
        if(r.canonicalTypeDrift==0)return; // no guessed change if editor proves no type difference
        var encoding=new UTF8Encoding(false,true);
        var targets=plan.textures.ToDictionary(Key,t=>t.index);
        var patched=new byte[plan.materials.Length][];int changes=0;
        // Validate all 16 candidate input documents before any deletion/write.
        foreach(var m in plan.materials){
            string source=Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat");
            var bytes=File.ReadAllBytes(source);Need(Hash(source)==m.sha256&&Hash(source+".meta")==m.metaSha256);
            string original=encoding.GetString(bytes);Need(encoding.GetBytes(original).SequenceEqual(bytes));
            var expected=new Dictionary<string,int>();var observed=new Dictionary<string,int>();
            foreach(var s in m.slots)if(s.textureIndex>=0)Add(expected,s.textureIndex+":"+s.pointerType);
            var b=new StringBuilder(original);
            foreach(Match x in TexturePointer.Matches(original)){
                string k=Key(x.Groups[2].Value,long.Parse(x.Groups[1].Value));Need(targets.ContainsKey(k));
                int index=targets[k],kind=int.Parse(x.Groups[3].Value);Add(observed,index+":"+kind);
                int next=canonical[index];Need(next==2||next==3);
                if(next!=kind){Need(x.Groups[3].Length==1);b[x.Groups[3].Index]=(char)('0'+next);changes++;}
            }
            Need(SameCounts(expected,observed));
            patched[m.index]=encoding.GetBytes(b.ToString());Need(patched[m.index].Length==bytes.Length);
        }
        Need(changes==r.canonicalTypeDrift&&changes>0);
        r.repairPatchedSlots=changes;r.repairInputOnlyTypeChanged=true;r.repairAttempted=true;Save(r);
        // Fresh candidate only. Prior actual receipt already established the unchanged baseline.
        r.phase="candidate_fresh_paths";Save(r);
        foreach(var m in plan.materials){
            string path=MaterialPath(m.index);
            Need(!File.Exists(Full(path))&&!File.Exists(Full(path)+".meta")&&string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid)));
            r.freshPathsVerified++;Save(r);
        }
        Need(r.freshPathsVerified==16);
        r.phase="candidate_write";Save(r);
        AssetDatabase.StartAssetEditing();
        try{
            foreach(var m in plan.materials){
                Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid)));
                string source=Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat");
                File.WriteAllBytes(Full(MaterialPath(m.index)),patched[m.index]);File.Copy(source+".meta",Full(MaterialPath(m.index))+".meta",false);
                Need(File.ReadAllBytes(Full(MaterialPath(m.index))).SequenceEqual(patched[m.index])&&Hash(Full(MaterialPath(m.index))+".meta")==m.metaSha256);
                r.repairInputsWritten++;Save(r);
            }
        }finally{r.phase="candidate_stop_editing";Save(r);AssetDatabase.StopAssetEditing();}
        Need(r.repairInputsWritten==16);
        r.phase="candidate_refresh";Save(r);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        r.phase="candidate_readback";Save(r);
        foreach(var m in plan.materials){
            string path=MaterialPath(m.index);var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(mat!=null)r.repairImportsObserved++;
            if(mat==null)continue;r.repairMaterialAssets++;
            if(Identity(mat,m.guid,m.fileId))r.repairMaterialIdentity++;
            if(mat.shader==sh)r.repairShaderMatches++;
            if(Hash(Full(path)+".meta")==m.metaSha256)r.repairMetaMatches++;
            foreach(var s in m.slots){
                if(!mat.HasProperty(s.name))continue;
                var actual=mat.GetTexture(s.name);
                if(s.textureIndex<0){if(actual==null)r.repairNullMatches++;}
                else if(SameTexture(actual,plan.textures[s.textureIndex]))r.repairNonnullMatches++;
                var scale=mat.GetTextureScale(s.name);var offset=mat.GetTextureOffset(s.name);
                if(Equal(scale.x,s.uv[0])&&Equal(scale.y,s.uv[1])&&Equal(offset.x,s.uv[2])&&Equal(offset.y,s.uv[3]))r.repairUvMatches++;
            }
            Save(r);
        }
    }


    // Serialize only the already imported candidate Material assets, never their original source packet or textures.
    static void PostText(Plan plan,Shader sh,SceneReceipt r){
        string folder=Path.Combine(Priv,"post-text");Need(!Directory.Exists(folder));Directory.CreateDirectory(folder);
        r.phase="post_text_serialize";Save(r);
        EditorSettings.serializationMode=SerializationMode.ForceText;
        string[] paths=plan.materials.Select(m=>MaterialPath(m.index)).ToArray();
        AssetDatabase.ForceReserializeAssets(paths,ForceReserializeAssetsOptions.ReserializeAssets);
        r.phase="post_text_reimport";Save(r);
        foreach(var path in paths)AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        r.phase="post_text_readback";Save(r);
        foreach(var m in plan.materials){
            string path=MaterialPath(m.index);var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            Need(mat!=null);
            if(Identity(mat,m.guid,m.fileId))r.postTextIdentity++;
            if(mat.shader==sh)r.postTextShader++;
            if(Hash(Full(path)+".meta")==m.metaSha256)r.postTextMeta++;
            foreach(var s in m.slots){
                if(!mat.HasProperty(s.name))continue;
                var actual=mat.GetTexture(s.name);
                if(s.textureIndex<0){if(actual==null)r.postTextNull++;}
                else if(SameTexture(actual,plan.textures[s.textureIndex]))r.postTextNonnull++;
                var scale=mat.GetTextureScale(s.name);var offset=mat.GetTextureOffset(s.name);
                if(Equal(scale.x,s.uv[0])&&Equal(scale.y,s.uv[1])&&Equal(offset.x,s.uv[2])&&Equal(offset.y,s.uv[3]))r.postTextUv++;
            }
            string dst=Path.Combine(folder,"material-"+m.index.ToString("D2")+".mat");
            var text=File.ReadAllText(Full(path));Need(text.StartsWith("%YAML")&&Regex.IsMatch(text,@"(?m)^--- !u!21 &2100000\r?$"));
            File.Copy(Full(path),dst,false);File.Copy(Full(path)+".meta",dst+".meta",false);
            Need(Hash(dst)==Hash(Full(path))&&Hash(dst+".meta")==Hash(Full(path)+".meta"));
            r.postTextDocuments++;Save(r);
        }
        r.postTextComplete=true;Save(r);
    }


    [Serializable] sealed class KeywordRow { public int index;public bool available;public string[] valid,invalid,enabled; }
    [Serializable] sealed class KeywordPacket { public string runId;public string[] shaderSpace;public KeywordRow[] rows; }
    static string[] ReadStrings(SerializedProperty p){
        if(p==null||!p.isArray||p.arraySize>1024)return null;
        var a=new string[p.arraySize];
        for(int i=0;i<a.Length;i++){var q=p.GetArrayElementAtIndex(i);if(q.propertyType!=SerializedPropertyType.String)return null;a[i]=q.stringValue;}
        if(a.Any(x=>!Regex.IsMatch(x??"",@"^[A-Za-z_][A-Za-z0-9_]*$"))||a.Distinct().Count()!=a.Length)return null;
        return a;
    }
    static bool SetEqual(string[] a,string[] b){return a!=null&&b!=null&&new HashSet<string>(a).SetEquals(b);}
    static KeywordPacket Keywords(Plan plan,Shader sh,SceneReceipt r,string file){
        var packet=new KeywordPacket{runId=r.runId,shaderSpace=sh.keywordSpace.keywords.Select(x=>x.name).Distinct().OrderBy(x=>x,StringComparer.Ordinal).ToArray(),rows=new KeywordRow[16]};
        foreach(var m in plan.materials){
            var mat=AssetDatabase.LoadAssetAtPath<Material>(MaterialPath(m.index));Need(Identity(mat,m.guid,m.fileId)&&mat.shader==sh);
            var so=new SerializedObject(mat);
            var v=ReadStrings(so.FindProperty("m_ValidKeywords"));var iv=ReadStrings(so.FindProperty("m_InvalidKeywords"));
            packet.rows[m.index]=new KeywordRow{index=m.index,available=v!=null&&iv!=null,valid=v,invalid=iv,enabled=mat.enabledKeywords.Select(x=>x.name).Distinct().OrderBy(x=>x,StringComparer.Ordinal).ToArray()};
        }
        File.WriteAllText(Path.Combine(Priv,file),JsonUtility.ToJson(packet,true));return packet;
    }
    static void RepairInvalidKeywords(Plan plan,Shader sh,SceneReceipt r,KeywordPacket baseline){
        // Only attempt an inactive metadata restoration when every serialized field and
        // enabled keyword set is available and the active set already matches source.
        if(baseline.rows.Any(x=>!x.available))return;
        var todo=new List<Mat>();
        foreach(var m in plan.materials){
            var row=baseline.rows[m.index];
            if(!SetEqual(row.valid,m.valid)||!SetEqual(row.enabled,m.valid))return;
            if(!SetEqual(row.invalid,m.invalid))todo.Add(m);
        }
        r.keywordRepairEligible=todo.Count;Save(r);
        if(todo.Count==0)return;
        r.keywordRepairAttempted=true;r.phase="keyword_restore_write";Save(r);
        foreach(var m in todo){
            var mat=AssetDatabase.LoadAssetAtPath<Material>(MaterialPath(m.index));var so=new SerializedObject(mat);so.Update();
            var v=so.FindProperty("m_ValidKeywords");var p=so.FindProperty("m_InvalidKeywords");
            Need(SetEqual(ReadStrings(v),m.valid)&&SetEqual(ReadStrings(p),baseline.rows[m.index].invalid));
            p.arraySize=m.invalid.Length;
            for(int i=0;i<m.invalid.Length;i++){var q=p.GetArrayElementAtIndex(i);Need(q.propertyType==SerializedPropertyType.String);q.stringValue=m.invalid[i];}
            Need(so.ApplyModifiedPropertiesWithoutUndo());EditorUtility.SetDirty(mat);r.keywordRepairWrites++;Save(r);
        }
        r.phase="keyword_restore_serialize";Save(r);
        AssetDatabase.SaveAssets();
        string[] paths=plan.materials.Select(m=>MaterialPath(m.index)).ToArray();
        AssetDatabase.ForceReserializeAssets(paths,ForceReserializeAssetsOptions.ReserializeAssets);
        r.phase="keyword_restore_reimport";Save(r);
        foreach(var path in paths)AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        Keywords(plan,sh,r,"keyword-repair-state.json");
        string folder=Path.Combine(Priv,"keyword-repair-text");Need(!Directory.Exists(folder));Directory.CreateDirectory(folder);
        r.phase="keyword_restore_readback";Save(r);
        foreach(var m in plan.materials){
            string path=MaterialPath(m.index);var mat=AssetDatabase.LoadAssetAtPath<Material>(path);Need(mat!=null);
            if(Identity(mat,m.guid,m.fileId))r.keywordRepairIdentity++;
            if(mat.shader==sh)r.keywordRepairShader++;
            if(Hash(Full(path)+".meta")==m.metaSha256)r.keywordRepairMeta++;
            foreach(var s in m.slots){
                if(!mat.HasProperty(s.name))continue;
                var actual=mat.GetTexture(s.name);
                if(s.textureIndex<0){if(actual==null)r.keywordRepairNull++;}
                else if(SameTexture(actual,plan.textures[s.textureIndex]))r.keywordRepairNonnull++;
                var scale=mat.GetTextureScale(s.name);var offset=mat.GetTextureOffset(s.name);
                if(Equal(scale.x,s.uv[0])&&Equal(scale.y,s.uv[1])&&Equal(offset.x,s.uv[2])&&Equal(offset.y,s.uv[3]))r.keywordRepairUv++;
            }
            string dst=Path.Combine(folder,"material-"+m.index.ToString("D2")+".mat");
            Need(File.ReadAllText(Full(path)).StartsWith("%YAML"));File.Copy(Full(path),dst,false);File.Copy(Full(path)+".meta",dst+".meta",false);
            Need(Hash(dst)==Hash(Full(path))&&Hash(dst+".meta")==Hash(Full(path)+".meta"));r.keywordRepairDocuments++;Save(r);
        }
        r.keywordRepairComplete=true;Save(r);
    }


    static string MeshPath(int index){return Root+"/mesh-"+index.ToString("D3")+".asset";}
    static string MeshInput(MeshItem m){return Path.Combine(Priv,"mesh-"+m.index.ToString("D3")+".asset");}
    static bool MeshInputsUnchanged(Plan plan){return plan.meshes.All(m=>Hash(MeshInput(m))==m.sha256&&Hash(MeshInput(m)+".meta")==m.metaSha256);}
    static void ImportMeshes(Plan plan,Shader sh,SceneReceipt r){
        Need(plan.meshes!=null&&plan.meshes.Length==130&&plan.links!=null&&plan.links.Length==630);
        Need(plan.meshes.Select((m,i)=>m.index==i&&m.fileId!=0&&Regex.IsMatch(m.guid,@"^[0-9a-f]{32}$")).All(x=>x));
        Need(plan.meshes.Select(m=>m.guid).Concat(plan.textures.Select(t=>t.guid)).Concat(plan.materials.Select(m=>m.guid)).Append(plan.shader.guid).Distinct().Count()==196);
        Need(plan.links.All(x=>x.meshIndex>=0&&x.meshIndex<130&&x.materialIndex>=0&&x.materialIndex<16));
        Need(plan.links.Select(x=>x.meshIndex+":"+x.materialIndex).Distinct().Count()==130&&plan.links.Select(x=>x.meshIndex).Distinct().Count()==130&&plan.links.Select(x=>x.materialIndex).Distinct().Count()==16);
        Need(MeshInputsUnchanged(plan));r.phase="mesh_stage";Save(r);
        EditorSettings.serializationMode=SerializationMode.ForceText;
        AssetDatabase.StartAssetEditing();
        try{
            foreach(var m in plan.meshes){
                string path=MeshPath(m.index),src=MeshInput(m);
                Need(!File.Exists(Full(path))&&!File.Exists(Full(path)+".meta")&&string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid)));
                File.Copy(src,Full(path),false);File.Copy(src+".meta",Full(path)+".meta",false);
                Need(Hash(Full(path))==m.sha256&&Hash(Full(path)+".meta")==m.metaSha256);
                r.meshInputsWritten++;Save(r);
            }
        }finally{AssetDatabase.StopAssetEditing();}
        r.phase="mesh_import";Save(r);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        foreach(var m in plan.meshes){
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(MeshPath(m.index));if(Identity(mesh,m.guid,m.fileId))r.meshIdentityReadbacks++;
            if(Hash(Full(MeshPath(m.index))+".meta")==m.metaSha256)r.meshMetaMatches++;
        }
        Need(r.meshInputsWritten==130&&r.meshIdentityReadbacks==130&&r.meshMetaMatches==130);
        r.phase="mesh_serialize";Save(r);
        string[] paths=plan.meshes.Select(m=>MeshPath(m.index)).ToArray();
        AssetDatabase.ForceReserializeAssets(paths,ForceReserializeAssetsOptions.ReserializeAssets);
        foreach(var path in paths)AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        string dir=Path.Combine(Priv,"mesh-post-text");Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
        r.phase="mesh_readback";Save(r);
        var meshes=new Mesh[130];
        foreach(var m in plan.meshes){
            string path=MeshPath(m.index);var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(Identity(mesh,m.guid,m.fileId))r.meshTextIdentity++;
            if(Hash(Full(path)+".meta")==m.metaSha256)r.meshTextMeta++;
            string dst=Path.Combine(dir,"mesh-"+m.index.ToString("D3")+".asset");
            Need(File.ReadAllText(Full(path)).StartsWith("%YAML"));File.Copy(Full(path),dst,false);File.Copy(Full(path)+".meta",dst+".meta",false);
            Need(Hash(dst)==Hash(Full(path))&&Hash(dst+".meta")==Hash(Full(path)+".meta"));
            meshes[m.index]=mesh;r.meshTextDocuments++;Save(r);
        }
        Need(r.meshTextDocuments==130&&r.meshTextIdentity==130&&r.meshTextMeta==130&&MeshInputsUnchanged(plan));
        r.meshAdmissionComplete=true;Save(r);
        // Authored inactive graph canary, not a source scene or source renderer identity.
        var materials=plan.materials.Select(m=>AssetDatabase.LoadAssetAtPath<Material>(MaterialPath(m.index))).ToArray();
        for(int i=0;i<materials.Length;i++)Need(Identity(materials[i],plan.materials[i].guid,plan.materials[i].fileId)&&materials[i].shader==sh);
        r.phase="link_canary_save";Save(r);
        const string prefab=Root+"/reference-canary.prefab";
        Need(!File.Exists(Full(prefab))&&!File.Exists(Full(prefab)+".meta"));
        var root=new GameObject("GT reference canary");root.SetActive(false);
        try{
            for(int i=0;i<plan.links.Length;i++){
                var row=plan.links[i];var go=new GameObject("slot-"+i.ToString("D3"));go.transform.SetParent(root.transform,false);
                go.AddComponent<MeshFilter>().sharedMesh=meshes[row.meshIndex];
                var mr=go.AddComponent<MeshRenderer>();mr.enabled=false;mr.sharedMaterials=new[]{materials[row.materialIndex]};
                r.linkCanaryCreated++;
            }
            bool ok;var saved=PrefabUtility.SaveAsPrefabAsset(root,prefab,out ok);Need(ok&&saved!=null);
        }finally{UnityEngine.Object.DestroyImmediate(root);}
        AssetDatabase.ImportAsset(prefab,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        r.phase="link_canary_reopen";Save(r);
        var loaded=PrefabUtility.LoadPrefabContents(prefab);
        Need(loaded!=null);
        try{
            Need(!loaded.activeSelf&&loaded.transform.childCount==630);
            for(int i=0;i<plan.links.Length;i++){
                var node=loaded.transform.GetChild(i);var row=plan.links[i];Need(node.name=="slot-"+i.ToString("D3"));
                var mf=node.GetComponent<MeshFilter>();var mr=node.GetComponent<MeshRenderer>();
                Need(mf!=null&&mr!=null&&!mr.enabled&&mr.sharedMaterials.Length==1);
                var mi=plan.meshes[row.meshIndex];var mat=plan.materials[row.materialIndex];
                if(Identity(mf.sharedMesh,mi.guid,mi.fileId))r.linkCanaryMeshExact++;
                if(Identity(mr.sharedMaterials[0],mat.guid,mat.fileId))r.linkCanaryMaterialExact++;
                if(mr.sharedMaterials[0]!=null&&mr.sharedMaterials[0].shader==sh)r.linkCanaryShaderExact++;
                r.linkCanaryReopened++;
            }
        }finally{PrefabUtility.UnloadPrefabContents(loaded);}
        Need(r.linkCanaryCreated==630&&r.linkCanaryReopened==630&&r.linkCanaryMeshExact==630&&r.linkCanaryMaterialExact==630&&r.linkCanaryShaderExact==630);
        r.linkCanaryComplete=true;Save(r);
        // Recheck all live materials and snapshot actual on-disk text after mesh/prefab import.
        r.phase="mesh_final_materials";Save(r);
        string final=Path.Combine(Priv,"mesh-final-materials");Need(!Directory.Exists(final));Directory.CreateDirectory(final);
        foreach(var m in plan.materials){
            string path=MaterialPath(m.index);var mat=AssetDatabase.LoadAssetAtPath<Material>(path);Need(mat!=null);
            if(Identity(mat,m.guid,m.fileId))r.finalMaterialIdentity++;
            if(mat.shader==sh)r.finalMaterialShader++;
            if(Hash(Full(path)+".meta")==m.metaSha256)r.finalMaterialMeta++;
            foreach(var s in m.slots){
                if(!mat.HasProperty(s.name))continue;
                var actual=mat.GetTexture(s.name);
                if(s.textureIndex<0){if(actual==null)r.finalMaterialNull++;}
                else if(SameTexture(actual,plan.textures[s.textureIndex]))r.finalMaterialNonnull++;
                var scale=mat.GetTextureScale(s.name);var offset=mat.GetTextureOffset(s.name);
                if(Equal(scale.x,s.uv[0])&&Equal(scale.y,s.uv[1])&&Equal(offset.x,s.uv[2])&&Equal(offset.y,s.uv[3]))r.finalMaterialUv++;
            }
            string dst=Path.Combine(final,"material-"+m.index.ToString("D2")+".mat");
            Need(File.ReadAllText(Full(path)).StartsWith("%YAML"));File.Copy(Full(path),dst,false);File.Copy(Full(path)+".meta",dst+".meta",false);
            Need(Hash(dst)==Hash(Full(path))&&Hash(dst+".meta")==Hash(Full(path)+".meta"));
        }
        Keywords(plan,sh,r,"mesh-final-keywords.json");
        r.finalMaterialComplete=true;Save(r);
    }

    public static void Run(){
        var r=new SceneReceipt{unityVersion=Application.unityVersion};Plan plan=null;int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")=="/github/workspace/gt-mip-import-private"&&r.unityVersion=="2021.3.45f2");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"../editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1);
            string pp=Path.Combine(Priv,"texture-join-plan.json");r.planSha=Hash(pp);plan=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(plan!=null&&plan.schema==1&&plan.textures.Length==49&&plan.materials.Length==16&&plan.textures.Count(x=>x.isArray)==1&&plan.textures.Sum(x=>(long)x.rawBytes)==128102208&&plan.textures.Sum(x=>x.mips*x.depth)==566&&plan.materials.Sum(x=>x.slots.Length)==96);
            Need(plan.textures.Select((x,i)=>x.index==i&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")&&x.fileId==(x.isArray?18700000:2800000)).All(x=>x)&&plan.materials.Select((x,i)=>x.index==i&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")&&x.fileId==2100000).All(x=>x));
            Need(plan.textures.Select(x=>x.guid).Concat(plan.materials.Select(x=>x.guid)).Append(plan.shader.guid).Distinct().Count()==66);
            r.phase="shader";Save(r);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>(plan.shader.asset);
            r.shaderIdentity=Identity(sh,plan.shader.guid,plan.shader.fileId)&&Hash(Full(plan.shader.asset))==plan.shader.sha256&&Hash(Full(plan.shader.asset)+".meta")==plan.shader.metaSha256&&!ShaderUtil.ShaderHasError(sh);
            Need(r.shaderIdentity);
            Need(!AssetDatabase.IsValidFolder(Root)&&!AssetDatabase.IsValidFolder("Assets/GTNativeStaging"));
            Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeJoin"))&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeStaging")));
            string saved=Path.Combine(Priv,"native-saved");Need(!Directory.Exists(saved));Directory.CreateDirectory(saved);
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            r.phase="create_native";Save(r);
            var upload=new Report();
            foreach(var t in plan.textures){
                Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(t.guid)));
                string temp="Assets/GTNativeStaging/texture-"+t.index.ToString("D2")+".asset";var tex=MakeTex(t,upload);
                AssetDatabase.CreateAsset(tex,temp);AssetDatabase.SaveAssets();
                string generated;long local;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out generated,out local)&&local==t.fileId);
                string target=Path.Combine(saved,"texture-"+t.index.ToString("D2")+".asset");
                File.Copy(Full(temp),target,false);
                File.WriteAllText(target+".meta",RejoinMeta(File.ReadAllText(Full(temp)+".meta"),t.guid,t.fileId));
                Need(AssetDatabase.DeleteAsset(temp));r.textureAssets++;Save(r);
            }
            Need(AssetDatabase.DeleteAsset("Assets/GTNativeStaging"));
            r.phase="rejoin_identity";Save(r);
            AssetDatabase.StartAssetEditing();
            try{
                foreach(var t in plan.textures){
                    string final=Full(TexturePath(t.index)),source=Path.Combine(saved,"texture-"+t.index.ToString("D2")+".asset");
                    File.Copy(source,final,false);File.Copy(source+".meta",final+".meta",false);
                }
            }finally{AssetDatabase.StopAssetEditing();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            r.phase="readback";Save(r);var textures=new Texture[49];
            foreach(var t in plan.textures){
                var tex=AssetDatabase.LoadAssetAtPath<Texture>(TexturePath(t.index));
                Need(Identity(tex,t.guid,t.fileId));r.textureIdentityReadbacks++;
                VerifyTexture(tex,t,r);textures[t.index]=tex;Save(r);
            }
            Need(r.textureReadbacks==49&&r.textureBytes==128102208&&r.mipExtents==566&&r.samplerReadbacks==49);
            r.nativeReadbackCompleted=true;Save(r);
            r.phase="reference_canary";Save(r);
            int[] canonical=Canonical(plan,sh,textures,r);
            r.phase="candidate";Save(r);
            Need(r.canaryComplete&&r.sourceType3==64&&r.canonicalType2==64&&r.canonicalTypeDrift==64);
            Candidate(plan,sh,canonical,r);
            Need(r.repairMaterialAssets==16&&r.repairMaterialIdentity==16&&r.repairShaderMatches==16&&r.repairMetaMatches==16&&r.repairNonnullMatches==64&&r.repairNullMatches==32&&r.repairUvMatches==96);
            r.candidateLinked=true;Save(r);
            Need(plan.materials.All(m=>m.valid!=null&&m.valid.Length==0&&m.invalid!=null)&&plan.materials.Sum(m=>m.invalid.Length)==16);
            Keywords(plan,sh,r,"keyword-before-text.json");r.keywordProbeBefore=true;Save(r);
            PostText(plan,sh,r);
            var after=Keywords(plan,sh,r,"keyword-after-text.json");r.keywordProbeAfter=true;Save(r);
            RepairInvalidKeywords(plan,sh,r,after);
            Need(r.keywordRepairComplete&&r.keywordRepairDocuments==16);
            ImportMeshes(plan,sh,r);
            r.sourcePacketUnchanged=MeshInputsUnchanged(plan)&&Hash(pp)==r.planSha&&plan.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha)&&plan.materials.All(m=>Hash(Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat"))==m.sha256&&Hash(Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat.meta"))==m.metaSha256);
            Need(r.sourcePacketUnchanged&&Hash(Full(plan.shader.asset))==plan.shader.sha256&&Hash(Full(plan.shader.asset)+".meta")==plan.shader.metaSha256);
            Need(r.repairMaterialAssets==16&&r.repairMaterialIdentity==16&&r.repairShaderMatches==16&&r.repairMetaMatches==16&&r.repairNonnullMatches==64&&r.repairNullMatches==32&&r.repairUvMatches==96);
            Need(r.postTextComplete&&r.postTextDocuments==16);
            r.phase="complete";rc=0;
        }catch(Exception ex){r.failureCategory=ex is IOException?"io":ex is UnauthorizedAccessException?"access":ex is InvalidOperationException?"contract":ex is ArgumentException?"argument":"other";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
