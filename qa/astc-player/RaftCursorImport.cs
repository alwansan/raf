using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

// GameManager.cursorTexture -> globalgamemanagers.assets:4; alternate sharedassets0:1358.
public sealed class RaftCursorImport : AssetPostprocessor
{
    public const string Source = "Assets/Texture2D/MouseCursor_Left.png";
    public const string Primary = "Assets/Texture2D/MouseCursor.png";

    void OnPreprocessTexture()
    {
        if ((assetPath != Source && assetPath != Primary) || EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            return;
        var importer = (TextureImporter)assetImporter;
        importer.isReadable = true;
        importer.mipmapEnabled = false;
        importer.npotScale = TextureImporterNPOTScale.None;
        var settings = importer.GetPlatformTextureSettings("Android");
        settings.name = "Android";
        settings.overridden = true;
        settings.format = TextureImporterFormat.RGBA32;
        settings.textureCompression = TextureImporterCompression.Uncompressed;
        settings.crunchedCompression = false;
        importer.SetPlatformTextureSettings(settings);
    }
}

public sealed class RaftCursorCheck : IPreprocessBuildWithReport
{
    public int callbackOrder => 9900;
    public void OnPreprocessBuild(BuildReport report)
    {
        if (report.summary.platform != BuildTarget.Android) return;
        Check(RaftCursorImport.Primary);
        Check(RaftCursorImport.Source);
    }

    static void Check(string path)
    {
        var image = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        if (!image || !image.isReadable || image.width != 44 || image.height != 44 ||
            image.mipmapCount != 1 || image.format != TextureFormat.RGBA32)
            throw new BuildFailedException("Unexpected Android cursor texture");
        Debug.Log("RAFT_CURSOR_IMPORT readable=true format=RGBA32 size=44x44 mips=1 primary="+(path==RaftCursorImport.Primary));
    }
}
