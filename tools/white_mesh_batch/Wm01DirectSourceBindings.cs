using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace RaftGT {
    // Diagnostic inactive prefabs only. No original scene is recreated.
    internal static class DirectSourceBindings {
        [Serializable] sealed class Row {public int mesh,material,source_instances;}
        [Serializable] sealed class Packet {public string run_id,candidate_sha256;public Row[] bindings;}
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01DirectBindingContract");}
        public static string[] Stage(string root,string run,string candidate,string[] meshPaths,string[] materialPaths){
            var p=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(root,"direct-mesh/bindings.json")));
            Need(p!=null&&p.run_id==run&&p.candidate_sha256==candidate&&p.bindings!=null&&p.bindings.Length>0&&p.bindings.Length<=75
                &&p.bindings.Sum(x=>x.source_instances)==1771&&p.bindings.Select(x=>x.material).Distinct().Count()==4);
            Need(meshPaths.Length==15&&materialPaths.Length==5);
            var meshes=meshPaths.Select(x=>AssetDatabase.LoadAssetAtPath<Mesh>(x)).ToArray();
            var materials=materialPaths.Select(x=>AssetDatabase.LoadAssetAtPath<Material>(x)).ToArray();
            Need(meshes.All(x=>x!=null)&&materials.All(x=>x!=null));
            const string folder="Assets/WM01DirectBindings";Need(!AssetDatabase.IsValidFolder(folder));AssetDatabase.CreateFolder("Assets","WM01DirectBindings");
            var paths=new string[p.bindings.Length];
            for(int i=0;i<paths.Length;i++){
                var x=p.bindings[i];Need(x.mesh>=0&&x.mesh<15&&x.material>=0&&x.material<5&&x.source_instances>0&&meshes[x.mesh].subMeshCount==1);
                var go=new GameObject("WM01Binding"+i);
                try {
                    go.SetActive(false);
                    var f=go.AddComponent<MeshFilter>();f.sharedMesh=meshes[x.mesh];
                    var r=go.AddComponent<MeshRenderer>();r.sharedMaterials=new[]{materials[x.material]};r.enabled=false;
                    paths[i]=folder+"/Binding"+i+".prefab";Need(!File.Exists(paths[i]));
                    var saved=PrefabUtility.SaveAsPrefabAsset(go,paths[i]);
                    Need(saved!=null&&!saved.activeSelf&&saved.GetComponent<MeshFilter>().sharedMesh==meshes[x.mesh]
                        &&!saved.GetComponent<MeshRenderer>().enabled&&saved.GetComponent<MeshRenderer>().sharedMaterials.Length==1
                        &&saved.GetComponent<MeshRenderer>().sharedMaterial==materials[x.material]);
                }finally{UnityEngine.Object.DestroyImmediate(go);}
            }
            AssetDatabase.SaveAssets();return paths;
        }
    }
}
