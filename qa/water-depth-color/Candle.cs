using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"depthcolor.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D2407");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        var colorShader=Resources.Load<Shader>("D2431");
        if(!colorShader||!colorShader.isSupported)return false;
        var mix=new Material(colorShader);
        int waterless=Shader.PropertyToID("_WaterlessDepthTexture");
        var background=new Color(32/255f,192/255f,128/255f,64/255f);
        var sceneColor=Image(N,N,(x,y)=>background);
        mix.SetTexture("_CameraGBufferTextureOriginal0",sceneColor);
        mix.SetTexture("_GlobalWaterLookupTex",Image(256,4,(x,y)=>new Color(y==3?(x==1?.25f:1f):.125f,.5f,0,1)));
        var padded=new RenderTexture(N+1,N,0,RenderTextureFormat.Default,RenderTextureReadWrite.Linear);
        padded.filterMode=FilterMode.Point;
        padded.wrapMode=TextureWrapMode.Clamp;
        var result=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        if(!padded.Create()||padded.sRGB||!result.Create())return false;
        Color[][] controls=new Color[3][];
        Report("RAFT_DEPTHCOLOR_STAGE passes "+m.passCount);
        if(m.passCount!=6)return false;
        var triangle=new Mesh();
        triangle.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,3,.5f),new Vector3(3,-1,.5f)};
        triangle.uv=new[]{new Vector2(0,1),new Vector2(0,-1),new Vector2(2,1)};
        triangle.triangles=new[]{0,1,2};
        int camera=Shader.PropertyToID("_CameraDepthTexture");
        int water=Shader.PropertyToID("_WaterDepthTexture");
        int errors=0;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        for(int route=0;route<2;route++){
            var surfaces=new RenderTexture[2];
            for(int k=0;k<2;k++){
                bool z=k<2 && route==1;
                var format=z?RenderTextureFormat.Depth:RenderTextureFormat.RFloat;
                var rt=new RenderTexture(N,N,z?32:0,format,RenderTextureReadWrite.Linear);
                rt.filterMode=FilterMode.Point;
                if(!rt.Create()||rt.format!=format)return false;
                surfaces[k]=rt;
            }

            for(int phase=0;phase<3;phase++){
                int offset=phase==1?1:0;
                // Mirrored rows preserve the same reference under vertical UV inversion.
                System.Func<int,int,int> region=(x,y)=>(x+Mathf.Min(y,N-1-y)/4+offset)%4;
                var original=Image(N,N,(x,y)=>Color.white*.5f);
                var wave=Image(N,N,(x,y)=>Color.white*(region(x,y)+1)/4f);
                mix.SetTexture("_CameraGBufferTexture0",Image(N,N,(x,y)=>
                    new Color(.875f,96/255f,160/255f,region(x,y)==2?1.5f/256:3.5f/256)));
                using(var cmd=new CommandBuffer()){
                    cmd.SetGlobalTexture(camera,new RenderTargetIdentifier(original));
                    cmd.SetGlobalTexture(water,new RenderTargetIdentifier(wave));
                    // DepthModule.Process preserves scene depth, then combines water.
                    for(int k=0;k<2;k++){
                        cmd.SetRenderTarget(surfaces[k]);
                        cmd.ClearRenderTarget(route==1,route==0,Color.clear);
                        cmd.DrawMesh(triangle,Matrix4x4.identity,m,0,route*3+k);
                    }
                    cmd.SetGlobalTexture(camera,new RenderTargetIdentifier(surfaces[1]));
                    cmd.SetGlobalTexture(waterless,new RenderTargetIdentifier(surfaces[0]));
                    cmd.Blit(sceneColor,padded,mix,0);
                    cmd.Blit(padded,result);
                    Graphics.ExecuteCommandBuffer(cmd);
                }
                RenderTexture.active=result;
                reader.ReadPixels(new Rect(0,0,N,N),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                int bad=0,leaks=0,drift=0,different=0;
                if(route==0)controls[phase]=pixels;
                for(int i=0;i<N*N;i++){
                    int zone=region(i%N,i/N);
                    Color expected=zone<2?background:new Color((zone==2?48:192)/255f,96/255f,160/255f,1);
                    Vector4 delta=pixels[i]-expected;
                    if(!(delta.sqrMagnitude<1e-6f)){
                        if(zone<2)leaks++;else bad++;
                    }
                    if(!pixels[i].Equals(controls[phase][i]))different++;
                    if(phase==2&&!pixels[i].Equals(controls[0][i]))drift++;
                }
                Report("RAFT_DEPTHCOLOR_RGB "+route+" "+phase+" "+pixels.Length+" "+leaks+" "+bad+" "+different+" "+drift);
                errors+=leaks+bad+different+drift;
            }
            foreach(var rt in surfaces)rt.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DEPTHCOLOR_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DEPTHCOLOR_PASS vulkan linear":"RAFT_DEPTHCOLOR_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DEPTHCOLOR_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
