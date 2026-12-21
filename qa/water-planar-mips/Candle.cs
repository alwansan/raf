using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_PLANARMIP_STAGE engine");}
    void Awake(){Report("RAFT_PLANARMIP_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"planarmip.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    Color Reference(int x,int y,int w,int h,float peak){
        float u=(x+.5f)/w-.5f,v=(y+.5f)/h-.5f;
        return new Color(x<w/2?peak:0,y<h/2?1:0,(x/4+y/4)%2,Mathf.Max(0,1-4*(u*u+v*v)));
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var utility=Resources.Load<Shader>("D2450");
        if(!utility||!utility.isSupported)return false;
        var lodShader=Resources.Load<Shader>("ReadLevel");
        if(!lodShader||!lodShader.isSupported)return false;
        var sampleLevel=new Material(lodShader);
        var mat=new Material(utility);
        if(mat.passCount!=1)return false;
        int errors=0;
        for(int route=0;route<2;route++){
            var format=route==0?RenderTextureFormat.ARGB32:RenderTextureFormat.ARGBHalf;
            float peak=route==0?1:4;
            var baseline=new Color[2731];
            for(int step=0;step<3;step++){
                int w=step==1?32:64,h=step==1?64:32;
                var seed=new Texture2D(w,h,TextureFormat.RGBAFloat,false,true);
                seed.filterMode=FilterMode.Point;
                for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                    var sample=Reference(x,y,w,h,peak);
                    sample.a=0;
                    seed.SetPixel(x,y,sample);
                }
                seed.Apply(false,true);
                var source=RenderTexture.GetTemporary(w,h,0,format,RenderTextureReadWrite.Linear);
                var output=new RenderTexture(w,h,0,format,RenderTextureReadWrite.Linear);
                output.useMipMap=true;output.autoGenerateMips=true;
                output.filterMode=FilterMode.Trilinear;output.wrapMode=TextureWrapMode.Clamp;
                if(!output.Create()||output.mipmapCount!=7||source.format!=format||output.format!=format)return false;
                Graphics.Blit(seed,source);
                Graphics.Blit(source,output,mat,0);
                RenderTexture.active=null;
                RenderTexture.ReleaseTemporary(source);
                int bad=0,alpha=0,drift=0,reads=0,disagree=0,cropMismatch=0;
                Color[] original=null;
                for(int mip=0;mip<7;mip++){
                    int mw=Mathf.Max(1,w>>mip),mh=Mathf.Max(1,h>>mip);
                    int sx=w/mw,sy=h/mh;
                    var reader=new Texture2D(mw,mh,TextureFormat.RGBAFloat,false,true);
                    // Read only single-level targets for the verdict. Compare the raw copy
                    // with a separate explicit-LOD shader sample before the legacy control.
                    var single=RenderTexture.GetTemporary(mw,mh,0,format,RenderTextureReadWrite.Linear);
                    if(single.useMipMap||single.format!=format)return false;
                    var rect=new Rect(0,0,mw,mh);
                    Graphics.CopyTexture(output,0,mip,single,0,0);
                    RenderTexture.active=single;
                    reader.ReadPixels(rect,0,0);
                    var pixels=reader.GetPixels();
                    RenderTexture.active=null;
                    sampleLevel.SetFloat("_Level",mip);
                    Graphics.Blit(output,single,sampleLevel,0);
                    RenderTexture.active=single;
                    reader.ReadPixels(rect,0,0);
                    var sampled=reader.GetPixels();
                    RenderTexture.active=null;
                    RenderTexture.ReleaseTemporary(single);
                    if(mip==0)original=pixels;
                    Graphics.SetRenderTarget(output,mip);
                    reader.ReadPixels(rect,0,0);
                    var legacy=reader.GetPixels();
                    RenderTexture.active=null;
                    Destroy(reader);
                    for(int y=0;y<mh;y++)for(int x=0;x<mw;x++){
                        Color expected=Color.clear;
                        for(int dy=0;dy<sy;dy++)for(int dx=0;dx<sx;dx++)
                            expected+=Reference(x*sx+dx,y*sy+dy,w,h,peak);
                        expected/=sx*sy;
                        Color a=pixels[y*mw+x];
                        Vector4 difference=a-sampled[y*mw+x];
                        if(!(difference.sqrMagnitude<.000001f))disagree++;
                        if(!legacy[y*mw+x].Equals(original[y*w+x]))cropMismatch++;
                        float tol=route==0?.002f*(mip+1):.0005f*(mip+1);
                        if(!(Mathf.Abs(a.r-expected.r)<=tol&&Mathf.Abs(a.g-expected.g)<=tol&&Mathf.Abs(a.b-expected.b)<=tol))bad++;
                        if(!(Mathf.Abs(a.a-expected.a)<=tol))alpha++;
                        if(step==0)baseline[reads]=a;
                        if(step==2&&!baseline[reads].Equals(a))drift++;
                        reads++;
                    }
                    Report("RAFT_PLANARMIP_STAGE mip "+(route*3+step)+" "+mip+" "+bad+" "+alpha);
                }
                Report("RAFT_PLANARMIP_RGB "+(route*3+step)+" "+reads+" "+bad+" "+alpha+" "+drift);
                Report("RAFT_PLANARMIP_STAGE compare "+(route*3+step)+" "+disagree+" "+cropMismatch);
                if(reads!=2731||disagree!=0)errors++;
                errors+=bad+alpha+drift;
                output.Release();Destroy(output);Destroy(seed);
            }
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_PLANARMIP_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_PLANARMIP_PASS vulkan linear":"RAFT_PLANARMIP_FAIL response"); }
        catch(System.Exception e){Report("RAFT_PLANARMIP_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
