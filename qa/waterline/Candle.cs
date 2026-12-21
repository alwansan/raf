using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"line.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    // Use symmetric stripes to isolate the two-texel sample distance
    // independently of the guest render target's vertical orientation.
    int Code(int pos,int phase){
        int i=Mathf.Clamp(pos,0,N-1);
        int k=Mathf.Min(i,N-1-i);
        return phase==0 ? k*4+(k%3==0?1:0) : 255-4*k-(k%5==0?1:0);
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        Shader shader=Resources.Load<Shader>("D869");
        if(!shader || !shader.isSupported || !SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.R8))return false;
        var m=new Material(shader);
        if(m.passCount!=4)return false;
        var mesh=new Mesh();
        mesh.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,3,.5f),new Vector3(3,-1,.5f)};
        mesh.uv=new[]{new Vector2(0,1),new Vector2(0,-1),new Vector2(2,1)};
        mesh.triangles=new[]{0,1,2};
        var src=new Texture2D(N,N,TextureFormat.R8,false,true);
        src.filterMode=FilterMode.Point;
        src.wrapMode=TextureWrapMode.Clamp;
        var output=new RenderTexture(N,N,0,RenderTextureFormat.R8,RenderTextureReadWrite.Linear);
        if(!output.Create() || output.format!=RenderTextureFormat.R8)return false;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        for(int phase=0;phase<2;phase++)for(int axis=0;axis<2;axis++){
            var codes=new byte[N*N];
            for(int i=0;i<codes.Length;i++)codes[i]=(byte)Code(axis==0?i%N:i/N,phase);
            src.LoadRawTextureData(codes);
            src.Apply(false,false);
            m.SetTexture("_UnderwaterMask2",src);
            m.SetVector("_MainTex_TexelSize",new Vector4(1f/N,1f/N,N,N));
            using(var cmd=new CommandBuffer()){
                cmd.SetRenderTarget(output);
                cmd.ClearRenderTarget(false,true,Color.gray);
                cmd.DrawMesh(mesh,Matrix4x4.identity,m,0,3);
                Graphics.ExecuteCommandBuffer(cmd);
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            int bad=0,changed=0,wet=0;
            for(int i=0;i<pixels.Length;i++){
                int x=axis==0?i%N:i/N;
                int center=Code(x,phase)&1;
                int votes=center+(Code(x-2,phase)&1)+(Code(x+2,phase)&1);
                int expected=votes>=2?1:0;
                wet+=expected;
                if(expected!=center)changed++;
                if(pixels[i].r!=expected)bad++;
            }
            Report("RAFT_LINE_RGB "+phase+" "+axis+" "+wet+" "+changed+" "+bad);
            if(wet==0 || wet==N*N || changed==0 || bad!=0)errors++;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_LINE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_LINE_PASS vulkan linear":"RAFT_LINE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_LINE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
