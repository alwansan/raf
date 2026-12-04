// Guarded isolated Unity observation; no game scripts/player or permanent assets.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class MipImportValidation
{
    const string Priv = "/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row
    {
        public int index,width,height,depth,mips,rawBytes,rows,columns;
        public long fileId;
        public string guid,pngSha,metaSha,rawSha;
        public bool linear;
    }
    [Serializable] sealed class Input { public string runId; public Row[] arrays; }
    [Serializable] sealed class Result
    {
        public string runId,unityVersion,phase;
        public bool guardVerified,privateAssetsRemoved;
        public int importAttempts,importedArrays,guidMatches,fileIdMatches,dimensionMatches,mipCountMatches,
            nativeAttempts,nativeArrays,nativeByteExactMips,nativeByteExactBytes,importerArrayShapeMatches,importerGridMatches;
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
    static void Import(Row row,Result r)
    {
        r.importAttempts++;
        string name="a"+row.index+".png",rel="Assets/"+name;
        string path=Path.Combine(Application.dataPath,name),mp=path+".meta";
        try
        {
            Need(!File.Exists(path)&&!File.Exists(mp)&&string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(row.guid)));
            Need(Hash(Path.Combine(Priv,name))==row.pngSha && Hash(Path.Combine(Priv,name+".meta"))==row.metaSha);
            AssetDatabase.DisallowAutoRefresh();
            try { File.Copy(Path.Combine(Priv,name),path,false); File.Copy(Path.Combine(Priv,name+".meta"),mp,false); }
            finally { AssetDatabase.AllowAutoRefresh(); }
            AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var importer=AssetImporter.GetAtPath(rel) as TextureImporter;
            if(importer!=null)
            {
                if(importer.textureShape==TextureImporterShape.Texture2DArray)r.importerArrayShapeMatches++;
                // Read the serialized importer values after actual import. No changes to original settings.
                int rows=0,cols=0;
                var pr=typeof(TextureImporter).GetProperty("flipbookRows");var pc=typeof(TextureImporter).GetProperty("flipbookColumns");
                if(pr!=null&&pc!=null&&pr.PropertyType==typeof(int)&&pc.PropertyType==typeof(int))
                { rows=(int)pr.GetValue(importer,null);cols=(int)pc.GetValue(importer,null); }
                else
                {
                    var so=new SerializedObject(importer);
                    var rr=so.FindProperty("m_FlipbookRows")??so.FindProperty("flipbookRows");
                    var cc=so.FindProperty("m_FlipbookColumns")??so.FindProperty("flipbookColumns");
                    if(rr!=null&&cc!=null){rows=rr.intValue;cols=cc.intValue;}
                }
                if(rows==row.rows&&cols==row.columns)r.importerGridMatches++;
            }
            var obj=AssetDatabase.LoadAssetAtPath<Texture2DArray>(rel);
            if(obj==null)return;
            r.importedArrays++;
            if(AssetDatabase.AssetPathToGUID(rel)==row.guid&&AssetDatabase.GUIDToAssetPath(row.guid)==rel)r.guidMatches++;
            string g;long id;
            if(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out g,out id)&&g==row.guid&&id==row.fileId)r.fileIdMatches++;
            if(obj.width==row.width&&obj.height==row.height&&obj.depth==row.depth)r.dimensionMatches++;
            if(obj.mipmapCount==row.mips)r.mipCountMatches++;
        }
        catch(Exception) { /* Only fixed counters leave the private log. */ }
        finally
        {
            AssetDatabase.DisallowAutoRefresh();
            try { File.Delete(path);File.Delete(mp); }
            finally { AssetDatabase.AllowAutoRefresh(); }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
    }
    static void Native(Row row,Result r)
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
            arr=new Texture2DArray(row.width,row.height,row.depth,TextureFormat.DXT5,true,row.linear);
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
            if(exact==row.depth*row.mips&&bytes==raw.Length)r.nativeArrays++;
        }
        catch(Exception) { /* Native unsupported/error stays unverified. */ }
        finally { if(arr!=null)UnityEngine.Object.DestroyImmediate(arr); }
    }
    public static void Run()
    {
        var r=new Result{unityVersion=Application.unityVersion,phase="guard"};
        try
        {
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            r.phase="admission";
            Need(!Directory.GetFiles(Application.dataPath,"*.png",SearchOption.AllDirectories).Any());
            var cfg=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(Priv,"input.json")));
            Need(cfg!=null&&cfg.runId==r.runId&&cfg.arrays!=null&&cfg.arrays.Length==5);
            Need(cfg.arrays.Select(x=>x.guid).Distinct().Count()==5);
            int layers=0,mips=0,bytes=0;
            for(int i=0;i<5;i++)
            {
                var x=cfg.arrays[i];
                Need(x.index==i&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")&&x.fileId==18700000);
                Need(x.width>0&&x.width<=16384&&x.height>0&&x.height<=16384&&x.depth>0&&x.depth<=2048&&x.mips>0&&x.mips<=15);
                Need((long)x.width*x.height*x.depth<=16*1024*1024 && x.rows>0 && x.columns>0 && (long)x.rows*x.columns==x.depth);
                int expected=0;
                for(int j=0;j<x.mips;j++)expected=checked(expected+MipBytes(x.width,x.height,j)*x.depth);
                Need(x.rawBytes==expected&&expected<=32*1024*1024);
                Need(Hash(Path.Combine(Priv,"a"+i+".png"))==x.pngSha&&Hash(Path.Combine(Priv,"a"+i+".png.meta"))==x.metaSha&&Hash(Path.Combine(Priv,"a"+i+".bc3"))==x.rawSha);
                layers+=x.depth;mips+=x.depth*x.mips;bytes+=x.rawBytes;
            }
            Need(layers==30&&mips==330&&bytes==41943840);
            r.phase="observations";
            foreach(var row in cfg.arrays){Import(row,r);Native(row,r);}
            r.privateAssetsRemoved=!Directory.GetFiles(Application.dataPath,"*.png",SearchOption.AllDirectories).Any()&&
                !Directory.GetFiles(Application.dataPath,"*.png.meta",SearchOption.AllDirectories).Any();
            Need(r.privateAssetsRemoved);
            r.phase="complete";
        }
        catch(Exception) { /* Fixed phase only. */ }
        finally
        {
            try { File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true)); }
            finally { EditorApplication.Exit(r.phase=="complete"?0:1); }
        }
    }
}
