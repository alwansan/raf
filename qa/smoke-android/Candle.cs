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
        var mask=Load("mask",512,false);
        mask.wrapModeU=TextureWrapMode.Clamp;
        var noise=Load("noise",1024,true);
        var zero=new Texture2D(1,1,TextureFormat.RGBA32,false);
        zero.SetPixel(0,0,Color.clear);
        zero.Apply();
        const string id="smoke";
        {
            var shader=Resources.Load<Shader>(id);
            if(!shader || !shader.isSupported) { Debug.Log("RAFT_SMOKE_FAIL shader"); return; }
            var mat=new Material(shader);
            mat.shaderKeywords=new string[0];
            mat.SetColor("_TintColor",Color.white);
            mat.SetFloat("_InvFade",1);
            mat.SetFloat("_TransitionDistance",75);
            mat.SetFloat("_Falloff",.5f);
            mat.SetFloat("_Intensity",.2f);
            mat.SetFloat("_Distance",1);
            mat.SetFloat("_Turbulence_Tiling",1);
            mat.SetFloat("_UV_Slide1",-.11f);
            mat.SetFloat("_UV_Slide2",-.11f);
            mat.SetFloat("_AlphaMultiplier",id=="fire"?2:1);
            if(id=="fire") mat.SetFloat("_BloomIntensity",1.5f);
            else mat.SetFloat("_OpacityClamp",0);
            mat.SetTexture("_MainTex",noise);
            mat.SetTexture("_MainTexture",mask);
            rendererComponent.sharedMaterial=mat;
            int baselineHits=0, diagnosticHits=0;
            foreach(int bg in new[]{0,1})
            {
                cam.backgroundColor=bg==0 ? Color.black : Color.white;
                rendererComponent.enabled=false;
                int empty=Draw(Color.white);
                rendererComponent.enabled=true;
                for(int mode=0;mode<4;mode++)
                {
                    float extra=(mode&1)==0 ? 0f : 1f;
                    mesh.SetUVs(0,new System.Collections.Generic.List<Vector4>{
                        new Vector4(0,0,extra,extra),new Vector4(0,1,extra,extra),
                        new Vector4(1,1,extra,extra),new Vector4(1,0,extra,extra)});
                    mat.SetFloat("_OpacityClamp",mode<2 ? 0f : .2f);
                    int full=Draw(Color.white), transparent=Draw(Color.clear), dark=Draw(Color.black);
                    mat.SetTexture("_MainTexture",zero);
                    int noMask=Draw(Color.white);
                    mat.SetTexture("_MainTexture",mask);
                    mat.SetTexture("_MainTex",zero);
                    int noNoise=Draw(Color.white);
                    mat.SetTexture("_MainTex",noise);
                    int restored=Draw(Color.white);
                    Debug.Log("RAFT_SMOKE_RGB "+bg+" "+mode+" "+empty+" "+full+" "+transparent+" "+dark+" "+noMask+" "+noNoise+" "+restored);
                    if(restored!=full) { Debug.Log("RAFT_SMOKE_FAIL unstable"); return; }
                    if(full!=empty || dark!=empty)
                    {
                        if(mode==0) baselineHits++;
                        else diagnosticHits++;
                    }
                }
            }
            Debug.Log("RAFT_SMOKE_HITS "+baselineHits+" "+diagnosticHits);
            Debug.Log(baselineHits>0 ? "RAFT_SMOKE_PASS baseline" : "RAFT_SMOKE_FAIL baseline");
        }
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
