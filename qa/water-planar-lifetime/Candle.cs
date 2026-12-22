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
    const int W=32,H=16;
    void Paint(RenderTexture target,Color color){
        RenderTexture.active=target;
        GL.Clear(true,true,color);
        RenderTexture.active=null;
    }
    System.Collections.IEnumerator Run(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear){
            Report("RAFT_PLANEDEPTH_FAIL device");yield break;
        }
        var shader=Resources.Load<Shader>("D2450");
        if(!shader||!shader.isSupported){Report("RAFT_PLANEDEPTH_FAIL shader");yield break;}
        var mat=new Material(shader);
        var output=new RenderTexture(W,H,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var allocator=new Allocator(output);
        var reader=new Texture2D(W,H,TextureFormat.RGBAFloat,false,true);
        var first=allocator.Allocate();
        var second=allocator.Allocate();
        var held=allocator.Allocate();
        var a=first.Texture;var b=second.Texture;var live=held.Texture;
        if(a==b||b==live||a==live||a.depth!=16||b.depth!=16||live.depth!=16){
            Report("RAFT_PLANEDEPTH_FAIL alias");yield break;
        }
        Paint(a,Color.green);Paint(b,Color.blue);Paint(live,Color.red);
        first.Dispose();second.Dispose();
        int start=Time.frameCount,errors=0;
        var end=new WaitForEndOfFrame();
        for(int frame=0;frame<8;frame++){
            yield return end;
            int age=Time.frameCount-start;
            int mask=(a?1:0)+(b?2:0)+(live?4:0);
            Report("RAFT_PLANEDEPTH_STAGE lifetime "+frame+" "+age+" "+mask);
            if(age!=frame||mask!=(frame<=3?7:frame==4?6:4)||!live||!live.IsCreated()){
                Report("RAFT_PLANEDEPTH_FAIL lifetime");yield break;
            }
            Graphics.Blit(live,output,mat,0);
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,W,H),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            int bad=0,alpha=0;
            for(int i=0;i<pixels.Length;i++){
                Color p=pixels[i];
                if(p.r!=1||p.g!=0||p.b!=0)bad++;
                float u=(i%W+.5f)/W-.5f,v=(i/W+.5f)/H-.5f;
                if(!(Mathf.Abs(p.a-Mathf.Max(0,1-4*(u*u+v*v)))<.001f))alpha++;
            }
            Report("RAFT_PLANEDEPTH_RGB "+frame+" "+pixels.Length+" "+bad+" "+alpha+" 0");
            errors+=bad+alpha;
            if(frame==5){
                var fresh=allocator.Allocate();
                if(!fresh.Texture||fresh.Texture==live||fresh.Texture.depth!=16){
                    Report("RAFT_PLANEDEPTH_FAIL replacement");yield break;
                }
                Paint(fresh.Texture,Color.green);
                fresh.Dispose();
            }
            if(frame<7)yield return null;
        }
        held.Dispose();
        output.Release();Destroy(output);
        Report(errors==0?"RAFT_PLANEDEPTH_PASS vulkan linear":"RAFT_PLANEDEPTH_FAIL response");
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        yield return null;
        var test=Run();
        while(true){
            bool next;
            try{next=test.MoveNext();}
            catch(System.Exception e){Report("RAFT_PLANEDEPTH_FAIL "+e.GetType().Name.ToLowerInvariant());next=false;}
            if(!next)yield break;
            yield return test.Current;
        }
    }
}
