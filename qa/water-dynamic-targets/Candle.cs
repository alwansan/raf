using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_DYNTARGET_STAGE engine");}
    void Awake(){Report("RAFT_DYNTARGET_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"dyntarget.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D865");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        var cam=new GameObject("Overlay").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.orthographic=true;
        cam.aspect=1;cam.orthographicSize=1;cam.nearClipPlane=.1f;cam.farClipPlane=10;
        var output=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        cam.targetTexture=output;
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,0),new Vector3(-1,1,0),new Vector3(1,1,0),new Vector3(1,-1,0)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        if(SystemInfo.supportedRenderTargetCount<2)return false;
        int errors=0;
        for(int route=0;route<4;route++){
            var displacement=(route&1)==0?RenderTextureFormat.ARGBHalf:RenderTextureFormat.ARGBFloat;
            var normals=(route&2)==0?RenderTextureFormat.RGHalf:RenderTextureFormat.RGFloat;
            var targets=new[]{new RenderTexture(N,N,24,displacement,RenderTextureReadWrite.Linear),
                new RenderTexture(N,N,0,normals,RenderTextureReadWrite.Linear)};
            var ids=new RenderTargetIdentifier[2];
            for(int j=0;j<2;j++){
                if(!targets[j].Create()||targets[j].format!=(j==0?displacement:normals))return false;
                ids[j]=new RenderTargetIdentifier(targets[j]);
            }
            var expanded=new RenderTexture(N,N,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            if(!expanded.Create()||expanded.format!=RenderTextureFormat.ARGBFloat)return false;
            bool half=normals==RenderTextureFormat.RGHalf;
            var native=new Texture2D(N,N,half?TextureFormat.RGHalf:TextureFormat.RGFloat,false,true);
            if(native.graphicsFormat!=targets[1].graphicsFormat)return false;
            Report("RAFT_DYNTARGET_STAGE route "+route);
            var background=new Color(.125f,.25f,.375f,.5f);
            System.Func<int,int,float> wave=(x,y)=>
                ((Mathf.Clamp(x,0,N-1)%8-4)*2+(Mathf.Clamp(y,0,N-1)%8-4))/32f;
            m.SetTexture("_SimulationMatrix",Image(N,N,(x,y)=>new Color(wave(x,y),1,0,1)));
            Color[][] first=new Color[2][];
            for(int phase=0;phase<7;phase++){
                float amplitude=phase==1?0:1;
                float multiplier=phase==2?0:2;
                int step=phase==3?2:1;
                bool fade=phase==4||phase==5;
                float power=phase==5?4:2;
                m.SetFloat("_Amplitude",amplitude);
                m.SetFloat("_Multiplier",multiplier);
                m.SetFloat("_Spread",(float)step/N);
                m.SetFloat("_Fadeout",fade?1:0);
                m.SetFloat("_FadePower",power);
                using(var cmd=new CommandBuffer()){
                    cmd.SetRenderTarget(ids,ids[0]);
                    cmd.ClearRenderTarget(true,true,background);
                    cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*2),m,0,0);
                    cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                    try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
                }
                int bad=0,leaks=0,drift=0;
                for(int j=0;j<2;j++){
                    RenderTexture.active=targets[j];
                    reader.ReadPixels(new Rect(0,0,N,N),0,0);
                    RenderTexture.active=null;
                    var pixels=reader.GetPixels();
                    if(j==1){
                        // Read the two stored components without CPU RG-to-RGBA conversion.
                        RenderTexture.active=targets[1];
                        native.ReadPixels(new Rect(0,0,N,N),0,0,false);
                        RenderTexture.active=null;
                        byte[] data=native.GetRawTextureData();
                        int stride=half?2:4;
                        if(data.Length!=N*N*2*stride)return false;
                        System.Func<int,float> channel=k=>half?
                            Mathf.HalfToFloat(System.BitConverter.ToUInt16(data,k*stride)):
                            System.BitConverter.ToSingle(data,k*stride);
                        // GPU sampling supplies the missing blue and alpha components.
                        Graphics.Blit(targets[1],expanded);
                        RenderTexture.active=expanded;
                        reader.ReadPixels(new Rect(0,0,N,N),0,0);
                        RenderTexture.active=null;
                        var sampled=reader.GetPixels();
                        int directRG=0,directBA=0,disagree=0;
                        for(int i=0;i<pixels.Length;i++){
                            float r=channel(2*i),g=channel(2*i+1);
                            if(pixels[i].r!=r||pixels[i].g!=g)directRG++;
                            if(pixels[i].b!=0||pixels[i].a!=1)directBA++;
                            if(!(Mathf.Abs(sampled[i].r-r)<.001f&&Mathf.Abs(sampled[i].g-g)<.001f))disagree++;
                            pixels[i]=new Color(r,g,sampled[i].b,sampled[i].a);
                        }
                        Report("RAFT_DYNTARGET_STAGE read "+(7*route+phase)+" "+directRG+" "+directBA+" "+disagree);
                        bad+=disagree;
                    }
                    if(phase==0)first[j]=pixels;
                    int mismatch=0,flipped=0;
                    for(int i=0;i<pixels.Length;i++){
                        int x=i%N,y=i/N;
                        float u=(2*x+1f)/N-1,v=(2*y+1f)/N-1;
                        float weight=fade?1-Mathf.Pow(Mathf.Min(1,Mathf.Sqrt(u*u+v*v)),power):1;
                        for(int orientation=0;orientation<2;orientation++){
                            int row=orientation==0?y:N-1-y;
                            Color expected=j==0?background:new Color(background.r,background.g,0,1);
                            if(j==0)expected.g+=wave(x,row)*amplitude*weight;
                            if(j==1){
                                expected.r+=(wave(x+step,row)-wave(x-step,row))*multiplier*weight;
                                expected.g+=(wave(x,row+step)-wave(x,row-step))*multiplier*weight;
                            }
                            Vector4 d=pixels[i]-expected;
                            if(!(d.sqrMagnitude<4e-6f)){
                                if(orientation==0)mismatch++;else flipped++;
                            }
                        }
                        if(j==0&&(pixels[i].b!=background.b||pixels[i].a!=background.a||pixels[i].r!=background.r))leaks++;
                        if(j==1&&(pixels[i].b!=0||pixels[i].a!=1))leaks++;
                        if(phase==6&&!pixels[i].Equals(first[j][i]))drift++;
                    }
                    Report("RAFT_DYNTARGET_STAGE target "+(7*route+phase)+" "+j+" "+mismatch+" "+flipped);
                    bad+=mismatch;
                }
                Report("RAFT_DYNTARGET_RGB "+(7*route+phase)+" "+(2*N*N)+" "+bad+" "+leaks+" "+drift);
                errors+=bad+leaks+drift;
            }
            expanded.Release();
            Destroy(native);
            foreach(var target in targets)target.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DYNTARGET_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DYNTARGET_PASS vulkan linear":"RAFT_DYNTARGET_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DYNTARGET_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
