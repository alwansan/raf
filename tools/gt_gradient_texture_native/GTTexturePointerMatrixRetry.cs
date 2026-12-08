// Isolated diagnostic of original export PPtr type versus native importer type.
// Never modify the original Gradient resource or its serialized PPtr.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

public static partial class GTGradientTextureNative {
    const string Exported="Assets/GTExportedTexture.png";
    [Serializable] sealed class PointerRow {
        public int arm,kind,serializedType;
        public bool witnessLoaded,referencePresent,guidExact,localIdExact,objectExact,rawReadable,rawExact,tupleUnchanged,deleted;
    }
    [Serializable] sealed class TargetRow {
        public int arm,width,height,mips,format;
        public bool native,loaded,guidExact,localIdExact,mainAsset,rawReadable,rawExact,descriptorExact,samplerExact,colorSpaceExact;
        public int serializerType;
    }
    [Serializable] sealed class MatrixReport {
        public string runId;
        public bool complete,originalPPtrUnchanged,originalPngPinsExact,nativeFilesRestored,sourcePinsExact;
        public List<TargetRow> targets=new List<TargetRow>();
        public List<PointerRow> rows=new List<PointerRow>();
    }
    static int matrixPhase,matrixArm,matrixKind;
    static bool matrixDeletedGuidHistory;
    static void MatrixProgress(string dir,int phase,int arm,int kind){
        matrixPhase=phase;matrixArm=arm;matrixKind=kind;
        File.WriteAllText(Path.Combine(dir,"pointer-matrix-progress.json"),"{\"phase\":"+phase+",\"arm\":"+arm+",\"kind\":"+kind+",\"deletedGuidHistory\":"+(matrixDeletedGuidHistory?"true":"false")+"}");
    }
    static void TransitionDrop(string path,string guid){
        DropAsset(path);
        matrixDeletedGuidHistory|=!string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid));
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        Need(string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path,AssetPathToGUIDOptions.OnlyExistingAssets)));
        Need(AssetDatabase.LoadMainAssetAtPath(path)==null&&!File.Exists(path)&&!File.Exists(path+".meta"));
    }
    static void DropAsset(string path) {
        Need(AssetDatabase.DeleteAsset(path)&&!File.Exists(path)&&!File.Exists(path+".meta"));
    }
    static bool TryRaw(Texture2D t,Query q) {
        if(t==null||!t.isReadable)return false;
        try{return Raw(t,q);}catch(Exception){return false;}
    }
    static PointerRow ReadWitness(int arm,int kind,int type,Texture2D target,Query q,string file,byte[] pin) {
        var row=new PointerRow{arm=arm,kind=kind,serializedType=type};
        var probe=AssetDatabase.LoadAssetAtPath<GTTextureReferenceWitness>(file);
        row.witnessLoaded=probe!=null;
        var tex=probe==null?null:probe.textureReference;
        row.referencePresent=tex!=null;
        if(tex!=null){
            string g;long id;
            if(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out g,out id)){
                row.guidExact=g==q.guid;row.localIdExact=id==q.localId;
            }
            row.objectExact=tex==target;row.rawReadable=tex.isReadable;row.rawExact=TryRaw(tex,q);
        }
        row.tupleUnchanged=Hash(file)==Sha(pin);
        DropAsset(file);row.deleted=true;
        return row;
    }
    static void MatrixArm(MatrixReport r,int arm,bool native,Texture2D target,Query q,string scriptGuid,string dir) {
        MatrixProgress(dir,1,arm,0);
        string path=native?Native:Exported;
        var t=new TargetRow{arm=arm,native=native,loaded=target!=null};
        Need(t.loaded);string g;long id;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(target,out g,out id));
        t.guidExact=g==q.guid&&AssetDatabase.AssetPathToGUID(path)==g&&AssetDatabase.GUIDToAssetPath(g)==path;
        t.localIdExact=id==q.localId;t.mainAsset=AssetDatabase.LoadMainAssetAtPath(path)==target;
        t.width=target.width;t.height=target.height;t.mips=target.mipmapCount;t.format=(int)target.format;
        t.rawReadable=target.isReadable;t.rawExact=TryRaw(target,q);t.descriptorExact=Descriptor(target,q);
        t.samplerExact=Sample(target,q);t.colorSpaceExact=ColorExact(target,q);
        Need(t.guidExact&&t.localIdExact&&t.mainAsset);
        if(native)Need(t.rawExact&&t.descriptorExact&&t.samplerExact&&t.colorSpaceExact);
        r.targets.Add(t);
        MatrixProgress(dir,2,arm,0);
        // Positive control: let Unity itself write its canonical reference.
        var authored=ScriptableObject.CreateInstance<GTTextureReferenceWitness>();
        authored.textureReference=target;
        string file="Assets/GTMatrixWitness"+arm+"0.asset";Need(!File.Exists(file));
        AssetDatabase.CreateAsset(authored,file);AssetDatabase.SaveAssets();
        AssetDatabase.ForceReserializeAssets(new[]{file},ForceReserializeAssetsOptions.ReserializeAssets);AssetDatabase.SaveAssets();
        byte[] pin=File.ReadAllBytes(file);
        MatrixProgress(dir,3,arm,0);
        var regex=new Regex(@"(?m)^\s*textureReference\s*:\s*\{\s*fileID\s*:\s*2800000\s*,\s*guid\s*:\s*"+q.guid+@"\s*,\s*type\s*:\s*([23])\s*\}\s*$");
        var matches=regex.Matches(System.Text.Encoding.UTF8.GetString(pin));Need(matches.Count==1);
        t.serializerType=int.Parse(matches[0].Groups[1].Value);
        Resources.UnloadAsset(authored);authored=null;
        MatrixProgress(dir,4,arm,0);
        var positive=ReadWitness(arm,0,t.serializerType,target,q,file,pin);
        r.rows.Add(positive);
        Need(positive.witnessLoaded&&positive.referencePresent&&positive.guidExact&&positive.localIdExact&&positive.objectExact&&positive.tupleUnchanged);
        foreach(int type in new[]{3,2}){
            int kind=type==3?1:2;file="Assets/GTMatrixWitness"+arm+kind+".asset";
            MatrixProgress(dir,4,arm,kind);
            string yaml="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"+
                "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 0}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"+
                "  m_Script: {fileID: 11500000, guid: "+scriptGuid+", type: 3}\n  m_Name: GTMatrixWitness\n  m_EditorClassIdentifier: \n"+
                "  textureReference: {fileID: 2800000, guid: "+q.guid+", type: "+type+"}\n";
            pin=System.Text.Encoding.UTF8.GetBytes(yaml);
            WriteNew(file,pin);AssetDatabase.ImportAsset(file,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var row=ReadWitness(arm,type==3?1:2,type,target,q,file,pin);r.rows.Add(row);
            Need(row.witnessLoaded&&row.tupleUnchanged&&row.deleted);
        }
    }
    static MatrixReport RunMatrix(string dir,Query q,Texture2D loaded,string scriptGuid) {
        var r=new MatrixReport{runId=q.runId};
        string png=Path.Combine(dir,"exported.png"),pngMeta=png+".meta";
        byte[] nativeBytes=File.ReadAllBytes(Native),nativeMeta=File.ReadAllBytes(Native+".meta");
        string pngSha=Hash(png),pngMetaSha=Hash(pngMeta);
        Need(!File.Exists(Exported)&&!File.Exists(Exported+".meta"));
        try {
            MatrixArm(r,0,true,loaded,q,scriptGuid,dir);
            MatrixProgress(dir,5,0,2);
            Resources.UnloadAsset(loaded);loaded=null;TransitionDrop(Native,q.guid);
            WriteNew(Exported,File.ReadAllBytes(png));WriteNew(Exported+".meta",File.ReadAllBytes(pngMeta));
            AssetDatabase.ImportAsset(Exported,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            loaded=AssetDatabase.LoadAssetAtPath<Texture2D>(Exported);
            MatrixArm(r,1,false,loaded,q,scriptGuid,dir);
            MatrixProgress(dir,5,1,2);
            Resources.UnloadAsset(loaded);loaded=null;TransitionDrop(Exported,q.guid);
            WriteNew(Native,nativeBytes);WriteNew(Native+".meta",nativeMeta);
            AssetDatabase.ImportAsset(Native,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            loaded=AssetDatabase.LoadAssetAtPath<Texture2D>(Native);
            MatrixArm(r,2,true,loaded,q,scriptGuid,dir);
            r.nativeFilesRestored=Hash(Native)==Sha(nativeBytes)&&Hash(Native+".meta")==Sha(nativeMeta);
            r.originalPngPinsExact=Hash(png)==pngSha&&Hash(pngMeta)==pngMetaSha;
            r.originalPPtrUnchanged=r.rows.Count==9&&r.rows.Where(x=>x.kind==1).All(x=>x.serializedType==3&&x.tupleUnchanged);
            r.sourcePinsExact=Hash(Path.Combine(dir,"texture.raw"))==q.rawSha;
            Need(r.nativeFilesRestored&&r.originalPngPinsExact&&r.originalPPtrUnchanged&&r.sourcePinsExact&&r.targets.Count==3);
            r.complete=true;MatrixProgress(dir,0,2,2);return r;
        }finally{File.WriteAllText(Path.Combine(dir,"pointer-matrix-result.json"),JsonUtility.ToJson(r));}
    }
}
