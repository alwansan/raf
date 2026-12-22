using UltimateWater.Internal;
using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_PLANEDEPTH_STAGE engine");}
    void Awake(){Report("RAFT_PLANEDEPTH_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"planedepth.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var camera=new GameObject("Projection").AddComponent<Camera>();
        camera.enabled=false;camera.nearClipPlane=.1f;camera.farClipPlane=100;
        var binding=new Binding();
        var a=RenderTexturesCache.GetTemporary(64,32,0,RenderTextureFormat.ARGBHalf,true,false,true);
        var b=RenderTexturesCache.GetTemporary(32,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
        if(!a.Texture.Create()||!b.Texture.Create()||a.Texture==b.Texture)return false;
        int errors=0;
        Matrix4x4 first=Matrix4x4.zero;
        for(int phase=0;phase<8;phase++){
            int index=phase==7?0:phase;
            int shift=index%4;
            float scale=1f/(1<<shift);
            var current=index%2==0?a:b;
            camera.aspect=index%2==0?2f:.5f;
            camera.fieldOfView=45+index*4;
            camera.transform.SetPositionAndRotation(new Vector3(index*.25f,3,-5),Quaternion.Euler(25,index*3,0));
            camera.ResetWorldToCameraMatrix();
            var reflect=Matrix4x4.identity;
            reflect.m11=-1;reflect.m13=.14f;
            camera.worldToCameraMatrix=camera.worldToCameraMatrix*reflect;
            var block=binding.Apply(camera,current,scale);
            var matrix=block.GetMatrix("_PlanarReflectionProj");
            float bias=block.GetFloat("_PlanarReflectionMipBias");
            int wrong=0,stale=0,drift=0;
            if(phase==0)first=matrix;
            if(phase==7&&!matrix.Equals(first))drift++;
            if(block.GetTexture("_PlanarReflectionTex")!=current.Texture||!(Mathf.Abs(bias+shift)<.00001f))stale++;
            for(int i=0;i<512;i++){
                Vector3 world=new Vector3((i%32-15.5f)*.09f,.07f+(i%5)*.03f,(i/32-7.5f)*.22f);
                Vector3 expected=camera.WorldToViewportPoint(world);
                Vector4 q=matrix*new Vector4(world.x,world.y,world.z,1);
                if(!(q.w>0&&Mathf.Abs(q.x/q.w-expected.x)<.00002f&&Mathf.Abs(q.y/q.w-expected.y)<.00002f))wrong++;
            }
            Report("RAFT_PLANEDEPTH_STAGE binding "+phase+" "+current.Texture.width+" "+Mathf.RoundToInt(-bias*100));
            Report("RAFT_PLANEDEPTH_RGB "+phase+" 512 "+wrong+" "+stale+" "+drift);
            errors+=wrong+stale+drift;
        }
        a.Dispose();b.Dispose();
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        yield return null;
        try{Report(Test()?"RAFT_PLANEDEPTH_PASS vulkan linear":"RAFT_PLANEDEPTH_FAIL response");}
        catch(System.Exception e){Report("RAFT_PLANEDEPTH_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
