using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"optid.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Texture2D Image(int width,int height,System.Func<int,int,Color> sample){
        var tex=new Texture2D(width,height,TextureFormat.RGBAFloat,false,true);
        tex.filterMode=FilterMode.Point;
        tex.wrapMode=TextureWrapMode.Clamp;
        for(int y=0;y<height;y++)for(int x=0;x<width;x++)tex.SetPixel(x,y,sample(x,y));
        tex.Apply(false,true);
        return tex;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear || !SystemInfo.usesReversedZBuffer)return false;
        Shader shader=Resources.Load<Shader>("D2446");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        var cam=new GameObject("DeferredProbe").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.nearClipPlane=.25f;cam.farClipPlane=64;
        cam.targetTexture=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,1,.5f),new Vector3(1,1,.5f),new Vector3(1,-1,.5f)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var scene=new Color(.25f,.375f,.625f,.5f);
        m.SetTexture("_RefractionTex",Image(2,2,(x,y)=>scene));
        m.SetTexture("_CameraGBufferTexture0",Image(N,N,(x,y)=>new Color(.5f,.375f,.25f,(x<N/2?1.5f:3.5f)/256)));
        m.SetTexture("_CameraGBufferTexture1",Image(2,2,(x,y)=>new Color(.125f,.125f,.125f,.5f)));
        m.SetTexture("_CameraGBufferTexture2",Image(2,2,(x,y)=>new Color(.5f,.5f,0,1)));

        m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(GL.GetGPUProjectionMatrix(cam.projectionMatrix,true)*cam.worldToCameraMatrix).inverse);
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        m.SetTexture("_CameraDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2)));
        m.SetTexture("_WaterlessDepthTexture",Image(N,N,(x,y)=>Color.white*raw(5)));
        m.SetTexture("_WaterColorTex",Image(2,2,(x,y)=>new Color(.125f,.25f,.375f,1)));
        var props=new MaterialPropertyBlock();
        props.SetFloat("_EdgeBlendFactorInv",1);
        // Original FinalColorMix samples lookup row 0 at v=.125, using GBuffer0 alpha.
        var common=new Color(.125f,.25f,.375f,.125f);
        var variant=new Color(1.25f,1.5f,1.75f,.125f);
        Color[][] frames=new Color[6][];
        for(int phase=0;phase<frames.Length;phase++){
            m.SetTexture("_GlobalWaterLookupTex",Image(256,4,(x,y)=>{
                bool change=phase==4?y!=0:y==0 && (phase==3 || (phase==1 && x==1) || (phase==2 && x==3));
                return change?variant:common;
            }));
            using(var cmd=new CommandBuffer()){
                cmd.SetRenderTarget(output);
                cmd.ClearRenderTarget(false,true,Color.clear);
                cmd.DrawMesh(quad,Matrix4x4.identity,m,0,0,props);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            frames[phase]=reader.GetPixels();
        }
        int bad=0,left=0,right=0,drift=0;
        for(int i=0;i<N*N;i++){
            Color a=frames[0][i],b=frames[3][i];
            bool first=i%N<N/2;
            Vector4 delta=a-b;
            if(!(delta.sqrMagnitude<1e6f)||a.a!=1||b.a!=1)bad++;
            if(!frames[1][i].Equals(first?b:a)||!frames[2][i].Equals(first?a:b))bad++;
            if(!frames[4][i].Equals(a))bad++;
            if(!frames[5][i].Equals(a))drift++;
            if(delta.sqrMagnitude>1e-6f){if(first)left++;else right++;}
        }
        Report("RAFT_OPTID_RGB "+left+" "+right+" "+bad+" "+drift);
        return bad==0 && drift==0 && left==N*N/2 && right==N*N/2;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_OPTID_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_OPTID_PASS vulkan linear":"RAFT_OPTID_FAIL response"); }
        catch(System.Exception e){Report("RAFT_OPTID_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
