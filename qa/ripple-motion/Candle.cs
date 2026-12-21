using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"ripple.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int W=64,H=32;
    float Seed(int layer,int x,int y){
        return (layer==0?1:-1)*(1+((x*17+y*11)%97))/128f;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        Shader s=Resources.Load<Shader>("D860");
        if(!s || !s.isSupported)return false;
        var m=new Material(s);
        if(m.passCount!=1)return false;
        var reader=new Texture2D(W,H,TextureFormat.RGBAFloat,false,true);
        var buffers=new RenderTexture[3];
        for(int i=0;i<3;i++){
            var rt=new RenderTexture(W,H,0,RenderTextureFormat.RHalf,RenderTextureReadWrite.Linear);
            rt.enableRandomWrite=true;
            rt.filterMode=FilterMode.Bilinear;
            rt.wrapMode=TextureWrapMode.Clamp;
            if(!rt.Create() || rt.format!=RenderTextureFormat.RHalf)return false;
            buffers[i]=rt;
        }
        int test=0,total=0;
        foreach(var offset in new[]{Vector2.zero,new Vector2(3,-2),new Vector2(-4,1),new Vector2(.5f,-1.5f)}){
            for(int layer=0;layer<2;layer++){
                for(int y=0;y<H;y++)for(int x=0;x<W;x++)
                    reader.SetPixel(x,y,new Color(Seed(layer,x,y),0,0,1));
                reader.Apply();
                Graphics.Blit(reader,buffers[layer]);
            }
            // MoveSimulation: previous minus current X/Z, 16 pixels per unit.
            var move=new Vector3(-offset.x/16f,0,-offset.y/16f);
            m.SetVector("_Offset",new Vector4(-move.x*16,-move.z*16,0,0));
            for(int i=0;i<2;i++){
                Graphics.Blit(buffers[i],buffers[2],m,0);
                var tmp=buffers[i];buffers[i]=buffers[2];buffers[2]=tmp;
            }
            for(int layer=0;layer<2;layer++){
                RenderTexture.active=buffers[layer];
                reader.ReadPixels(new Rect(0,0,W,H),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                int bad=0,changed=0;
                for(int y=0;y<H;y++)for(int x=0;x<W;x++){
                    float u=Mathf.Clamp(x+offset.x,0,W-1),v=Mathf.Clamp(y+offset.y,0,H-1);
                    int l=(int)u,r=Mathf.Min(l+1,W-1),b=(int)v,t=Mathf.Min(b+1,H-1);
                    float expected=Mathf.Lerp(Mathf.Lerp(Seed(layer,l,b),Seed(layer,r,b),u-l),
                        Mathf.Lerp(Seed(layer,l,t),Seed(layer,r,t),u-l),v-b);
                    float actual=pixels[y*W+x].r;
                    if(!(Mathf.Abs(actual-expected)<.001f))bad++;
                    if(Mathf.Abs(actual-Seed(layer,x,y))>.001f)changed++;
                }
                Report("RAFT_RIPPLE_RGB "+test+" "+layer+" "+changed+" "+bad);
                total+=bad;
                if((test==0)!=(changed==0))total++;
            }
            test++;
        }
        return total==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_RIPPLE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_RIPPLE_PASS vulkan linear":"RAFT_RIPPLE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_RIPPLE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
