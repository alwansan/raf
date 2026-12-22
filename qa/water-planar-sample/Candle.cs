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
    void Mark(RenderTexture target,float key){
        target.autoGenerateMips=false;
        target.filterMode=FilterMode.Point;
        target.wrapMode=TextureWrapMode.Clamp;
        for(int level=0;level<target.mipmapCount;level++){
            var t=RenderTexture.GetTemporary(Mathf.Max(1,target.width>>level),Mathf.Max(1,target.height>>level),0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            RenderTexture.active=t;
            GL.Clear(false,true,new Color(key,(level+1)/8f,0,1));
            RenderTexture.active=null;
            Graphics.CopyTexture(t,0,0,target,0,level);
            RenderTexture.ReleaseTemporary(t);
        }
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
        Mark(a.Texture,.25f);Mark(b.Texture,.75f);
        var shader=Resources.Load<Shader>("Probe");
        if(!shader||!shader.isSupported)return false;
        var mat=new Material(shader);
        var output=new RenderTexture(512,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
        if(!output.Create())return false;
        var reader=new Texture2D(512,1,TextureFormat.RGBAFloat,false,true);
        Color[] first=null;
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
            var commands=new CommandBuffer();
            commands.SetRenderTarget(output);
            commands.ClearRenderTarget(false,true,Color.magenta);
            commands.DrawProcedural(Matrix4x4.identity,mat,0,MeshTopology.Triangles,3,1,block);
            Graphics.ExecuteCommandBuffer(commands);
            commands.Release();
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,512,1),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int wrong=0,stale=0,drift=0;
            for(int i=0;i<512;i++){
                Vector3 world=new Vector3((i%32-15.5f)*.09f,.07f+(i%5)*.03f,(i/32-7.5f)*.22f);
                Vector3 expected=camera.WorldToViewportPoint(world);
                var actual=pixels[i];
                if(!(Mathf.Abs(actual.r-expected.x)<.00003f&&Mathf.Abs(actual.g-expected.y)<.00003f))wrong++;
                if(actual.b!=(index%2==0?.25f:.75f)||actual.a!=(4-shift)/8f)stale++;
                if(phase==7&&!first[i].Equals(actual))drift++;
            }
            Report("RAFT_PLANEDEPTH_STAGE sample "+phase+" "+Mathf.RoundToInt(pixels[0].b*4)+" "+Mathf.RoundToInt(pixels[0].a*8));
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
