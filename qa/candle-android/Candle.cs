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
        { Debug.Log("RAFT_CANDLE_FAIL device"); return; }
        var shader=Resources.Load<Shader>("glow");
        if(!shader || !shader.isSupported) { Debug.Log("RAFT_CANDLE_FAIL shader"); return; }
        var mat=new Material(shader);
        var mask=new Texture2D(64,64,TextureFormat.RGBA32,true,false);
        mask.LoadRawTextureData(Resources.Load<TextAsset>("mask").bytes);
        mask.Apply(false,true);
        mat.shaderKeywords=new string[0];
        mat.SetTexture("_MainTex",mask);
        mat.SetColor("_TintColor",Color.white);
        mat.SetFloat("_InvFade",1);
        mat.SetFloat("_TransitionDistance",75);
        mat.SetFloat("_Falloff",.5f);
        mat.SetFloat("_EmissiveMultiplier",1);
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
        gameObject.AddComponent<MeshRenderer>().sharedMaterial=mat;
        int white=Draw(Color.white), black=Draw(Color.black), clear=Draw(new Color(1,1,1,0));
        int red=Draw(Color.red);
        Debug.Log("RAFT_CANDLE_RGB "+white+" "+black+" "+clear+" "+red);
        Debug.Log(white>1000 && black==0 && clear==0 && red>0 && red<white ?
            "RAFT_CANDLE_PASS vulkan linear" : "RAFT_CANDLE_FAIL response");
    }
}
