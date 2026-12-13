// Editor-only inventory of authenticated disposable scenes. No runtime invocation,
// forced selection, scene mutation, or disclosure of proprietary type/path identifiers.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;

namespace RaftIndependentProof
{
    public sealed class RaftProofOriginalModuleInventory
    {
        readonly string run;
        readonly Dictionary<Type,List<string>> scripts=new Dictionary<Type,List<string>>();
        readonly Dictionary<string,List<string>> playerSources=new Dictionary<string,List<string>>(StringComparer.Ordinal);
        readonly Dictionary<string,List<string>> plugins=new Dictionary<string,List<string>>(StringComparer.Ordinal);
        readonly Dictionary<Type,string> maps=new Dictionary<Type,string>();
        int sceneCount,moduleCount,systemCount,menuCount;
        static string B(bool b){return b?"true":"false";}
        static void Need(bool b){if(!b)throw new InvalidOperationException("module inventory bound");}
        static string Full(string path){return Path.GetFullPath(path);}
        static string Sha(string path)
        {
            using(var h=SHA256.Create())
            using(var f=File.OpenRead(path))return Convert.ToBase64String(h.ComputeHash(f));
        }
        static bool Asset(string path,string extension)
        {
            return !String.IsNullOrEmpty(path) && path.StartsWith("Assets/",StringComparison.Ordinal) &&
                path.EndsWith(extension,StringComparison.OrdinalIgnoreCase) &&
                Full(path).StartsWith(Full("Assets")+Path.DirectorySeparatorChar,StringComparison.Ordinal) &&
                File.Exists(path);
        }
        public RaftProofOriginalModuleInventory(string id)
        {
            run=id;
            foreach(var a in CompilationPipeline.GetAssemblies(AssembliesType.Player))
            {
                if(String.IsNullOrEmpty(a.name))continue;
                List<string> list;
                if(!playerSources.TryGetValue(a.name,out list))playerSources.Add(a.name,list=new List<string>());
                list.AddRange(a.sourceFiles.Select(Full));
            }
            var all=MonoImporter.GetAllRuntimeMonoScripts();
            Need(all.Length<=100000);
            foreach(var script in all)
            {
                if(!script)continue;
                try
                {
                    var type=script.GetClass();
                    var path=AssetDatabase.GetAssetPath(script);
                    if(type==null || !Asset(path,".cs"))continue;
                    List<string> list;
                    if(!scripts.TryGetValue(type,out list))scripts.Add(type,list=new List<string>());
                    if(!list.Contains(Full(path)))list.Add(Full(path));
                }
                catch(Exception){} // unresolved scripts are not admitted by the mapping.
            }
            foreach(var path in AssetDatabase.GetAllAssetPaths().Where(p=>p.StartsWith("Assets/",StringComparison.Ordinal)&&p.EndsWith(".dll",StringComparison.OrdinalIgnoreCase)))
            {
                try
                {
                    if(!Asset(path,".dll") || !(AssetImporter.GetAtPath(path) is PluginImporter))continue;
                    string identity=AssemblyName.GetAssemblyName(path).FullName;
                    List<string> list;
                    if(!plugins.TryGetValue(identity,out list))plugins.Add(identity,list=new List<string>());
                    if(!list.Contains(path))list.Add(path);
                }
                catch(Exception){} // no fallback to a simple assembly name.
            }
        }
        string Mapping(Type type)
        {
            if(type==null)return "UNAVAILABLE";
            string cached;
            if(maps.TryGetValue(type,out cached))return cached;
            string result="NO_EXACT_MAPPING";
            try
            {
                if(type.Assembly==typeof(BaseInputModule).Assembly)result="UGUI";
                else
                {
                    List<string> sources,player;
                    if(scripts.TryGetValue(type,out sources) && sources.Count!=1)result="SOURCE_AMBIGUOUS";
                    else if(sources!=null && sources.Count==1 && playerSources.TryGetValue(type.Assembly.GetName().Name,out player) &&
                        player.Count(x=>String.Equals(x,sources[0],StringComparison.Ordinal))==1)
                        result="PLAYER_SOURCE_EXACT";
                    else
                    {
                        List<string> candidates;
                        if(plugins.TryGetValue(type.Assembly.GetName().FullName,out candidates))
                        {
                            if(candidates.Count!=1)result="PLUGIN_AMBIGUOUS";
                            else
                            {
                                var path=candidates[0];
                                var importer=AssetImporter.GetAtPath(path) as PluginImporter;
                                if(importer==null || !importer.GetCompatibleWithPlatform(BuildTarget.Android))
                                    result="PLUGIN_NOT_ANDROID";
                                else
                                {
                                    var loaded=type.Assembly.Location;
                                    result=File.Exists(loaded) && Sha(loaded)==Sha(path)?
                                        "PLUGIN_ANDROID_BYTES_EXACT":"PLUGIN_ANDROID_IDENTITY_ONLY";
                                }
                            }
                        }
                    }
                }
            }
            catch(Exception){result="UNAVAILABLE";}
            maps.Add(type,result);return result;
        }
        Type ProcessOwner(Type t)
        {
            try
            {
                if(!RaftProofModuleProcessAudit.Describe(t).valid)return null;
                var m=t.GetMethod("Process",BindingFlags.Instance|BindingFlags.Public,null,Type.EmptyTypes,null);
                return m==null?null:m.DeclaringType;
            }
            catch(Exception){return null;}
        }
        public void Observe(Scene scene,int index,bool menu)
        {
            Need(scene.IsValid() && scene.isLoaded && index==sceneCount && index>=0 && index<40);
            var roots=scene.GetRootGameObjects();
            var systems=roots.SelectMany(g=>g.GetComponentsInChildren<EventSystem>(true)).Where(x=>x).ToArray();
            var modules=roots.SelectMany(g=>g.GetComponentsInChildren<BaseInputModule>(true)).Where(x=>x).ToArray();
            Need(systems.Length<=256 && modules.Length<=256 && systemCount+systems.Length<=1024 && moduleCount+modules.Length<=1024);
            int n=0,active=0,associated=0;
            foreach(var module in modules)
            {
                Need(module.gameObject.scene==scene);
                var local=module.GetComponents<EventSystem>().Where(x=>x && x.gameObject.scene==scene).ToArray();
                Need(local.Length<=256 && local.All(x=>systems.Contains(x)));
                var localActive=local.Count(x=>x.enabled && x.gameObject.activeInHierarchy);
                bool enabled=module.enabled, hierarchy=module.gameObject.activeInHierarchy;
                if(enabled && hierarchy)active++;
                if(local.Length==1 && localActive==1 && enabled && hierarchy)associated++;
                var t=module.GetType();var q=RaftProofModuleProcessAudit.Describe(t);
                var owner=ProcessOwner(t);
                Debug.Log("RAFT_ORIGINAL_MODULE_ROW run="+run+" scene="+index+" ordinal="+(++n)+
                    " menu="+B(menu)+" enabled="+B(enabled)+" hierarchy="+B(hierarchy)+
                    " systems="+local.Length+" active_systems="+localActive+
                    " status="+q.status+" lineage="+q.lineage+" module="+q.moduleOrigin+
                    " process="+q.processOrigin+" declaration="+q.declaration+
                    " module_map="+Mapping(t)+" process_map="+Mapping(owner));
            }
            Debug.Log("RAFT_ORIGINAL_MODULE_SCENE run="+run+" scene="+index+" menu="+B(menu)+
                " systems="+systems.Length+" active_systems="+systems.Count(x=>x.enabled && x.gameObject.activeInHierarchy)+
                " modules="+modules.Length+" enabled_active="+active+" associated_active="+associated);
            sceneCount++;moduleCount+=modules.Length;systemCount+=systems.Length;if(menu)menuCount++;
        }
        public void Finish()
        {
            Need(sceneCount==40);
            Debug.Log("RAFT_ORIGINAL_MODULE_SUMMARY run="+run+" scenes="+sceneCount+
                " menu_scenes="+menuCount+" systems="+systemCount+" modules="+moduleCount+
                " editor_only=true live_current=false process_invoked=false");
        }
    }
}
