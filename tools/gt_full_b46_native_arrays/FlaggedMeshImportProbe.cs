// Authored Mesh serialization experiment only. No original asset acquisition.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    [Serializable] sealed class Row {public int dimension,flag;public string status;}
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,complete;
        public int baselines;
        public List<Row> rows=new List<Row>();
    }
    static string priv;
    static void Need(bool ok){if(!ok)throw new InvalidOperationException("GT_authored_mesh_import_gate");}
    static string Arg(string name){
        var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,name);
        Need(i>=0&&i+1<args.Length&&args.Count(x=>x==name)==1);return args[i+1];
    }
    static void Save(Report r){File.WriteAllText(Path.Combine(priv,"flagged-result.json"),JsonUtility.ToJson(r));}
    static float[] Vertices(int d){
        var v=new List<float>();
        float[] xyz={-0.7f,-0.6f,0,0.7f,-0.6f,0,0,0.7f,0};
        for(int i=0;i<3;i++){
            for(int j=0;j<3;j++)v.Add(xyz[3*i+j]);
            for(int j=0;j<d;j++)v.Add((i*4+j+1)*0.03125f);
        }
        return v.ToArray();
    }
    static byte[] Bytes(float[] v){var b=new byte[v.Length*4];Buffer.BlockCopy(v,0,b,0,b.Length);return b;}
    static string Full(string asset){return Path.Combine(Application.dataPath,asset.Substring("Assets/".Length));}
    static Mesh Make(int d){
        var m=new Mesh();m.name="authored";
        m.SetVertexBufferParams(3,new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3,0),new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,d,0));
        var v=Vertices(d);
        m.SetVertexBufferData(v,0,0,v.Length);
        m.SetIndexBufferParams(3,IndexFormat.UInt16);
        m.SetIndexBufferData(new ushort[]{0,1,2},0,0,3);
        m.subMeshCount=1;
        m.SetSubMesh(0,new SubMeshDescriptor(0,3,MeshTopology.Triangles){firstVertex=0,vertexCount=3});
        m.RecalculateBounds();return m;
    }
    static string Check(Mesh m,int d){
        if(m==null)return "import_missing";
        if(m.vertexCount!=3||m.vertexBufferCount!=1||m.GetVertexBufferStride(0)!=4*(3+d)||!m.HasVertexAttribute(VertexAttribute.TexCoord0)||m.GetVertexAttributeDimension(VertexAttribute.TexCoord0)!=d||m.GetVertexAttributeOffset(VertexAttribute.TexCoord0)!=12||m.GetVertexAttributeFormat(VertexAttribute.TexCoord0)!=VertexAttributeFormat.Float32||m.GetVertexAttributeStream(VertexAttribute.TexCoord0)!=0||m.subMeshCount!=1||m.indexFormat!=IndexFormat.UInt16)return "layout_mismatch";
        var sub=m.GetSubMesh(0);
        if(sub.indexStart!=0||sub.indexCount!=3||sub.baseVertex!=0||sub.firstVertex!=0||sub.vertexCount!=3||sub.topology!=MeshTopology.Triangles)return "layout_mismatch";
        using(var data=Mesh.AcquireReadOnlyMeshData(m)){
            var v=data[0].GetVertexData<byte>(0);var expected=Bytes(Vertices(d));var ix=data[0].GetIndexData<ushort>();
            if(v.Length!=expected.Length||ix.Length!=3)return "bytes_mismatch";
            for(int i=0;i<v.Length;i++)if(v[i]!=expected[i])return "bytes_mismatch";
            for(int i=0;i<3;i++)if(ix[i]!=i)return "bytes_mismatch";
        }
        return "exact";
    }
    static string Patch(string text,int d,int flag){
        // Parse only the native vertex channel table; no global substitution.
        var table=Regex.Match(text,@"(?m)^[ \t]*m_Channels:[ \t]*\r?\n(?<rows>(?:[ \t]*-[ \t]+stream:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*offset:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*format:[ \t]*[0-9]+[ \t]*\r?\n[ \t]*dimension:[ \t]*[0-9]+[ \t]*(?:\r?\n|$))+)");
        Need(table.Success);
        var rows=Regex.Matches(table.Groups["rows"].Value,@"(?m)^[ \t]*-[ \t]+stream:[ \t]*(?<stream>[0-9]+)[ \t]*\r?\n[ \t]*offset:[ \t]*(?<offset>[0-9]+)[ \t]*\r?\n[ \t]*format:[ \t]*(?<format>[0-9]+)[ \t]*\r?\n[ \t]*dimension:[ \t]*(?<dimension>[0-9]+)[ \t]*(?:\r?\n|$)");
        Need(rows.Count>=5&&rows.Count<=14);
        var uv=rows[4];var dim=uv.Groups["dimension"];
        Need(uv.Groups["stream"].Value=="0"&&uv.Groups["offset"].Value=="12"&&uv.Groups["format"].Value=="0"&&dim.Value==d.ToString());
        int pos=table.Groups["rows"].Index+dim.Index;
        Need(text.Substring(pos,dim.Length)==d.ToString());
        return text.Substring(0,pos)+(flag*16+d).ToString()+text.Substring(pos+dim.Length);
    }
    static string Import(string asset,string text,int d){
        File.WriteAllText(Full(asset),text);
        try{
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
            if(File.ReadAllText(Full(asset))!=text)return "input_changed";
            return Check(AssetDatabase.LoadAssetAtPath<Mesh>(asset),d);
        }catch(Exception){return "managed_exception";}
    }
    public static void Run(){
        var r=new Report();int rc=2;
        try{
            priv=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");r.unityVersion=Application.unityVersion;
            r.guardVerified=File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.guardVerified&&r.vulkan&&r.unityVersion=="2021.3.45f2");
            EditorSettings.serializationMode=SerializationMode.ForceText;
            AssetDatabase.CreateFolder("Assets","FlaggedMeshProbe");
            for(int d=1;d<=4;d++){
                r.phase="baseline";Save(r);
                string prefix="Assets/FlaggedMeshProbe/d"+d;
                string authored=prefix+"-authored.asset";
                var m=Make(d);Need(Check(m,d)=="exact");
                AssetDatabase.CreateAsset(m,authored);AssetDatabase.SaveAssets();
                AssetDatabase.ForceReserializeAssets(new[]{authored},ForceReserializeAssetsOptions.ReserializeAssets);
                string text=File.ReadAllText(Full(authored));Need(text.StartsWith("%YAML"));
                Need(Import(prefix+"-copy.asset",text,d)=="exact");
                r.baselines++;Save(r);
                for(int flag=1;flag<=15;flag++){
                    r.phase="flagged_import";Save(r);
                    string status=Import(prefix+"-f"+flag+".asset",Patch(text,d,flag),d);
                    r.rows.Add(new Row{dimension=d,flag=flag,status=status});Save(r);
                }
            }
            r.phase="complete";r.complete=r.baselines==4&&r.rows.Count==60;Need(r.complete);rc=0;
        }catch(Exception){r.complete=false;}
        finally{if(!String.IsNullOrEmpty(priv))Save(r);EditorApplication.Exit(rc);}
    }
}
