using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_CUBEMIP_STAGE engine");}
    void Awake(){Report("RAFT_CUBEMIP_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"cubemip.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    RenderTexture Cube(int n,bool automatic=true){
        var t=new RenderTexture(n,n,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default);
        t.dimension=TextureDimension.Cube;
        t.antiAliasing=1;t.useMipMap=true;t.autoGenerateMips=automatic;
        t.wrapMode=TextureWrapMode.Clamp;t.filterMode=FilterMode.Bilinear;t.anisoLevel=0;
        return t.Create()?t:null;
    }
    Color Pixel(RenderTexture cube,int face,int mip,Texture2D reader){
        var saved=RenderTexture.active;
        int size=cube.width>>mip;
        var single=RenderTexture.GetTemporary(size,size,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default);
        if(single.useMipMap||single.graphicsFormat!=cube.graphicsFormat)throw new System.InvalidOperationException();
        Graphics.CopyTexture(cube,face,mip,single,0,0);
        RenderTexture.active=single;
        reader.ReadPixels(new Rect(size/2,size/2,1,1),0,0);
        RenderTexture.active=saved;
        RenderTexture.ReleaseTemporary(single);
        return reader.GetPixel(0,0);
    }
    static readonly Color[] hues={Color.red,new Color(1,1,0,1),Color.green,Color.cyan,Color.blue,Color.magenta};
    void Fill(RenderTexture cube,int offset){
        var saved=RenderTexture.active;
        for(int face=0;face<6;face++){
            Graphics.SetRenderTarget(cube,0,(CubemapFace)face);
            GL.Clear(true,true,hues[(face+offset)%6]);
        }
        RenderTexture.active=saved;
        cube.GenerateMips();
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear){
            Report("RAFT_CUBEMIP_FAIL device");yield break;
        }
        var reader=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
        var saved=RenderSettings.customReflection;
        int errors=0;
        for(int phase=0;phase<6;phase++){
            int n=phase%3==0?16:phase%3==1?32:8;
            QualitySettings.masterTextureLimit=phase<3?1:0;
            var start=Cube(n);var end=Cube(n);var combined=Cube(n);var check=Cube(n,false);var snapshot=Cube(n,false);
            if(!start||!end||!combined||!check||!snapshot){Report("RAFT_CUBEMIP_FAIL create");yield break;}
            var current=new Cubemap(n,TextureFormat.RGBA32,true);
            Fill(start,0);Fill(end,1);
            int levels=combined.mipmapCount;
            if(levels!=current.mipmapCount||levels!=(n==16?5:n==32?6:4)){Report("RAFT_CUBEMIP_FAIL levels");yield break;}
            // A uniform face cannot detect a read from level zero. Rotate the six endpoint
            // colors by level so each face changes at every mip including the last.
            var prior=RenderTexture.active;
            for(int mip=0;mip<levels;mip++)for(int face=0;face<6;face++){
                Graphics.SetRenderTarget(snapshot,mip,(CubemapFace)face);
                GL.Clear(false,true,hues[(face+mip)%6]);
            }
            RenderTexture.active=prior;
            Graphics.CopyTexture(snapshot,check);
            int wrongLevel=0,legacyBase=0;
            for(int mip=0;mip<levels;mip++)for(int face=0;face<6;face++){
                Color expected=hues[(face+mip)%6];
                if(!Pixel(check,face,mip,reader).Equals(expected))wrongLevel++;
                if(mip==0)continue;
                Graphics.SetRenderTarget(snapshot,mip,(CubemapFace)face);
                reader.ReadPixels(new Rect(0,0,1,1),0,0);
                RenderTexture.active=prior;
                if(reader.GetPixel(0,0).Equals(hues[face]))legacyBase++;
            }
            Report("RAFT_CUBEMIP_STAGE control "+phase+" "+(levels*6)+" "+wrongLevel+" "+legacyBase);
            if(wrongLevel!=0){Report("RAFT_CUBEMIP_FAIL control");yield break;}
            var first=new Color[levels*6];
            int bad=0,copy=0,drift=0,reads=0;
            Report("RAFT_CUBEMIP_STAGE size "+phase+" "+n+" "+combined.mipmapCount+" "+current.mipmapCount);
            for(int step=0;step<6;step++){
                float amount=step==5?0:step*.25f;
                if(!ReflectionProbe.BlendCubemap(start,end,amount,combined)){
                    Report("RAFT_CUBEMIP_FAIL blend");yield break;
                }
                // Freeze the source before readback so binding a face cannot regenerate its mip chain.
                Graphics.CopyTexture(combined,snapshot);
                Graphics.CopyTexture(combined,current);
                RenderSettings.customReflection=current;
                yield return null;
                Graphics.CopyTexture(current,check);
                int stepBad=0,stepCopy=0;
                for(int mip=0;mip<levels;mip++)for(int face=0;face<6;face++){
                    int index=6*mip+face;
                    Color a=Pixel(snapshot,face,mip,reader),b=Pixel(check,face,mip,reader);
                    if(step==0)first[index]=a;
                    Color expected=Color.Lerp(hues[face],hues[(face+1)%6],amount).gamma;
                    Vector4 delta=a-expected;
                    if(!(delta.sqrMagnitude<.0004f))stepBad++;
                    if(!a.Equals(b)||RenderSettings.customReflection!=current)stepCopy++;
                    if(step==5&&!a.Equals(first[index]))drift++;
                    reads++;
                }
                bad+=stepBad;copy+=stepCopy;
                Report("RAFT_CUBEMIP_STAGE step "+phase+" "+step+" "+stepBad+" "+stepCopy);
            }
            if(reads!=36*levels)errors++;
            Report("RAFT_CUBEMIP_RGB "+phase+" "+reads+" "+bad+" "+copy+" "+drift);
            errors+=bad+copy+drift;
            RenderSettings.customReflection=saved;
            foreach(var t in new[]{start,end,combined,check,snapshot}){t.Release();Destroy(t);}
            Destroy(current);
            yield return null;
        }
        Report(errors==0?"RAFT_CUBEMIP_PASS vulkan linear":"RAFT_CUBEMIP_FAIL response");
    }
}
