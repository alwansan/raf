// Source-free Unity editor controls. Never load original scenes or dispatch kernels.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

public static class MipImportValidation
{
    const string Priv="/github/workspace/gt-mip-import-private";
    const string Root="Assets/Probe";
    const string Field="slot";
    const long Local=7200000;
    const string Missing="abcdef0123456789abcdef0123456789";
    static readonly string[] Variants={"base","type2","repaired","missing","wronglocal","decoy"};
    [Serializable] sealed class Query
    {
        public string runId,scriptGuid,targetGuid,decoyGuid;
        public string[] shaderGuids,componentIds,sceneHashes;
    }
    [Serializable] sealed class Result
    {
        public string runId,unityVersion,phase;
        public bool guardVerified,vulkan,authoredOnly,sourceFilesUnchanged;
        public int importedShaders,exactScriptObjects,sceneOpens,objectIds,serializedFields;
        public int[] exactTarget=new int[6],nullValue=new int[6],exactDecoy=new int[6],other=new int[6];
        public bool production,device,XAPK,dispatchExecuted,originalSceneLoaded,runtimeBindingVerified;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_scene_consumer_control_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var p=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();Need(p.Length==1&&p[0]+1<a.Length);return a[p[0]+1];}
    static string Absolute(string p){Need(p.StartsWith("Assets/",StringComparison.Ordinal));return Path.Combine(Application.dataPath,p.Substring(7));}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=1024*1024);using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();}
    static string Guid(UnityEngine.Object o,long local)
    {
        Need(o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out string g,out long n)&&n==local&&Regex.IsMatch(g,@"^[0-9a-f]{32}$"));
        AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out string result,out long ignored);
        return result;
    }
    static string ScenePath(int scene,int variant)=>Root+"/"+Variants[variant]+scene+".unity";
    static string ShaderPath(int i)=>Root+"/shader"+i+".compute";
    static string Slot(string guid,long local,int kind)=>"  "+Field+": {fileID: "+local+", guid: "+guid+", type: "+kind+"}";
    static string ExactReplace(string text,string from,string to)
    {
        Need(Regex.Matches(text,Regex.Escape(from)).Count==3);
        return text.Replace(from,to);
    }
    static void EmptyScene(){EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);}
    static string Id(GTSceneConsumer c)
    {
        var id=GlobalObjectId.GetGlobalObjectIdSlow(c);
        Need(id.targetObjectId!=0);
        return id.targetObjectId.ToString(System.Globalization.CultureInfo.InvariantCulture);
    }
    static Query Create(string run)
    {
        Need(!Directory.Exists(Absolute(Root))&&!File.Exists(Absolute(Root)+".meta"));
        Directory.CreateDirectory(Absolute(Root));
        const string shader="#pragma kernel GTControl\n#pragma only_renderers vulkan\n#pragma target 5.0\nRWStructuredBuffer<uint> outputData;\n[numthreads(1,1,1)] void GTControl(uint3 id:SV_DispatchThreadID){outputData[id.x]=id.x;}\n";
        for(int i=0;i<7;i++)File.WriteAllText(Absolute(ShaderPath(i)),shader,new UTF8Encoding(false));
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        var shaders=Enumerable.Range(0,7).Select(i=>AssetDatabase.LoadAssetAtPath<ComputeShader>(ShaderPath(i))).ToArray();
        var guids=shaders.Select(s=>Guid(s,Local)).ToArray();
        Need(guids.Distinct().Count()==7&&!guids.Contains(Missing)&&string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(Missing)));
        EditorSettings.serializationMode=SerializationMode.ForceText;
        var q=new Query{runId=run,targetGuid=guids[0],decoyGuid=guids[1],shaderGuids=guids,componentIds=new string[9],sceneHashes=new string[18]};
        q.scriptGuid=Guid(AssetDatabase.LoadAssetAtPath<MonoScript>("Assets/GTSceneConsumer.cs"),11500000);
        for(int i=0;i<3;i++)
        {
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var components=new GTSceneConsumer[3];
            for(int j=0;j<3;j++)
            {
                var go=new GameObject("Authored"+j);
                go.SetActive(false);
                var c=go.AddComponent<GTSceneConsumer>();c.slot=shaders[0];components[j]=c;
            }
            Need(EditorSceneManager.SaveScene(scene,ScenePath(i,0)));
            for(int j=0;j<3;j++)q.componentIds[i*3+j]=Id(components[j]);
            Need(components.Select(Id).Distinct().Count()==3);
            EmptyScene();
            string baseline=new UTF8Encoding(false,true).GetString(File.ReadAllBytes(Absolute(ScenePath(i,0))));
            var slot=Slot(q.targetGuid,Local,3);
            Need(Regex.Matches(baseline,Regex.Escape(slot)).Count==3);
            string type2=ExactReplace(baseline,slot,Slot(q.targetGuid,Local,2));
            string repaired=ExactReplace(type2,Slot(q.targetGuid,Local,2),slot);
            Need(repaired==baseline);
            string[] variants={baseline,type2,repaired,ExactReplace(baseline,slot,Slot(Missing,Local,3)),ExactReplace(baseline,slot,Slot(q.targetGuid,Local+1,3)),ExactReplace(baseline,slot,Slot(q.decoyGuid,Local,3))};
            for(int k=1;k<6;k++)File.WriteAllText(Absolute(ScenePath(i,k)),variants[k],new UTF8Encoding(false));
            for(int k=0;k<6;k++)q.sceneHashes[i*6+k]=Hash(Absolute(ScenePath(i,k)));
        }
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        File.WriteAllText(Path.Combine(Priv,"fixture.json"),JsonUtility.ToJson(q,true));
        return q;
    }
    static void Inspect(Query q,Result r)
    {
        Need(q!=null&&q.runId==r.runId&&q.shaderGuids.Length==7&&q.shaderGuids.Distinct().Count()==7&&q.targetGuid==q.shaderGuids[0]&&q.decoyGuid==q.shaderGuids[1]&&q.componentIds.Length==9&&q.sceneHashes.Length==18);
        Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(Missing)));
        var shaders=Enumerable.Range(0,7).Select(i=>AssetDatabase.LoadAssetAtPath<ComputeShader>(ShaderPath(i))).ToArray();
        for(int i=0;i<7;i++)
        {
            var s=shaders[i];
            Need(Guid(s,Local)==q.shaderGuids[i]&&AssetDatabase.GUIDToAssetPath(q.shaderGuids[i])==ShaderPath(i)&&AssetImporter.GetAtPath(ShaderPath(i)).GetType().Name=="ComputeShaderImporter");
            Need(s.HasKernel("GTControl")&&s.FindKernel("GTControl")==0);
            s.GetKernelThreadGroupSizes(0,out uint x,out uint y,out uint z);Need(x==1&&y==1&&z==1);
            foreach(var asset in AssetDatabase.LoadAllAssetsAtPath(ShaderPath(i)))
                if(asset!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(asset,out string g,out long n))Need(n!=Local+1);
            r.importedShaders++;
        }
        var script=AssetDatabase.LoadAssetAtPath<MonoScript>("Assets/GTSceneConsumer.cs");
        Need(Guid(script,11500000)==q.scriptGuid&&script.GetClass()==typeof(GTSceneConsumer));
        for(int i=0;i<3;i++)for(int k=0;k<6;k++)
        {
            string path=ScenePath(i,k);
            Need(Hash(Absolute(path))==q.sceneHashes[i*6+k]);
            var scene=EditorSceneManager.OpenScene(path,OpenSceneMode.Single);
            Need(scene.IsValid()&&scene.isLoaded&&scene.path==path);
            r.sceneOpens++;
            var roots=scene.GetRootGameObjects().OrderBy(g=>g.name,StringComparer.Ordinal).ToArray();
            Need(roots.Length==3);
            for(int j=0;j<3;j++)
            {
                var go=roots[j];Need(go.name=="Authored"+j&&!go.activeSelf&&go.transform.childCount==0);
                var all=go.GetComponents<GTSceneConsumer>();Need(all.Length==1);
                var c=all[0];Need(Id(c)==q.componentIds[i*3+j]);r.objectIds++;
                Need(MonoScript.FromMonoBehaviour(c)==script);r.exactScriptObjects++;
                var so=new SerializedObject(c);var field=so.FindProperty(Field);
                Need(field!=null&&field.propertyType==SerializedPropertyType.ObjectReference);
                var value=field.objectReferenceValue;Need(value==c.slot);r.serializedFields++;
                if(value==null)r.nullValue[k]++;
                else if(value==shaders[0]&&Guid(value,Local)==q.targetGuid)r.exactTarget[k]++;
                else if(value==shaders[1]&&Guid(value,Local)==q.decoyGuid)r.exactDecoy[k]++;
                else r.other[k]++;
            }
            EmptyScene();
            Need(Hash(Absolute(path))==q.sceneHashes[i*6+k]);
        }
        Need(r.sceneOpens==18&&r.objectIds==54&&r.exactScriptObjects==54&&r.serializedFields==54);
        Need(r.exactTarget[0]==9&&r.exactTarget[2]==9&&r.exactDecoy[5]==9&&r.nullValue[3]==9);
        // type2 and wrong-local behavior are measured, not presumed.
        for(int k=0;k<6;k++)Need(r.exactTarget[k]+r.nullValue[k]+r.exactDecoy[k]+r.other[k]==9);
        r.sourceFilesUnchanged=Enumerable.Range(0,3).All(i=>Enumerable.Range(0,6).All(k=>Hash(Absolute(ScenePath(i,k)))==q.sceneHashes[i*6+k]));
        Need(r.sourceFilesUnchanged);
    }
    public static void Run()
    {
        var r=new Result{unityVersion=Application.unityVersion,phase="guard"};
        bool restart=Environment.GetCommandLineArgs().Contains("-gtSceneRestart");
        string output=Path.Combine(Priv,restart?"restart-result.json":"result.json");
        try
        {
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&r.unityVersion=="2021.3.45f2"&&Arg("-gtMipPrivate")==Priv&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId&&!File.Exists(output));
            r.guardVerified=true;r.authoredOnly=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.supportsComputeShaders;Need(r.vulkan);
            r.phase="fixture";
            if(restart)Need(Arg("-gtSceneRestart")=="true"&&File.Exists(Path.Combine(Priv,"result.json")));
            var q=restart?JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"fixture.json"))):Create(r.runId);
            r.phase="inspect";Inspect(q,r);r.phase="complete";
        }
        catch(Exception){}
        finally
        {
            try{File.WriteAllText(output,JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"?0:1);}
        }
    }
}
