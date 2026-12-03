#if UNITY_EDITOR
using System;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

internal static class TerrainLinkObserver
{
    internal const string PrototypePath = "m_DetailDatabase.m_DetailPrototypes";
    internal const string PreloadPath = "m_DetailDatabase.m_PreloadTextureAtlasData";
    internal sealed class Expected
    {
        internal string Guid, Path;
        internal long LocalId;
        internal bool Native;
    }

    internal static void Need(bool ok)
    {
        if (!ok) throw new InvalidOperationException();
    }
    internal static SerializedProperty Array(SerializedObject so, string path)
    {
        var p = so.FindProperty(path);
        Need(p != null && p.isArray && p.arraySize >= 0 && p.arraySize <= 4096);
        return p;
    }
    internal static void Pointer(UnityEngine.Object value, Expected expected)
    {
        Need(value is Texture2D && expected != null && expected.LocalId == 2800000);
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(value,out string guid,out long id)
             && guid == expected.Guid && id == expected.LocalId);
        Need(AssetDatabase.GetAssetPath(value) == expected.Path
             && AssetDatabase.GUIDToAssetPath(guid) == expected.Path
             && AssetDatabase.AssetPathToGUID(expected.Path,AssetPathToGUIDOptions.OnlyExistingAssets) == guid
             && EditorUtility.IsPersistent(value) && AssetDatabase.IsMainAsset(value));
        var importer = AssetImporter.GetAtPath(expected.Path);
        Need(importer != null);
        if (!expected.Native) { Need(importer is TextureImporter); return; }
        // Prior saved native oracle also admits generic AssetImporter, but
        // only with affirmative persisted identity and exact native metadata.
        Need(importer.GetType().FullName == "UnityEditor.NativeFormatImporter" ||
             importer.GetType().FullName == "UnityEditor.AssetImporter");
        Need(AssetDatabase.LoadMainAssetAtPath(expected.Path)==value &&
             AssetDatabase.GetMainAssetTypeAtPath(expected.Path)==typeof(Texture2D));
        string path=expected.Path+".meta";
        var file=new FileInfo(path);
        Need(file.Exists&&file.Length>0&&file.Length<=256*1024);
        string meta=File.ReadAllText(path);
        Need(Regex.Matches(meta,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&
             Regex.IsMatch(meta,@"(?m)^guid: "+expected.Guid+@"\r?$")&&
             Regex.Matches(meta,@"(?m)^NativeFormatImporter:[ \t]*\r?$").Count==1&&
             !Regex.IsMatch(meta,@"(?m)^TextureImporter:")&&
             Regex.Matches(meta,@"(?m)^  mainObjectFileID: 2800000\r?$").Count==1);
    }
    internal static int Observe(TerrainData terrain, Expected[] prototypes, Expected[] preload)
    {
        Need(terrain != null && prototypes != null && preload != null);
        var so = new SerializedObject(terrain);
        so.Update();
        var p = Array(so,PrototypePath);
        var l = Array(so,PreloadPath);
        var publicRows = terrain.detailPrototypes;
        Need(p.arraySize == prototypes.Length && publicRows.Length == prototypes.Length
             && l.arraySize == preload.Length);
        int n = 0;
        for (int i = 0; i < prototypes.Length; i++)
        {
            var x = p.GetArrayElementAtIndex(i).FindPropertyRelative("prototypeTexture");
            Need(x != null && x.propertyType == SerializedPropertyType.ObjectReference);
            Pointer(x.objectReferenceValue,prototypes[i]);
            // Independently check the public API exposes the same object.
            Need(publicRows[i].prototypeTexture == x.objectReferenceValue);
            n++;
        }
        for (int i = 0; i < preload.Length; i++)
        {
            var x = l.GetArrayElementAtIndex(i);
            Need(x.propertyType == SerializedPropertyType.ObjectReference);
            Pointer(x.objectReferenceValue,preload[i]);
            n++;
        }
        return n;
    }
}
#endif
