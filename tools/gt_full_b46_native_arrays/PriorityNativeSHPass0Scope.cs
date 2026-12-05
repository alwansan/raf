// Private, isolated native receiver SH L1-x / L2-m8 A/B/A. No original runtime claims.
using System;
using System.Linq;
using System.IO;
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
        public int mask,band;
        public List<SHFrame> frames=new List<SHFrame>();
        public int rgbChangedLeft,rgbChangedRight,rgbChangedOutside;
        public int inputRestore=-1,markerRestore=-1,nativeRestore=-1;
        public bool completed;
    }
    [Serializable] sealed class SHResult {
        public bool attempted,canarySupported,shaderErrorsAbsent,originalPropertyBlocksEmpty,settingsRestored;
        public List<SHArm> arms=new List<SHArm>();
    }
    [Serializable] sealed class SHScopeArm {
        public int band,mask;
        public int[] rgbDiff=new int[3],rgbaDiff=new int[3];
        public int effectDeltaLeft,effectDeltaRight,effectDeltaOutside;
        public bool completed;
    }
    [Serializable] sealed class SHScopeComparison {
        public bool attempted,isolatedShadersExact,isolatedShadersUnchanged;
        public List<SHScopeArm> arms=new List<SHScopeArm>();
    }
    [Serializable] sealed class SHScopePin {
        public int schema;
        public string nativeSha,markerSha;
    }
    static Shader SHLoadPass0(string name,string sha) {
        string src=Path.Combine(Priv,name),dst="Assets/"+name;
        Need(HashFile(src)==sha);
        if(!File.Exists(Full(dst))){
            File.Copy(src,Full(dst),false);
            AssetDatabase.ImportAsset(dst,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        }
        var sh=AssetDatabase.LoadAssetAtPath<Shader>(dst);
        Need(sh!=null&&sh.isSupported&&sh.passCount==1&&!ShaderUtil.ShaderHasError(sh)&&HashFile(Full(dst))==sha);
        return sh;
    }
    static bool SHKeywordState(Material a,Material b,Shader s,int passes) {
        if(passes==4)return EngineKeywordState(a,b,s,-1);
        return passes==1&&b.shader==s&&b.passCount==1&&s.passCount==1
            &&!b.shaderKeywords.Any(Pass0Selector)&&SameProperties(a,b,false,null,true);
    }
    static Color SHConstant(int receiver)=>receiver==0?new Color(.625f,.75f,.875f,0):new Color(.875f,.625f,.75f,0);
    static Color SHExpected(int receiver,int step){
        if(step==1)return receiver==0?new Color(5f/64,6f/64,7f/64,0):new Color(7f/64,5f/64,6f/64,0);
        return receiver==0?new Color(1f/64,2f/64,3f/64,0):new Color(3f/64,1f/64,2f/64,0);
    }
    // Hypothesized Unity packing is independently checked by exact CPU array reads
    // and the per-band GPU canary. No admission if the mapping is not reproduced.
    static Vector4[] SHPacked(Color l0,Color c,int band){
        Need(band==1||band==2);
        return new[]{new Vector4(band==1?c.r:0,0,0,l0.r),new Vector4(band==1?c.g:0,0,0,l0.g),new Vector4(band==1?c.b:0,0,0,l0.b),Vector4.zero,Vector4.zero,Vector4.zero,band==2?new Vector4(c.r,c.g,c.b,1):new Vector4(0,0,0,1)};
    }
    static void SHSet(MeshRenderer r,Color l0,Color c,int band){
        Need(band==1||band==2);
        var sh=new SphericalHarmonicsL2();sh[0,0]=l0.r;sh[1,0]=l0.g;sh[2,0]=l0.b;
        int lane=band==1?3:8;
        sh[0,lane]=c.r;sh[1,lane]=c.g;sh[2,lane]=c.b;
        var block=new MaterialPropertyBlock();block.CopySHCoefficientArraysFrom(new[]{sh});
        r.lightProbeUsage=LightProbeUsage.CustomProvided;r.SetPropertyBlock(block);
    }
    static bool SHRead(MeshRenderer r,Color l0,Color c,int band){
        var block=new MaterialPropertyBlock();r.GetPropertyBlock(block);var v=SHPacked(l0,c,band);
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
        var full=new List<Color[][]>();var isolated=new List<Color[][]>();
        SHInterveneScope(cam,a,b,mat,shaders[1],shaders[3],4,read,row.shIntervention,clear,geometry,baseline,full);
        var report=row.shScopeComparison;report.attempted=true;
        try{
            var p=Path.Combine(Priv,"sh-pass0-scope-plan.json");
            Need(new FileInfo(p).Length<=1024);
            var pin=JsonUtility.FromJson<SHScopePin>(File.ReadAllText(p));Need(pin!=null&&pin.schema==1);
            var native=SHLoadPass0("sh-pass0-native.shader",pin.nativeSha);
            var marked=SHLoadPass0("sh-pass0-marker.shader",pin.markerSha);
            Need(native!=marked);report.isolatedShadersExact=true;
            SHInterveneScope(cam,a,b,mat,native,marked,1,read,row.shPass0,clear,geometry,baseline,isolated);
            report.isolatedShadersUnchanged=HashFile(Path.Combine(Priv,"sh-pass0-native.shader"))==pin.nativeSha
                &&HashFile(Path.Combine(Priv,"sh-pass0-marker.shader"))==pin.markerSha
                &&HashFile(Full("Assets/sh-pass0-native.shader"))==pin.nativeSha
                &&HashFile(Full("Assets/sh-pass0-marker.shader"))==pin.markerSha;
            for(int i=0;i<Math.Min(full.Count,isolated.Count);i++){
                var f=full[i];var s=isolated[i];var x=new SHScopeArm{band=i/2+1,mask=i%2==0?3:19};
                report.arms.Add(x);
                Need(f.Length==3&&s.Length==3&&f.All(v=>v.Length==Side*Side)&&s.All(v=>v.Length==Side*Side));
                for(int j=0;j<3;j++){x.rgbDiff[j]=Delta(f[j],s[j],true);x.rgbaDiff[j]=Delta(f[j],s[j],false);}
                for(int k=0;k<Side*Side;k++){
                    var df=f[1][k]-f[0][k];var ds=s[1][k]-s[0][k];
                    if(!RGB(df,ds))continue;
                    if(!Diff(f[0][k],clear[k])||!Diff(f[1][k],clear[k])||!Diff(s[0][k],clear[k])||!Diff(s[1][k],clear[k]))x.effectDeltaOutside++;
                    else if(k%Side<Side/2)x.effectDeltaLeft++;else x.effectDeltaRight++;
                }
                x.completed=true;
            }
        }catch(Exception){}
    }
    static void SHInterveneScope(Camera cam,MeshRenderer a,MeshRenderer b,Material mat,Shader nativeShader,Shader markerShader,int passes,Texture2D read,SHResult q,Color[] clear,Color[] geometry,Color[][] baseline,List<Color[][]> captures){
        q.attempted=true;
        Material canary=null,native=null,marked=null,reference=null;
        var oldAM=a.sharedMaterials;var oldBM=b.sharedMaterials;bool oldAE=a.enabled,oldBE=b.enabled;
        var oldAP=a.lightProbeUsage;var oldBP=b.lightProbeUsage;var oldMask=cam.cullingMask;
        var oldAB=new MaterialPropertyBlock();var oldBB=new MaterialPropertyBlock();a.GetPropertyBlock(oldAB);b.GetPropertyBlock(oldBB);
        bool blocksTouched=false;
        try{
            q.originalPropertyBlocksEmpty=SHEmpty(a)&&SHEmpty(b);Need(q.originalPropertyBlocksEmpty);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/ForwardBaseSHBandCanary.shader");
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
            for(int band=1;band<=2;band++)for(int arm=0;arm<2;arm++){
                bool inst=arm==1;int mask=inst?19:3;
                var group=new SHArm{mask=mask,band=band};q.arms.Add(group);
                reference=new Material(mat);reference.enableInstancing=inst;
                native=SHClone(mat,nativeShader,inst);marked=SHClone(mat,markerShader,inst);canary.enableInstancing=inst;
                Need(SHKeywordState(reference,native,nativeShader,passes)&&SHKeywordState(reference,marked,markerShader,passes));
                var input=new Color[3][];var constant=new Color[3][];var marker=new Color[3][];var output=new Color[3][];
                for(int step=0;step<3;step++){
                    var frame=new SHFrame{step=step,expectedMask=mask,finite=true};group.frames.Add(frame);
                    var ca=SHExpected(0,step);var cb=SHExpected(1,step);
                    var la=SHConstant(0);var lb=SHConstant(1);
                    blocksTouched=true;SHSet(a,la,ca,band);SHSet(b,lb,cb,band);
                    bool packed=SHRead(a,la,ca,band)&&SHRead(b,lb,cb,band);
                    canary.SetFloat("_GTBand",band);
                    input[step]=DualPixels(cam,a,b,canary,read);
                    frame.inputRepeat=Delta(input[step],DualPixels(cam,a,b,canary,read),false);
                    bool bandExact=canary.GetFloat("_GTBand")==band;
                    canary.SetFloat("_GTBand",0);
                    constant[step]=DualPixels(cam,a,b,canary,read);
                    frame.inputRepeat=Math.Max(frame.inputRepeat,Delta(constant[step],DualPixels(cam,a,b,canary,read),false));
                    if(step==1)frame.inputRepeat=Math.Max(frame.inputRepeat,Delta(constant[step],constant[0],false));
                    packed&=SHRead(a,la,ca,band)&&SHRead(b,lb,cb,band);
                    bool config=bandExact&&canary.GetFloat("_GTBand")==0&&Stable()&&a.enabled&&b.enabled&&canary.enableInstancing==inst&&a.sharedMaterials.All(x=>x==canary)&&b.sharedMaterials.All(x=>x==canary);
                    marker[step]=DualPixels(cam,a,b,marked,read);
                    frame.markerRepeat=Delta(marker[step],DualPixels(cam,a,b,marked,read),false);
                    packed&=SHRead(a,la,ca,band)&&SHRead(b,lb,cb,band);
                    config&=Stable()&&SHKeywordState(reference,marked,markerShader,passes)&&a.sharedMaterials.All(x=>x==marked)&&b.sharedMaterials.All(x=>x==marked);
                    output[step]=DualPixels(cam,a,b,native,read);
                    frame.nativeRepeat=Delta(output[step],DualPixels(cam,a,b,native,read),false);
                    packed&=SHRead(a,la,ca,band)&&SHRead(b,lb,cb,band);
                    frame.packedExact=packed;
                    frame.configurationExact=config&&Stable()&&SHKeywordState(reference,native,nativeShader,passes)&&a.sharedMaterials.All(x=>x==native)&&b.sharedMaterials.All(x=>x==native);
                    frame.forward=cam.actualRenderingPath==RenderingPath.Forward;
                    frame.inputCoverageExact=SHCoverage(input[step],geometry,clear)&&SHCoverage(constant[step],geometry,clear);
                    frame.markerNativeCoverageExact=SHCoverage(marker[step],output[step],clear);
                    frame.baselineNativeCoverageExact=SHCoverage(output[step],baseline[arm],clear);
                    frame.stableNativeCoverage=step==0||SHCoverage(output[step],output[0],clear);
                    for(int k=0;k<Side*Side;k++){
                        bool left=k%Side<Side/2,geom=Diff(geometry[k],clear[k]);
                        var ci=input[step][k];var cl=constant[step][k];var cm=marker[step][k];var co=output[step][k];
                        if(!SHFinite(ci)||!SHFinite(cl)||!SHFinite(cm)||!SHFinite(co)){frame.finite=false;continue;}
                        if(Diff(ci,clear[k])){
                            if(left)frame.inputLeft++;else frame.inputRight++;
                            if(!geom)frame.inputOutside++;
                            var expect=left?ca:cb;int m=DecodeDualMask(ci.a);
                            var l0=left?la:lb;
                            if(m!=mask||!SHNear(ci.r,expect.r)||!SHNear(ci.g,expect.g)||!SHNear(ci.b,expect.b)
                                ||DecodeDualMask(cl.a)!=mask||!SHNear(cl.r,l0.r)||!SHNear(cl.g,l0.g)||!SHNear(cl.b,l0.b))frame.inputInvalid++;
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
                group.inputRestore=Math.Max(Delta(input[0],input[2],false),Delta(constant[0],constant[2],false));group.markerRestore=Delta(marker[0],marker[2],false);group.nativeRestore=Delta(output[0],output[2],false);
                group.completed=true;captures.Add(output);
                UnityEngine.Object.DestroyImmediate(reference);reference=null;
                UnityEngine.Object.DestroyImmediate(native);native=null;
                UnityEngine.Object.DestroyImmediate(marked);marked=null;
            }
            q.shaderErrorsAbsent=!ShaderUtil.ShaderHasError(shader)&&!ShaderUtil.ShaderHasError(nativeShader)&&!ShaderUtil.ShaderHasError(markerShader);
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
