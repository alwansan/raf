// SPDX-License-Identifier: GPL-3.0-only
// Disposable exporter: re-admit only the authenticated source Fire34 shader.
// Other shaders, including the shared builtin alias peer, use existing export.
using AssetRipper.Assets;
using AssetRipper.Assets.Bundles;
using AssetRipper.Export.UnityProjects.EngineAssets;
using AssetRipper.Export.UnityProjects.Shaders;
using AssetRipper.SourceGenerated.Classes.ClassID_48;
using System.Security.Cryptography;
using System.Text.Json;
using AssetType = AssetRipper.IO.Files.AssetType;

namespace AssetRipper.Export.UnityProjects;

internal sealed class RaftGTFire34SourceExporter : ShaderExporterBase
{
    private readonly IShader selected;
    private readonly byte[] candidate;
    private readonly string digest;
    private RaftGTFire34SourceExporter(IShader shader, byte[] bytes, string hash)
    { selected=shader; candidate=bytes; digest=hash; }
    private static void Need(bool ok,string reason)
    { if(!ok) throw new InvalidDataException(reason); }
    private static object Identity(IUnityObjectBase a) => new { owner=a.Collection.Name, path_id=a.PathID };
    private static object Ptr(MetaPtr p) => new { file_id=p.FileID, guid=p.GUID.ToString(), type=(int)p.AssetType };

    public static void Register(ProjectExporter project, GameBundle bundle, Func<IUnityObjectBase,IExportCollection> existing)
    {
        string? approval=Environment.GetEnvironmentVariable("RAFT_GT_FIRE34_SOURCE_APPROVAL");
        if(string.IsNullOrEmpty(approval)) return;
        Need(File.Exists(approval) && new FileInfo(approval).Length<=65536,"fire34_private_approval");
        using var doc=JsonDocument.Parse(File.ReadAllBytes(approval));
        var root=doc.RootElement;
        string owner=root.GetProperty("owner").GetString()!;
        long id=root.GetProperty("path_id").GetInt64();
        string digest=root.GetProperty("candidate_sha256").GetString()!;
        int length=root.GetProperty("candidate_bytes").GetInt32();
        string parent=Path.GetDirectoryName(Path.GetFullPath(approval))!;
        string candidatePath=Path.Combine(parent,"candidate.shader");
        string observedPath=Path.Combine(parent,"prior-redirect.json");
        Need(id>0 && digest.Length==64 && length>0 && length<=8*1024*1024 &&
             File.Exists(candidatePath) && new FileInfo(candidatePath).Length==length &&
             !File.Exists(observedPath),"fire34_private_approval");
        byte[] bytes=File.ReadAllBytes(candidatePath);
        Need(Convert.ToHexStringLower(SHA256.HashData(bytes))==digest,"fire34_candidate_sha");
        var shaders=bundle.FetchAssets().Where(a=>a.ClassID==48).ToArray();
        Need(shaders.Length>0 && shaders.Length<=4096,"fire34_shader_population");
        var hits=shaders.Where(a=>a.Collection.Name==owner && a.PathID==id).ToArray();
        Need(hits.Length==1 && hits[0] is IShader,"fire34_exact_source_identity");
        var target=(IShader)hits[0];
        IExportCollection initial=existing(target);
        Need(initial is SingleRedirectExportCollection && !initial.Exportable && initial.Contains(target),
             "fire34_prior_redirect_not_observed");
        var prior=(SingleRedirectExportCollection)initial;
        Need(prior.Pointer.FileID>0 && prior.Pointer.AssetType==AssetType.Internal &&
             (prior.Pointer.GUID==PredefinedAssetCache.EGUID || prior.Pointer.GUID==PredefinedAssetCache.FGUID),
             "fire34_prior_not_engine");
        var peers=new List<IUnityObjectBase>();
        foreach(var other in shaders)
        {
            if(ReferenceEquals(other,target)) continue;
            if(existing(other) is SingleRedirectExportCollection r && r.Pointer==prior.Pointer)
            {
                Need(ReferenceEquals(r.Asset,other),"fire34_prior_peer_identity");
                peers.Add(other);
            }
        }
        Need(peers.Count==1,"fire34_prior_alias_count");
        using(var stream=new FileStream(observedPath,FileMode.CreateNew,FileAccess.Write,FileShare.None))
        {
            JsonSerializer.Serialize(stream,new { selected=Identity(target),peer=Identity(peers[0]),
                prior=Ptr(prior.Pointer),candidate_sha256=digest,alias_count=2 });
            stream.Flush(true);
        }
        project.OverrideExporter<IUnityObjectBase>(new RaftGTFire34SourceExporter(target,bytes,digest));
        Console.WriteLine("GT_FIRE34_EXACT_SOURCE_REDIRECT_ADMITTED=true");
    }
    public override bool TryCreateCollection(IUnityObjectBase asset,[NotNullWhen(true)] out IExportCollection? collection)
    {
        if(!ReferenceEquals(asset,selected)){ collection=null;return false; }
        Need(asset.ClassID==48,"fire34_selected_class");
        // Normal AssetRipper collection owns the real export GUID, PPtr and importer.
        collection=new ShaderExportCollection(this,selected);
        return true;
    }
    public override bool Export(IExportContainer container,IUnityObjectBase asset,string path,FileSystem fileSystem)
    {
        Need(ReferenceEquals(asset,selected) && Convert.ToHexStringLower(SHA256.HashData(candidate))==digest,
             "fire34_export_candidate_identity");
        fileSystem.File.WriteAllBytes(path,candidate);
        return true;
    }
}
