using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_PLANARFILTER_STAGE engine");}
    void Awake(){Report("RAFT_PLANARFILTER_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"planarfilter.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    Color Reference(int x,int y,int w,int h,float peak){
        float u=(x+.5f)/w-.5f,v=(y+.5f)/h-.5f;
        return new Color(x<w/2?peak:0,y<h/2?1:0,(x/4+y/4)%2,Mathf.Max(0,1-4*(u*u+v*v)));
    }
    Color Filter(Color[] pixels,int width,int height,float u,float v){
        float x=Mathf.Clamp(u*width-.5f,0,width-1),y=Mathf.Clamp(v*height-.5f,0,height-1);
        int l=(int)x,r=Mathf.Min(l+1,width-1),b=(int)y,t=Mathf.Min(b+1,height-1);
        var lo=Color.Lerp(pixels[b*width+l],pixels[b*width+r],x-l);
        var hi=Color.Lerp(pixels[t*width+l],pixels[t*width+r],x-l);
        return Color.Lerp(lo,hi,y-b);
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
            var baseline=new Color[12288];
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
                int bad=0,alpha=0,drift=0,reads=0;
                var chain=new Color[7][];
                for(int m=0;m<7;m++){
                    int mw=Mathf.Max(1,w>>m),mh=Mathf.Max(1,h>>m);
                    var single=RenderTexture.GetTemporary(mw,mh,0,format,RenderTextureReadWrite.Linear);
                    Graphics.CopyTexture(output,0,m,single,0,0);
                    RenderTexture.active=single;
                    var raw=new Texture2D(mw,mh,TextureFormat.RGBAFloat,false,true);
                    raw.ReadPixels(new Rect(0,0,mw,mh),0,0);
                    chain[m]=raw.GetPixels();
                    RenderTexture.active=null;
                    Destroy(raw);RenderTexture.ReleaseTemporary(single);
                }
                var result=RenderTexture.GetTemporary(w,h,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
                var reader=new Texture2D(w,h,TextureFormat.RGBAFloat,false,true);
                for(int m=0;m<6;m++){
                    float f=(1+m%3)*.25f;
                    float du=m%2==0?.125f:-.125f,dv=m%2==0?-.0625f:.0625f;
                    sampleLevel.SetFloat("_Level",m+f);
                    sampleLevel.SetVector("_ShiftUV",new Vector4(du,dv,0,0));
                    Graphics.Blit(output,result,sampleLevel,0);
                    RenderTexture.active=result;
                    reader.ReadPixels(new Rect(0,0,w,h),0,0);
                    RenderTexture.active=null;
                    var actual=reader.GetPixels();
                    int sensitive=0,edge=0;
                    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                        float u=(x+.5f)/w+du,v=(y+.5f)/h+dv;
                        var a=Filter(chain[m],Mathf.Max(1,w>>m),Mathf.Max(1,h>>m),u,v);
                        var b=Filter(chain[m+1],Mathf.Max(1,w>>(m+1)),Mathf.Max(1,h>>(m+1)),u,v);
                        Color expected=Color.Lerp(a,b,f),got=actual[y*w+x];
                        Vector4 delta=a-b;
                        if(delta.sqrMagnitude>.01f)sensitive++;
                        if(u<0||u>1||v<0||v>1)edge++;
                        float tol=route==0?.009f:.002f;
                        if(!(Mathf.Abs(got.r-expected.r)<=tol&&Mathf.Abs(got.g-expected.g)<=tol&&Mathf.Abs(got.b-expected.b)<=tol))bad++;
                        if(!(Mathf.Abs(got.a-expected.a)<=tol))alpha++;
                        if(step==0)baseline[reads]=got;
                        if(step==2&&!baseline[reads].Equals(got))drift++;
                        reads++;
                    }
                    Report("RAFT_PLANARFILTER_STAGE transition "+(route*3+step)+" "+m+" "+sensitive+" "+edge+" "+bad+" "+alpha);
                    if(sensitive==0||edge!=368)errors++;
                }
                Destroy(reader);RenderTexture.ReleaseTemporary(result);
                Report("RAFT_PLANARFILTER_RGB "+(route*3+step)+" "+reads+" "+bad+" "+alpha+" "+drift);
                if(reads!=12288)errors++;
                errors+=bad+alpha+drift;
                output.Release();Destroy(output);Destroy(seed);
            }
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_PLANARFILTER_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_PLANARFILTER_PASS vulkan linear":"RAFT_PLANARFILTER_FAIL response"); }
        catch(System.Exception e){Report("RAFT_PLANARFILTER_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
