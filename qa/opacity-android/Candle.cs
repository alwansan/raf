using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    Camera cam;
    Mesh mesh;
    RenderTexture rt;
    Texture2D pixels;
    int Draw(Color color)
    {
        mesh.colors=new[]{color,color,color,color};
        cam.Render();
        RenderTexture.active=rt;
        pixels.ReadPixels(new Rect(0,0,128,128),0,0);
        pixels.Apply();
        RenderTexture.active=null;
        int sum=0;
        foreach(var c in pixels.GetPixels32()) sum+=c.r+c.g+c.b;
        return sum;
    }
    void Start()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_SMOKE_FAIL device"); return; }
        cam=new GameObject("TestCamera").AddComponent<Camera>();
        cam.enabled=false;
        cam.transform.position=new Vector3(0,0,-5);
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=Color.black;
        cam.orthographic=true;
        cam.orthographicSize=1;
        cam.allowHDR=false;
        rt=new RenderTexture(128,128,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        cam.targetTexture=rt;
        pixels=new Texture2D(128,128,TextureFormat.RGBA32,false,true);
        mesh=new Mesh();
        mesh.vertices=new[]{new Vector3(-.9f,-.9f,0),new Vector3(-.9f,.9f,0),new Vector3(.9f,.9f,0),new Vector3(.9f,-.9f,0)};
        mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        mesh.triangles=new[]{0,1,2,0,2,3};
        gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
        var rendererComponent=gameObject.AddComponent<MeshRenderer>();
        var mask=Load("mask",512,true);
        var noise=Load("noise",1024,true);
        var shader=Resources.Load<Shader>("smoke");
        if(!shader || !shader.isSupported) { Debug.Log("RAFT_SMOKE_FAIL shader"); return; }
        var values=new float[14];
        System.Buffer.BlockCopy(Resources.Load<TextAsset>("values").bytes,0,values,0,56);
        var mat=new Material(shader);
        mat.shaderKeywords=new string[0];
        string[] keys={"_AlphaMultiplier","_Distance","_Falloff","_Intensity","_InvFade","_OpacityClamp","_TransitionDistance","_Turbulence_Tiling","_UV_Slide1","_UV_Slide2"};
        for(int i=0;i<keys.Length;i++) mat.SetFloat(keys[i],values[i]);
        mat.SetColor("_TintColor",new Color(values[10],values[11],values[12],values[13]));
        mat.SetTexture("_MainTex",noise);
        mat.SetTexture("_MainTexture",mask);
        rendererComponent.sharedMaterial=mat;
        bool pass=true;
        for(int bg=0;bg<2;bg++)
        {
            cam.backgroundColor=bg==0 ? Color.black : Color.white;
            Color contrast=bg==0 ? Color.white : Color.black;
            rendererComponent.enabled=false;
            int empty=Draw(contrast);
            rendererComponent.enabled=true;
            int original=Draw(contrast);
            mat.SetFloat("_OpacityClamp",0f);
            int zero=Draw(contrast);
            mat.SetFloat("_OpacityClamp",values[5]);
            int restored=Draw(contrast);
            Debug.Log("RAFT_SMOKE_RGB "+bg+" "+empty+" "+original+" "+zero+" "+restored);
            pass &= original!=empty && zero==empty && restored==original;
        }
        Debug.Log(pass ? "RAFT_SMOKE_PASS control" : "RAFT_SMOKE_FAIL control");
    }

    Texture2D Load(string id,int size,bool mips)
    {
        var tex=new Texture2D(size,size,TextureFormat.RGBA32,mips,false);
        tex.LoadRawTextureData(Resources.Load<TextAsset>(id).bytes);
        tex.Apply(false,true);
        tex.filterMode=FilterMode.Bilinear;
        tex.wrapMode=TextureWrapMode.Repeat;
        return tex;
    }
}
