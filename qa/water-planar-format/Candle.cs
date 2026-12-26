using UltimateWater.Internal;
using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_LAYOUT_STAGE engine");}
    void Awake(){Report("RAFT_LAYOUT_STAGE awake");}
    static void Report(string message){
        Debug.Log(message);
        try{
            System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"dpi.txt"),message+"\n");
        }catch(System.IO.IOException){}catch(System.UnauthorizedAccessException){}
    }
    const int N=96;
    string stage="init";
    Camera cam;
    Mesh mesh;
    RenderTexture rt;
    Texture2D reader;
    Texture2D Solid(Color v) {
        var t=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        t.SetPixels(new[]{v,v,v,v}); t.Apply(false,true);
        return t;
    }
    MaterialPropertyBlock bound;
    readonly RenderTexture[] snapshots=new RenderTexture[2];
    readonly CommandBuffer[] recorded=new CommandBuffer[2];
    readonly Color[][] referenceFrames=new Color[2][];
    static int ScreenError(Color32 a,Color32 b){
        return Mathf.Max(Mathf.Abs(a.r-b.r),Mathf.Max(Mathf.Abs(a.g-b.g),Mathf.Abs(a.b-b.b)));
    }
    static int EncodeDisplay(float channel){
        double x=Mathf.Clamp01(channel);
        double y=x<=.0031308?12.92*x:1.055*System.Math.Pow(x,1.0/2.4)-.055;
        return (int)System.Math.Round(255*y);
    }
    bool readyForFrames;
    int tidePhase=-1;
    System.Func<int,int,bool,CommandBuffer,bool> prepareLive;
    readonly Color[][] movedFrames=new Color[5][];
    readonly Color[][] waveFrames=new Color[5][];
    System.Func<bool> finishLive;
    Color[] Draw(Material mat,int pass,float uniformWaterScale=1f,float offsetX=0,float offsetZ=0,Matrix4x4? model=null) {
        // WaterMaterials.OnWaterRender: (offset.x, water.y, offset.y, UniformWaterScale).
        var properties=bound??new MaterialPropertyBlock();
        properties.SetVector("_SurfaceOffset",new Vector4(offsetX,0,offsetZ,uniformWaterScale));
        // WaterMaterials.CreateMaterials / OnWaterIdChanged, water index 1.
        properties.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
        using(var commands=new CommandBuffer()) {
            Matrix4x4 vp=cam.projectionMatrix*cam.worldToCameraMatrix;
            properties.SetMatrix("_WaterProjectorVP",vp);
            if(bound==null)properties.SetMatrix("_PlanarReflectionProj",Matrix4x4.TRS(new Vector3(.5f,.5f,0),Quaternion.identity,new Vector3(.5f,.5f,1))*vp);
            if(bound==null)properties.SetFloat("_PlanarReflectionMipBias",0);
            commands.SetGlobalVector("_WorldSpaceLightPos0",new Vector4(0,1,0,0));
            commands.SetGlobalColor("_LightColor0",Color.white);
            commands.DrawMesh(mesh,model??Matrix4x4.identity,mat,0,pass,properties);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,commands);
            try { cam.Render(); }
            finally { cam.RemoveCommandBuffer(CameraEvent.AfterEverything,commands); }
        }
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    bool Wide(Material mat,int pass,RenderTexture image){
        var prior=rt;
        var priorReader=reader;
        float aspect=cam.aspect;
        var priorBlock=bound;
        var size=RaftMobileProfile.Target(2400,1080);
        var target=new RenderTexture(size.x,size.y,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        if(!target.Create())return false;
        var capture=new Texture2D(size.x,size.y,TextureFormat.RGBA32,false,true);
        try{
            rt=target;reader=capture;cam.targetTexture=target;cam.aspect=(float)size.x/size.y;
            cam.Render();
            RenderTexture.active=rt;
            reader.ReadPixels(new Rect(0,0,size.x,size.y),0,0,false);
            RenderTexture.active=null;
            var clearWide=reader.GetPixels();
            bound=new MaterialPropertyBlock();
            bound.SetMatrix("_PlanarReflectionProj",priorBlock.GetMatrix("_PlanarReflectionProj"));
            bound.SetFloat("_PlanarReflectionMipBias",priorBlock.GetFloat("_PlanarReflectionMipBias"));
            bound.SetVector("_PlanarReflectionPack",priorBlock.GetVector("_PlanarReflectionPack"));
            bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
            var unlit=Draw(mat,pass);
            int covered=Changes(clearWide,unlit);
            bound.SetTexture("_PlanarReflectionTex",image);
            var first=Draw(mat,pass);
            int reflected=Changes(first,unlit);
            int replay=0,black=0,white=0;
            for(int i=0;i<4;i++){
                var next=Draw(mat,pass);
                replay+=Changes(first,next);
                foreach(var px in next){
                    if(px.r==0&&px.g==0&&px.b==0)black++;
                    if(px.r==1&&px.g==1&&px.b==1)white++;
                }
            }
            bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
            int reset=Changes(unlit,Draw(mat,pass));
            Report("RAFT_LAYOUT_STAGE wide "+size.x+" "+size.y+" "+covered+" "+reflected+" "+replay+" "+reset+" "+black+" "+white);
            return covered>1000&&covered<first.Length&&reflected>0&&reflected<=covered&&replay==0&&reset==0&&black<4*covered&&white<4*covered;
        }finally{
            RenderTexture.active=null;cam.targetTexture=prior;cam.aspect=aspect;
            rt=prior;reader=priorReader;bound=priorBlock;
            target.Release();Destroy(target);Destroy(capture);
        }
    }
    int Changes(Color[] a,Color[] b) {
        int count=0;
        for(int i=0;i<a.Length;i++) {
            Vector3 d=new Vector3(a[i].r-b[i].r,a[i].g-b[i].g,a[i].b-b[i].b);
            if(float.IsNaN(d.sqrMagnitude)||float.IsInfinity(d.sqrMagnitude))throw new System.ArithmeticException();
            if(d.sqrMagnitude>1e-8f) count++;
        }
        return count;
    }
    GameObject Marker(Shader s,float x,float y,Color tint){
        var go=GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.layer=8;
        go.transform.position=new Vector3(x,y,0);
        go.transform.localScale=new Vector3(1,.25f,1);
        var mat=new Material(s);
        mat.SetVector("_Tint",tint);
        go.GetComponent<Renderer>().sharedMaterial=mat;
        return go;
    }
    int Lit(RenderTexture target){
        var previous=RenderTexture.active;
        var copy=new Texture2D(target.width,target.height,TextureFormat.RGBAFloat,false,true);
        try{
            RenderTexture.active=target;
            copy.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
            int count=0;
            foreach(var v in copy.GetPixels())if(v.r+v.g+v.b>.01f)count++;
            return count;
        }finally{RenderTexture.active=previous;Destroy(copy);}
    }
    static Color Flow(int band,int tick,int x,int y){
        if(tick==4)return Color.clear;
        int u=(x+(3+band)*tick+11*band)&63;
        int v=(y-(2+band)*tick+7*band)&63;
        return new Color((u-32)/512f,(v-32)/512f,0,0);
    }
    bool Test(int id) {
        stage="load";
        var shader=Resources.Load<Shader>("D"+id);
        if(!shader || !shader.isSupported) {Report("RAFT_LAYOUT_FAIL shader "+id);return false;}
        var m=new Material(shader);
        int pass=m.FindPass("FORWARD");
        if(pass<0)return false;
        m.EnableKeyword("DIRECTIONAL");
        m.EnableKeyword("_PROJECTION_GRID_OFF");
        m.EnableKeyword("_WATER_FRONT");
        m.EnableKeyword("_WATER_OVERLAYS");
        m.EnableKeyword("_WAVES_FFT");
        m.SetFloat("_Cull",0);
        // Keep the serialized tile inverses and detail fade. At this distance
        // none of the four displacement bands should be faded out.
        stage="bindings";
        var zero=Solid(Color.clear);
        var normal=Solid(new Color(.5f,.5f,1,1));
        foreach(string suffix in new[]{"","1","2","3"}){
            m.SetTexture("_GlobalDisplacementMap"+suffix,zero);
            if(suffix==""||suffix=="1")m.SetTexture("_GlobalNormalMap"+suffix,zero);
        }
        m.SetTexture("_LocalDiffuseMap",zero);
        m.SetTexture("_FoamMap",zero);
        m.SetTexture("_FoamNormalMap",normal);
        m.SetTexture("_FoamTex",zero);
        // Supply valid finite background depth at ten world units.
        float near=cam.nearClipPlane,far=cam.farClipPlane;
        float depth=(1f-near/10f)/(1f-near/far);
        if(SystemInfo.usesReversedZBuffer)depth=1f-depth;
        m.SetTexture("_WaterlessDepthTexture",Solid(new Color(depth,depth,depth,1)));
        m.SetColor("_ReflectionColor",Color.white);
        // RaftWaterProfile 24255: intensity, flatten, vertical offset at 584.
        var pack=new Vector4(.353f,6.24f,.0015f,0);
        m.SetVector("_PlanarReflectionPack",pack);
        m.SetFloat("_SrcBlend",1);
        m.SetFloat("_DstBlend",0);
        m.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
        m.SetTexture("_RefractionTex",Texture2D.blackTexture);
        stage="clear";
        cam.Render();
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var clear=reader.GetPixels();
        stage="baseline";
        var baseline=Draw(m,pass);
        int invalid=0;
        foreach(Color pixel in baseline){
            float total=pixel.r+pixel.g+pixel.b+pixel.a;
            if(float.IsInfinity(total)||float.IsNaN(total))invalid++;
        }
        Report("RAFT_LAYOUT_RGB 2408 5 "+invalid);
        if(invalid!=0)return false;
        int coverage=Changes(clear,baseline);
        Report("RAFT_LAYOUT_RGB "+id+" 4 "+coverage);
        bool ok=coverage>0 && coverage<N*N;
        stage="linked";
        var utility=Resources.Load<Shader>("D2450");
        if(!utility||!utility.isSupported)return false;
        var blit=new Material(utility);
        var binder=new Binding();
        var reflection=new GameObject("Mirror").AddComponent<Camera>();
        reflection.enabled=false;
        reflection.projectionMatrix=cam.projectionMatrix;
        var mirror=Matrix4x4.identity;
        mirror.m11=-1;mirror.m13=.14f;
        reflection.worldToCameraMatrix=cam.worldToCameraMatrix*mirror;
        var view=reflection.worldToCameraMatrix;
        var point=view.MultiplyPoint(Vector3.up*.07f);
        var normalView=view.MultiplyVector(Vector3.up).normalized;
        reflection.projectionMatrix=reflection.CalculateObliqueMatrix(new Vector4(normalView.x,normalView.y,normalView.z,-Vector3.Dot(point,normalView)));
        reflection.allowHDR=true;reflection.allowMSAA=false;reflection.useOcclusionCulling=false;
        reflection.clearFlags=CameraClearFlags.SolidColor;reflection.backgroundColor=Color.black;
        reflection.cullingMask=1<<8;
        var marker=Resources.Load<Shader>("Marker");
        if(!marker||!marker.isSupported)return false;
        var front=Marker(marker,0,.45f,Color.red);
        front.transform.position+=Vector3.forward*.4f;
        var back=Marker(marker,0,1,Color.green);
        var eye=mirror.MultiplyPoint(cam.transform.position);
        back.transform.position=eye+1.5f*(front.transform.position-eye);
        back.transform.position+=Vector3.right*.72f;
        back.transform.localScale=front.transform.localScale*1.5f;
        var wall=Marker(marker,0,2,Color.blue);
        wall.transform.position=new Vector3(0,2,1.8f);
        wall.transform.localScale=new Vector3(6,3.8f,.2f);
        var ceiling=Marker(marker,0,5,Color.blue);
        ceiling.transform.localScale=new Vector3(96,.2f,96);
        var callback=new GameObject("Source").AddComponent<Camera>();
        callback.enabled=true;callback.cullingMask=0;
        callback.projectionMatrix=cam.projectionMatrix;
        callback.worldToCameraMatrix=cam.worldToCameraMatrix;
        stage="utilities";
        var utilities=Resources.Load<Shader>("Utilities");
        if(!utilities||!utilities.isSupported)return false;
        var fft=new Material(utilities);
        if(fft.passCount!=7)return false;
        const int size=64;
        // WavesRendererFFT._OffsetsDual, two RG pairs per destination.
        var offsets=new[]{new Vector4(0,0,.5f,0),new Vector4(0,.5f,.5f,.5f)};
        var atlas=new RenderTexture(2*size,2*size,0,RenderTextureFormat.RGHalf,RenderTextureReadWrite.Linear);
        atlas.filterMode=FilterMode.Point;
        if(!atlas.Create()||atlas.format!=RenderTextureFormat.RGHalf)return false;
        var inputs=new Texture2D[5];
        var controls=new Texture2D[5,2];
        for(int i=0;i<5;i++){
            var tex=new Texture2D(2*size,2*size,TextureFormat.RGBAHalf,false,true);
            var values=new Color[4*size*size];
            for(int k=0;k<values.Length;k++){
                int quadrant=(k%(2*size))/size+2*(k/(2*size*size));
                values[k]=Flow(quadrant,i,k%size,(k/(2*size))%size);
            }
            tex.filterMode=FilterMode.Point;
            tex.SetPixels(values);tex.Apply(false,true);
            inputs[i]=tex;
            // Pack each band pair directly, without sampling the source atlas.
            for(int slot=0;slot<2;slot++){
                var control=new Texture2D(size,size,TextureFormat.RGBAHalf,true,true);
                control.filterMode=FilterMode.Trilinear;
                control.wrapMode=TextureWrapMode.Repeat;
                var pixelsCPU=new Color[size*size];
                for(int y=0;y<size;y++)for(int x=0;x<size;x++){
                    var rg=Flow(2*slot,i,x,y);
                    var ba=Flow(2*slot+1,i,x,y);
                    pixelsCPU[y*size+x]=new Color(rg.r,rg.g,ba.r,ba.g);
                }
                control.SetPixels(pixelsCPU);control.Apply(true,false);
                controls[i,slot]=control;
            }
        }
        var checkMap=new Texture2D(size,size,TextureFormat.RGBAFloat,false,true);
        var levels=new RenderTexture[7];
        var readers=new Texture2D[7];
        for(int level=1;level<7;level++){
            int extent=size>>level;
            levels[level]=new RenderTexture(extent,extent,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            if(!levels[level].Create())return false;
            readers[level]=new Texture2D(extent,extent,TextureFormat.RGBAFloat,false,true);
        }
        var targets=new RenderTexture[2];
        for(int i=0;i<2;i++){
            var target=new RenderTexture(size,size,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            target.wrapMode=TextureWrapMode.Repeat;
            target.filterMode=FilterMode.Trilinear;
            target.useMipMap=true;target.autoGenerateMips=true;
            if(!target.Create())return false;
            targets[i]=target;
        }
        var shifts=new[]{new Vector3(.125f,.0625f,-.1875f),new Vector3(-.125f,-.0625f,.1875f)};
        int coordinateRoute=-1;
        var originalVertices=mesh.vertices;
        // Spatially uniform normals prevent different world UVs from moving the wave pattern.
        var fixedSlopes=new[]{zero,Solid(new Color(.0625f,0,0,0)),Solid(new Color(0,-.0625f,0,0)),Solid(new Color(-.0625f,.0625f,0,0))};
        var pieces=new Texture2D[2,4];
        for(int sign=0;sign<2;sign++){
            var d=shifts[sign];
            pieces[sign,0]=Solid(new Color(d.x,0,0,0));
            pieces[sign,1]=Solid(new Color(0,d.y,0,0));
            pieces[sign,2]=Solid(new Color(0,0,d.z,0));
            pieces[sign,3]=Solid(new Color(d.x,d.y,d.z,0));
        }
        string[] displacement={"_GlobalDisplacementMap","_GlobalDisplacementMap1","_GlobalDisplacementMap2","_GlobalDisplacementMap3"};
        var references=new System.Collections.Generic.Dictionary<int,Color[]>();
        for(int phase=0;phase<8;phase++){
            stage="allocate";
            bool portrait=phase==5||phase==6;
            bool small=phase==4||phase==5;
            float multiplier=small?.125f:.25f;
            bool hdr=phase==0||phase>=4;
            int width=portrait?1080:2400,height=portrait?2400:1080;
            int w=(portrait?256:512)/(small?2:1),h=(portrait?512:256)/(small?2:1);
            if(!binder.Select(440,.5f,multiplier,multiplier,0))return false;
            reflection.allowHDR=phase!=1;
            var output=binder.Target(width,height,reflection,phase!=2,phase!=3);
            var t=output.Texture;
            if(!t.IsCreated()&&!t.Create())return false;
            Report("RAFT_LAYOUT_STAGE target "+phase+" "+t.width+" "+t.height+" "+(int)t.format+" "+t.mipmapCount);
            if(t.width!=w||t.height!=h||t.depth!=0||t.mipmapCount!=(small?9:10)||
               t.filterMode!=FilterMode.Trilinear||t.wrapMode!=TextureWrapMode.Clamp||t.sRGB||
               (hdr?t.format!=RenderTextureFormat.ARGBHalf:(t.format!=RenderTextureFormat.ARGB32&&t.format!=RenderTextureFormat.BGRA32)))return false;
            var temp=new Allocator(t).Allocate();
            if(temp.Texture.depth!=16||temp.Texture.format!=t.format)return false;
            wall.SetActive(false);
            ceiling.SetActive(false);
            stage="mirror";
            reflection.targetTexture=temp.Texture;
            bool saved=GL.invertCulling;
            try{GL.invertCulling=true;reflection.Render();}
            finally{GL.invertCulling=saved;reflection.targetTexture=null;}
            int raw=Lit(temp.Texture);
            Graphics.Blit(temp.Texture,t,blit,0);
            int filtered=Lit(t);
            RenderTexture.active=null;

            if(!binder.Invoke(callback,reflection,output,true,true,1))return false;
            bound=binder.Block;
            if(bound.GetTexture("_PlanarReflectionTex")!=t||bound.GetFloat("_PlanarReflectionMipBias")!=(small?-3:-2))return false;
            bound.SetVector("_PlanarReflectionPack",pack);
            stage="binding";
            var held=bound;
            bound.SetTexture("_PlanarReflectionTex",Texture2D.whiteTexture);
            int white=Changes(baseline,Draw(m,pass));
            bound.SetTexture("_PlanarReflectionTex",t);
            var original=Draw(m,pass);
            float bias=bound.GetFloat("_PlanarReflectionMipBias");
            int[] counts=new int[4];
            for(int i=0;i<4;i++){
                bound.SetFloat("_PlanarReflectionMipBias",i*2);
                counts[i]=Changes(baseline,Draw(m,pass));
            }
            bound.SetFloat("_PlanarReflectionMipBias",bias);
            int restored=Changes(original,Draw(m,pass));
            Report("RAFT_LAYOUT_STAGE bias "+phase+" "+Changes(baseline,original)+" "+counts[0]+" "+counts[1]+" "+counts[2]+" "+counts[3]+" "+restored);
            stage="geometry";
            wall.SetActive(true);
            reflection.targetTexture=temp.Texture;
            try{GL.invertCulling=true;reflection.Render();}
            finally{GL.invertCulling=saved;reflection.targetTexture=null;}
            Graphics.Blit(temp.Texture,t,blit,0);
            RenderTexture.active=null;
            int wallLit=Lit(t);
            var narrow=Draw(m,pass);
            Report("RAFT_LAYOUT_STAGE wall "+phase+" "+wallLit+" "+Changes(original,narrow));
            stage="normals";
            var names=new[]{"_GlobalNormalMap","_GlobalNormalMap1"};
            stage="generated";
            Color[] priorWave=null;
            for(int band=0;band<4;band++){
                Color[] first=null;
                for(int turn=0;turn<3;turn++){
                    int activeBand=turn==1?4:band;
                    Graphics.Blit(inputs[activeBand],atlas);
                    int errors=0;
                    int edges=0;
                    int mipErrors=0,mipReads=0;
                    for(int slot=0;slot<2;slot++){
                        fft.SetVector("_Offset",offsets[slot]);
                        Graphics.Blit(atlas,targets[slot],fft,3);
                        RenderTexture.active=targets[slot];
                        checkMap.ReadPixels(new Rect(0,0,size,size),0,0,false);
                        RenderTexture.active=null;
                        var samples=checkMap.GetPixels();
                        var expected=controls[activeBand,slot].GetPixels();
                        for(int n=0;n<samples.Length;n++){
                            if(samples[n].Equals(expected[n]))continue;
                            errors++;
                            if(n<size||n>=size*(size-1)||n%size==0||n%size==size-1)edges++;
                        }
                        if(targets[slot].mipmapCount!=7)return false;
                        for(int level=1;level<7;level++){
                            int extent=size>>level;
                            Graphics.CopyTexture(targets[slot],0,level,levels[level],0,0);
                            RenderTexture.active=levels[level];
                            readers[level].ReadPixels(new Rect(0,0,extent,extent),0,0,false);
                            RenderTexture.active=null;
                            var actualMip=readers[level].GetPixels();
                            var cpuMip=controls[activeBand,slot].GetPixels(level);
                            for(int n=0;n<actualMip.Length;n++){
                                if(!actualMip[n].Equals(cpuMip[n]))mipErrors++;
                                mipReads++;
                            }
                        }
                        bound.SetTexture(names[slot],targets[slot]);
                    }
                    Report("RAFT_LAYOUT_STAGE atlas "+phase+" "+band+" "+turn+" "+errors);
                    Report("RAFT_LAYOUT_STAGE mips "+phase+" "+band+" "+turn+" "+mipReads+" "+mipErrors);
                    ok &= errors==0&&mipReads==2730&&mipErrors==0;
                    bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
                    var dark=Draw(m,pass);
                    bound.SetTexture("_PlanarReflectionTex",t);
                    var frame=Draw(m,pass);
                    if(turn==0){
                        for(int sign=0;sign<2;sign++){
                            for(int part=0;part<3;part++)
                                bound.SetTexture(displacement[(band+part)%4],pieces[sign,part]);
                            var split=Draw(m,pass);
                            foreach(string displacementName in displacement)bound.SetTexture(displacementName,zero);
                            bound.SetTexture(displacement[band],pieces[sign,3]);
                            var combined=Draw(m,pass);
                            bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
                            var combinedDark=Draw(m,pass);
                            bound.SetTexture("_PlanarReflectionTex",t);
                            bound.SetTexture(names[0],fixedSlopes[band]);
                            bound.SetTexture(names[1],zero);
                            var displacedLight=Draw(m,pass);
                            bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
                            var displacedDark=Draw(m,pass);
                            bound.SetTexture("_PlanarReflectionTex",t);
                            bound.SetTexture(displacement[band],zero);
                            int mismatch=Changes(split,combined);
                            int moved=Changes(frame,combined);
                            var shifted=new Vector3[originalVertices.Length];
                            for(int n=0;n<shifted.Length;n++)shifted[n]=originalVertices[n]+shifts[sign];
                            Color[] geometric;
                            try{
                                mesh.vertices=shifted;mesh.RecalculateBounds();
                                geometric=Draw(m,pass);
                                bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
                                var geometricDark=Draw(m,pass);
                                bound.SetTexture("_PlanarReflectionTex",t);
                                int visibleLight=Changes(displacedLight,displacedDark);
                                int visibleReference=Changes(geometric,geometricDark);
                                int litDrift=Changes(displacedLight,geometric);
                                int darkDrift=Changes(displacedDark,geometricDark);
                                var deltaA=new Color[geometric.Length];
                                var deltaB=new Color[geometric.Length];
                                for(int pixel=0;pixel<geometric.Length;pixel++){
                                    deltaA[pixel]=displacedLight[pixel]-displacedDark[pixel];
                                    deltaB[pixel]=geometric[pixel]-geometricDark[pixel];
                                }
                                int reflectionDrift=Changes(deltaA,deltaB);
                                Report("RAFT_LAYOUT_STAGE projected "+phase+" "+band+" "+sign+" "+visibleLight+" "+visibleReference+" "+litDrift+" "+darkDrift+" "+reflectionDrift);
                                ok &= visibleLight>0&&visibleLight==visibleReference&&reflectionDrift==0;
                                // Compare world-locked sampling, inverse translation and forward
                                // translation. Require a single consistent match in both lighting states.
                                bound.SetTexture(names[0],targets[0]);
                                bound.SetTexture(names[1],targets[1]);
                                var shift=shifts[sign];
                                int[] differences=new int[3];
                                int matches=0;
                                for(int route=0;route<3;route++){
                                    float factor=route==0?0:(route==1?-1:1);
                                    float u=factor*shift.x,v=factor*shift.z;
                                    bound.SetTexture("_PlanarReflectionTex",t);
                                    int illuminated=Changes(combined,Draw(m,pass,1f,u,v));
                                    bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
                                    int unlit=Changes(combinedDark,Draw(m,pass,1f,u,v));
                                    differences[route]=illuminated+unlit;
                                    if(differences[route]==0){
                                        if(coordinateRoute<0)coordinateRoute=route;
                                        ok &= coordinateRoute==route;
                                        matches++;
                                    }
                                }
                                int response=Changes(combinedDark,combined);
                                Report("RAFT_LAYOUT_STAGE coordinates "+phase+" "+band+" "+sign+" "+differences[0]+" "+differences[1]+" "+differences[2]+" "+response);
                                ok &= matches==1&&coordinateRoute==1&&response>0;
                                // Keep the original local mesh and translate only the model matrix.
                                mesh.vertices=originalVertices;mesh.RecalculateBounds();
                                var modelTranslation=Matrix4x4.Translate(shift);
                                var matrixDark=Draw(m,pass,1f,-shift.x,-shift.z,modelTranslation);
                                bound.SetTexture("_PlanarReflectionTex",t);
                                var matrixLit=Draw(m,pass,1f,-shift.x,-shift.z,modelTranslation);
                                int litError=Changes(combined,matrixLit);
                                int darkError=Changes(combinedDark,matrixDark);
                                int missingX=Changes(matrixLit,Draw(m,pass,1f,0,-shift.z,modelTranslation));
                                int missingZ=Changes(matrixLit,Draw(m,pass,1f,-shift.x,0,modelTranslation));
                                int matrixResponse=Changes(matrixLit,matrixDark);
                                Report("RAFT_LAYOUT_STAGE model "+phase+" "+band+" "+sign+" "+litError+" "+darkError+" "+missingX+" "+missingZ+" "+matrixResponse);
                                ok &= litError==0&&darkError==0&&missingX>0&&missingZ>0&&matrixResponse==response;
                            }finally{
                                mesh.vertices=originalVertices;mesh.RecalculateBounds();
                                bound.SetTexture("_PlanarReflectionTex",t);
                                bound.SetTexture(names[0],targets[0]);
                                bound.SetTexture(names[1],targets[1]);
                            }
                            int silhouette=0,outlineChange=0;
                            for(int n=0;n<combined.Length;n++){
                                bool inside=!combined[n].Equals(clear[n]);
                                if(inside!=(!geometric[n].Equals(clear[n])))silhouette++;
                                if(inside!=(!frame[n].Equals(clear[n])))outlineChange++;
                            }
                            int restore=Changes(frame,Draw(m,pass));
                            Report("RAFT_LAYOUT_STAGE vector "+phase+" "+band+" "+sign+" "+moved+" "+outlineChange+" "+mismatch+" "+silhouette+" "+restore);
                            ok &= moved>0&&outlineChange>0&&mismatch==0&&silhouette==0&&restore==0;
                        }
                    }
                    var east=Draw(m,pass,1f,1.375f,0);
                    var north=Draw(m,pass,1f,0,-.875f);
                    int dx=Changes(frame,east),dz=Changes(frame,north);
                    int resetOffset=Changes(frame,Draw(m,pass));
                    var reference0=controls[activeBand,0];
                    var reference1=controls[activeBand,1];
                    bound.SetTexture(names[0],reference0);
                    bound.SetTexture(names[1],reference1);
                    int offsetError=Changes(east,Draw(m,pass,1f,1.375f,0))+Changes(north,Draw(m,pass,1f,0,-.875f));
                    Report("RAFT_LAYOUT_STAGE offset "+phase+" "+band+" "+turn+" "+dx+" "+dz+" "+resetOffset+" "+offsetError);
                    ok &= resetOffset==0&&offsetError==0&&dx<=coverage&&dz<=coverage;
                    ok &= turn==1?(dx==0&&dz==0):(dx>0&&dz>0);
                    int difference=Changes(frame,Draw(m,pass));
                    if(turn==0){
                        int motion=Changes(priorWave??narrow,frame);
                        Report("RAFT_LAYOUT_STAGE motion "+phase+" "+band+" "+motion+" "+edges);
                        ok &= motion>0&&motion<=coverage;
                        priorWave=frame;
                    }
                    Report("RAFT_LAYOUT_STAGE reference "+phase+" "+band+" "+turn+" "+difference);
                    ok &= difference==0;
                    int effect=Changes(narrow,frame);
                    int reflected=Changes(dark,frame);
                    if(turn==0)first=frame;
                    int driftWave=turn==1?Changes(baseline,dark):Changes(first,frame);
                    Report("RAFT_LAYOUT_STAGE generated "+phase+" "+band+" "+turn+" "+effect+" "+reflected+" "+driftWave);
                    ok &= (turn==1?effect==0:effect>0)&&effect<=coverage&&reflected>0&&reflected<=coverage&&driftWave==0;
                }
            }
            foreach(string name in names)bound.SetTexture(name,zero);
            int recovery=Changes(narrow,Draw(m,pass));
            Report("RAFT_LAYOUT_STAGE recovery "+phase+" "+recovery);
            ok &= recovery==0;
            stage="bands";
            var mask=new Texture2D(w,h,TextureFormat.RGBA32,false,true);
            var data=new Color32[w*h];
            for(int axis=0;axis<2;axis++){
                int[] hits=new int[4];
                for(int band=0;band<4;band++){
                    for(int k=0;k<data.Length;k++){
                        int index=axis==0?(k%w)*4/w:(k/w)*4/h;
                        byte v=index==band?(byte)255:(byte)0;
                        data[k]=new Color32(v,v,v,255);
                    }
                    mask.SetPixels32(data);mask.Apply(false,false);
                    Graphics.Blit(mask,t);
                    RenderTexture.active=null;
                    hits[band]=Changes(baseline,Draw(m,pass));
                }
                Report("RAFT_LAYOUT_STAGE bands "+phase+" "+axis+" "+hits[0]+" "+hits[1]+" "+hits[2]+" "+hits[3]);
                ok &= hits[0]+hits[1]+hits[2]+hits[3]>=coverage;
            }
            Destroy(mask);
            stage="ceiling";
            ceiling.SetActive(true);
            Color[] blue=null,pixels=null;
            for(int shade=0;shade<2;shade++){
                ceiling.GetComponent<Renderer>().sharedMaterial.SetVector("_Tint",shade==0?Color.blue:Color.yellow);
                reflection.targetTexture=temp.Texture;
                try{GL.invertCulling=true;reflection.Render();}
                finally{GL.invertCulling=saved;reflection.targetTexture=null;}
                Graphics.Blit(temp.Texture,t,blit,0);
                RenderTexture.active=null;
                pixels=Draw(m,pass);
                if(shade==0)blue=pixels;
            }
            int expanded=Lit(t);
            temp.Dispose();
            int geometry=Changes(blue,pixels);
            ok &= wallLit>filtered&&expanded>wallLit&&Changes(original,pixels)>0&&counts[3]>0;
            Report("RAFT_LAYOUT_STAGE geometry "+phase+" "+filtered+" "+expanded+" "+geometry);
            ok &= restored==0&&expanded>filtered&&geometry>0&&geometry<=coverage;
            bound=new Binding().Apply(reflection,output,multiplier);
            bound.SetVector("_PlanarReflectionPack",pack);
            var independent=Draw(m,pass);
            int direct=Changes(baseline,independent);
            ok &= Changes(independent,pixels)==0;
            bound=held;
            Report("RAFT_LAYOUT_STAGE probe "+phase+" "+raw+" "+filtered+" "+white+" "+direct);
            ok &= raw>0&&filtered>0&&white>0&&direct>0;
            int visible=Changes(baseline,pixels),key=hdr?(portrait?2:0)+(small?1:0):4;
            if(!references.ContainsKey(key))references[key]=pixels;
            int drift=Changes(references[key],pixels);
            int repeat=Changes(pixels,Draw(m,pass));
            Report("RAFT_LAYOUT_STAGE layout "+phase+" "+w+" "+h+" "+visible+" "+drift+" "+repeat);
            ok &= visible>0&&visible<=coverage&&drift==0&&repeat==0;
            if(phase==1){
                stage="wide";
                ok &= Wide(m,pass,t);
                ok &= Changes(pixels,Draw(m,pass))==0;
            }
            if(!binder.Finish(callback,0))return false;
        }
        stage="refresh";
        {
            var mobile=RaftMobileProfile.Target(2400,1080);
            var screen=new RenderTexture(mobile.x,mobile.y,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
            if(!screen.Create())return false;
            var capture=new Texture2D(mobile.x,mobile.y,TextureFormat.RGBA32,false,true);
            var oldRT=rt;
            var oldReader=reader;
            var oldProjection=reflection.projectionMatrix;
            var homeView=cam.worldToCameraMatrix;
            var previousMirror=Matrix4x4.identity;
            float oldAspect=cam.aspect;
            try{
                rt=screen;reader=capture;cam.targetTexture=screen;
                cam.aspect=(float)mobile.x/mobile.y;
                callback.projectionMatrix=cam.projectionMatrix;
                reflection.allowHDR=false;
                Color[] initial=null,alternate=null;
                for(int tick=0;tick<6;tick++){
                    if(tick>=3)stage="pan";
                    float yaw=tick==3?8f:tick==4?-8f:0f;
                    cam.worldToCameraMatrix=yaw==0?homeView:Matrix4x4.Rotate(Quaternion.AngleAxis(yaw,Vector3.up))*homeView;
                    callback.worldToCameraMatrix=cam.worldToCameraMatrix;
                    var movingView=cam.worldToCameraMatrix*mirror;
                    reflection.worldToCameraMatrix=movingView;
                    var movingPoint=movingView.MultiplyPoint(Vector3.up*.07f);
                    var movingNormal=movingView.MultiplyVector(Vector3.up).normalized;
                    reflection.projectionMatrix=cam.projectionMatrix;
                    reflection.projectionMatrix=reflection.CalculateObliqueMatrix(new Vector4(movingNormal.x,movingNormal.y,movingNormal.z,-Vector3.Dot(movingPoint,movingNormal)));
                    if(!binder.Select(440,.5f,.25f,.25f,0))return false;
                    var lease=binder.Target(mobile.x,mobile.y,reflection,true,true);
                    var surface=lease.Texture;
                    if(!surface.IsCreated()&&!surface.Create())return false;
                    if(surface.width!=256||surface.height!=128||surface.mipmapCount!=9||
                       (surface.format!=RenderTextureFormat.ARGB32&&surface.format!=RenderTextureFormat.BGRA32))return false;
                    var depthTarget=new Allocator(surface).Allocate();
                    bool priorCull=GL.invertCulling;
                    try{
                        if(depthTarget.Texture.depth!=16)return false;
                        ceiling.GetComponent<Renderer>().sharedMaterial.SetVector("_Tint",tick==1?Color.blue:Color.yellow);
                        reflection.targetTexture=depthTarget.Texture;
                        GL.invertCulling=true;
                        reflection.Render();
                        GL.invertCulling=priorCull;
                        reflection.targetTexture=null;
                        Graphics.Blit(depthTarget.Texture,surface,blit,0);
                        RenderTexture.active=null;
                    }finally{
                        GL.invertCulling=priorCull;reflection.targetTexture=null;depthTarget.Dispose();
                    }
                    if(!binder.Invoke(callback,reflection,lease,true,true,1))return false;
                    bound=binder.Block;
                    if(bound.GetTexture("_PlanarReflectionTex")!=surface||bound.GetFloat("_PlanarReflectionMipBias")!=-2)return false;
                    bound.SetVector("_PlanarReflectionPack",pack);
                    var live=Draw(m,pass);
                    bound.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
                    int contribution=Changes(live,Draw(m,pass));
                    bound.SetTexture("_PlanarReflectionTex",surface);
                    int replayDrift=Changes(live,Draw(m,pass));
                    if(tick<2){
                        // Retain independent copies of both reflection mip chains past lease cleanup.
                        snapshots[tick]=new RenderTexture(surface.descriptor);
                        snapshots[tick].filterMode=surface.filterMode;
                        snapshots[tick].wrapMode=surface.wrapMode;
                        if(!snapshots[tick].Create())return false;
                        Graphics.CopyTexture(surface,snapshots[tick]);
                        referenceFrames[tick]=live;
                        bound.SetTexture("_PlanarReflectionTex",snapshots[tick]);
                        var queued=new CommandBuffer();
                        recorded[tick]=queued;
                        queued.SetGlobalVector("_WorldSpaceLightPos0",new Vector4(0,1,0,0));
                        queued.SetGlobalColor("_LightColor0",Color.white);
                        queued.DrawMesh(mesh,Matrix4x4.identity,m,0,pass,bound);
                        bound.SetTexture("_PlanarReflectionTex",surface);
                    }
                    if(tick==0){
                        initial=live;
                        // Independently packed CPU controls, same mirror and viewport as the stream.
                        for(int sampleIndex=0;sampleIndex<4;sampleIndex++){
                            bound.SetTexture("_GlobalNormalMap",controls[sampleIndex,0]);
                            bound.SetTexture("_GlobalNormalMap1",controls[sampleIndex,1]);
                            waveFrames[sampleIndex]=Draw(m,pass);
                            var translation=shifts[sampleIndex%2];
                            movedFrames[sampleIndex]=Draw(m,pass,1f,-translation.x,-translation.z,Matrix4x4.Translate(translation));
                        }
                        bound.SetTexture("_GlobalNormalMap",zero);
                        bound.SetTexture("_GlobalNormalMap1",zero);
                        waveFrames[4]=live;
                        movedFrames[4]=live;
                        ok &= Changes(live,Draw(m,pass))==0;
                    }
                    if(tick==1)alternate=live;
                    int fromStart=Changes(initial,live);
                    int fromBlue=tick==2?Changes(alternate,live):0;
                    var freshMirror=bound.GetMatrix("_PlanarReflectionProj");
                    if(tick<3){
                        Report("RAFT_LAYOUT_STAGE refresh "+tick+" "+surface.width+" "+surface.height+" "+contribution+" "+fromStart+" "+fromBlue+" "+replayDrift);
                        ok &= (tick==1?fromStart>0:fromStart==0)&&(tick==2?fromBlue>0:fromBlue==0);
                    }else{
                        var liveBlock=bound;
                        bound.SetMatrix("_PlanarReflectionProj",previousMirror);
                        int stalePixels=Changes(live,Draw(m,pass));
                        bound.SetMatrix("_PlanarReflectionProj",freshMirror);
                        bound=new Binding().Apply(reflection,lease,.25f);
                        bound.SetVector("_PlanarReflectionPack",pack);
                        int directDrift=Changes(live,Draw(m,pass));
                        bound=liveBlock;
                        Report("RAFT_LAYOUT_STAGE pan "+(tick-3)+" "+contribution+" "+fromStart+" "+stalePixels+" "+directDrift+" "+replayDrift);
                        ok &= stalePixels>0&&directDrift==0&&(tick==5?fromStart==0:fromStart>0);
                    }
                    previousMirror=freshMirror;
                    if(!binder.Finish(callback,0))return false;
                    ok &= contribution>0&&replayDrift==0;
                }
                // Last pan returned to the original wide, oblique mirror projection.
                var liveProjection=reflection.projectionMatrix;
                prepareLive=(shadeIndex,waveIndex,moveSurface,buffer)=>{
                    reflection.projectionMatrix=liveProjection;
                    if(!binder.Select(440,.5f,.25f,.25f,0))return false;
                    var activeLease=binder.Target(mobile.x,mobile.y,reflection,true,true);
                    var mirrorImage=activeLease.Texture;
                    if(!mirrorImage.IsCreated()&&!mirrorImage.Create())return false;
                    if(mirrorImage.width!=256||mirrorImage.height!=128||mirrorImage.mipmapCount!=9)return false;
                    var scratch=new Allocator(mirrorImage).Allocate();
                    var activeBefore=RenderTexture.active;
                    bool cullBefore=GL.invertCulling;
                    try{
                        if(scratch.Texture.depth!=16)return false;
                        ceiling.GetComponent<Renderer>().sharedMaterial.SetVector("_Tint",shadeIndex==1?Color.blue:Color.yellow);
                        reflection.targetTexture=scratch.Texture;
                        GL.invertCulling=true;
                        reflection.Render();
                        GL.invertCulling=cullBefore;
                        reflection.targetTexture=null;
                        Graphics.Blit(scratch.Texture,mirrorImage,blit,0);
                    }finally{
                        GL.invertCulling=cullBefore;reflection.targetTexture=null;
                        RenderTexture.active=activeBefore;scratch.Dispose();
                    }
                    if(!binder.Invoke(cam,reflection,activeLease,true,true,1))return false;
                    var props=binder.Block;
                    if(props.GetTexture("_PlanarReflectionTex")!=mirrorImage||props.GetFloat("_PlanarReflectionMipBias")!=-2)return false;
                    if(waveIndex>=0){
                        var beforeFFT=RenderTexture.active;
                        try{
                            Graphics.Blit(inputs[waveIndex],atlas);
                            for(int pair=0;pair<2;pair++){
                                fft.SetVector("_Offset",offsets[pair]);
                                Graphics.Blit(atlas,targets[pair],fft,3);
                                props.SetTexture(pair==0?"_GlobalNormalMap":"_GlobalNormalMap1",targets[pair]);
                            }
                        }finally{RenderTexture.active=beforeFFT;}
                    }
                    if(moveSurface){
                        foreach(var mapName in displacement)props.SetTexture(mapName,zero);
                        // Split X/Y/Z across rotating bands; the reference uses only a model matrix.
                        if(tidePhase>=0){
                            // Two signed vertical contributions, changing the carrier pair on replay.
                            int firstBand=tidePhase==0||tidePhase==2?0:1;
                            props.SetTexture(displacement[firstBand],pieces[tidePhase==1?1:0,1]);
                            props.SetTexture(displacement[firstBand+2],pieces[tidePhase==0||tidePhase==3?0:1,1]);
                        }else if(waveIndex<4)for(int axisIndex=0;axisIndex<3;axisIndex++)
                            props.SetTexture(displacement[(waveIndex+axisIndex)%4],pieces[waveIndex%2,axisIndex]);
                    }
                    props.SetVector("_PlanarReflectionPack",pack);
                    props.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
                    props.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
                    props.SetMatrix("_WaterProjectorVP",cam.projectionMatrix*cam.worldToCameraMatrix);
                    if(buffer==null){
                        // Let Unity choose the Forward pass, light and queue for this camera.
                        Graphics.DrawMesh(mesh,Matrix4x4.identity,m,9,cam,0,props,
                            ShadowCastingMode.Off,false,null,LightProbeUsage.Off,null);
                        return true;
                    }
                    buffer.SetGlobalVector("_WorldSpaceLightPos0",new Vector4(0,1,0,0));
                    buffer.SetGlobalColor("_LightColor0",Color.white);
                    buffer.DrawMesh(mesh,Matrix4x4.identity,m,0,pass,props);
                    return true;
                };
                finishLive=()=>binder.Finish(cam,0);
            }finally{
                RenderTexture.active=null;cam.targetTexture=oldRT;cam.aspect=oldAspect;
                cam.ResetWorldToCameraMatrix();callback.worldToCameraMatrix=homeView;
                reflection.worldToCameraMatrix=view;
                reflection.projectionMatrix=oldProjection;callback.projectionMatrix=cam.projectionMatrix;
                rt=oldRT;reader=oldReader;bound=null;
                screen.Release();Destroy(screen);Destroy(capture);
            }
        }
        callback.enabled=false;
        bound=null;
        return ok&&references.Count==5&&Changes(baseline,Draw(m,pass))==0;
    }
    System.Collections.IEnumerator Start() {
        Application.runInBackground=true;
        Report("RAFT_LAYOUT_STAGE start");
        yield return null;
        yield return CheckRuntimeCamera();
        if(!runtimePassed){Report("RAFT_LAYOUT_FAIL runtime-camera");yield break;}
        Run();
        if(!readyForFrames)yield break;
        stage="frames";
        var size=RaftMobileProfile.Target(2400,1080);
        var output=new RenderTexture(size.x,size.y,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        var copy=new Texture2D(size.x,size.y,TextureFormat.RGBA32,false,true);
        var savedAspect=cam.aspect;
        var delayed=new RenderTexture[6];
        var frameIds=new int[delayed.Length];
        Light sun=null;
        Color[] firstQueued=null,flatQueued=null;
        GameObject occluder=null;
        int previous=-1;
        bool stable=true;
        try{
            if(!output.Create()){Report("RAFT_LAYOUT_FAIL frames allocation");yield break;}
            cam.targetTexture=output;
            cam.aspect=(float)size.x/size.y;
            for(int index=0;index<6;index++){
                yield return null;
                int selected=index%2;
                cam.AddCommandBuffer(CameraEvent.AfterEverything,recorded[selected]);
                cam.enabled=true;
                yield return new WaitForEndOfFrame();
                cam.enabled=false;
                cam.RemoveCommandBuffer(CameraEvent.AfterEverything,recorded[selected]);
                var prior=RenderTexture.active;
                try{
                    RenderTexture.active=output;
                    copy.ReadPixels(new Rect(0,0,size.x,size.y),0,0,false);
                }finally{RenderTexture.active=prior;}
                var pixels=copy.GetPixels();
                int drift=Changes(referenceFrames[selected],pixels);
                int stale=Changes(referenceFrames[1-selected],pixels);
                int frame=Time.frameCount;
                Report("RAFT_LAYOUT_STAGE frames "+index+" "+frame+" "+drift+" "+stale);
                stable &= frame>previous&&drift==0&&stale>0;
                previous=frame;
            }
            for(int mode=0;mode<4;mode++){
                bool animated=mode!=0;
                bool moving=mode>=2;
                bool queued=mode==3;
                stage=queued?"queue":moving?"movedstream":animated?"wavestream":"stream";
                if(queued){
                    cam.cullingMask=1<<9;
                    sun=new GameObject("WaterQueueLight").AddComponent<Light>();
                    sun.type=LightType.Directional;
                    sun.cullingMask=cam.cullingMask;
                    sun.transform.rotation=Quaternion.LookRotation(Vector3.down,Vector3.forward);
                    sun.color=Color.white;sun.intensity=1f;sun.shadows=LightShadows.None;
                    sun.renderMode=LightRenderMode.ForcePixel;
                }
                // No ReadPixels, CPU copy, or persistent reflection snapshot between submissions.
                for(int k=0;k<delayed.Length;k++){
                    yield return null;
                    if(!animated)delayed[k]=new RenderTexture(output.descriptor);
                    if(!delayed[k].IsCreated()&&!delayed[k].Create()){Report("RAFT_LAYOUT_FAIL stream allocation");yield break;}
                    cam.targetTexture=delayed[k];
                    cam.enabled=true;
                    using(var buffer=queued?null:new CommandBuffer()){
                        if(!prepareLive(animated?0:k%2,animated?k%5:-1,moving,buffer)){Report("RAFT_LAYOUT_FAIL "+stage+" binding");yield break;}
                        if(!queued)cam.AddCommandBuffer(CameraEvent.AfterEverything,buffer);
                        try{yield return new WaitForEndOfFrame();}
                        finally{if(!queued)cam.RemoveCommandBuffer(CameraEvent.AfterEverything,buffer);}
                        if(!finishLive()){Report("RAFT_LAYOUT_FAIL stream release");yield break;}
                    }
                    cam.enabled=false;
                    frameIds[k]=Time.frameCount;
                    stable &= frameIds[k]==previous+1;
                    previous=frameIds[k];
                }
                for(int k=0;k<delayed.Length;k++){
                    var prior=RenderTexture.active;
                    try{
                        RenderTexture.active=delayed[k];
                        copy.ReadPixels(new Rect(0,0,size.x,size.y),0,0,false);
                    }finally{RenderTexture.active=prior;}
                    var pixels=copy.GetPixels();
                    var references=moving?movedFrames:waveFrames;
                    var expected=animated?references[k%5]:referenceFrames[k%2];
                    var old=animated?references[(k+4)%5]:referenceFrames[1-k%2];
                    int drift=Changes(expected,pixels);
                    int stale=Changes(old,pixels);
                    int flat=Changes(referenceFrames[0],pixels);
                    if(queued){
                        // Automatic light and GrabPass can affect RGB. Require identical geometry
                        // and repeatability, and expose RGB differences separately.
                        if(k==0)firstQueued=pixels;
                        if(k==4)flatQueued=pixels;
                        int activePixels=0,maskError=0,white=0,black=0;
                        int peak=0,aboveOne=0,aboveThree=0,totalRGB=0,alphaChanges=0;
                        Color bg=referenceFrames[0][0];
                        for(int n=0;n<pixels.Length;n++){
                            Color px=pixels[n];
                            Color32 actualByte=px,expectedByte=expected[n];
                            int dr=Mathf.Abs(actualByte.r-expectedByte.r);
                            int dg=Mathf.Abs(actualByte.g-expectedByte.g);
                            int db=Mathf.Abs(actualByte.b-expectedByte.b);
                            int worst=Mathf.Max(dr,Mathf.Max(dg,db));
                            peak=Mathf.Max(peak,worst);
                            totalRGB+=dr+dg+db;
                            if(worst>1)aboveOne++;
                            if(worst>3)aboveThree++;
                            if(actualByte.a!=expectedByte.a)alphaChanges++;
                            bool outside=px.Equals(bg);
                            if(outside!=expected[n].Equals(bg))maskError++;
                            if(outside)continue;
                            activePixels++;
                            if(px.r==1&&px.g==1&&px.b==1)white++;
                            if(px.r==0&&px.g==0&&px.b==0)black++;
                        }
                        Report("RAFT_LAYOUT_STAGE precision "+k+" "+peak+" "+aboveOne+" "+aboveThree+" "+totalRGB+" "+alphaChanges);
                        stable &= aboveThree==0&&alphaChanges==0;
                        int delta=Changes(firstQueued,pixels);
                        Report("RAFT_LAYOUT_STAGE queue "+k+" "+frameIds[k]+" "+activePixels+" "+maskError+" "+drift+" "+delta+" "+white+" "+black);
                        stable &= activePixels>0&&maskError==0&&white+black<activePixels&&
                            ((k==0||k==5)?delta==0:delta>0);
                        continue;
                    }
                    if(moving){
                        var stationary=waveFrames[k%5];
                        int changed=Changes(stationary,pixels);
                        int edges=0,outlineError=0;
                        Color background=referenceFrames[0][0];
                        for(int px=0;px<pixels.Length;px++){
                            bool outside=pixels[px].Equals(background);
                            if(outside!=stationary[px].Equals(background))edges++;
                            if(outside!=expected[px].Equals(background))outlineError++;
                        }
                        Report("RAFT_LAYOUT_STAGE movedstream "+k+" "+frameIds[k]+" "+drift+" "+stale+" "+changed+" "+edges+" "+outlineError);
                        stable &= outlineError==0&&(k==4?changed==0&&edges==0:changed>=edges&&edges>0);
                    }else if(animated){
                        Report("RAFT_LAYOUT_STAGE wavestream "+k+" "+frameIds[k]+" "+drift+" "+stale+" "+flat);
                        stable &= k==4?flat==0:flat>0;
                    }else Report("RAFT_LAYOUT_STAGE stream "+k+" "+frameIds[k]+" "+drift+" "+stale);
                    stable &= drift==0&&stale>0;
                }
            }
            stage="occlusion";
            // Keep projected silhouette fixed while moving the opaque cube along
            // the camera ray. A marker-only draw establishes its exact footprint.
            occluder=Marker(Resources.Load<Shader>("Marker"),0,0,Color.magenta);
            occluder.layer=9;
            var eyePos=cam.transform.position;
            Color[] footprint=null;
            for(int step=0;step<4;step++){
                yield return null;
                float depthScale=step==2?1.25f:.75f;
                occluder.SetActive(step!=3);
                occluder.transform.position=eyePos*(1f-depthScale);
                occluder.transform.localScale=Vector3.one*(.32f*depthScale);
                cam.targetTexture=delayed[step];
                cam.enabled=true;
                if(step!=0&&!prepareLive(0,4,true,null)){Report("RAFT_LAYOUT_FAIL occlusion binding");yield break;}
                yield return new WaitForEndOfFrame();
                if(step!=0&&!finishLive()){Report("RAFT_LAYOUT_FAIL occlusion cleanup");yield break;}
                cam.enabled=false;
                var prior=RenderTexture.active;
                try{
                    RenderTexture.active=delayed[step];
                    copy.ReadPixels(new Rect(0,0,size.x,size.y),0,0,false);
                }finally{RenderTexture.active=prior;}
                var pixels=copy.GetPixels();
                if(step==0)footprint=pixels;
                int mask=0,visible=0,leaked=0,missed=0;
                for(int i=0;i<pixels.Length;i++){
                    bool inside=footprint[i].Equals(Color.magenta);
                    bool shown=pixels[i].Equals(Color.magenta);
                    if(inside)mask++;
                    if(shown)visible++;
                    if(shown&&(!inside||step>=2))leaked++;
                    if(inside&&step<2&&!shown)missed++;
                }
                int difference=Changes(flatQueued,pixels);
                int frame=Time.frameCount;
                Report("RAFT_LAYOUT_STAGE occlusion "+step+" "+frame+" "+mask+" "+visible+" "+leaked+" "+missed+" "+difference);
                stable &= frame==previous+1&&mask>100&&mask<61164&&leaked==0&&missed==0&&
                    (step<2?visible==mask:visible==0)&&(step!=3||difference==0);
                previous=frame;
            }
            stage="intersection";
            occluder.SetActive(true);
            occluder.transform.position=Vector3.zero;
            occluder.transform.localScale=Vector3.one*.32f;
            var hull=new Bounds(Vector3.zero,occluder.transform.localScale);
            Color[] crossing=null;
            Color[] crest=null;
            float[] heights={0f,0f,0f,.125f,-.125f,0f,.125f};
            for(int sample=0;sample<heights.Length;sample++){
                yield return null;
                if(sample>=3){stage="tide";tidePhase=sample-3;}
                cam.targetTexture=delayed[sample%delayed.Length];
                cam.enabled=true;
                if(sample>0&&!prepareLive(0,4,true,null)){Report("RAFT_LAYOUT_FAIL intersection binding");yield break;}
                yield return new WaitForEndOfFrame();
                if(sample>0&&!finishLive()){Report("RAFT_LAYOUT_FAIL intersection cleanup");yield break;}
                cam.enabled=false;
                var saved=RenderTexture.active;
                try{
                    RenderTexture.active=cam.targetTexture;
                    copy.ReadPixels(new Rect(0,0,size.x,size.y),0,0,false);
                }finally{RenderTexture.active=saved;}
                var pixels=copy.GetPixels();
                if(sample==0){footprint=pixels;continue;}
                if(sample==1)crossing=pixels;
                int above=0,below=0,seam=0,wrong=0,spill=0;
                for(int i=0;i<pixels.Length;i++){
                    bool visible=pixels[i].Equals(Color.magenta);
                    if(!footprint[i].Equals(Color.magenta)){
                        if(visible)spill++;
                        continue;
                    }
                    // Derive the front surface in world space at the centre of each pixel.
                    var ray=cam.ScreenPointToRay(new Vector3(i%size.x+.5f,i/size.x+.5f,0));
                    float distance;
                    if(!hull.IntersectRay(ray,out distance)){wrong++;continue;}
                    float y=ray.GetPoint(distance).y-heights[sample];
                    if(Mathf.Abs(y)<.0005f){seam++;continue;}
                    if(y>0)above++;else below++;
                    if(visible!=(y>0))wrong++;
                }
                int drift=Changes(crossing,pixels);
                int frame=Time.frameCount;
                if(sample<3){
                    Report("RAFT_LAYOUT_STAGE intersection "+sample+" "+frame+" "+above+" "+below+" "+seam+" "+wrong+" "+spill+" "+drift);
                    stable &= drift==0;
                }else{
                    if(tidePhase==0)crest=pixels;
                    int crestDiff=Changes(crest,pixels);
                    Report("RAFT_LAYOUT_STAGE tide "+tidePhase+" "+frame+" "+above+" "+below+" "+seam+" "+wrong+" "+spill+" "+drift+" "+crestDiff);
                    stable &= seam==0&&(tidePhase==2?drift==0:drift>0)&&
                        ((tidePhase==0||tidePhase==3)?crestDiff==0:crestDiff>0);
                }
                stable &= frame==previous+sample+1&&above>100&&below>100&&seam<=100&&wrong==0&&spill==0;
            }
            stage="display";
            occluder.SetActive(false);
            tidePhase=-1;
            var radiance=new RenderTexture(size.x,size.y,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            var display=new RenderTexture(size.x,size.y,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var linearRead=new Texture2D(size.x,size.y,TextureFormat.RGBAFloat,false,true);
            var encodedRead=new Texture2D(size.x,size.y,TextureFormat.RGBA32,false,false);
            try{
                if(!radiance.Create()||!display.Create()||radiance.sRGB||!display.sRGB){
                    Report("RAFT_LAYOUT_FAIL display format");yield break;
                }
                Color[] reference=null;
                Color32[] originalDisplay=null;
                for(int shot=0;shot<6;shot++){
                    yield return null;
                    bool encode=shot%2==1;
                    int state=shot/2;
                    cam.targetTexture=encode?display:radiance;
                    cam.enabled=true;
                    if(!prepareLive(0,state==1?0:4,true,null)){Report("RAFT_LAYOUT_FAIL display binding");yield break;}
                    yield return new WaitForEndOfFrame();
                    if(!finishLive()){Report("RAFT_LAYOUT_FAIL display cleanup");yield break;}
                    cam.enabled=false;
                    var oldTarget=RenderTexture.active;
                    try{
                        RenderTexture.active=cam.targetTexture;
                        (encode?encodedRead:linearRead).ReadPixels(new Rect(0,0,size.x,size.y),0,0,false);
                    }finally{RenderTexture.active=oldTarget;}
                    if(!encode){reference=linearRead.GetPixels();continue;}
                    var bytes=encodedRead.GetPixels32();
                    if(state==0)originalDisplay=bytes;
                    int covered=0,peakError=0,errors=0,wrongSpace=0,changed=0;
                    var mask=state==1?movedFrames[0]:referenceFrames[0];
                    for(int i=0;i<bytes.Length;i++){
                        Color32 got=bytes[i];
                        if(!got.Equals(originalDisplay[i]))changed++;
                        if(mask[i].Equals(referenceFrames[0][0]))continue;
                        covered++;
                        Color v=reference[i];
                        int error=Mathf.Max(Mathf.Abs(got.r-EncodeDisplay(v.r)),
                            Mathf.Max(Mathf.Abs(got.g-EncodeDisplay(v.g)),Mathf.Abs(got.b-EncodeDisplay(v.b))));
                        peakError=Mathf.Max(peakError,error);
                        if(error>2)errors++;
                        Color32 raw=v;
                        if(Mathf.Abs(raw.r-got.r)>3||Mathf.Abs(raw.g-got.g)>3||Mathf.Abs(raw.b-got.b)>3)wrongSpace++;
                    }
                    Report("RAFT_LAYOUT_STAGE display "+state+" "+covered+" "+peakError+" "+errors+" "+wrongSpace+" "+changed);
                    stable &= covered>0&&peakError<=2&&errors==0&&wrongSpace>0&&(state==1?changed>0:changed==0);
                }
            }finally{
                cam.targetTexture=rt;
                radiance.Release();display.Release();Destroy(radiance);Destroy(display);
                Destroy(linearRead);Destroy(encodedRead);
            }
            stage="screen";
            // Keep the same projection and mirror bindings for both destinations.
            // Read Unity's backbuffer before presentation; no OS screenshots.
            int sw=Screen.width,sh=Screen.height;
            if(sw<128||sh<128||sw>1280||sh>1280){
                Report("RAFT_LAYOUT_FAIL screen dimensions");yield break;
            }
            var matchTarget=new RenderTexture(sw,sh,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var screenReader=new Texture2D(sw,sh,TextureFormat.RGBA32,false,false);
            try{
                if(!matchTarget.Create()||!matchTarget.sRGB){Report("RAFT_LAYOUT_FAIL screen srgb");yield break;}
                Color32[] offscreen=null,firstScreen=null;
                for(int drawIndex=0;drawIndex<6;drawIndex++){
                    yield return null;
                    int pose=drawIndex/2;
                    bool direct=drawIndex%2==1;
                    cam.targetTexture=direct?null:matchTarget;
                    cam.aspect=(float)size.x/size.y;
                    cam.enabled=true;
                    if(!prepareLive(0,pose==1?0:4,true,null)){Report("RAFT_LAYOUT_FAIL screen binding");yield break;}
                    yield return new WaitForEndOfFrame();
                    if(!finishLive()){Report("RAFT_LAYOUT_FAIL screen cleanup");yield break;}
                    cam.enabled=false;
                    if(Screen.width!=sw||Screen.height!=sh){Report("RAFT_LAYOUT_FAIL screen resized");yield break;}
                    var beforeRead=RenderTexture.active;
                    try{
                        RenderTexture.active=direct?null:matchTarget;
                        screenReader.ReadPixels(new Rect(0,0,sw,sh),0,0,false);
                    }finally{RenderTexture.active=beforeRead;}
                    var rgb=screenReader.GetPixels32();
                    if(!direct){offscreen=rgb;continue;}
                    if(pose==0)firstScreen=rgb;
                    int waterPixels=0,badRGB=0,flipped=0,motion=0,blackout=0;
                    for(int i=0;i<rgb.Length;i++){
                        var pixel=rgb[i];
                        if(ScreenError(pixel,firstScreen[i])>2)motion++;
                        if(ScreenError(offscreen[i],offscreen[0])<=2)continue;
                        waterPixels++;
                        if(ScreenError(pixel,offscreen[i])>2)badRGB++;
                        if(ScreenError(pixel,offscreen[(sh-1-i/sw)*sw+i%sw])>2)flipped++;
                        if((pixel.r==0&&pixel.g==0&&pixel.b==0)||(pixel.r==255&&pixel.g==255&&pixel.b==255))blackout++;
                    }
                    Report("RAFT_LAYOUT_STAGE screen "+pose+" "+sw+" "+sh+" "+waterPixels+" "+badRGB+" "+flipped+" "+motion+" "+blackout);
                    stable &= waterPixels>sw*sh/40&&waterPixels<sw*sh/2&&badRGB==0&&flipped>0&&
                        blackout<waterPixels&&(pose==1?motion>0:motion==0);
                }
            }finally{
                cam.targetTexture=rt;matchTarget.Release();Destroy(matchTarget);Destroy(screenReader);
            }
        }finally{
            if(occluder)Destroy(occluder);
            cam.enabled=false;cam.targetTexture=rt;cam.aspect=savedAspect;
            foreach(var target in delayed)if(target){target.Release();Destroy(target);}
            cam.cullingMask=0;
            if(sun)Destroy(sun.gameObject);
            prepareLive=null;finishLive=null;
            for(int slot=0;slot<2;slot++){
                recorded[slot].Dispose();
                snapshots[slot].Release();Destroy(snapshots[slot]);
            }
            output.Release();Destroy(output);Destroy(copy);
        }
        Report(stable?"RAFT_LAYOUT_PASS vulkan linear":"RAFT_LAYOUT_FAIL "+stage+" drift");
    }
    bool runtimePassed;
    System.Collections.IEnumerator CheckRuntimeCamera(){
        var depth=Resources.Load<Shader>("D862");
        var mask=Resources.Load<Shader>("D893");
        if(!depth||!mask||depth.passCount!=2||mask.passCount!=1||
           !depth.isSupported||!mask.isSupported)yield break;
        var old=Camera.main;
        if(old)old.tag="Untagged";
        var scene=UnityEngine.SceneManagement.SceneManager.CreateScene("RuntimeCameraCheck");
        var target=new RenderTexture(32,32,16);
        for(int generation=0;generation<2;generation++){
            var go=new GameObject("RuntimePlayer");
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go,scene);
            go.tag="MainCamera";
            var player=go.AddComponent<Camera>();
            player.cullingMask=0;
            player.renderingPath=RenderingPath.DeferredShading;
            player.allowHDR=true;player.allowMSAA=true;
            player.targetTexture=target;
            var water=go.AddComponent<UltimateWater.WaterCamera>();
            var post=go.AddComponent<UnityEngine.PostProcessing.PostProcessingBehaviour>();
            var fog=go.AddComponent<UnityEngine.AzureSky.AzureSkyFogScattering>();
            var settings=go.AddComponent<GraphicsSettingsBox>();
            var front=new Material(Resources.Load<Shader>("D2408"));
            water.MainWater=go.AddComponent<UltimateWater.Water>();
            water.MainWater.Materials.SurfaceMaterial=front;
            var back=new Material(front);
            back.EnableKeyword("_WATER_FRONT");
            back.EnableKeyword("_WATER_BACK");
            water.MainWater.Materials.SurfaceBackMaterial=back;
            front.SetFloat("_Cull",2);
            player.depthTextureMode=DepthTextureMode.DepthNormals;
            yield return null;
            if(Camera.main!=player||!player.allowHDR||!player.allowMSAA||
               player.renderingPath!=RenderingPath.DeferredShading||water.rebuilds!=0||
               !post.enabled||!fog.enabled||!settings.disableEffectsUnderwater||front.GetFloat("_Cull")!=2)yield break;
            player.targetTexture=null;
            Application.targetFrameRate=60;
            yield return null;
            if(Application.targetFrameRate!=30||player.renderingPath!=RenderingPath.Forward||
               player.allowHDR||player.allowMSAA||!water.RenderWaterDepth||
                player.useOcclusionCulling||post.enabled||fog.enabled||settings.disableEffectsUnderwater||
                QualitySettings.shadows!=ShadowQuality.Disable||
               (player.depthTextureMode&DepthTextureMode.Depth)==0||
               !front.IsKeywordEnabled("_WATER_FRONT")||!front.IsKeywordEnabled("_PROJECTION_GRID_OFF")||
               back.IsKeywordEnabled("_WATER_FRONT")||!back.IsKeywordEnabled("_WATER_BACK")||
               front.GetFloat("_Cull")!=0||
               water.RenderMode!=UltimateWater.WaterRenderMode.DefaultQueue||water.rebuilds!=1)yield break;
            player.allowHDR=true;
            water.ContainingWater=water.MainWater;
            front.EnableKeyword("_PROJECTION_GRID");
            player.depthTextureMode=DepthTextureMode.DepthNormals;
            yield return null;
            if(player.allowHDR||water.rebuilds!=1||front.GetFloat("_Cull")!=2||
               front.IsKeywordEnabled("_PROJECTION_GRID_OFF")||
               !front.IsKeywordEnabled("_PROJECTION_GRID")||
               player.depthTextureMode!=(DepthTextureMode.DepthNormals|DepthTextureMode.Depth))yield break;
            Destroy(front);
            Destroy(back);
            go.SetActive(false);
            Destroy(go);
        }
        if(old)old.tag="MainCamera";
        target.Release();Destroy(target);
        yield return UnityEngine.SceneManagement.SceneManager.UnloadSceneAsync(scene);
        runtimePassed=true;
    }
    void Run() {
        try {
            if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
                throw new System.Exception();
            stage="profile";
            if(!RaftMobileProfile.Individual("Vegetation")||!RaftMobileProfile.Individual("Tri-Planar")||
               !RaftMobileProfile.Individual("Shark")||RaftMobileProfile.Individual("Standard")||
               RaftMobileProfile.Individual("Nature/SpeedTree8"))throw new System.Exception();
            var terrain=GameObject.Find("TerrainCheck").GetComponent<Terrain>();
            if(terrain.drawInstanced || !terrain.drawHeightmap ||
               terrain.terrainData!=terrain.GetComponent<TerrainCollider>().terrainData ||
               Mathf.Abs(terrain.terrainData.GetHeight(16,16)-8f)>.01f ||
               terrain.terrainData.GetHeight(0,0)!=0f)throw new System.Exception();
            terrain.gameObject.SetActive(false);
            var paint=new Material(Resources.Load<Shader>("PaintProbe"));
            var control=new Material(Resources.Load<Shader>("D2408"));
            paint.enableInstancing=control.enableInstancing=true;
            if(!RaftMobileProfile.Paint(paint)||paint.enableInstancing||RaftMobileProfile.Paint(paint)||
               RaftMobileProfile.Paint(control)||!control.enableInstancing)throw new System.Exception();
            Destroy(paint);Destroy(control);
            Report("RAFT_LAYOUT_STAGE terrain 33 8");
            var probe=GameObject.Find("ProfileCheck");
            var pc=probe.GetComponent<Camera>();
            var wc=probe.GetComponent<UltimateWater.WaterCamera>();
            if(pc.renderingPath!=RenderingPath.Forward||pc.allowHDR||pc.allowMSAA||
               wc._RenderMode!=UltimateWater.WaterCamera.Mode.DefaultQueue||!wc._RenderWaterDepth||
               probe.GetComponent<ReflectionProbeUpdater>().enabled||
               Application.targetFrameRate!=30||QualitySettings.shadowDistance>32||
               QualitySettings.realtimeReflectionProbes||
               RaftMobileProfile.Target(2400,1080)!=new Vector2Int(1280,576)||
               RaftMobileProfile.Target(1080,2400)!=new Vector2Int(576,1280)||
               RaftMobileProfile.Target(960,540)!=new Vector2Int(960,540))throw new System.Exception();
            Report("RAFT_LAYOUT_STAGE profile 1280 576 30");
            rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
            cam=new GameObject("Offscreen").AddComponent<Camera>();
            cam.enabled=false;cam.cullingMask=0;cam.targetTexture=rt;
            cam.renderingPath=RenderingPath.Forward;cam.allowHDR=false;cam.allowMSAA=false;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.25f,.5f,.75f,1);
            cam.orthographic=false;cam.fieldOfView=60;cam.aspect=1;
            cam.nearClipPlane=.1f;cam.farClipPlane=100f;
            cam.transform.position=new Vector3(0,2,-2);cam.transform.LookAt(Vector3.zero);
            mesh=new Mesh();
            mesh.vertices=new[]{new Vector3(-.8f,0,-.8f),new Vector3(-.8f,0,.8f),new Vector3(.8f,0,.8f),new Vector3(.8f,0,-.8f)};
            mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
            bool both=Test(2408);
            readyForFrames=both;
            if(!both)Report("RAFT_LAYOUT_FAIL response "+stage);
        } catch(System.Exception e){
            Report("RAFT_LAYOUT_FAIL "+stage+" "+e.GetType().Name.ToLowerInvariant());
        }
    }
}
