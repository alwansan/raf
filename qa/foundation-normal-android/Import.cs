using UnityEditor;
public class FoundationImport : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        if(assetPath!="Assets/Resources/Wood.png") return;
        var t=(TextureImporter)assetImporter;
        t.textureType=TextureImporterType.NormalMap;
        t.convertToNormalmap=false;
        t.sRGBTexture=false;
        t.mipmapEnabled=true;
        t.alphaIsTransparency=false;
        var settings=t.GetPlatformTextureSettings("Android");
        settings.overridden=true;
        settings.maxTextureSize=1024;
        settings.format=TextureImporterFormat.ASTC_4x4;
        t.SetPlatformTextureSettings(settings);
    }
}
