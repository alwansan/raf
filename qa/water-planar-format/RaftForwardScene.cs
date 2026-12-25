using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;

// Modify only temporary player scene copies, before Awake installs command buffers.
public sealed class RaftForwardScene : IProcessSceneWithReport {
    public int callbackOrder { get { return 9900; } }
    public void OnProcessScene(Scene scene,BuildReport report){
        if(report==null||report.summary.platform!=BuildTarget.Android)return;
        int cameras=0,waters=0,disabled=0,terrainChanges=0;
        foreach(var root in scene.GetRootGameObjects()){
            // Use Unity's CPU-built terrain patches, retaining TerrainData, colliders,
            // material, quality settings and all original shader variants.
            foreach(var terrain in root.GetComponentsInChildren<UnityEngine.Terrain>(true)){
                if(!terrain.drawInstanced || !terrain.drawHeightmap)continue;
                terrain.drawInstanced=false;
                if(terrain.drawInstanced)throw new BuildFailedException("Terrain patch selection failed");
                terrainChanges++;
            }
            foreach(var cam in root.GetComponentsInChildren<Camera>(true)){
                if(cam.targetTexture!=null)continue;
                cam.renderingPath=RenderingPath.Forward;
                cam.allowHDR=false;
                cam.allowMSAA=false;
                cameras++;
            }
            foreach(var behaviour in root.GetComponentsInChildren<MonoBehaviour>(true)){
                if(!behaviour)continue;
                string name=behaviour.GetType().FullName;
                if(name=="UltimateWater.WaterCamera"){
                    var data=new SerializedObject(behaviour);
                    var mode=data.FindProperty("_RenderMode");
                    if(mode==null||mode.propertyType!=SerializedPropertyType.Enum||
                       mode.enumNames.Length<1||mode.enumNames[0]!="DefaultQueue")
                        throw new BuildFailedException("Unexpected water rendering mode");
                    mode.enumValueIndex=0;
                    var depth=data.FindProperty("_RenderWaterDepth");
                    if(depth!=null)depth.boolValue=true;
                    data.ApplyModifiedPropertiesWithoutUndo();
                    waters++;
                }
                if(name=="UnityEngine.PostProcessing.PostProcessingBehaviour"||
                   name=="VolumetricLightRenderer"||name=="VolumetricLight"||
                   name=="ReflectionProbeUpdater"){
                    behaviour.enabled=false;
                    disabled++;
                }
            }
        }
        Debug.Log("RAFT_FORWARD_SCENE cameras="+cameras+" waters="+waters+" effects="+disabled+" terrainCPU="+terrainChanges);
    }
}
