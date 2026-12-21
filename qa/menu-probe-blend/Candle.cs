using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_CUBEBLEND_STAGE engine");}
    void Awake(){Report("RAFT_CUBEBLEND_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"cubeblend.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    RenderTexture Cube(int n){
        var t=new RenderTexture(n,n,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default);
        t.dimension=TextureDimension.Cube;
        t.antiAliasing=1;t.useMipMap=true;t.autoGenerateMips=true;
        t.wrapMode=TextureWrapMode.Clamp;t.filterMode=FilterMode.Bilinear;t.anisoLevel=0;
        return t.Create()?t:null;
    }
    Color Pixel(RenderTexture cube,int face,Texture2D reader){
        var saved=RenderTexture.active;
        Graphics.SetRenderTarget(cube,0,(CubemapFace)face);
        reader.ReadPixels(new Rect(cube.width/2,cube.height/2,1,1),0,0);
        RenderTexture.active=saved;
        return reader.GetPixel(0,0);
    }
    void Fill(RenderTexture cube,Color color){
        var saved=RenderTexture.active;
        for(int face=0;face<6;face++){
            Graphics.SetRenderTarget(cube,0,(CubemapFace)face);
            GL.Clear(true,true,color);
        }
        RenderTexture.active=saved;
        cube.GenerateMips();
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear){
            Report("RAFT_CUBEBLEND_FAIL device");yield break;
        }
        var reader=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
        var saved=RenderSettings.customReflection;
        int errors=0;
        for(int phase=0;phase<6;phase++){
            int n=phase%3==0?16:phase%3==1?32:8;
            QualitySettings.masterTextureLimit=phase<3?1:0;
            var start=Cube(n);var end=Cube(n);var combined=Cube(n);var check=Cube(n);
            if(!start||!end||!combined||!check){Report("RAFT_CUBEBLEND_FAIL create");yield break;}
            var current=new Cubemap(n,TextureFormat.RGBA32,true);
            Fill(start,Color.red);Fill(end,Color.green);
            var first=new Color[6];var last=new Color[6];
            int bad=0,copy=0,drift=0,reads=0;
            Report("RAFT_CUBEBLEND_STAGE size "+phase+" "+n+" "+combined.mipmapCount+" "+current.mipmapCount);
            for(int step=0;step<6;step++){
                float amount=step==5?0:step*.25f;
                if(!ReflectionProbe.BlendCubemap(start,end,amount,combined)){
                    Report("RAFT_CUBEBLEND_FAIL blend");yield break;
                }
                Graphics.CopyTexture(combined,current);
                RenderSettings.customReflection=current;
                yield return null;
                Fill(check,Color.blue);
                Graphics.CopyTexture(current,check);
                for(int face=0;face<6;face++){
                    Color a=Pixel(combined,face,reader),b=Pixel(check,face,reader);
                    if(step==0)first[face]=a;
                    if(!(a.b<.02f&&a.r>=0&&a.g>=0&&a.r<=1&&a.g<=1))bad++;
                    if((step==0||step==5)&&!(a.r>.95f&&a.g<.05f))bad++;
                    if(step==4&&!(a.g>.95f&&a.r<.05f))bad++;
                    if(step>0&&step<=4&&!(a.r<last[face].r&&a.g>last[face].g))bad++;
                    if(!a.Equals(b)||RenderSettings.customReflection!=current)copy++;
                    if(step==5&&!a.Equals(first[face]))drift++;
                    last[face]=a;
                    reads++;
                }
                Report("RAFT_CUBEBLEND_STAGE sample "+phase+" "+step+" "+Mathf.RoundToInt(last[0].r*255)+" "+Mathf.RoundToInt(last[0].g*255));
            }
            Report("RAFT_CUBEBLEND_RGB "+phase+" "+reads+" "+bad+" "+copy+" "+drift);
            errors+=bad+copy+drift;
            RenderSettings.customReflection=saved;
            foreach(var t in new[]{start,end,combined,check}){t.Release();Destroy(t);}
            Destroy(current);
            yield return null;
        }
        Report(errors==0?"RAFT_CUBEBLEND_PASS vulkan linear":"RAFT_CUBEBLEND_FAIL response");
    }
}
