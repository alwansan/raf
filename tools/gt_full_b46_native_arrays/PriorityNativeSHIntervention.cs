// Private, isolated native receiver SH A/B/A intervention. No game runtime claims.
using System;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static partial class PriorityNativeRendererContext {
    static readonly string[] SHNames={"unity_SHAr","unity_SHAg","unity_SHAb","unity_SHBr","unity_SHBg","unity_SHBb","unity_SHC"};
    [Serializable] sealed class SHFrame {
        public int step,expectedMask,inputMask=-1,vertexMask=-1,fragmentMask=-1;
        public int inputLeft,inputRight,nativeLeft,nativeRight,markerLeft,markerRight;
        public int inputInvalid,markerInvalid,nativeInvalid,inputOutside,markerOutside,nativeOutside;
        public int inputRepeat,markerRepeat,nativeRepeat;
        public bool inputCoverageExact,markerNativeCoverageExact,baselineNativeCoverageExact,stableNativeCoverage,packedExact,configurationExact,finite,forward;
    }
    [Serializable] sealed class SHArm {
        public int mask;
        public List<SHFrame> frames=new List<SHFrame>();
        public int rgbChangedLeft,rgbChangedRight,rgbChangedOutside;
        public int inputRestore=-1,markerRestore=-1,nativeRestore=-1;
        public bool completed;
    }
    [Serializable] sealed class SHResult {
        public bool attempted,canarySupported,shaderErrorsAbsent,originalPropertyBlocksEmpty,settingsRestored;
        public List<SHArm> arms=new List<SHArm>();
    }
    static Color SHExpected(int receiver,int step){
        if(step==1)return receiver==0?new Color(.625f,.75f,.875f,0):new Color(.875f,.625f,.75f,0);
        return receiver==0?new Color(.125f,.25f,.375f,0):new Color(.375f,.125f,.25f,0);
    }
    static Vector4[] SHPacked(Color c)=>new[]{new Vector4(0,0,0,c.r),new Vector4(0,0,0,c.g),new Vector4(0,0,0,c.b),Vector4.zero,Vector4.zero,Vector4.zero,new Vector4(0,0,0,1)};
    static void SHSet(MeshRenderer r,Color c){
        var sh=new SphericalHarmonicsL2();sh[0,0]=c.r;sh[1,0]=c.g;sh[2,0]=c.b;
        var block=new MaterialPropertyBlock();block.CopySHCoefficientArraysFrom(new[]{sh});
        r.lightProbeUsage=LightProbeUsage.CustomProvided;r.SetPropertyBlock(block);
    }
    static bool SHRead(MeshRenderer r,Color c){
        var block=new MaterialPropertyBlock();r.GetPropertyBlock(block);var v=SHPacked(c);
        if(r.lightProbeUsage!=LightProbeUsage.CustomProvided)return false;
        for(int i=0;i<7;i++){var ar=block.GetVectorArray(SHNames[i]);if(ar==null||ar.Length!=1||!ar[0].Equals(v[i]))return false;}
        return true;
    }
    static bool SHEmpty(MeshRenderer r){
        var block=new MaterialPropertyBlock();r.GetPropertyBlock(block);if(!block.isEmpty)return false;
        for(int i=0;i<r.sharedMaterials.Length;i++){block.Clear();r.GetPropertyBlock(block,i);if(!block.isEmpty)return false;}
        return true;
    }
    static bool SHFinite(Color c)=>Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a);
    static bool SHNear(float a,float b)=>Finite(a)&&Math.Abs(a-b)<=.0002f;
    static bool SHCoverage(Color[] a,Color[] b,Color[] clear){
        return Enumerable.Range(0,a.Length).All(i=>Diff(a[i],clear[i])==Diff(b[i],clear[i]));
    }
    static Material SHClone(Material mat,Shader shader,bool inst){
        var m=new Material(mat);m.shader=shader;m.CopyPropertiesFromMaterial(mat);
        m.renderQueue=mat.renderQueue;m.enableInstancing=inst;m.shaderKeywords=mat.shaderKeywords.Where(k=>!Pass0Selector(k)).ToArray();
        return m;
    }
    static void SHIntervene(Camera cam,MeshRenderer a,MeshRenderer b,Material mat,Shader[] shaders,Texture2D read,Row row,Color[] clear,Color[] geometry,Color[][] baseline){
        var q=row.shIntervention;q.attempted=true;
        Material canary=null,native=null,marked=null,reference=null;
        var oldAM=a.sharedMaterials;var oldBM=b.sharedMaterials;bool oldAE=a.enabled,oldBE=b.enabled;
        var oldAP=a.lightProbeUsage;var oldBP=b.lightProbeUsage;var oldMask=cam.cullingMask;
        var oldAB=new MaterialPropertyBlock();var oldBB=new MaterialPropertyBlock();a.GetPropertyBlock(oldAB);b.GetPropertyBlock(oldBB);
        bool blocksTouched=false;
        try{
            q.originalPropertyBlocksEmpty=SHEmpty(a)&&SHEmpty(b);Need(q.originalPropertyBlocksEmpty);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/ForwardBaseSHInputCanary.shader");
            q.canarySupported=shader!=null&&shader.isSupported&&!ShaderUtil.ShaderHasError(shader);Need(q.canarySupported);
            var sun=RenderSettings.sun;Need(sun!=null&&sun.enabled&&sun.type==LightType.Directional);
            var lc=sun.color;float li=sun.intensity;var lr=sun.transform.rotation;var ls=sun.shadows;
            var amb=RenderSettings.ambientProbe;var am=RenderSettings.ambientMode;float ai=RenderSettings.ambientIntensity;
            var ac=RenderSettings.ambientSkyColor;var ae=RenderSettings.ambientEquatorColor;var ag=RenderSettings.ambientGroundColor;
            var ar=a.reflectionProbeUsage;var br=b.reflectionProbeUsage;
            var ash=a.shadowCastingMode;var bsh=b.shadowCastingMode;bool ars=a.receiveShadows,brs=b.receiveShadows;
            var ap=a.transform.localToWorldMatrix;var bp=b.transform.localToWorldMatrix;
            var meshA=a.GetComponent<MeshFilter>().sharedMesh;var meshB=b.GetComponent<MeshFilter>().sharedMesh;
            var cp=cam.projectionMatrix;var cv=cam.worldToCameraMatrix;var rt=cam.targetTexture;var cc=cam.backgroundColor;var cf=cam.clearFlags;
            int pixels=QualitySettings.pixelLightCount;var shadows=QualitySettings.shadows;
            var keys=Public.Select(k=>Shader.IsKeywordEnabled(k)).ToArray();
            bool Stable()=>RenderSettings.sun==sun&&sun.enabled&&sun.color.Equals(lc)&&sun.intensity==li&&sun.transform.rotation.Equals(lr)&&sun.shadows==ls
                &&RenderSettings.ambientProbe.Equals(amb)&&RenderSettings.ambientMode==am&&RenderSettings.ambientIntensity==ai
                &&RenderSettings.ambientSkyColor.Equals(ac)&&RenderSettings.ambientEquatorColor.Equals(ae)&&RenderSettings.ambientGroundColor.Equals(ag)
                &&a.reflectionProbeUsage==ar&&b.reflectionProbeUsage==br&&a.shadowCastingMode==ash&&b.shadowCastingMode==bsh
                &&a.receiveShadows==ars&&b.receiveShadows==brs&&a.transform.localToWorldMatrix.Equals(ap)&&b.transform.localToWorldMatrix.Equals(bp)
                &&a.GetComponent<MeshFilter>().sharedMesh==meshA&&b.GetComponent<MeshFilter>().sharedMesh==meshB
                &&cam.projectionMatrix.Equals(cp)&&cam.worldToCameraMatrix.Equals(cv)&&cam.targetTexture==rt&&cam.backgroundColor.Equals(cc)&&cam.clearFlags==cf&&cam.cullingMask==(1<<29)
                &&QualitySettings.pixelLightCount==pixels&&QualitySettings.shadows==shadows&&Public.Select(k=>Shader.IsKeywordEnabled(k)).SequenceEqual(keys);
            canary=new Material(shader);
            for(int arm=0;arm<2;arm++){
                bool inst=arm==1;int mask=inst?19:3;
                var group=new SHArm{mask=mask};q.arms.Add(group);
                reference=new Material(mat);reference.enableInstancing=inst;
                native=SHClone(mat,shaders[1],inst);marked=SHClone(mat,shaders[3],inst);canary.enableInstancing=inst;
                Need(EngineKeywordState(reference,native,shaders[1],-1)&&EngineKeywordState(reference,marked,shaders[3],-1));
                var input=new Color[3][];var marker=new Color[3][];var output=new Color[3][];
                for(int step=0;step<3;step++){
                    var frame=new SHFrame{step=step,expectedMask=mask,finite=true};group.frames.Add(frame);
                    var ca=SHExpected(0,step);var cb=SHExpected(1,step);
                    blocksTouched=true;SHSet(a,ca);SHSet(b,cb);
                    bool packed=SHRead(a,ca)&&SHRead(b,cb);
                    input[step]=DualPixels(cam,a,b,canary,read);
                    frame.inputRepeat=Delta(input[step],DualPixels(cam,a,b,canary,read),false);
                    packed&=SHRead(a,ca)&&SHRead(b,cb);
                    bool config=Stable()&&a.enabled&&b.enabled&&canary.enableInstancing==inst&&a.sharedMaterials.All(x=>x==canary)&&b.sharedMaterials.All(x=>x==canary);
                    marker[step]=DualPixels(cam,a,b,marked,read);
                    frame.markerRepeat=Delta(marker[step],DualPixels(cam,a,b,marked,read),false);
                    packed&=SHRead(a,ca)&&SHRead(b,cb);
                    config&=Stable()&&EngineKeywordState(reference,marked,shaders[3],-1)&&a.sharedMaterials.All(x=>x==marked)&&b.sharedMaterials.All(x=>x==marked);
                    output[step]=DualPixels(cam,a,b,native,read);
                    frame.nativeRepeat=Delta(output[step],DualPixels(cam,a,b,native,read),false);
                    packed&=SHRead(a,ca)&&SHRead(b,cb);
                    frame.packedExact=packed;
                    frame.configurationExact=config&&Stable()&&EngineKeywordState(reference,native,shaders[1],-1)&&a.sharedMaterials.All(x=>x==native)&&b.sharedMaterials.All(x=>x==native);
                    frame.forward=cam.actualRenderingPath==RenderingPath.Forward;
                    frame.inputCoverageExact=SHCoverage(input[step],geometry,clear);
                    frame.markerNativeCoverageExact=SHCoverage(marker[step],output[step],clear);
                    frame.baselineNativeCoverageExact=SHCoverage(output[step],baseline[arm],clear);
                    frame.stableNativeCoverage=step==0||SHCoverage(output[step],output[0],clear);
                    for(int k=0;k<Side*Side;k++){
                        bool left=k%Side<Side/2,geom=Diff(geometry[k],clear[k]);
                        var ci=input[step][k];var cm=marker[step][k];var co=output[step][k];
                        if(!SHFinite(ci)||!SHFinite(cm)||!SHFinite(co)){frame.finite=false;continue;}
                        if(Diff(ci,clear[k])){
                            if(left)frame.inputLeft++;else frame.inputRight++;
                            if(!geom)frame.inputOutside++;
                            var expect=left?ca:cb;int m=DecodeDualMask(ci.a);
                            if(m!=mask||!SHNear(ci.r,expect.r)||!SHNear(ci.g,expect.g)||!SHNear(ci.b,expect.b))frame.inputInvalid++;
                            else if(frame.inputMask<0)frame.inputMask=m;
                        }
                        if(Diff(cm,clear[k])){
                            if(left)frame.markerLeft++;else frame.markerRight++;
                            if(!geom)frame.markerOutside++;
                            int vm=DecodeDualMask(cm.r),fm=DecodeDualMask(cm.g);
                            if(vm!=mask||fm!=mask||!SHNear(cm.a,1))frame.markerInvalid++;
                            else{frame.vertexMask=vm;frame.fragmentMask=fm;}
                        }
                        if(Diff(co,clear[k])){
                            if(left)frame.nativeLeft++;else frame.nativeRight++;
                            if(!geom)frame.nativeOutside++;
                            if(Eq(co.r,1)&&Eq(co.g,0)&&Eq(co.b,1))frame.nativeInvalid++;
                        }
                    }
                }
                for(int k=0;k<Side*Side;k++){
                    if(!RGB(output[0][k],output[1][k]))continue;
                    if(!Diff(output[0][k],clear[k])||!Diff(output[1][k],clear[k]))group.rgbChangedOutside++;
                    else if(k%Side<Side/2)group.rgbChangedLeft++;else group.rgbChangedRight++;
                }
                group.inputRestore=Delta(input[0],input[2],false);group.markerRestore=Delta(marker[0],marker[2],false);group.nativeRestore=Delta(output[0],output[2],false);
                group.completed=true;
                UnityEngine.Object.DestroyImmediate(reference);reference=null;
                UnityEngine.Object.DestroyImmediate(native);native=null;
                UnityEngine.Object.DestroyImmediate(marked);marked=null;
            }
            q.shaderErrorsAbsent=!ShaderUtil.ShaderHasError(shader)&&!ShaderUtil.ShaderHasError(shaders[1])&&!ShaderUtil.ShaderHasError(shaders[3]);
        }catch(Exception){}
        finally{
            if(blocksTouched){a.SetPropertyBlock(oldAB);b.SetPropertyBlock(oldBB);}
            a.lightProbeUsage=oldAP;b.lightProbeUsage=oldBP;
            a.enabled=b.enabled=false;a.sharedMaterials=oldAM;b.sharedMaterials=oldBM;a.enabled=oldAE;b.enabled=oldBE;cam.cullingMask=oldMask;
            q.settingsRestored=q.originalPropertyBlocksEmpty&&SHEmpty(a)&&SHEmpty(b)&&a.lightProbeUsage==oldAP&&b.lightProbeUsage==oldBP&&a.sharedMaterials.SequenceEqual(oldAM)&&b.sharedMaterials.SequenceEqual(oldBM)&&a.enabled==oldAE&&b.enabled==oldBE&&cam.cullingMask==oldMask;
            if(canary!=null)UnityEngine.Object.DestroyImmediate(canary);
            if(reference!=null)UnityEngine.Object.DestroyImmediate(reference);
            if(native!=null)UnityEngine.Object.DestroyImmediate(native);
            if(marked!=null)UnityEngine.Object.DestroyImmediate(marked);
        }
    }
}
