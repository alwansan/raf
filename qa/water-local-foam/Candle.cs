using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=64;
    RenderTexture rt;
    Texture2D reader;
    Material Load(int id,int count)
    {
        Shader s=Resources.Load<Shader>("D"+id);
        if(!s || !s.isSupported) throw new System.Exception();
        Material m=new Material(s);
        Debug.Log("RAFT_LOCALFOAM_RGB "+id+" "+m.passCount);
        if(m.passCount!=count) throw new System.Exception();
        return m;
    }
    Texture2D Solid(Color value)
    {
        var t=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        t.SetPixels(new[]{value,value,value,value});t.Apply(false,true);
        return t;
    }
    Color[] Draw(Material m)
    {
        RenderTexture.active=rt;
        GL.Clear(true,true,new Color(0,.25f,.5f,.75f));
        // Blit can discard existing channels on tile GPUs. Draw into the
        // already-cleared target so the red-only write check has defined inputs.
        GL.PushMatrix();
        try {
            GL.LoadOrtho();
            if(!m.SetPass(0))throw new System.Exception();
            GL.Begin(GL.QUADS);
            GL.TexCoord2(0,0); GL.Vertex3(0,0,0);
            GL.TexCoord2(1,0); GL.Vertex3(1,0,0);
            GL.TexCoord2(1,1); GL.Vertex3(1,1,0);
            GL.TexCoord2(0,1); GL.Vertex3(0,1,0);
            GL.End();
        } finally { GL.PopMatrix(); }
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Compare(Color[] a,Color[] b)
    {
        int count=0;
        for(int i=0;i<a.Length;i++){
            float d=Mathf.Abs(a[i].r-b[i].r);
            if(float.IsNaN(d)||float.IsInfinity(d))throw new System.Exception();
            if(d>.001f)count++;
        }
        return count;
    }
    int Check(Color[] pixels,float alpha,float previous)
    {
        // Central samples: previous red is a constant; displacement RGB is zero.
        // The original vertex projects the current pixel; edge attenuation is
        // negligible inside this 8x8 region.
        float v=Mathf.Log(1f/(1f-previous),2f)*.9f*13.86294365f+(.94f+.5f*alpha)*.6f;
        float expected=1f-Mathf.Pow(2f,-.07213475555f*v);
        int bad=0;
        for(int y=28;y<36;y++)for(int x=28;x<36;x++){
            Color p=pixels[y*N+x];
            if(!(Mathf.Abs(p.r-expected)<.002f && p.g==.25f && p.b==.5f && p.a==.75f))bad++;
        }
        return bad;
    }
    bool Test()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
           QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var m=Load(2423,1);
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var zero=Solid(Color.clear);
        var delta=Solid(new Color(0,0,0,1));
        var history=Solid(new Color(.5f,0,0,0));
        m.SetVector("_WaterTileSizeInv",Vector4.one);
        m.SetVector("_WaterOffsetDelta",Vector4.zero);
        m.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        m.SetVector("_FoamParameters",new Vector4(.6f,0,0,.9f));
        // Keep every previous-frame coordinate in the center of the history texture.
        var prev=Matrix4x4.zero;prev.m33=1;
        m.SetMatrix("_WaterProjectorPreviousVP",prev);
        m.SetTexture("_FoamMapPrevious",zero);
        string[] maps={"_DisplacementDeltaMap","_DisplacementDeltaMap1","_DisplacementDeltaMap2","_DisplacementDeltaMap3"};
        foreach(string map in maps)m.SetTexture(map,zero);
        Debug.Log("RAFT_LOCALFOAM_STAGE draw");
        var baseline=Draw(m);
        Debug.Log("RAFT_LOCALFOAM_STAGE readback");
        int bad=Check(baseline,0,0);
        bool ok=true;
        for(int i=0;i<4;i++){
            m.SetTexture(maps[i],delta);
            var active=Draw(m);
            bad+=Check(active,1,0);
            int moved=Compare(active,baseline);
            m.SetTexture(maps[i],zero);
            int drift=Compare(Draw(m),baseline);
            Debug.Log("RAFT_LOCALFOAM_RGB "+i+" "+moved+" "+drift);
            ok &= moved>0 && drift==0;
        }
        m.SetTexture("_FoamMapPrevious",history);
        var wet=Draw(m);
        bad+=Check(wet,0,.5f);
        int retained=Compare(wet,baseline);
        m.SetTexture("_FoamMapPrevious",zero);
        int cleared=Compare(Draw(m),baseline);
        Debug.Log("RAFT_LOCALFOAM_RGB 4 "+retained+" "+cleared+" "+bad);
        return ok && retained>0 && cleared==0 && bad==0;
    }
    void Start()
    {
        Debug.Log("RAFT_LOCALFOAM_STAGE start");
        try{Debug.Log(Test()?"RAFT_LOCALFOAM_PASS vulkan linear":"RAFT_LOCALFOAM_FAIL response");}
        catch(System.Exception){Debug.Log("RAFT_LOCALFOAM_FAIL setup");}
    }
}
