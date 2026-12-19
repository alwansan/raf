using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;

public static class InstancedBatchProbe {
    [Serializable] public class Row { public string path,name; public int id,properties,passes; }
    [Serializable] public class Request { public Row[] rows; }
    public static void Run() {
        int valid=0;
        try {
            var rows=JsonUtility.FromJson<Request>(File.ReadAllText("request.json")).rows;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            if(Application.unityVersion!="2021.3.45f2" ||
               EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android ||
               !PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan}))
                throw new InvalidOperationException();
            // The private bundle project has no scenes or instanced materials.
            // Unity's StripUnused would remove every INSTANCING_ON route.
            var graphics=AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset").Single();
            var settings=new SerializedObject(graphics);
            var stripping=settings.FindProperty("m_InstancingStripping");
            if(stripping==null || stripping.propertyType!=SerializedPropertyType.Enum)
                throw new InvalidOperationException("instancing_property_missing");
            int keep=Array.FindIndex(stripping.enumNames,n=>String.Equals(n.Replace(" ",""),"KeepAll",StringComparison.OrdinalIgnoreCase));
            if(keep<0) throw new InvalidOperationException("instancing_enum_missing");
            stripping.enumValueIndex=keep;
            settings.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
            settings.Update();
            if(settings.FindProperty("m_InstancingStripping").enumValueIndex!=keep)
                throw new InvalidOperationException("instancing_settings_drift");
            Debug.Log("VULKAN_BUNDLE_INSTANCING "+stripping.enumNames[keep]);
            Directory.CreateDirectory("private");
            var builds=rows.Select(row=>new AssetBundleBuild {
                assetBundleName="water"+row.id, assetNames=new[]{row.path}
            }).ToArray();
            var manifest=BuildPipeline.BuildAssetBundles("private",builds,
                BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
            foreach(var row in rows) {
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(row.path);
                bool ok=manifest!=null && shader && shader.name==row.name &&
                    ShaderUtil.GetPropertyCount(shader)==row.properties &&
                    shader.GetPassCountInSubshader(0)==row.passes && !ShaderUtil.ShaderHasError(shader) &&
                    manifest.GetAllAssetBundles().Contains("water"+row.id);
                Debug.Log("PARTICLE_IMPORT id="+row.id+" verified="+ok);
                if(ok) valid++;
            }
            if(valid!=rows.Length || valid==0) throw new InvalidOperationException();
        } catch(Exception ex) {
            Debug.LogError("PARTICLE_IMPORT_FAILED "+ex.GetType().Name);
            EditorApplication.Exit(2);
            return;
        }
        EditorApplication.Exit(0);
    }
}
