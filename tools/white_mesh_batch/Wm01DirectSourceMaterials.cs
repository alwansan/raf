using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace RaftGT {
    // Diagnostic reconstruction only. Exact saved-property arrays are written
    // rather than relying on default material properties or name matching.
    internal static class DirectSourceMaterials {
        [Serializable] sealed class Slot {public string name;public int texture;public int[] uv_bits;}
        [Serializable] sealed class FloatRow {public string name;public int bits;}
        [Serializable] sealed class IntRow {public string name;public int value;}
        [Serializable] sealed class ColorRow {public string name;public int[] bits;}
        [Serializable] sealed class Row {
            public Slot[] slots;public FloatRow[] floats;public IntRow[] ints;public ColorRow[] colors;public string[] keywords;
            public int custom_queue,lightmap_flags;public bool instancing,double_sided_gi;
        }
        [Serializable] sealed class Packet {public string run_id,candidate_sha256;public Row[] materials;}
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01DirectMaterialContract");}
        static float F(int bits){return BitConverter.ToSingle(BitConverter.GetBytes(bits),0);}
        static SerializedProperty Prop(SerializedProperty p,string name){var q=p.FindPropertyRelative(name);Need(q!=null);return q;}
        static SerializedProperty Array(SerializedObject so,string name,int count){
            var p=so.FindProperty("m_SavedProperties."+name);Need(p!=null&&p.isArray);p.arraySize=count;return p;
        }
        static SerializedProperty Pair(SerializedProperty array,int i,string name){
            var p=array.GetArrayElementAtIndex(i);Need(!String.IsNullOrEmpty(name));Prop(p,"first").stringValue=name;return Prop(p,"second");
        }
        static void Write(Material m,Row x,Texture2D[] textures){
            m.shaderKeywords=x.keywords;
            m.renderQueue=x.custom_queue;m.globalIlluminationFlags=(MaterialGlobalIlluminationFlags)x.lightmap_flags;
            m.enableInstancing=x.instancing;m.doubleSidedGI=x.double_sided_gi;
            var so=new SerializedObject(m);so.Update();
            var slots=Array(so,"m_TexEnvs",x.slots.Length);
            for(int j=0;j<x.slots.Length;j++){
                var s=x.slots[j];Need(s.texture>=-1&&s.texture<12&&s.uv_bits.Length==4);
                var p=Pair(slots,j,s.name);Prop(p,"m_Texture").objectReferenceValue=s.texture<0?null:textures[s.texture];
                Prop(p,"m_Scale").vector2Value=new Vector2(F(s.uv_bits[0]),F(s.uv_bits[1]));
                Prop(p,"m_Offset").vector2Value=new Vector2(F(s.uv_bits[2]),F(s.uv_bits[3]));
            }
            var floats=Array(so,"m_Floats",x.floats.Length);
            for(int j=0;j<x.floats.Length;j++)Pair(floats,j,x.floats[j].name).floatValue=F(x.floats[j].bits);
            var ints=Array(so,"m_Ints",x.ints.Length);
            for(int j=0;j<x.ints.Length;j++)Pair(ints,j,x.ints[j].name).intValue=x.ints[j].value;
            var colors=Array(so,"m_Colors",x.colors.Length);
            for(int j=0;j<x.colors.Length;j++){
                var b=x.colors[j].bits;Need(b.Length==4);Pair(colors,j,x.colors[j].name).colorValue=new Color(F(b[0]),F(b[1]),F(b[2]),F(b[3]));
            }
            so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(m);
        }
        public static string[] Stage(string root,string run,string candidate,Shader shader,string[] nativePaths){
            var q=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(root,"direct-native/materials.json")));
            Need(q!=null&&q.run_id==run&&q.candidate_sha256==candidate&&q.materials.Length==5&&q.materials.Sum(x=>x.slots.Length)==45);
            var textures=nativePaths.Select(p=>AssetDatabase.LoadAssetAtPath<Texture2D>(p)).ToArray();
            Need(textures.Length==12&&textures.All(t=>t!=null));
            const string folder="Assets/WM01DirectMaterials";Need(!AssetDatabase.IsValidFolder(folder));AssetDatabase.CreateFolder("Assets","WM01DirectMaterials");
            var paths=new string[5];
            for(int i=0;i<5;i++){
                var m=new Material(shader);m.name="WM01Material"+i;
                Write(m,q.materials[i],textures);
                paths[i]=folder+"/Material"+i+".mat";Need(!File.Exists(paths[i]));AssetDatabase.CreateAsset(m,paths[i]);
            }
            AssetDatabase.SaveAssets();
            foreach(var path in paths){
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);Need(m!=null&&m.shader==shader);
            }
            return paths;
        }
    }
}
