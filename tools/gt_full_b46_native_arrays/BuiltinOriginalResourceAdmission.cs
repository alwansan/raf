// Private exact same-export builtin pointer resolution and metadata, not program equivalence.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private/builtin-resource-private";
    const string Asset="Assets/GTBuiltinReferenceWitness.asset";
    [Serializable] sealed class Prop {public string name,textureDefault;public int kind,flags,textureDimension;public long[] defaults;}
    [Serializable] sealed class Value {public string name;public long[] values;}
    [Serializable] sealed class Slot {public string name;public long[] uv;}
    [Serializable] sealed class ShaderRow {public string guid,name;public long fileId;public int[] passCounts;public Prop[] properties;}
    [Serializable] sealed class MaterialRow {
        public string guid,name,shaderGuid;public long fileId,shaderFileId;public int queue;
        public bool shaderKnown;public Value[] colors,floats,ints;public string[] valid,invalid;public Slot[] slots;
    }
    [Serializable] sealed class Plan {public int schema;public MaterialRow[] materials;public ShaderRow[] shaders;}
    [Serializable] sealed class FieldDiff {public bool readable;public int source,actual,exact,missing,extra,drift,unreadable,nonnull,uvDrift;}
    [Serializable] sealed class EffectiveFloat {
        public bool observed;public int expected,identityUnproved,propertyAbsent,typeMismatch,exact,drift,unreadable,defaultExact,defaultDrift,defaultUnreadable;
    }
    [Serializable] sealed class ExtraTexenv {
        public bool observed;public int expected,nullPointer,nonnullPointer,unreadable,neutralUv,nonneutralUv,uvUnreadable;
    }
    [Serializable] sealed class MaterialResult {
        public int index;public bool resolved,identity,nameExact,shaderKnown,shaderIdentity,queueExact,savedColorsExact,savedFloatsExact,savedIntsExact,savedTexenvExact,savedKeywordsExact,exception;
        public FieldDiff colorDiff=new FieldDiff(),floatDiff=new FieldDiff(),intDiff=new FieldDiff(),textureDiff=new FieldDiff();
        public EffectiveFloat missingFloatEffective=new EffectiveFloat();
        public ExtraTexenv extraTexenv=new ExtraTexenv();
    }
    [Serializable] sealed class PassDescriptor {public string name,lightMode;public bool hasLightMode;}
    [Serializable] sealed class SubshaderDescriptors {public PassDescriptor[] rows;}
    [Serializable] sealed class ShaderResult {
        public int index,activePassCount=-1;public bool resolved,identity,nameExact,supported,noErrors,topologyExact,propertyNamesTypesExact,propertyFlagsExact,propertyDefaultsExact,exception,topologyRead,topologyException;
        public int[] actualPassCounts=new int[0];
        public bool passDescriptorRead,passDescriptorException;
        public SubshaderDescriptors[] actualPassDescriptors=new SubshaderDescriptors[0];
    }
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard",planSha;
        public bool guardVerified,vulkan,referenceAssetReopened,serializedPointersExact,settingsRestored;
        public List<MaterialResult> materials=new List<MaterialResult>();
        public List<ShaderResult> shaders=new List<ShaderResult>();
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("GT_builtin_resource_guard");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string path){using(var s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();}
    static string Full(string path){Need(path.StartsWith("Assets/"));return Path.Combine(Application.dataPath,path.Substring(7));}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"../builtin-resource-result.json"),JsonUtility.ToJson(r,true));}
    static bool Identity(UnityEngine.Object o,string g,long id){string a;long b;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out a,out b)&&a==g&&b==id;}
    static bool Guid(string g){return g=="0000000000000000e000000000000000"||g=="0000000000000000f000000000000000";}
    static string Pointer(string g,long id){Need(Guid(g)&&id!=0);return "{fileID: "+id.ToString(System.Globalization.CultureInfo.InvariantCulture)+", guid: "+g+", type: 0}";}
    static long Bits(float x){return BitConverter.ToUInt32(BitConverter.GetBytes(x),0);}
    static bool Same(long[] expect,params float[] actual){return expect!=null&&expect.Length==actual.Length&&expect.SequenceEqual(actual.Select(Bits));}
    static string Patch(string text,string field,string[] pointers){
        var rx=new Regex(@"(?m)^  "+field+@":\r?\n(?:(?:  |    )- \{fileID: 0\}\r?\n)+");
        var hits=rx.Matches(text);Need(hits.Count==1);
        var m=hits[0];Need(Regex.Matches(m.Value,@"\{fileID: 0\}").Count==pointers.Length);
        int i=0;var value=Regex.Replace(m.Value,@"\{fileID: 0\}",x=>pointers[i++]);
        Need(i==pointers.Length);return text.Substring(0,m.Index)+value+text.Substring(m.Index+m.Length);
    }
    static bool ExactPointers(string text,string field,string[] pointers){
        var rx=new Regex(@"(?m)^  "+field+@":\r?\n(?:(?:  |    )- \{[^\r\n]*\}\r?\n)+");
        var m=rx.Matches(text);return m.Count==1&&Regex.Matches(m[0].Value,@"\{[^\r\n]*\}").Cast<Match>().Select(x=>x.Value).SequenceEqual(pointers);
    }
    static Dictionary<string,SerializedProperty> Saved(SerializedObject obj,string name){
        var p=obj.FindProperty("m_SavedProperties."+name);Need(p!=null&&p.isArray&&p.arraySize<=4096);
        var result=new Dictionary<string,SerializedProperty>(StringComparer.Ordinal);
        for(int i=0;i<p.arraySize;i++){
            var a=p.GetArrayElementAtIndex(i);var k=a.FindPropertyRelative("first");var v=a.FindPropertyRelative("second");
            Need(k!=null&&k.propertyType==SerializedPropertyType.String&&v!=null&&!result.ContainsKey(k.stringValue));result.Add(k.stringValue,v.Copy());
        }
        return result;
    }
    static bool Exact(FieldDiff q){return q.readable&&q.source==q.actual&&q.exact==q.source;}
    static FieldDiff Values(SerializedObject o,string field,Value[] want){
        var q=new FieldDiff{source=want==null?0:want.Length};
        try{
            var got=Saved(o,field);
            Need(want!=null&&want.Select(x=>x.name).Distinct().Count()==want.Length);
            q.actual=got.Count;q.extra=got.Keys.Except(want.Select(x=>x.name)).Count();
            foreach(var v in want){
                SerializedProperty x;if(!got.TryGetValue(v.name,out x)){q.missing++;continue;}
                try{
                    bool equal;
                    if(field=="m_Colors"){
                        if(x.propertyType==SerializedPropertyType.Color){var p=x.colorValue;equal=Same(v.values,p.r,p.g,p.b,p.a);}
                        else if(x.propertyType==SerializedPropertyType.Vector4){var p=x.vector4Value;equal=Same(v.values,p.x,p.y,p.z,p.w);}
                        else {q.unreadable++;continue;}
                    }else if(field=="m_Floats"){
                        if(x.propertyType!=SerializedPropertyType.Float){q.unreadable++;continue;}
                        equal=Same(v.values,x.floatValue);
                    }else{
                        if(x.propertyType!=SerializedPropertyType.Integer||v.values==null||v.values.Length!=1){q.unreadable++;continue;}
                        equal=v.values[0]==x.intValue;
                    }
                    if(equal)q.exact++;else q.drift++;
                }catch(Exception){q.unreadable++;}
            }
            q.readable=true;
        }catch(Exception){}
        return q;
    }
    static FieldDiff Texenv(SerializedObject o,Slot[] want){
        var q=new FieldDiff{source=want==null?0:want.Length};
        try{
            var got=Saved(o,"m_TexEnvs");
            Need(want!=null&&want.Select(x=>x.name).Distinct().Count()==want.Length);
            q.actual=got.Count;q.extra=got.Keys.Except(want.Select(x=>x.name)).Count();
            foreach(var v in want){
                SerializedProperty x;if(!got.TryGetValue(v.name,out x)){q.missing++;continue;}
                try{
                    var t=x.FindPropertyRelative("m_Texture");var s=x.FindPropertyRelative("m_Scale");var f=x.FindPropertyRelative("m_Offset");
                    if(t==null||s==null||f==null||t.propertyType!=SerializedPropertyType.ObjectReference||s.propertyType!=SerializedPropertyType.Vector2||f.propertyType!=SerializedPropertyType.Vector2){q.unreadable++;continue;}
                    bool ptr=t.objectReferenceValue==null&&t.objectReferenceInstanceIDValue==0;
                    var u=s.vector2Value;var w=f.vector2Value;bool uv=Same(v.uv,u.x,u.y,w.x,w.y);
                    if(!ptr)q.nonnull++;if(!uv)q.uvDrift++;
                    if(ptr&&uv)q.exact++;else q.drift++;
                }catch(Exception){q.unreadable++;}
            }
            q.readable=true;
        }catch(Exception){}
        return q;
    }
    static bool Keywords(SerializedObject o,string field,string[] want){
        var p=o.FindProperty(field);if(p==null||!p.isArray||want==null||p.arraySize!=want.Length)return false;
        var v=new List<string>();
        for(int i=0;i<p.arraySize;i++){var a=p.GetArrayElementAtIndex(i);if(a.propertyType!=SerializedPropertyType.String)return false;v.Add(a.stringValue);}
        return v.Distinct().Count()==v.Count&&new HashSet<string>(v).SetEquals(want);
    }
    static EffectiveFloat MissingFloatEffective(Material m,SerializedObject so,MaterialRow p,MaterialResult r){
        var q=new EffectiveFloat{expected=r.floatDiff.missing};
        if(!r.floatDiff.readable)return q;
        try{
            var got=Saved(so,"m_Floats");var missing=p.floats.Where(x=>!got.ContainsKey(x.name)).ToArray();
            Need(missing.Length==q.expected);
            foreach(var v in missing){
                if(!r.shaderIdentity||m.shader==null){q.identityUnproved++;continue;}
                try{
                    int idx=m.shader.FindPropertyIndex(v.name);
                    if(idx<0||!m.HasProperty(v.name)){q.propertyAbsent++;continue;}
                    var kind=m.shader.GetPropertyType(idx);
                    if(kind!=ShaderPropertyType.Float&&kind!=ShaderPropertyType.Range){q.typeMismatch++;continue;}
                    if(Same(v.values,m.GetFloat(v.name)))q.exact++;else q.drift++;
                }catch(Exception){q.unreadable++;continue;}
                try{
                    int idx=m.shader.FindPropertyIndex(v.name);
                    if(Same(v.values,m.shader.GetPropertyDefaultFloatValue(idx)))q.defaultExact++;else q.defaultDrift++;
                }catch(Exception){q.defaultUnreadable++;}
            }
            q.observed=true;
        }catch(Exception){}
        return q;
    }
    static ExtraTexenv ExtraTextureEntries(SerializedObject so,MaterialRow p,MaterialResult r){
        var q=new ExtraTexenv{expected=r.textureDiff.extra};
        if(!r.textureDiff.readable)return q;
        try{
            var got=Saved(so,"m_TexEnvs");var names=new HashSet<string>(p.slots.Select(x=>x.name),StringComparer.Ordinal);
            var extra=got.Where(x=>!names.Contains(x.Key)).ToArray();Need(extra.Length==q.expected);
            foreach(var entry in extra){
                try{
                    var t=entry.Value.FindPropertyRelative("m_Texture");Need(t!=null&&t.propertyType==SerializedPropertyType.ObjectReference);
                    if(t.objectReferenceValue==null&&t.objectReferenceInstanceIDValue==0)q.nullPointer++;else q.nonnullPointer++;
                }catch(Exception){q.unreadable++;}
                try{
                    var s=entry.Value.FindPropertyRelative("m_Scale");var f=entry.Value.FindPropertyRelative("m_Offset");
                    Need(s!=null&&f!=null&&s.propertyType==SerializedPropertyType.Vector2&&f.propertyType==SerializedPropertyType.Vector2);
                    var u=s.vector2Value;var v=f.vector2Value;
                    if(Bits(u.x)==Bits(1f)&&Bits(u.y)==Bits(1f)&&Bits(v.x)==Bits(0f)&&Bits(v.y)==Bits(0f))q.neutralUv++;else q.nonneutralUv++;
                }catch(Exception){q.uvUnreadable++;}
            }
            q.observed=true;
        }catch(Exception){}
        return q;
    }
    static void ObserveMaterial(Material m,MaterialRow p,MaterialResult q){
        q.colorDiff.source=p.colors.Length;q.floatDiff.source=p.floats.Length;q.intDiff.source=p.ints.Length;q.textureDiff.source=p.slots.Length;
        q.resolved=m!=null;q.shaderKnown=p.shaderKnown;if(!q.resolved)return;
        q.identity=Identity(m,p.guid,p.fileId);q.nameExact=m.name==p.name;q.shaderIdentity=p.shaderKnown&&Identity(m.shader,p.shaderGuid,p.shaderFileId);
        var so=new SerializedObject(m);var queue=so.FindProperty("m_CustomRenderQueue");q.queueExact=queue!=null&&queue.propertyType==SerializedPropertyType.Integer&&queue.intValue==p.queue;
        // Observe independently so an unsupported field does not erase other evidence.
        q.colorDiff=Values(so,"m_Colors",p.colors);q.savedColorsExact=Exact(q.colorDiff);
        q.floatDiff=Values(so,"m_Floats",p.floats);q.savedFloatsExact=Exact(q.floatDiff);
        q.intDiff=Values(so,"m_Ints",p.ints);q.savedIntsExact=Exact(q.intDiff);
        q.textureDiff=Texenv(so,p.slots);q.savedTexenvExact=Exact(q.textureDiff);
        q.missingFloatEffective=MissingFloatEffective(m,so,p,q);
        q.extraTexenv=ExtraTextureEntries(so,p,q);
        try{q.savedKeywordsExact=Keywords(so,"m_ValidKeywords",p.valid)&&Keywords(so,"m_InvalidKeywords",p.invalid);}catch(Exception){}
    }
    static void ObserveShader(Shader s,ShaderRow p,ShaderResult q){
        q.resolved=s!=null;if(!q.resolved)return;
        q.identity=Identity(s,p.guid,p.fileId);q.nameExact=s.name==p.name;q.supported=s.isSupported;q.noErrors=!ShaderUtil.ShaderHasError(s);
        try{
            var data=ShaderUtil.GetShaderData(s);Need(data!=null&&data.SerializedSubshaderCount>=0&&data.SerializedSubshaderCount<=128);
            var counts=Enumerable.Range(0,data.SerializedSubshaderCount).Select(i=>data.GetSerializedSubshader(i).PassCount).ToArray();
            Need(counts.All(x=>x>=0&&x<=4096));q.actualPassCounts=counts;q.topologyRead=true;q.topologyExact=counts.SequenceEqual(p.passCounts);
        }catch(Exception){q.topologyException=true;}
        try{q.activePassCount=s.passCount;}catch(Exception){}
        if(q.topologyRead)try{
            var data=ShaderUtil.GetShaderData(s);Need(data!=null&&data.SerializedSubshaderCount==q.actualPassCounts.Length);
            var subs=new List<SubshaderDescriptors>();
            for(int i=0;i<q.actualPassCounts.Length;i++){
                var sub=data.GetSerializedSubshader(i);Need(sub!=null&&sub.PassCount==q.actualPassCounts[i]);
                var passes=new List<PassDescriptor>();
                for(int j=0;j<sub.PassCount;j++){
                    var pass=sub.GetPass(j);Need(pass!=null);
                    string name=pass.Name;var tag=pass.FindTagValue(new ShaderTagId("LightMode"));
                    bool has=tag!=ShaderTagId.none;string mode=has?tag.name:"";
                    Need(name!=null&&name.Length<=1024&&mode!=null&&mode.Length<=1024);
                    passes.Add(new PassDescriptor{name=name,hasLightMode=has,lightMode=mode});
                }
                subs.Add(new SubshaderDescriptors{rows=passes.ToArray()});
            }
            q.actualPassDescriptors=subs.ToArray();q.passDescriptorRead=true;
        }catch(Exception){q.passDescriptorException=true;}
        var by=new Dictionary<string,int>(StringComparer.Ordinal);
        for(int i=0;i<s.GetPropertyCount();i++)by.Add(s.GetPropertyName(i),i);
        q.propertyNamesTypesExact=by.Count==p.properties.Length&&p.properties.All(x=>by.ContainsKey(x.name)&&(int)s.GetPropertyType(by[x.name])==x.kind);
        q.propertyFlagsExact=q.propertyNamesTypesExact&&p.properties.All(x=>(int)s.GetPropertyFlags(by[x.name])==x.flags);
        if(q.propertyNamesTypesExact){
            bool equal=true;
            foreach(var x in p.properties){
                int i=by[x.name];bool v=false;
                if(x.kind==0||x.kind==1){var a=s.GetPropertyDefaultVectorValue(i);v=Same(x.defaults,a.x,a.y,a.z,a.w);}
                else if(x.kind==2)v=x.defaults.Length==4&&Bits(s.GetPropertyDefaultFloatValue(i))==x.defaults[0];
                else if(x.kind==3){var a=s.GetPropertyRangeLimits(i);v=x.defaults.Length==4&&Bits(s.GetPropertyDefaultFloatValue(i))==x.defaults[0]&&Bits(a.x)==x.defaults[1]&&Bits(a.y)==x.defaults[2];}
                else if(x.kind==4)v=(int)s.GetPropertyTextureDimension(i)==x.textureDimension&&s.GetPropertyTextureDefaultName(i)==x.textureDefault;
                equal&=v;
            }q.propertyDefaultsExact=equal;
        }
    }
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};var old=EditorSettings.serializationMode;int rc=2;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")=="/github/workspace/gt-mip-import-private"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&r.unityVersion=="2021.3.45f2"&&File.ReadAllText(Path.Combine(Priv,"../editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan);
            string pp=Path.Combine(Priv,"builtin-plan.json");r.planSha=Hash(pp);var p=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(p!=null&&p.schema==1&&p.materials.Length==2&&p.shaders.Length==3&&p.materials.All(x=>Guid(x.guid)&&x.fileId!=0)&&p.shaders.All(x=>Guid(x.guid)&&x.fileId!=0));
            var mp=p.materials.Select(x=>Pointer(x.guid,x.fileId)).ToArray();var sp=p.shaders.Select(x=>Pointer(x.guid,x.fileId)).ToArray();
            Need(mp.Concat(sp).Distinct().Count()==5&&!File.Exists(Full(Asset)));
            r.phase="authored_reference_asset";Save(r);EditorSettings.serializationMode=SerializationMode.ForceText;
            var obj=ScriptableObject.CreateInstance<GTBuiltinReferences>();obj.materials=new Material[2];obj.shaders=new Shader[3];
            AssetDatabase.CreateAsset(obj,Asset);AssetDatabase.SaveAssets();AssetDatabase.ForceReserializeAssets(new[]{Asset},ForceReserializeAssetsOptions.ReserializeAssets);
            string baseline=File.ReadAllText(Full(Asset));Need(baseline.StartsWith("%YAML"));string text=Patch(Patch(baseline,"materials",mp),"shaders",sp);
            Need(ExactPointers(text,"materials",mp)&&ExactPointers(text,"shaders",sp));
            Resources.UnloadAsset(obj);File.WriteAllText(Full(Asset),text);AssetDatabase.ImportAsset(Asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var actual=AssetDatabase.LoadAssetAtPath<GTBuiltinReferences>(Asset);r.referenceAssetReopened=actual!=null&&actual.materials!=null&&actual.materials.Length==2&&actual.shaders!=null&&actual.shaders.Length==3;Need(r.referenceAssetReopened);
            string readback=File.ReadAllText(Full(Asset));r.serializedPointersExact=ExactPointers(readback,"materials",mp)&&ExactPointers(readback,"shaders",sp);Need(r.serializedPointersExact);
            r.phase="observations";Save(r);
            for(int i=0;i<2;i++){var q=new MaterialResult{index=i};r.materials.Add(q);try{ObserveMaterial(actual.materials[i],p.materials[i],q);}catch(Exception){q.exception=true;}Save(r);}
            for(int i=0;i<3;i++){var q=new ShaderResult{index=i};r.shaders.Add(q);try{ObserveShader(actual.shaders[i],p.shaders[i],q);}catch(Exception){q.exception=true;}Save(r);}
            Need(Hash(pp)==r.planSha);r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{
            EditorSettings.serializationMode=old;r.settingsRestored=EditorSettings.serializationMode==old;try{Save(r);}finally{EditorApplication.Exit(rc);}
        }
    }
}
