using UnityEngine;
using UnityEngine.SceneManagement;

// Staged only for the private Android compatibility trial.
public sealed class RaftMobileProfile : MonoBehaviour
{
    public static Vector2Int Target(int w,int h){
        if(w<=0||h<=0||Mathf.Max(w,h)<=1280)return new Vector2Int(w,h);
        float scale=1280f/Mathf.Max(w,h);
        return new Vector2Int(2*Mathf.RoundToInt(w*scale/2),2*Mathf.RoundToInt(h*scale/2));
    }
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){
        if(Application.platform!=RuntimePlatform.Android)return;
        var size=Target(Screen.width,Screen.height);
        if(size.x>0&&size.y>0&&(size.x!=Screen.width||size.y!=Screen.height))
            Screen.SetResolution(size.x,size.y,true);
        Apply();
        var host=new GameObject("RaftMobileProfile");
        DontDestroyOnLoad(host);
        host.AddComponent<RaftMobileProfile>();
    }
    static void Apply(){
        QualitySettings.vSyncCount=0;
        Application.targetFrameRate=30;
        QualitySettings.antiAliasing=0;
        QualitySettings.pixelLightCount=1;
        QualitySettings.shadows=ShadowQuality.HardOnly;
        QualitySettings.shadowDistance=Mathf.Min(QualitySettings.shadowDistance,32f);
        QualitySettings.shadowCascades=0;
        QualitySettings.realtimeReflectionProbes=false;
    }
    int samples;
    float next;
    void OnEnable(){SceneManager.sceneLoaded+=Loaded;}
    void OnDisable(){SceneManager.sceneLoaded-=Loaded;}
    void Loaded(Scene scene,LoadSceneMode mode){
        Apply(); samples=0; next=0;
    }
    void LateUpdate(){
        if(samples>=8||Time.realtimeSinceStartup<next)return;
        next=Time.realtimeSinceStartup+3;
        if(samples++==0)Apply();
        var cam=Camera.main;
        Debug.Log("RAFT_MOBILE_PROFILE size="+Screen.width+"x"+Screen.height+" fpsCap="+Application.targetFrameRate+
            " camera="+(cam?cam.actualRenderingPath.ToString():"none")+" hdr="+(cam&&cam.allowHDR)+
            " shadows="+QualitySettings.shadowDistance+" probes="+QualitySettings.realtimeReflectionProbes);
    }
}
