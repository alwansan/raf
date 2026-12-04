// Private original material property import and authored texture-array GPU witness.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const string Slice="gt_private_array_probe_slice";
    const float Tol=0.0005f;
    [Serializable] sealed class Asset { public string asset,sha256; }
    [Serializable] sealed class Slot { public int edge,arrayIndex,probeIndex; public string propertyName; }
    [Serializable] sealed class Mat { public int shaderIndex; public Slot[] slots; }
    [Serializable] sealed class Plan { public int schema,arrayCount,edgeCount; public Asset[] shaders,probes; public Mat[] materials; }
    [Serializable] sealed class Row { public int edge,draws,finiteChannels,matchedChannels,changedChannels,restoredChannels; public bool propertyExact,initialBinding,swapBinding,restoreBinding,otherSlotsUnchanged,probeExact,complete; public float maxError; }
    [Serializable] sealed class Report { public string runId,unityVersion,phase="guard"; public bool guardVerified,vulkan,cleanup,qualityRestored,planScope,arraysSupported; public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,shadersImported,probesImported,materialsBound; public List<Row> rows=new List<Row>(); }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_private_material_array_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length<=64L*1024*1024);using(var sha=SHA256.Create())using(var stream=File.OpenRead(p))return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();}
    static Dictionary<string,string> Snapshot(){var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);return files.ToDictionary(x=>x,Hash,StringComparer.Ordinal);}
    static bool Exact(Shader sh,string name){int i=sh.FindPropertyIndex(name);return i>=0&&sh.GetPropertyName(i)==name&&sh.GetPropertyType(i)==ShaderPropertyType.Texture&&sh.GetPropertyTextureDimension(i)==TextureDimension.Tex2DArray;}
    static Shader Import(Asset item,string path){
        Need(item.asset==path&&Regex.IsMatch(item.sha256,@"^[0-9a-f]{64}$")&&Hash(Path.Combine(Application.dataPath,path.Substring(7)))==item.sha256);
        var sh=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh));return sh;
    }
    static Color Pixel(int n,int s){return new Color((n+1)/32f+s/2f,(n+2)/32f+s/2f,(n+3)/32f+s/2f,(n+4)/32f+s/2f);}
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static bool Bound(Material m,Slot slot,Texture2DArray[] arrays,int idx){return m.GetTexture(slot.propertyName)==arrays[idx];}
    static bool Others(Material m,Slot[] slots,Slot slot,Texture2DArray[] arrays){return slots.Where(x=>x!=slot).All(x=>Bound(m,x,arrays,x.arrayIndex));}
    static void Observe(Report r,Material m,Slot[] slots,Slot slot,Texture2DArray[] arrays,Shader[] probes,RenderTexture rt,Texture2D read){
        var q=new Row{edge=slot.edge};r.rows.Add(q);Material p=null;
        try{
            q.propertyExact=Exact(m.shader,slot.propertyName)&&m.HasProperty(slot.propertyName);
            q.initialBinding=Bound(m,slot,arrays,slot.arrayIndex);Need(q.propertyExact&&q.initialBinding);
            var sh=probes[slot.probeIndex];q.probeExact=Exact(sh,slot.propertyName);Need(q.probeExact);
            p=new Material(sh);Need(p.passCount==1&&p.HasProperty(slot.propertyName)&&p.HasProperty(Slice));q.otherSlotsUnchanged=true;
            var baseline=new Color[2];int other=(slot.arrayIndex+1)%arrays.Length;
            for(int phase=0;phase<3;phase++){
                int index=phase==1?other:slot.arrayIndex;
                m.SetTexture(slot.propertyName,arrays[index]);
                bool bound=Bound(m,slot,arrays,index);
                if(phase==1)q.swapBinding=bound;if(phase==2)q.restoreBinding=bound;
                q.otherSlotsUnchanged&=Others(m,slots,slot,arrays);Need(bound&&q.otherSlotsUnchanged);
                p.SetTexture(slot.propertyName,m.GetTexture(slot.propertyName));Need(p.GetTexture(slot.propertyName)==arrays[index]);
                for(int slice=0;slice<2;slice++){
                    p.SetFloat(Slice,slice);RenderTexture.active=rt;GL.Clear(false,true,new Color(-99,-99,-99,-99));
                    Graphics.Blit(null,rt,p,0);RenderTexture.active=rt;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
                    Color actual=read.GetPixel(0,0),want=Pixel(index,slice);if(phase==0)baseline[slice]=actual;
                    for(int c=0;c<4;c++){
                        if(!Finite(actual[c]))continue;q.finiteChannels++;
                        float err=Math.Abs(actual[c]-want[c]);q.maxError=Math.Max(q.maxError,err);
                        if(err<=Tol){q.matchedChannels++;if(phase==1&&Math.Abs(actual[c]-baseline[slice][c])>0.01f)q.changedChannels++;if(phase==2&&Math.Abs(actual[c]-baseline[slice][c])<=Tol)q.restoredChannels++;}
                    }
                    q.draws++;
                }
            }
            q.complete=true;
        }catch(Exception){}finally{m.SetTexture(slot.propertyName,arrays[slot.arrayIndex]);if(p!=null)UnityEngine.Object.DestroyImmediate(p);}
    }
    static void Draw(Report r,Plan p){
        var arrays=new Texture2DArray[9];RenderTexture rt=null;Texture2D read=null;var old=RenderTexture.active;var quality=QualitySettings.anisotropicFiltering;
        try{
            r.phase="import";var shaders=p.shaders.Select((x,i)=>Import(x,"Assets/GTPrivateArray/"+i.ToString("D2")+".shader")).ToArray();r.shadersImported=shaders.Length;
            var probes=p.probes.Select((x,i)=>Import(x,"Assets/GTPrivateArrayProbes/"+i.ToString("D2")+".shader")).ToArray();r.probesImported=probes.Length;
            r.arraysSupported=SystemInfo.supports2DArrayTextures&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat);Need(r.arraysSupported);
            QualitySettings.anisotropicFiltering=AnisotropicFiltering.Disable;
            for(int n=0;n<9;n++){
                arrays[n]=new Texture2DArray(1,1,2,TextureFormat.RGBAFloat,false,true){filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp,anisoLevel=1};
                for(int s=0;s<2;s++)arrays[n].SetPixels(new[]{Pixel(n,s)},s,0);arrays[n].Apply(false,false);
            }
            rt=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
            r.phase="draw";
            foreach(var item in p.materials){
                var m=new Material(shaders[item.shaderIndex]);try{
                    foreach(var slot in item.slots)m.SetTexture(slot.propertyName,arrays[slot.arrayIndex]);
                    if(item.slots.All(x=>Exact(m.shader,x.propertyName)&&Bound(m,x,arrays,x.arrayIndex)))r.materialsBound++;
                    foreach(var slot in item.slots)Observe(r,m,item.slots,slot,arrays,probes,rt,read);
                }finally{UnityEngine.Object.DestroyImmediate(m);}
            }
            Need(shaders.All(x=>!ShaderUtil.ShaderHasError(x))&&probes.All(x=>!ShaderUtil.ShaderHasError(x)));r.phase="complete";
        }catch(Exception){}finally{
            QualitySettings.anisotropicFiltering=quality;r.qualityRestored=QualitySettings.anisotropicFiltering==quality;RenderTexture.active=old;
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}if(read!=null)UnityEngine.Object.DestroyImmediate(read);foreach(var a in arrays)if(a!=null)UnityEngine.Object.DestroyImmediate(a);
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            var p=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(Priv,"material-plan.json")));Need(p!=null&&p.schema==1&&p.shaders.Length==5&&p.probes.Length>0&&p.probes.Length<=28&&p.materials.Length==24&&p.arrayCount==9&&p.edgeCount==28);
            Need(p.materials.All(x=>x.shaderIndex>=0&&x.shaderIndex<5&&x.slots.Length>0&&x.slots.Select(s=>s.propertyName).Distinct().Count()==x.slots.Length));
            var slots=p.materials.SelectMany(x=>x.slots).ToArray();Need(slots.Length==28&&slots.Select(x=>x.edge).SequenceEqual(Enumerable.Range(0,28))&&slots.All(x=>x.arrayIndex>=0&&x.arrayIndex<9&&x.probeIndex>=0&&x.probeIndex<p.probes.Length&&Regex.IsMatch(x.propertyName,@"^[A-Za-z_][A-Za-z0-9_]*$")));
            r.planScope=true;before=Snapshot();Draw(r,p);
        }catch(Exception){}finally{
            if(before!=null)try{var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup&&r.qualityRestored?0:1);}
        }
    }
}
