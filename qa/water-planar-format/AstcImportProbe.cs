using UnityEditor;
using UnityEngine;
using System.IO;

// Disposable project only. Count actual importer callbacks, including those
// before the build method or across an editor domain reload.
public sealed class AstcImportProbe : AssetPostprocessor
{
    const string Prefix = "Assets/Resources/ImportProbe";
    static string Record(int channels) => "Library/astc-probe-" + channels + ".txt";

    void OnPostprocessTexture(Texture2D image)
    {
        for (int n=3;n<=4;n++)
            if (assetPath==Prefix+n+".png")
                File.AppendAllText(Record(n),image.format.ToString()+"\n");
    }

    static int Check(string phase)
    {
        int errors=0;
        for (int n=3;n<=4;n++)
        {
            string path=Prefix+n+".png";
            var importer=(TextureImporter)AssetImporter.GetAtPath(path);
            var image=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            var history=File.Exists(Record(n))?File.ReadAllLines(Record(n)):new string[0];
            var format=importer.GetAutomaticFormat("Android").ToString();
            Debug.Log("RAFT_ASTC_IMPORT "+phase+" channels="+n+" imports="+history.Length+
                " first="+(history.Length>0?history[0]:"none")+" resolved="+format+
                " loaded="+image.format+" target="+EditorUserBuildSettings.androidBuildSubtarget);
            if (history.Length!=1 || !format.StartsWith("ASTC") ||
                !image.format.ToString().StartsWith("ASTC") || PlayerSettings.colorSpace!=ColorSpace.Linear ||
                image.width!=256 || image.height!=256 || image.mipmapCount!=9 ||
                importer.GetPlatformTextureSettings("Android").overridden) errors++;
        }
        return errors;
    }

    static int initial;
    public static void Observe(string phase)
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        Debug.Log("RAFT_ASTC_PHASE "+phase+" color="+PlayerSettings.colorSpace+
            " graphics="+string.Join(",",PlayerSettings.GetGraphicsAPIs(BuildTarget.Android)));
        initial+=Check(phase);
        if (phase=="linear" && initial!=0)
            throw new System.Exception("Import changed before player build; see RAFT_ASTC_PHASE");
    }

    public static void Begin()
    {
        initial=Check("initial");
        EditorUserBuildSettings.androidBuildSubtarget=MobileTextureSubtarget.ASTC;
        Observe("subtarget");
    }

    public static void End()
    {
        int final=Check("final");
        if (initial+final!=0 || EditorUserBuildSettings.androidBuildSubtarget!=MobileTextureSubtarget.ASTC)
            throw new System.Exception("ASTC first-import or repeat-import control failed");
        Debug.Log("RAFT_ASTC_IMPORT_PASS rgb rgba");
    }
}
