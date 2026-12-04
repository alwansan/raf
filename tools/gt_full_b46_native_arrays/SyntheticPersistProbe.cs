// Source-free synthetic reproduction of the prior native persistence route. No original game assets.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation
{
    const string Priv = "/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row
    {
        public int index,width,height,depth,mips,rawBytes,rows,columns,filter,aniso,wrapU,wrapV,wrapW;
        public float bias;
        public string name;
        public long fileId;
        public string guid,pngSha,metaSha,rawSha;
        public bool linear;
    }
    [Serializable] sealed class Input { public string runId; public Row[] arrays; }
    [Serializable] sealed class Result
    {
        public string runId,unityVersion,phase;
        public bool guardVerified,privateAssetsRemoved;
        public string persistPhase,persistException;
        public bool occupiedBeforePersist,occupiedBeforeRebind,tempAssetExists,tempMetaExists,tempSidecarExists;
        public int samplerAfterSetMask,samplerAfterCreateMask,samplerAfterReserializeMask,samplerAfterReloadMask;
        public int formatAfterSet,formatAfterReload,requestedFormat,activeColorSpace,projectColorSpace;
        public bool explicitFormatConstructor;
        public bool primaryIdMatches;
        public bool oldGuidMapped,oldGuidLive,oldPathAbsent;
        public int importAttempts,importedArrays,guidMatches,fileIdMatches,dimensionMatches,mipCountMatches,
            nativeAttempts,nativeArrays,nativeByteExactMips,nativeByteExactBytes,importerArrayShapeMatches,importerGridMatches,
            savedArrays,reloadArrays,reloadGuidMatches,reloadFileIdMatches,reloadSamplerMatches,reloadByteExactMips,reloadByteExactBytes;
    }
    static void Need(bool b) { if (!b) throw new InvalidOperationException("GT_array_gate"); }
    static string Arg(string k)
    {
        var a=Environment.GetCommandLineArgs();
        var hits=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(hits.Length==1 && hits[0]+1<a.Length);
        return a[hits[0]+1];
    }
    static string Hash(string file)
    {
        var info=new FileInfo(file);
        Need(info.Exists && info.Length>0 && info.Length<=128L*1024*1024);
        using(var f=File.OpenRead(file))
        using(var h=SHA256.Create())
            return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();
    }
    static int MipBytes(int w,int h,int m)
    {
        return checked(Math.Max(1,((Math.Max(1,w>>m)+3)/4))*Math.Max(1,((Math.Max(1,h>>m)+3)/4))*16);
    }
    // Seven independent equality bits: name, filter, aniso, U, V, W, bias.
    static int SamplerMask(Texture2DArray obj,Row row)
    {
        int mask=0;
        if(obj.name==row.name)mask|=1;
        if((int)obj.filterMode==row.filter)mask|=2;
        if(obj.anisoLevel==row.aniso)mask|=4;
        if((int)obj.wrapModeU==row.wrapU)mask|=8;
        if((int)obj.wrapModeV==row.wrapV)mask|=16;
        if((int)obj.wrapModeW==row.wrapW)mask|=32;
        if(obj.mipMapBias==row.bias)mask|=64;
        return mask;
    }
    static bool IsLiveAsset(string rel,string guid)
    {
        if(string.IsNullOrEmpty(rel))return false;
        // A stale GUIDToAssetPath mapping is not sufficient evidence of a live asset.
        return AssetDatabase.AssetPathToGUID(rel,AssetPathToGUIDOptions.OnlyExistingAssets)==guid
            || AssetDatabase.LoadMainAssetAtPath(rel)!=null
            || File.Exists(Path.Combine(Path.GetDirectoryName(Application.dataPath),rel))
            || File.Exists(Path.Combine(Path.GetDirectoryName(Application.dataPath),rel)+".meta");
    }
    static bool CanRebind(string guid,Result r,bool permitTombstone)
    {
        string old=AssetDatabase.GUIDToAssetPath(guid);
        if(string.IsNullOrEmpty(old))return true;
        r.oldGuidMapped=true;r.oldGuidLive=IsLiveAsset(old,guid);
        string full=Path.GetFullPath(Path.Combine(Path.GetDirectoryName(Application.dataPath),old));
        string root=Path.GetFullPath(Application.dataPath)+Path.DirectorySeparatorChar;
        r.oldPathAbsent=full.StartsWith(root,StringComparison.Ordinal)&&!File.Exists(full)&&!File.Exists(full+".meta")&&!Directory.Exists(full);
        return permitTombstone&&r.oldPathAbsent&&!r.oldGuidLive;
    }
    static void Persist(Row row,Texture2DArray arr,byte[] raw,Result r,bool permitTombstone,bool restoreName)
    {
        string stem="a"+row.index;
        string rel="Assets/"+stem+".asset",path=Path.Combine(Application.dataPath,stem+".asset"),mp=path+".meta";
        string tempRel="Assets/"+stem+"-temp.asset",temp=Path.Combine(Application.dataPath,stem+"-temp.asset"),tm=temp+".meta";
        string saved=Path.Combine(Priv,"saved",stem+".asset"),savedMeta=saved+".meta";
        try
        {
            r.persistPhase="fresh_paths";
            Need(!File.Exists(path)&&!File.Exists(mp)&&!File.Exists(temp)&&!File.Exists(tm));
            r.persistPhase="guid_before_create";
            r.occupiedBeforePersist=!string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(row.guid));
            Need(CanRebind(row.guid,r,permitTombstone));
            r.persistPhase="sampler_setters";
            arr.name=row.name;
            arr.filterMode=(FilterMode)row.filter;arr.anisoLevel=row.aniso;
            arr.wrapModeU=(TextureWrapMode)row.wrapU;arr.wrapModeV=(TextureWrapMode)row.wrapV;arr.wrapModeW=(TextureWrapMode)row.wrapW;
            arr.mipMapBias=row.bias;
            r.samplerAfterSetMask=SamplerMask(arr,row);r.formatAfterSet=(int)arr.graphicsFormat;
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            r.persistPhase="create_asset";
            AssetDatabase.CreateAsset(arr,tempRel);
            r.samplerAfterCreateMask=SamplerMask(arr,row);
            // Creation may normalize the name; test setting it again on the persistent object.
            if(restoreName){arr.name=row.name;EditorUtility.SetDirty(arr);}
            r.persistPhase="save_assets";
            AssetDatabase.SaveAssets();
            r.persistPhase="force_reserialize";
            AssetDatabase.ForceReserializeAssets(new[]{tempRel},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);
            r.persistPhase="save_reserialized";
            AssetDatabase.SaveAssets();
            r.samplerAfterReserializeMask=SamplerMask(arr,row);
            r.persistPhase="native_file_extent";
            r.tempAssetExists=File.Exists(temp);r.tempMetaExists=File.Exists(tm);
            r.tempSidecarExists=File.Exists(temp+".resS")||File.Exists(temp+".resource");
            Need(r.tempAssetExists&&r.tempMetaExists&&!r.tempSidecarExists);
            Need(new FileInfo(temp).Length<=128L*1024*1024);
            r.persistPhase="native_meta_shape";
            string originalMeta=File.ReadAllText(tm);
            r.primaryIdMatches=Regex.IsMatch(originalMeta,@"(?m)^  mainObjectFileID: 18700000\r?$");
            var rx=new Regex(@"(?m)^guid: [0-9a-f]{32}\r?$");
            Need(rx.Matches(originalMeta).Count==1&&Regex.IsMatch(originalMeta,@"(?m)^NativeFormatImporter:\s*$"));
            string newMeta=rx.Replace(originalMeta,"guid: "+row.guid,1);
            string scratch=Path.Combine(Priv,stem+"-pending.asset");
            r.persistPhase="copy_temp";
            File.Copy(temp,scratch,false);
            r.persistPhase="delete_temp";
            Need(AssetDatabase.DeleteAsset(tempRel));
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            r.persistPhase="guid_before_rebind";
            r.occupiedBeforeRebind=!string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(row.guid));
            Need(CanRebind(row.guid,r,permitTombstone));
            r.persistPhase="install_binary_meta";
            AssetDatabase.DisallowAutoRefresh();
            try { File.Copy(scratch,path,false);File.WriteAllText(mp,newMeta,new System.Text.UTF8Encoding(false)); }
            finally {AssetDatabase.AllowAutoRefresh();}
            File.Delete(scratch);
            r.persistPhase="import_binary";
            AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            r.persistPhase="load_binary";
            var loaded=AssetDatabase.LoadAssetAtPath<Texture2DArray>(rel);
            Need(loaded!=null);
            r.savedArrays++;
            // Unload the imported object and read it back again, without any SetPixelData call.
            r.persistPhase="unload_reload";
            Resources.UnloadAsset(loaded);loaded=null;
            AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            loaded=AssetDatabase.LoadAssetAtPath<Texture2DArray>(rel);
            Need(loaded!=null&&loaded.width==row.width&&loaded.height==row.height&&loaded.depth==row.depth&&loaded.mipmapCount==row.mips);
            r.reloadArrays++;
            if(AssetDatabase.AssetPathToGUID(rel)==row.guid&&AssetDatabase.GUIDToAssetPath(row.guid)==rel)r.reloadGuidMatches++;
            string g;long id;
            if(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(loaded,out g,out id)&&g==row.guid&&id==row.fileId)r.reloadFileIdMatches++;
            r.samplerAfterReloadMask=SamplerMask(loaded,row);r.formatAfterReload=(int)loaded.graphicsFormat;
            if(r.samplerAfterReloadMask==127)r.reloadSamplerMatches++;
            r.persistPhase="reload_bytes";
            int cursor=0,exact=0,bytes=0;
            for(int layer=0;layer<row.depth;layer++)
                for(int mip=0;mip<row.mips;mip++)
                {
                    int n=MipBytes(row.width,row.height,mip);
                    var data=loaded.GetPixelData<byte>(mip,layer);
                    bool same=data.Length==n;
                    if(same)for(int i=0;i<n;i++)if(data[i]!=raw[cursor+i]){same=false;break;}
                    if(same){exact++;bytes+=n;}
                    cursor+=n;
                }
            Need(cursor==raw.Length);
            r.reloadByteExactMips+=exact;r.reloadByteExactBytes+=bytes;
            Need(!File.Exists(path+".resS")&&!File.Exists(path+".resource"));
            r.persistPhase="copy_saved";
            File.Copy(path,saved,false);File.Copy(mp,savedMeta,false);
            r.persistPhase="complete";
        }
        catch(Exception e) { r.persistException=e is InvalidOperationException?"invalid_operation":e is IOException?"io":e is ArgumentException?"argument":"other"; }
        finally
        {
            if(File.Exists(temp))AssetDatabase.DeleteAsset(tempRel);
            if(File.Exists(path))AssetDatabase.DeleteAsset(rel);
            AssetDatabase.DisallowAutoRefresh();
            try {File.Delete(temp);File.Delete(tm);File.Delete(path);File.Delete(mp);}
            finally {AssetDatabase.AllowAutoRefresh();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
    }
    static void Native(Row row,Result r,bool permitTombstone,bool restoreName,bool explicitFormat)
    {
        r.nativeAttempts++;
        Texture2DArray arr=null;
        try
        {
            Need(SystemInfo.supports2DArrayTextures&&SystemInfo.SupportsTextureFormat(TextureFormat.DXT5));
            string rawPath=Path.Combine(Priv,"a"+row.index+".bc3");
            Need(Hash(rawPath)==row.rawSha);
            byte[] raw=File.ReadAllBytes(rawPath);
            Need(raw.Length==row.rawBytes);
            // Original arrays are full mip chains. No generated mip data is accepted.
            int full=1;for(int d=Math.Max(row.width,row.height);d>1;d>>=1)full++;
            Need(row.mips==full);
            GraphicsFormat wanted=row.linear?GraphicsFormat.RGBA_DXT5_UNorm:GraphicsFormat.RGBA_DXT5_SRGB;
            r.requestedFormat=(int)wanted;r.explicitFormatConstructor=explicitFormat;
            r.activeColorSpace=(int)QualitySettings.activeColorSpace;r.projectColorSpace=(int)PlayerSettings.colorSpace;
            arr=explicitFormat
                ?new Texture2DArray(row.width,row.height,row.depth,wanted,TextureCreationFlags.MipChain,row.mips)
                :new Texture2DArray(row.width,row.height,row.depth,TextureFormat.DXT5,true,row.linear);
            Need(arr.width==row.width&&arr.height==row.height&&arr.depth==row.depth&&arr.mipmapCount==row.mips);
            int cursor=0;
            for(int layer=0;layer<row.depth;layer++)
                for(int mip=0;mip<row.mips;mip++)
                {
                    int n=MipBytes(row.width,row.height,mip);
                    Need(cursor<=raw.Length-n);
                    arr.SetPixelData<byte>(raw,mip,layer,cursor);
                    cursor+=n;
                }
            Need(cursor==raw.Length);
            arr.Apply(false,false);
            cursor=0;int exact=0,bytes=0;
            for(int layer=0;layer<row.depth;layer++)
                for(int mip=0;mip<row.mips;mip++)
                {
                    int n=MipBytes(row.width,row.height,mip);
                    var data=arr.GetPixelData<byte>(mip,layer);
                    bool same=data.Length==n;
                    if(same)for(int i=0;i<n;i++)if(data[i]!=raw[cursor+i]){same=false;break;}
                    if(same){exact++;bytes+=n;}
                    cursor+=n;
                }
            r.nativeByteExactMips+=exact;r.nativeByteExactBytes+=bytes;
            if(exact==row.depth*row.mips&&bytes==raw.Length){r.nativeArrays++;Persist(row,arr,raw,r,permitTombstone,restoreName);}
        }
        catch(Exception) { /* Native unsupported/error stays unverified. */ }
        finally { if(arr!=null&&!EditorUtility.IsPersistent(arr))UnityEngine.Object.DestroyImmediate(arr); }
    }
    [Serializable] sealed class ProbeCase
    {
        public string caseLabel;
        public Result result;
        public bool priorImportObserved;
    }
    [Serializable] sealed class ProbeReport
    {
        public string runId,unityVersion,phase;
        public ProbeCase[] cases;
        public bool guardVerified,cleanup;
        public int activeColorSpace,projectColorSpace;
    }
    static string FormerPngGuid(int i)
    {
        // Exercise the same delete-files + synchronous refresh history as the original probe.
        string rel="Assets/prior"+i+".png",p=Path.Combine(Application.dataPath,"prior"+i+".png");
        var tex=new Texture2D(8,8,TextureFormat.RGBA32,false);
        try { tex.SetPixels32(Enumerable.Repeat(new Color32(30,90,120,255),64).ToArray());tex.Apply();File.WriteAllBytes(p,tex.EncodeToPNG()); }
        finally { UnityEngine.Object.DestroyImmediate(tex); }
        AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        string guid=AssetDatabase.AssetPathToGUID(rel);
        Need(Regex.IsMatch(guid,@"^[0-9a-f]{32}$")&&AssetDatabase.GUIDToAssetPath(guid)==rel);
        AssetDatabase.DisallowAutoRefresh();
        try { File.Delete(p);File.Delete(p+".meta"); }
        finally { AssetDatabase.AllowAutoRefresh(); }
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        return guid;
    }
    public static void Run()
    {
        var report=new ProbeReport{unityVersion=Application.unityVersion,phase="guard",cases=new ProbeCase[4]};
        try
        {
            report.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(report.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&report.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==report.runId);
            report.guardVerified=true;report.phase="color_space_gate";
            report.projectColorSpace=(int)PlayerSettings.colorSpace;
            report.activeColorSpace=(int)QualitySettings.activeColorSpace;
            Need(PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            report.phase="synthetic_observations";
            Directory.CreateDirectory(Path.Combine(Priv,"saved"));
            for(int i=0;i<4;i++)
            {
                bool prior=true,empty=(i%2)==1,permitTombstone=true,restoreName=true,explicitFormat=i>=2;
                string prefix=explicitFormat?"explicit_":"legacy_";
                var result=new Result{phase="synthetic",persistPhase="not_entered"};
                var item=new ProbeCase{caseLabel=prefix+(empty?"srgb_empty_name":"linear_named"),result=result};
                report.cases[i]=item;
                string guid=prior?FormerPngGuid(i):Guid.NewGuid().ToString("N");
                item.priorImportObserved=prior;
                var row=new Row{index=i,width=8,height=8,depth=2,mips=4,rows=2,columns=1,
                    guid=guid,fileId=18700000,linear=i%2==0,name=empty?"":"Synthetic",filter=1,aniso=1,wrapU=0,wrapV=0,wrapW=0,bias=0f};
                var raw=new byte[224];for(int j=0;j<raw.Length;j++)raw[j]=(byte)((j*17+i*31)&255);
                string p=Path.Combine(Priv,"a"+i+".bc3");
                File.WriteAllBytes(p,raw);row.rawBytes=raw.Length;row.rawSha=Hash(p);
                Native(row,result,permitTombstone,restoreName,explicitFormat);
            }
            report.cleanup=!Directory.GetFiles(Application.dataPath,"*.asset",SearchOption.AllDirectories).Any()&&
                !Directory.GetFiles(Application.dataPath,"*.asset.meta",SearchOption.AllDirectories).Any()&&
                !Directory.GetFiles(Application.dataPath,"*.png",SearchOption.AllDirectories).Any()&&
                !Directory.GetFiles(Application.dataPath,"*.png.meta",SearchOption.AllDirectories).Any();
            Need(report.cleanup);
            report.phase="complete";
        }
        catch(Exception) { /* Bounded synthetic status only. */ }
        finally
        {
            try {File.WriteAllText(Path.Combine(Priv,"probe-result.json"),JsonUtility.ToJson(report,true));}
            finally {EditorApplication.Exit(report.phase=="complete"?0:1);}
        }
    }
}
