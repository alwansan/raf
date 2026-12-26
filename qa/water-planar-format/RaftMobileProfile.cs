using UnityEngine;
using UnityEngine.SceneManagement;

// Staged only for the private Android compatibility trial.
[DefaultExecutionOrder(30000)]
public sealed class RaftMobileProfile : MonoBehaviour
{
    public static Vector2Int Target(int w,int h){
        if(w<=0||h<=0||Mathf.Max(w,h)<=1280)return new Vector2Int(w,h);
        float scale=1280f/Mathf.Max(w,h);
        return new Vector2Int(2*Mathf.RoundToInt(w*scale/2),2*Mathf.RoundToInt(h*scale/2));
    }
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){
        if(Application.platform!=RuntimePlatform.Android)return;
        var size=Target(Screen.width,Screen.height);
        if(size.x>0&&size.y>0&&(size.x!=Screen.width||size.y!=Screen.height))
            Screen.SetResolution(size.x,size.y,true);
        Apply();
        var host=new GameObject("RaftMobileProfile");
        DontDestroyOnLoad(host);
        host.AddComponent<RaftMobileProfile>();
    }
    static void Apply(){
        QualitySettings.vSyncCount=0;
        Application.targetFrameRate=30;
        QualitySettings.antiAliasing=0;
        QualitySettings.pixelLightCount=1;
        // Avoid sampling desktop screen-space shadow masks from a mobile
        // Forward shadow atlas. Keep the original no-shadow lighting variants.
        QualitySettings.shadows=ShadowQuality.Disable;
        QualitySettings.shadowDistance=Mathf.Min(QualitySettings.shadowDistance,32f);
        QualitySettings.shadowCascades=0;
        QualitySettings.realtimeReflectionProbes=false;
    }
    int samples;
    float next;
    void OnEnable(){
        SceneManager.sceneLoaded+=Loaded;
        Camera.onPostRender+=AfterCamera;
    }
    void OnDisable(){
        SceneManager.sceneLoaded-=Loaded;
        Camera.onPostRender-=AfterCamera;
        pending=null;
    }
    Camera pending;
    int observedCamera, observations;
    float observeAt;
    float paintCheck=-1;
    int paintReports;
    float nextGround;
    int groundSamples;
    static void Ground(Camera cam,Vector3 direction,string ray){
        RaycastHit hit;
        var hits=Physics.RaycastNonAlloc(cam.transform.position,direction,groundHits,100f,
                                         Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
        hit=default;
        for(int n=0;n<hits;n++){
            var candidate=groundHits[n];
            if(candidate.collider is CharacterController && candidate.distance<2f)continue;
            if(!hit.collider||candidate.distance<hit.distance)hit=candidate;
        }
        if(!hit.collider){
            Debug.Log("RAFT_GROUND "+ray+" none");
            return;
        }
        var terrain=hit.collider.GetComponent<UnityEngine.Terrain>();
        var renderer=hit.collider.GetComponentInParent<Renderer>();
        var material=renderer?renderer.sharedMaterial:null;
        Debug.Log("RAFT_GROUND "+ray+" distance="+hit.distance+" collider="+hit.collider.GetType().Name+
            " layer="+hit.collider.gameObject.layer+
            " terrain="+(terrain&&terrain.terrainData?terrain.terrainData.heightmapResolution:0)+
            " instanced="+(terrain && terrain.drawInstanced)+
            " renderer="+(renderer?renderer.enabled.ToString():"unlinked")+
            " shader="+(material&&material.shader?material.shader.name:"none")+
            " paintBatch="+(material && material.enableInstancing));
    }
    static readonly RaycastHit[] groundHits=new RaycastHit[24];
    internal static bool Individual(string name){
        switch(name){
            case " BlockPaint":case "BlockPaint":case "Shark":case "Shimmer":
            case "Vegetation":case "Tri-Planar":case "Terrain_Boulders":
            case "GlobalVertexAnimation":case "CaravanIslandRocks":case "Mountains":
                return true;
            default:return false;
        }
    }
    internal static bool Paint(Material material){
        if(!material || !material.enableInstancing || !material.shader)return false;
        var name=material.shader.name;
        if(!Individual(name))return false;
        material.enableInstancing=false;
        return true;
    }
    void CheckPaint(){
        int changed=0;
        foreach(var material in Resources.FindObjectsOfTypeAll<Material>())
            if(Paint(material))changed++;
        if(paintReports++<8)Debug.Log("RAFT_PAINT nonInstanced="+changed);
    }
    MonoBehaviour[] effects;
    Camera effectOwner;
    int effectReports;
    bool menu;
    void OwnFog(){
        // SettingsUpdate re-enables skyFog every dry frame. Suppress only
        // that policy on live settings instances, never edit the saved options.
        if(menu)return;
        foreach(var box in Object.FindObjectsOfType<GraphicsSettingsBox>(true))
            if(box && box.gameObject.scene.isLoaded && box.disableEffectsUnderwater){
                box.disableEffectsUnderwater=false;
                if(effectReports++<12)Debug.Log("RAFT_CAMERA_EFFECT worldFogOwner=mobile");
            }
    }
    void PrepareDepth(Camera cam){
        if(effectOwner!=cam){
            effectOwner=cam;
            effects=cam.GetComponents<MonoBehaviour>();
            OwnFog();
        }
        // The runtime player prefab bypasses IProcessSceneWithReport. Its
        // post stack replaces depthTextureMode in OnPreCull and clears it on disable.
        foreach(var effect in effects){
            if(!effect || !effect.enabled)continue;
            var type=effect.GetType().FullName;
            if(type=="UnityEngine.PostProcessing.PostProcessingBehaviour" ||
               (!menu && type=="UnityEngine.AzureSky.AzureSkyFogScattering")){
                effect.enabled=false;
                if(effectReports++<12)Debug.Log("RAFT_CAMERA_EFFECT disabled="+type);
            }
        }
        if((cam.depthTextureMode & DepthTextureMode.Depth)==0)
            cam.depthTextureMode|=DepthTextureMode.Depth;
    }
    static void Surface(UltimateWater.WaterCamera wc){
        var water=wc.MainWater;
        if(!water || !water.isActiveAndEnabled || water.Materials==null)return;
        var front=water.Materials.SurfaceMaterial;
        if(!front || !front.shader || !front.HasProperty("_Cull"))return;
        // Preserve the geometry selected by the owner. Make the default sides
        // of the paired multi_compile axes explicit, as in the Vulkan fixture.
        if(!front.IsKeywordEnabled("_PROJECTION_GRID") && !front.IsKeywordEnabled("_PROJECTION_GRID_OFF"))
            front.EnableKeyword("_PROJECTION_GRID_OFF");
        if(front.IsKeywordEnabled("_PROJECTION_GRID") && front.IsKeywordEnabled("_PROJECTION_GRID_OFF"))
            front.DisableKeyword("_PROJECTION_GRID_OFF");
        if(!front.IsKeywordEnabled("_WATER_BACK") && !front.IsKeywordEnabled("_WATER_FRONT"))
            front.EnableKeyword("_WATER_FRONT");
        var back=water.Materials.SurfaceBackMaterial;
        if(back && back!=front && back.IsKeywordEnabled("_WATER_BACK") && back.IsKeywordEnabled("_WATER_FRONT"))
            back.DisableKeyword("_WATER_FRONT");
        // Below the surface the engine submits a separate back material.
        float cull=wc.ContainingWater ? 2f : 0f;
        if(front.GetFloat("_Cull")!=cull)front.SetFloat("_Cull",cull);
    }
    static string TargetInfo(string key){
        var texture=Shader.GetGlobalTexture(key);
        if(!texture)return "unset";
        var rt=texture as RenderTexture;
        return texture.width+"x"+texture.height+(rt?":"+rt.format+":"+rt.IsCreated():":texture");
    }
    static string ShaderInfo(string key){
        var shader=Shader.Find(key);
        return shader?shader.passCount+":"+shader.isSupported:"absent";
    }
    void AfterCamera(Camera cam){
        if(!pending||cam!=pending)return;
        pending=null;
        if(cam.targetTexture||cam!=Camera.main||cam.cameraType!=CameraType.Game)return;
        // A post-render snapshot can see fallback bindings or released temporaries.
        // It cannot prove that a specific pass contributed visible pixels.
        try{
            var projector=Shader.GetGlobalMatrix("_WaterProjectorVP");
            var lights=Light.GetLights(LightType.Directional,0);
            float brightest=0;
            foreach(var light in lights)
                if(light&&light.isActiveAndEnabled)brightest=Mathf.Max(brightest,light.intensity);
            var wc=cam.GetComponent<UltimateWater.WaterCamera>();
            var water=wc?wc.MainWater:null;
            var mat=water && water.Materials!=null?water.Materials.SurfaceMaterial:null;
            string surface=mat&&mat.shader ? mat.shader.name+" queue="+mat.renderQueue+
                " passes="+mat.passCount+" grid="+mat.IsKeywordEnabled("_PROJECTION_GRID")+
                " front="+mat.IsKeywordEnabled("_WATER_FRONT")+
                " cull="+(mat.HasProperty("_Cull")?mat.GetFloat("_Cull"):-1f) : "none";
            Debug.Log("RAFT_SURFACE id="+cam.GetInstanceID()+" geometry="+(wc?wc.GeometryType.ToString():"none")+
                " sourceGeometry="+(water&&water.Geometry!=null?water.Geometry.GeometryType.ToString():"none")+
                " sky="+(RenderSettings.skybox&&RenderSettings.skybox.shader?RenderSettings.skybox.shader.name:"none")+
                " shadows="+QualitySettings.shadows+" clip="+cam.nearClipPlane+"/"+cam.farClipPlane+
                " mask="+cam.cullingMask+" invert="+GL.invertCulling+
                " afterDepth="+cam.GetCommandBuffers(UnityEngine.Rendering.CameraEvent.AfterDepthTexture).Length+
                " under="+(wc && wc.ContainingWater)+" material="+surface);
            Debug.Log("RAFT_WATER_CAMERA id="+cam.GetInstanceID()+" sample="+observations+
                " path="+cam.actualRenderingPath+" layer0="+((cam.cullingMask&1)!=0)+
                " depthMode="+cam.depthTextureMode+" buffers="+cam.commandBufferCount+
                " depthShader="+ShaderInfo("UltimateWater/Depth/Water Depth")+
                " maskShader="+ShaderInfo("UltimateWater/Underwater/Screen-Space Mask")+
                " waterless="+TargetInfo("_WaterlessDepthTexture")+
                " water="+TargetInfo("_WaterDepthTexture")+
                " projectorDet="+projector.determinant+
                " directional="+brightest+" ambient="+RenderSettings.ambientSkyColor+
                " mipLimit="+QualitySettings.masterTextureLimit+" pixelsVerified=false");
        }catch(System.Exception ex){
            Debug.LogWarning("RAFT_WATER_CAMERA unavailable="+ex.GetType().Name);
        }
    }
    void Loaded(Scene scene,LoadSceneMode mode){
        Apply(); samples=0; next=0;
        if(scene.name=="MainScene" || scene.name=="MainMenuScene"){
            menu=scene.name=="MainMenuScene";
            effectOwner=null;
            pending=null;
            nextGround=Time.realtimeSinceStartup+5f;
            groundSamples=0;
            CheckPaint();
            paintCheck=Time.realtimeSinceStartup+6f;
        }
    }
    int corrections;
    void LateUpdate(){
        if(paintCheck>=0 && Time.realtimeSinceStartup>=paintCheck){
            paintCheck=-1;
            CheckPaint();
            OwnFog();
        }
        // GameManager.Update restores the saved desktop cap.
        if(Application.targetFrameRate!=30)Application.targetFrameRate=30;
        if(QualitySettings.shadows!=ShadowQuality.Disable)QualitySettings.shadows=ShadowQuality.Disable;
        var cam=Camera.main;
        // Do not touch reflection, depth, preview or other offscreen cameras.
        if(cam && cam.cameraType==CameraType.Game && !cam.targetTexture){
            bool changed=cam.renderingPath!=RenderingPath.Forward||cam.allowHDR||cam.allowMSAA;
            if(cam.renderingPath!=RenderingPath.Forward)cam.renderingPath=RenderingPath.Forward;
            if(cam.allowHDR)cam.allowHDR=false;
            if(cam.allowMSAA)cam.allowMSAA=false;
            UltimateWater.WaterCamera water;
            if(cam.TryGetComponent(out water) && water.isActiveAndEnabled){
                if(cam.useOcclusionCulling)cam.useOcclusionCulling=false;
                if(observedCamera!=cam.GetInstanceID()){
                    observedCamera=cam.GetInstanceID();observations=0;observeAt=0;
                }
                if(observations<60&&Time.realtimeSinceStartup>=observeAt){
                    pending=cam;
                    observations++;
                    observeAt=Time.realtimeSinceStartup+(observations<4?3f:15f);
                }
                if(!water.RenderWaterDepth){water.RenderWaterDepth=true;changed=true;}
                // The mode setter rebuilds command buffers via OnDisable/OnEnable.
                if(water.RenderMode!=UltimateWater.WaterRenderMode.DefaultQueue){
                    water.RenderMode=UltimateWater.WaterRenderMode.DefaultQueue;
                    changed=true;
                }
                PrepareDepth(cam);
                Surface(water);
                if(groundSamples<90 && Time.realtimeSinceStartup>=nextGround &&
                   SceneManager.GetActiveScene().name=="MainScene"){
                    groundSamples++;
                    nextGround=Time.realtimeSinceStartup+6f;
                    Ground(cam,Vector3.down,"below");
                    Ground(cam,cam.transform.forward,"ahead");
                }
            }
            if(changed && corrections++<12)
                Debug.Log("RAFT_RUNTIME_FORWARD id="+cam.GetInstanceID()+" scene="+cam.gameObject.scene.name+
                    " path="+cam.actualRenderingPath+" hdr="+cam.allowHDR+" msaa="+cam.allowMSAA+
                    " water="+(water?water.RenderMode.ToString():"none"));
        }
        if(samples>=8||Time.realtimeSinceStartup<next)return;
        next=Time.realtimeSinceStartup+3;
        samples++;
        Debug.Log("RAFT_MOBILE_PROFILE size="+Screen.width+"x"+Screen.height+" fpsCap="+Application.targetFrameRate+
            " camera="+(cam?cam.actualRenderingPath.ToString():"none")+" hdr="+(cam&&cam.allowHDR)+
            " shadows="+QualitySettings.shadowDistance+" probes="+QualitySettings.realtimeReflectionProbes);
    }
}
