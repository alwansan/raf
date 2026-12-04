// Isolated native Mesh recreation and serialized channel flag experiment.
// Not an original complete Mesh asset or original scene import.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    [Serializable] sealed class Channel {public int attribute,stream,offset,format,dimension,rawDimension;}
    [Serializable] sealed class Geometry {public int ordinal,vertices,stride,indexFormat,indexStart,indexCount,baseVertex,firstVertex,subVertexCount,vertexBytes,indexBytes;public string vertexSha,indexSha;public Channel[] channels;}
    [Serializable] sealed class Plan {public Geometry[] meshes;}
    [Serializable] sealed class Row {public int ordinal,flaggedChannels;public string baseline="not_reached",copy="not_reached",flagged="not_reached";}
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";public bool guardVerified,vulkan,complete,planUnchanged;
        public List<Row> rows=new List<Row>();
    }
    static string priv;
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_private_mesh_gate");}
    static string Arg(string key){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,key);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==key)==1);return a[i+1];}
    static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static byte[] Read(string name,int size,string pin){
        var f=new FileInfo(Path.Combine(priv,name));Need(f.Exists&&f.Length==size&&size>0&&size<=5241130);
        var b=File.ReadAllBytes(f.FullName);Need(Hash(b)==pin);return b;
    }
    static void Save(Report r){File.WriteAllText(Path.Combine(priv,"original-flagged-result.json"),JsonUtility.ToJson(r));}
    static string Full(string asset){return Path.Combine(Application.dataPath,asset.Substring("Assets/".Length));}
    static Mesh Make(Geometry g,byte[] vb,byte[] ib){
        var m=new Mesh();m.name="private";
        m.SetVertexBufferParams(g.vertices,g.channels.Select(c=>new VertexAttributeDescriptor((VertexAttribute)c.attribute,(VertexAttributeFormat)c.format,c.dimension,c.stream)).ToArray());
        var flags=MeshUpdateFlags.DontRecalculateBounds|MeshUpdateFlags.DontValidateIndices;
        m.SetVertexBufferData(vb,0,0,vb.Length,0,flags);
        int unit=g.indexFormat==0?2:4;
        m.SetIndexBufferParams(ib.Length/unit,g.indexFormat==0?IndexFormat.UInt16:IndexFormat.UInt32);
        if(unit==2){var a=new ushort[ib.Length/2];Buffer.BlockCopy(ib,0,a,0,ib.Length);m.SetIndexBufferData(a,0,0,a.Length,flags);}
        else{var a=new uint[ib.Length/4];Buffer.BlockCopy(ib,0,a,0,ib.Length);m.SetIndexBufferData(a,0,0,a.Length,flags);}
        m.subMeshCount=1;m.SetSubMesh(0,new SubMeshDescriptor(g.indexStart,g.indexCount,MeshTopology.Triangles){baseVertex=g.baseVertex,firstVertex=g.firstVertex,vertexCount=g.subVertexCount},flags);
        m.RecalculateBounds();return m;
    }
    static string Check(Mesh m,Geometry g,byte[] vb,byte[] ib){
        if(m==null)return "import_missing";
        if(m.vertexCount!=g.vertices||m.vertexBufferCount!=1||m.GetVertexBufferStride(0)!=g.stride||m.subMeshCount!=1||m.indexFormat!=(g.indexFormat==0?IndexFormat.UInt16:IndexFormat.UInt32)||m.GetVertexAttributes().Length!=g.channels.Length)return "layout_mismatch";
        foreach(var c in g.channels){var a=(VertexAttribute)c.attribute;
            if(!m.HasVertexAttribute(a)||m.GetVertexAttributeDimension(a)!=c.dimension||m.GetVertexAttributeOffset(a)!=c.offset||m.GetVertexAttributeFormat(a)!=(VertexAttributeFormat)c.format||m.GetVertexAttributeStream(a)!=c.stream)return "layout_mismatch";}
        var sub=m.GetSubMesh(0);
        if(sub.indexStart!=g.indexStart||sub.indexCount!=g.indexCount||sub.baseVertex!=g.baseVertex||sub.firstVertex!=g.firstVertex||sub.vertexCount!=g.subVertexCount||sub.topology!=MeshTopology.Triangles)return "layout_mismatch";
        using(var data=Mesh.AcquireReadOnlyMeshData(m)){
            var v=data[0].GetVertexData<byte>(0);
            if(v.Length!=vb.Length)return "bytes_mismatch";
            for(int j=0;j<vb.Length;j++)if(v[j]!=vb[j])return "bytes_mismatch";
            if(g.indexFormat==0){var z=data[0].GetIndexData<ushort>();if(z.Length*2!=ib.Length)return "bytes_mismatch";for(int j=0;j<z.Length;j++)if(z[j]!=BitConverter.ToUInt16(ib,2*j))return "bytes_mismatch";}
            else{var z=data[0].GetIndexData<uint>();if(z.Length*4!=ib.Length)return "bytes_mismatch";for(int j=0;j<z.Length;j++)if(z[j]!=BitConverter.ToUInt32(ib,4*j))return "bytes_mismatch";}
        }
        return "exact";
    }
    static string Patch(string text,Geometry g){
        var table=Regex.Match(text,@"(?m)^[ \t]*m_Channels:[ \t]*\r?\n(?<rows>(?:[ \t]*-[ \t]+stream:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*offset:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*format:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*dimension:[ \t]*[0-9]+[ \t]*(?:\r?\n|$))+)");
        Need(table.Success);
        var rows=Regex.Matches(table.Groups["rows"].Value,@"(?m)^[ \t]*-[ \t]+stream:[ \t]*(?<stream>[0-9]+)[ \t]*\r?\n[ \t]*offset:[ \t]*(?<offset>[0-9]+)[ \t]*\r?\n[ \t]*format:[ \t]*(?<format>[0-9]+)[ \t]*\r?\n[ \t]*dimension:[ \t]*(?<dimension>[0-9]+)[ \t]*(?:\r?\n|$)");
        Need(rows.Count>g.channels.Max(c=>c.attribute)&&rows.Count<=14);
        var active=g.channels.ToDictionary(c=>c.attribute);var changes=new List<Tuple<int,int,string,string>>();
        for(int i=0;i<rows.Count;i++){
            var row=rows[i];var dim=row.Groups["dimension"];
            if(!active.ContainsKey(i)){Need(dim.Value=="0");continue;}
            var c=active[i];
            Need(row.Groups["stream"].Value==c.stream.ToString()&&row.Groups["offset"].Value==c.offset.ToString()&&row.Groups["format"].Value==c.format.ToString()&&dim.Value==c.dimension.ToString());
            if(c.rawDimension!=c.dimension)changes.Add(Tuple.Create(table.Groups["rows"].Index+dim.Index,dim.Length,dim.Value,c.rawDimension.ToString()));
        }
        Need(changes.Count==g.channels.Count(c=>c.rawDimension!=c.dimension)&&changes.Count>0);
        foreach(var c in changes.OrderByDescending(c=>c.Item1)){Need(text.Substring(c.Item1,c.Item2)==c.Item3);text=text.Substring(0,c.Item1)+c.Item4+text.Substring(c.Item1+c.Item2);}
        return text;
    }
    static string Import(string asset,string text,Geometry g,byte[] vb,byte[] ib){
        File.WriteAllText(Full(asset),text);
        try{
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
            if(File.ReadAllText(Full(asset))!=text)return "input_changed";
            return Check(AssetDatabase.LoadAssetAtPath<Mesh>(asset),g,vb,ib);
        }catch(Exception){return "managed_exception";}
    }
    public static void Run(){
        var r=new Report();int rc=2;
        try{
            priv=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");r.unityVersion=Application.unityVersion;
            r.guardVerified=File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.guardVerified&&r.vulkan&&r.unityVersion=="2021.3.45f2");
            var planPath=Path.Combine(priv,"mesh-plan.json");var planHash=Hash(File.ReadAllBytes(planPath));var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(planPath));
            Need(plan.meshes.Length==127&&plan.meshes.Sum(g=>g.vertices)==135946&&plan.meshes.Sum(g=>g.vertexBytes)==4378240&&plan.meshes.Sum(g=>g.indexBytes)==862890);
            EditorSettings.serializationMode=SerializationMode.ForceText;AssetDatabase.CreateFolder("Assets","PrivateMeshProbe");
            foreach(var g in plan.meshes){
                Need(g.ordinal==r.rows.Count&&(g.indexFormat==0||g.indexFormat==1)&&g.channels.Length>0&&g.channels.All(c=>c.attribute>=0&&c.attribute<14&&c.stream==0&&c.format>=0&&c.format<=11&&c.dimension>=1&&c.dimension<=4&&(c.rawDimension&15)==c.dimension&&c.rawDimension<=255));
                var row=new Row{ordinal=g.ordinal,flaggedChannels=g.channels.Count(c=>c.rawDimension!=c.dimension)};r.rows.Add(row);r.phase="baseline";Save(r);
                var vb=Read("mesh-"+g.ordinal+"-v.bin",g.vertexBytes,g.vertexSha);var ib=Read("mesh-"+g.ordinal+"-i.bin",g.indexBytes,g.indexSha);
                string prefix="Assets/PrivateMeshProbe/m"+g.ordinal,asset=prefix+"-base.asset";
                try{
                    var m=Make(g,vb,ib);row.baseline=Check(m,g,vb,ib);Save(r);
                    if(row.baseline!="exact"){UnityEngine.Object.DestroyImmediate(m);continue;}
                    AssetDatabase.CreateAsset(m,asset);AssetDatabase.SaveAssets();
                    AssetDatabase.ForceReserializeAssets(new[]{asset},ForceReserializeAssetsOptions.ReserializeAssets);
                    string text=File.ReadAllText(Full(asset));Need(text.StartsWith("%YAML"));
                    r.phase="copy";Save(r);row.copy=Import(prefix+"-copy.asset",text,g,vb,ib);Save(r);
                    if(row.copy!="exact")continue;
                    r.phase="flagged";Save(r);string patched;
                    try{patched=Patch(text,g);}catch(Exception){row.flagged="patch_rejected";Save(r);continue;}
                    row.flagged=Import(prefix+"-flagged.asset",patched,g,vb,ib);Save(r);
                }catch(Exception){if(row.baseline=="not_reached")row.baseline="managed_exception";else if(row.copy=="not_reached")row.copy="managed_exception";else if(row.flagged=="not_reached")row.flagged="managed_exception";Save(r);}
                finally{
                    foreach(string suffix in new[]{"-base.asset","-copy.asset","-flagged.asset"}){
                        string path=prefix+suffix;
                        if(File.Exists(Full(path)))Need(AssetDatabase.DeleteAsset(path));
                    }
                    if((g.ordinal+1)%16==0)EditorUtility.UnloadUnusedAssetsImmediate();
                }
            }
            r.planUnchanged=Hash(File.ReadAllBytes(planPath))==planHash;
            r.complete=r.rows.Count==127&&r.planUnchanged;r.phase="complete";Need(r.complete);rc=0;
        }catch(Exception){r.complete=false;}
        finally{if(!String.IsNullOrEmpty(priv))Save(r);EditorApplication.Exit(rc);}
    }
}
