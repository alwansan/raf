#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Exact original exported Material copies. No shader replacement or draw.
public static class MipImportValidation {
    [Serializable] sealed class Slot {
        public string name,textureGuid;
        public long textureFileId;
        public float scaleX,scaleY,offsetX,offsetY;
    }
    [Serializable] sealed class Row {
        public string materialGuid,assetPath,shaderGuid;
        public long materialFileId,shaderFileId;
        public int shaderPointerType;
        public bool directShaderCopied;
        public Slot[] slots;
    }
    [Serializable] sealed class Contract { public string schema; public Row[] materials; }
    [Serializable] sealed class Safe {
        public string status="INCONCLUSIVE",phase="admission",unityVersion,failureType;
        public bool v2GuardPassed,linear,playerBuilt,gameRender;
        public int materials,materialIdentities,slots,directShaderMaterials;
        public int serializedSlotMissing,serializedSlotDuplicate,serializedSlotUnique,serializedPointerExact,serializedUVExact,serializedExact;
        public int shaderIdentityExact,shaderIdentityMissingOrDifferent,shaderIdentityExactSlots;
        public int apiTextureArrayDeclared,apiPropertyAbsentOrWrongType,apiPointerExact,apiUVExact,apiExact;
    }
    static void Need(bool b,string code){if(!b)throw new InvalidOperationException(code);}
    static int Bits(float f){return BitConverter.ToInt32(BitConverter.GetBytes(f),0);}
    static bool UV(Vector2 s,Vector2 o,Slot row){
        return Bits(s.x)==Bits(row.scaleX)&&Bits(s.y)==Bits(row.scaleY)&&Bits(o.x)==Bits(row.offsetX)&&Bits(o.y)==Bits(row.offsetY);
    }
    static bool Identity(UnityEngine.Object obj,string guid,long id){
        return obj!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long f)&&String.Equals(g,guid,StringComparison.OrdinalIgnoreCase)&&f==id;
    }
    static bool TextureIdentity(UnityEngine.Object obj,Slot s){
        return obj is Texture2DArray&&Identity(obj,s.textureGuid,s.textureFileId);
    }
    static void Execute(Safe q,string root){
        q.unityVersion=Application.unityVersion;
        q.linear=PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear;
        Need(q.unityVersion=="2021.3.45f2"&&q.linear&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.StandaloneLinux64,"Environment");
        q.phase="v2_guard";
        RaftAndroid.Editor.OriginalTextureArrayImportGuardV2.Validate();q.v2GuardPassed=true;
        var c=JsonUtility.FromJson<Contract>(File.ReadAllText(Path.Combine(root,"private-material-slot-contract.json")));
        Need(c!=null&&c.schema=="GT_PRIVATE_P03_REAL_MATERIAL_SLOT_IMPORT"&&c.materials!=null&&c.materials.Length>0&&c.materials.Length<=28,"Contract");
        q.phase="material_import";
        foreach(Row row in c.materials){
            Need(row.slots!=null&&row.slots.Length>0,"ContractRow");
            var m=AssetDatabase.LoadAssetAtPath<Material>(row.assetPath);
            Need(Identity(m,row.materialGuid,row.materialFileId),"MaterialIdentity");
            q.materials++;q.materialIdentities++;
            if(row.directShaderCopied)q.directShaderMaterials++;
            // An actual GUID/local-ID match is required; a fallback with the
            // same name is not an identity match.
            bool shader=Identity(m.shader,row.shaderGuid,row.shaderFileId);
            if(shader){q.shaderIdentityExact++;q.shaderIdentityExactSlots+=row.slots.Length;}
            else q.shaderIdentityMissingOrDifferent++;
            var so=new SerializedObject(m);so.Update();
            var tex=so.FindProperty("m_SavedProperties.m_TexEnvs");
            Need(tex!=null&&tex.isArray,"SerializedTexEnvs");
            q.phase="slots";
            foreach(Slot s in row.slots){
                q.slots++;
                SerializedProperty found=null;int matches=0;
                for(int i=0;i<tex.arraySize;i++){
                    var e=tex.GetArrayElementAtIndex(i);var name=e.FindPropertyRelative("first");
                    Need(name!=null&&name.propertyType==SerializedPropertyType.String,"SerializedKey");
                    if(name.stringValue==s.name){matches++;found=e;}
                }
                if(matches==0)q.serializedSlotMissing++;
                else if(matches>1)q.serializedSlotDuplicate++;
                else{
                    q.serializedSlotUnique++;
                    var v=found.FindPropertyRelative("second");Need(v!=null,"SerializedValue");
                    var p=v.FindPropertyRelative("m_Texture");
                    var scale=v.FindPropertyRelative("m_Scale");var offset=v.FindPropertyRelative("m_Offset");
                    Need(p!=null&&p.propertyType==SerializedPropertyType.ObjectReference&&scale!=null&&offset!=null,"SerializedFields");
                    bool pointer=TextureIdentity(p.objectReferenceValue,s);
                    bool uv=UV(scale.vector2Value,offset.vector2Value,s);
                    if(pointer)q.serializedPointerExact++;
                    if(uv)q.serializedUVExact++;
                    if(pointer&&uv)q.serializedExact++;
                }
                if(shader){
                    int i=m.shader.FindPropertyIndex(s.name);
                    if(i<0||m.shader.GetPropertyType(i)!=ShaderPropertyType.Texture||m.shader.GetPropertyTextureDimension(i)!=TextureDimension.Tex2DArray||!m.HasProperty(s.name)){
                        q.apiPropertyAbsentOrWrongType++;continue;
                    }
                    q.apiTextureArrayDeclared++;
                    bool pointer=TextureIdentity(m.GetTexture(s.name),s);
                    bool uv=UV(m.GetTextureScale(s.name),m.GetTextureOffset(s.name),s);
                    if(pointer)q.apiPointerExact++;
                    if(uv)q.apiUVExact++;
                    if(pointer&&uv)q.apiExact++;
                }
            }
        }
        Need(q.materials==c.materials.Length&&q.materialIdentities==q.materials&&q.slots==28,"Population");
        q.phase="complete";q.status="OBSERVED_P03_REAL_MATERIAL_SLOT_IMPORT";
    }
    public static void Run(){
        var q=new Safe();int exit=2;
        string root=Directory.GetParent(Application.dataPath).FullName;
        string output=Path.Combine(root,"ProbeResults");
        try{Execute(q,root);exit=0;}catch(Exception e){q.failureType=e.GetType().Name;}
        File.WriteAllText(Path.Combine(output,"gt-p03-real-material-slot-import.json"),JsonUtility.ToJson(q,true));
        Debug.Log("GT_P03_REAL_MATERIAL_SLOT "+JsonUtility.ToJson(q));
        EditorApplication.Exit(exit);
    }
}
#endif
