using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    const int N=64;
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"compose.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var shader=Resources.Load<Shader>("D892");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        var input=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        input.filterMode=FilterMode.Point;
        input.wrapMode=TextureWrapMode.Clamp;
        // Keep the large mask sentinels in full precision. Adjacent values
        // distinguish both strict inequalities in the original fragment code.
        float[] codes={0,699999,700000,700001,800000,899999,900000,900001};
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)
            input.SetPixel(x,y,new Color(2,.3f,codes[x%8],(x/8)/8f));
        input.Apply();
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        output.Create();
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int id=Shader.PropertyToID("_SubtractiveMask");
        int bad=0,leaks=0;
        foreach(float prior in new[]{0f,.375f,1f}){
            using(var cmd=new CommandBuffer()){
                cmd.SetGlobalTexture(id,new RenderTargetIdentifier(input));
                cmd.SetRenderTarget(output);
                cmd.ClearRenderTarget(false,true,new Color(prior,.25f,.5f,.75f));
                cmd.Blit(new RenderTargetIdentifier(id),new RenderTargetIdentifier(output),m,0);
                Graphics.ExecuteCommandBuffer(cmd);
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            for(int i=0;i<pixels.Length;i++){
                int x=i%N;
                float z=codes[x%8];
                // Blend SrcAlpha SrcColor, ColorMask R.
                float expected=z>900000 ? prior*((x/8)/8f) : prior+(z>700000 && z<900000?1:0);
                Color v=pixels[i];
                if(!(Mathf.Abs(v.r-expected)<.001f))bad++;
                if(v.g!=.25f || v.b!=.5f || v.a!=.75f)leaks++;
            }
            Report("RAFT_COMPOSE_RGB "+Mathf.RoundToInt(prior*1000)+" "+pixels.Length+" "+bad+" "+leaks);
        }
        return bad==0 && leaks==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_COMPOSE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_COMPOSE_PASS vulkan linear":"RAFT_COMPOSE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_COMPOSE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
