using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

// Uses the common private Android fixture's scene entry point.
public class Candle : MonoBehaviour
{
    Camera cam;
    RenderTexture target;
    Texture2D reader;
    const string P="_Azure_";
    void Load(string name,int size,bool cube=false,bool mips=false)
    {
        byte[] bytes=Resources.Load<TextAsset>(name).bytes;
        Texture tex;
        if(cube)
        {
            var map=new Cubemap(size,GraphicsFormat.R8G8B8A8_UNorm,TextureCreationFlags.None);
            for(int i=0;i<6;i++) map.SetPixelData(bytes,0,(CubemapFace)i,i*size*size*4);
            map.Apply(false,true);
            tex=map;
        }
        else
        {
            var map=new Texture2D(size,size,TextureFormat.RGBA32,mips,true);
            map.LoadRawTextureData(bytes);
            map.Apply(false,true);
            tex=map;
        }
        Shader.SetGlobalTexture(P+name,tex);
    }
    Color32[] Draw(float exposure,float density)
    {
        Shader.SetGlobalFloat(P+"Exposure",exposure);
        Shader.SetGlobalFloat(P+"DynamicCloudLayer1Density",density);
        cam.Render();
        RenderTexture.active=target;
        reader.ReadPixels(new Rect(0,0,160,96),0,0);
        RenderTexture.active=null;
        return reader.GetPixels32();
    }
    int Delta(Color32[] a,Color32[] b)
    {
        int n=0;
        for(int i=0;i<a.Length;i++)
            if(Mathf.Abs(a[i].r-b[i].r)+Mathf.Abs(a[i].g-b[i].g)+Mathf.Abs(a[i].b-b[i].b)>3) n++;
        return n;
    }
    void Start()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_SKY_FAIL graphics"); return; }
        var shader=Resources.Load<Shader>("sky");
        if(!shader || !shader.isSupported) { Debug.Log("RAFT_SKY_FAIL shader"); return; }
        Load("MoonTexture",512,false,true);
        Load("SunTexture",256);
        Load("CloudNoise",1024);
        Load("StarNoiseTexture",256,true);
        Load("StarfieldTexture",512,true);
        // Controlled inputs for sensitivity measurements only, not a captured weather profile.
        foreach(string m in new[]{"Sun","Moon","Star","Noise","RelativeSun","Up"})
            Shader.SetGlobalMatrix(P+m+"Matrix",Matrix4x4.identity);
        var sun=new Vector3(.4f,.65f,.6f).normalized;
        Shader.SetGlobalVector(P+"SunDirection",sun);
        Shader.SetGlobalVector(P+"MoonDirection",-sun);
        Shader.SetGlobalVector(P+"Br",new Vector3(.0000058f,.0000135f,.0000331f));
        Shader.SetGlobalVector(P+"Bm",new Vector3(.000021f,.000021f,.000021f));
        Shader.SetGlobalVector(P+"MieG",new Vector3(.36f,1.64f,1.6f));
        Shader.SetGlobalVector(P+"StarfieldColorBalance",Vector3.one);
        foreach(string key in new[]{"RayleighColor","MieColor","SunDiskColor","MoonColor","MoonBrightColor"})
            Shader.SetGlobalColor(P+key,Color.white);
        Shader.SetGlobalColor(P+"DynamicCloudLayer1Color1",new Color(.15f,.2f,.56f));
        Shader.SetGlobalColor(P+"DynamicCloudLayer1Color2",new Color(1,.66f,.45f));
        foreach(string key in new[]{"SunSize","MoonSize","SunDiskIntensity","LightSpeed","MoonBrightRange","MoonEmission","StarfieldIntensity","MilkyWayIntensity"})
            Shader.SetGlobalFloat(P+key,1);
        Shader.SetGlobalFloat(P+"DynamicCloudLayer1Altitude",5);
        Shader.SetGlobalFloat(P+"Pi",Mathf.PI);
        Shader.SetGlobalFloat(P+"Pi316",3/(16*Mathf.PI));
        Shader.SetGlobalFloat(P+"Pi14",1/(4*Mathf.PI));
        Shader.SetGlobalFloat(P+"Kr",8400);
        Shader.SetGlobalFloat(P+"Km",1200);
        Shader.SetGlobalFloat(P+"Scattering",15);
        Shader.SetGlobalFloat(P+"NightIntensity",.1f);
        cam=gameObject.AddComponent<Camera>();
        cam.enabled=false;
        cam.allowHDR=false;
        cam.transform.rotation=Quaternion.Euler(-28,0,0);
        cam.clearFlags=CameraClearFlags.Skybox;
        RenderSettings.skybox=new Material(shader);
        target=new RenderTexture(160,96,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        cam.targetTexture=target;
        reader=new Texture2D(160,96,TextureFormat.RGBA32,false,true);
        var a=Draw(1,.5f);
        int light=Delta(a,Draw(.05f,.5f)),cloud=Delta(a,Draw(1,.95f)),repeat=Delta(a,Draw(1,.5f));
        int pink=0;
        foreach(var pixel in a) if(pixel.r>210 && pixel.g<55 && pixel.b>210) pink++;
        Debug.Log("RAFT_SKY_RGB "+light+" "+cloud+" "+repeat+" "+pink);
        Debug.Log(light>150 && cloud>150 && repeat==0 && pink<15 ? "RAFT_SKY_PASS vulkan linear" : "RAFT_SKY_FAIL response");
    }
}
