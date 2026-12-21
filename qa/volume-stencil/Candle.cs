using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=96;
    Camera cam;
    Mesh mesh;
    RenderTexture rt;
    Texture2D reader;
    int draw;
    void Report(string marker){
        Debug.Log(marker);
        try {
            System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"stencil.txt"),marker+"\n");
        } catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    void Awake(){
        Application.runInBackground=true;
        Report("RAFT_STENCIL_STAGE awake");
    }
    Material Load(int id,int passes,int stencil){
        Report("RAFT_STENCIL_STAGE load "+id);
        Shader shader=Resources.Load<Shader>("D"+id);
        if(!shader || !shader.isSupported)throw new System.Exception();
        Material m=new Material(shader);
        if(m.passCount!=passes)throw new System.Exception();
        m.SetFloat("_WaterStencilId",stencil);
        if(id!=898){
            m.SetFloat("_WaterStencilIdInv",(~stencil)&255);
            m.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
        }
        return m;
    }
    Color[] Draw(Material front,Material next=null,int pass=0){
        Report("RAFT_STENCIL_STAGE render "+(++draw));
        using(var cmd=new CommandBuffer()){
            cmd.ClearRenderTarget(true,true,new Color(-1,-2,-3,.5f));
            cmd.DrawMesh(mesh,Matrix4x4.identity,front,0,0);
            if(next!=null)cmd.DrawMesh(mesh,Matrix4x4.identity,next,0,pass);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
            try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
        }
        Report("RAFT_STENCIL_STAGE read "+draw);
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    bool Test(){
        var simple=Load(857,1,1);
        var front=Load(872,2,1);
        var back=Load(898,1,1);
        var wrong=Load(898,1,2);
        var inverse=Load(898,1,254);
        var reference=Draw(simple);
        var matched=Draw(simple,back);
        var rejected=Draw(simple,wrong);
        var first=Draw(front);
        var invMatch=Draw(front,inverse);
        var invReject=Draw(front,back);
        var second=Draw(front,front,1);
        var repeat=Draw(simple);
        int covered=0,bad=0,written=0;
        for(int i=0;i<reference.Length;i++){
            Color a=reference[i],b=matched[i];
            bool inside=a.r==2;
            if(inside)covered++;
            if(!a.Equals(first[i]) || !a.Equals(rejected[i]) || !a.Equals(invReject[i]) ||
               !a.Equals(second[i]) || !a.Equals(repeat[i]) || !b.Equals(invMatch[i]))bad++;
            if(!inside){
                if(!a.Equals(new Color(-1,-2,-3,.5f)) || !a.Equals(b))bad++;
                continue;
            }
            if(a.g!=-2 || a.a!=.5f || !(a.b>=0 && a.b<=1) ||
               a.r!=b.r || a.b!=b.b || a.a!=b.a)bad++;
            if(b.g>=0 && b.g<=1)written++;
        }
        Report("RAFT_STENCIL_RGB "+covered+" "+written+" "+bad);
        return covered>0 && covered<N*N && written==covered && bad==0;
    }
    System.Collections.IEnumerator Start() {
        Report("RAFT_STENCIL_STAGE start");
        yield return null;
        try {
            if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
                throw new System.Exception();
            rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
            cam=new GameObject("Offscreen").AddComponent<Camera>();
            cam.enabled=false;cam.cullingMask=0;cam.targetTexture=rt;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.25f,.5f,.75f,1);
            cam.orthographic=true;cam.orthographicSize=1.6f;cam.aspect=1;
            cam.transform.position=new Vector3(0,2,-2);cam.transform.LookAt(Vector3.zero);
            mesh=new Mesh();
            mesh.vertices=new[]{new Vector3(-.8f,0,-.8f),new Vector3(-.8f,0,.8f),new Vector3(.8f,0,.8f),new Vector3(.8f,0,-.8f)};
            mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            mesh.triangles=new[]{0,1,2,0,2,3,2,1,0,3,2,0};mesh.RecalculateNormals();mesh.RecalculateBounds();
            bool both=Test();
            Report(both?"RAFT_STENCIL_PASS vulkan linear":"RAFT_STENCIL_FAIL response");
        } catch(System.Exception e){Report("RAFT_STENCIL_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
