using System;
using System.IO;
using UnityEditor;
using UnityEngine;
namespace RaftGT {
    public static class QualityEditorProbe {
        [Serializable] sealed class State {
            public string[] names;
            public int index, pixelLightCount;
            public float lodBias, shadowDistance;
        }
        [Serializable] sealed class Result {
            public string runId, version, target, phase, errorType;
            public State before, after;
            public bool ordinarySaveAssetsReturned;
        }
        static string Arg(string key) {
            var a=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(a,key);
            if(i<0||i+1>=a.Length)throw new InvalidOperationException("arg");
            return a[i+1];
        }
        static State Observe() {
            return new State {
                names=QualitySettings.names,
                index=QualitySettings.GetQualityLevel(),
                pixelLightCount=QualitySettings.pixelLightCount,
                lodBias=QualitySettings.lodBias,
                shadowDistance=QualitySettings.shadowDistance
            };
        }
        public static void Validate() {
            string project=Directory.GetParent(Application.dataPath).FullName;
            string output=Path.Combine(project,"ProbeResults");
            Directory.CreateDirectory(output);
            var r=new Result{phase="entry"};int exit=2;
            try {
                r.runId=Arg("-gtQualityRunId");
                r.version=Application.unityVersion;
                r.target=EditorUserBuildSettings.activeBuildTarget.ToString();
                string priv=Path.Combine(Directory.GetParent(project).FullName,"gt-quality-editor-private");
                if(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()!=r.runId ||
                   r.version!="2021.3.45f2" || r.target!="Android")throw new InvalidOperationException("scope");
                r.phase="observe";
                r.before=Observe();
                r.phase="save";
                // No SetQualityLevel, forced dirty, or setting mutation.
                AssetDatabase.SaveAssets();
                r.ordinarySaveAssetsReturned=true;
                r.after=Observe();
                r.phase="complete";exit=0;
            } catch(Exception e) {
                r.errorType=e.GetType().Name;
                Debug.Log("GT_QUALITY_EDITOR_INCONCLUSIVE="+r.errorType);
            } finally {
                File.WriteAllText(Path.Combine(output,"editor.json"),JsonUtility.ToJson(r));
                EditorApplication.Exit(exit);
            }
        }
    }
}
