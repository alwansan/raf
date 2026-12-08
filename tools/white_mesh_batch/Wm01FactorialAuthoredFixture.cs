// Entirely authored fixture. No original game assets, shaders or identifiers.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.SceneManagement;
public static class Wm01FactorialAuthoredFixture {
 static void Need(bool v){if(!v)throw new InvalidOperationException("WM01 authored factorial fixture");}
 static readonly string[] Slots={"_BumpMap","_S0","_S1","_S2","_S3","_S4","_S5","_S6","_S7"};
 static readonly bool[] NativeOn={false,true,false,false,true,false,false},ShaderOn={false,false,false,true,true,true,false};
 static string ShaderText(string name,bool candidate){
   return "Shader \""+name+"\" { Properties {\n"+String.Join("\n",Slots.Select(n=>n+"(\""+n+"\", 2D) = \"white\" {}"))+"\n} SubShader { Tags { \"RenderType\"=\"Opaque\" } Pass { Cull Off ZWrite On ZTest LEqual CGPROGRAM\n#pragma vertex vert\n#pragma fragment frag\n#include \"UnityCG.cginc\"\nsampler2D _BumpMap;\nstruct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; };\nv2f vert(appdata_base v){v2f o;o.pos=UnityObjectToClipPos(v.vertex);o.uv=v.texcoord.xy;return o;}\nfloat4 frag(v2f i):SV_Target { return "+(candidate?"float4(tex2D(_BumpMap,i.uv).rgb,1)":"float4(1,1,1,1)")+"; }\nENDCG\n} } Fallback Off }";
 }
 static Texture2D Texture(byte[] raw,TextureFormat fmt,string path){
   var t=new Texture2D(4,4,fmt,1,true);t.LoadRawTextureData(raw);
   t.filterMode=FilterMode.Bilinear;t.anisoLevel=1;t.mipMapBias=0;t.wrapModeU=t.wrapModeV=t.wrapModeW=TextureWrapMode.Clamp;t.Apply(false,false);
   Need(t.isReadable&&t.GetRawTextureData<byte>().ToArray().SequenceEqual(raw)&&t.width==4&&t.height==4&&t.mipmapCount==1&&t.format==fmt&&!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat));
   if(fmt==TextureFormat.ASTC_4x4)Need(t.graphicsFormat==GraphicsFormat.RGBA_ASTC4X4_UNorm);
   AssetDatabase.CreateAsset(t,path);return t;
 }
 public static void Build(string output,string run){
   string p="Assets/AuthoredFactorial";Need(!Directory.Exists(p));Directory.CreateDirectory(p);
   string root=Directory.GetParent(Application.dataPath).FullName;
   var bytes=File.ReadAllBytes(Path.Combine(Directory.GetParent(root).FullName,"wm01-runtime-private","authored-astc.bin"));Need(bytes.Length==16);
   File.WriteAllText(p+"/A.shader",ShaderText("Hidden/WM01/AuthoredFactorialWhite",false));
   File.WriteAllText(p+"/S.shader",ShaderText("Hidden/WM01/IntegratedOriginalRoutes",true));
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   var a=AssetDatabase.LoadAssetAtPath<Shader>(p+"/A.shader");var s=AssetDatabase.LoadAssetAtPath<Shader>(p+"/S.shader");
   Need(a!=null&&s!=null&&a!=s&&a.GetPropertyCount()==9&&s.GetPropertyCount()==9&&!ShaderUtil.ShaderHasError(a)&&!ShaderUtil.ShaderHasError(s));
   var rgba=Enumerable.Range(0,16).SelectMany(i=>new byte[]{64,32,128,255}).ToArray();
   var baseline=Texture(rgba,TextureFormat.RGBA32,p+"/base.asset");var native=Texture(bytes,TextureFormat.ASTC_4x4,p+"/native.asset");
   var mat=new Material(a);AssetDatabase.CreateAsset(mat,p+"/material.mat");
   var mesh=new Mesh();mesh.vertices=new[]{new Vector3(-1,-1,0),new Vector3(1,-1,0),new Vector3(1,1,0),new Vector3(-1,1,0)};
   mesh.uv=new[]{Vector2.zero,Vector2.right,Vector2.one,Vector2.up};mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();AssetDatabase.CreateAsset(mesh,p+"/mesh.asset");
   var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   GameObject go=new GameObject("Authored root");
   for(int i=1;i<7;i++){var child=new GameObject("Authored level "+i);child.transform.SetParent(go.transform,false);go=child;}
   go.layer=0;go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=mat;
   string scenePath=p+"/fixture.unity";Need(EditorSceneManager.SaveScene(scene,scenePath));
   string dest=Path.Combine(output,"authored-factorial");Need(!Directory.Exists(dest));Directory.CreateDirectory(dest);
   for(int i=0;i<7;i++){
     mat.shader=ShaderOn[i]?s:a;
     foreach(string slot in Slots){mat.SetTexture(slot,slot=="_BumpMap"?(NativeOn[i]?native:baseline):null);mat.SetTextureScale(slot,Vector2.one);mat.SetTextureOffset(slot,Vector2.zero);}
     Need(mat.shaderKeywords.Length==0&&Slots.All(n=>mat.HasProperty(n))&&Slots.Count(n=>mat.GetTexture(n)!=null)==1);
     EditorUtility.SetDirty(mat);AssetDatabase.SaveAssets();Need(EditorSceneManager.SaveScene(scene,scenePath));
     string folder=Path.Combine(dest,"build"+i);Directory.CreateDirectory(folder);
     var result=BuildPipeline.BuildAssetBundles(folder,new[]{new AssetBundleBuild{assetBundleName="authored-scene",assetNames=new[]{scenePath}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
     Need(result!=null&&result.GetAllAssetBundles().SequenceEqual(new[]{"authored-scene"})&&!ShaderUtil.ShaderHasError(a)&&!ShaderUtil.ShaderHasError(s));
     string bundle=Path.Combine(folder,"authored-scene");Need(File.Exists(bundle)&&new FileInfo(bundle).Length>0);File.Copy(bundle,Path.Combine(dest,"arm"+i),false);Directory.Delete(folder,true);
   }
   Need(mat.shader==a&&mat.GetTexture("_BumpMap")==baseline);File.WriteAllText(Path.Combine(dest,"complete"),run);
 }
}
#endif
