// SPDX-License-Identifier: GPL-3.0-only
// Private exact range -> native Texture2D, without reconstructing a provider.
// Only the selected object's inline bytes are temporarily set during native
// collection export; original stream fields and bytes restored in finally.
using AssetRipper.Assets;
using AssetRipper.Assets.Bundles;
using AssetRipper.Assets.Collections;
using AssetRipper.Export.UnityProjects.Project;
using AssetRipper.Export.UnityProjects.Textures;
using AssetRipper.IO.Files;
using AssetRipper.IO.Files.SerializedFiles;
using AssetRipper.Processing.Textures;
using AssetRipper.SourceGenerated.Classes.ClassID_28;
using AssetRipper.SourceGenerated.Extensions;
using System.Security.Cryptography;
using System.Text.Json;

namespace AssetRipper.Export.UnityProjects;

internal sealed class RaftGTFire34NativeTextureExporter : IAssetExporter
{
    private readonly ITexture2D texture;
    private readonly SpriteInformationObject group;
    private readonly byte[] raw;
    private readonly string digest, path;
    private readonly ulong offset;
    private readonly YamlStreamedAssetExporter native = new();
    private RaftGTFire34NativeTextureExporter(ITexture2D t,SpriteInformationObject g,byte[] bytes,string hash,string p,ulong o)
    {texture=t;group=g;raw=bytes;digest=hash;path=p;offset=o;}
    private static void Need(bool ok,string reason)
    {if(!ok)throw new InvalidDataException(reason);}
    private void Check()
    {
        Need(texture.ClassID==28 && texture.Collection is SerializedAssetCollection &&
             texture.Width_C28==32 && texture.Height_C28==32 && texture.ImageCount_C28==1 &&
             (int)texture.Format_C28E==12 && (int)texture.LightmapFormat_C28E==0 &&
             texture.MipCount_C28==6 && texture.CompleteImageSize==1392,
             "fire34_native_descriptor");
        Need(ReferenceEquals(texture.MainAsset,group) && ReferenceEquals(group.Texture,texture) &&
             group.Sprites.Count==0,"fire34_native_group");
        var stream=texture.StreamData_C28;
        Need(stream is not null && stream.Path.String==path && stream.GetOffset()==offset &&
             stream.Size==1392 && texture.ImageData_C28.Length==0,
             "fire34_native_original_stream");
        Need(raw.Length==1392 && Convert.ToHexStringLower(SHA256.HashData(raw))==digest,
             "fire34_native_range_sha");
    }
    public static void Register(ProjectExporter project,GameBundle bundle,Func<IUnityObjectBase,IExportCollection> existing)
    {
        string? approval=Environment.GetEnvironmentVariable("RAFT_GT_FIRE34_TEXTURE_APPROVAL");
        if(string.IsNullOrEmpty(approval))return;
        Need(File.Exists(approval) && new FileInfo(approval).Length<=65536,"fire34_texture_approval");
        using var doc=JsonDocument.Parse(File.ReadAllBytes(approval));
        var a=doc.RootElement;
        string owner=a.GetProperty("owner").GetString()!;
        long id=a.GetProperty("path_id").GetInt64();
        string hash=a.GetProperty("payload_sha256").GetString()!;
        string path=a.GetProperty("stream_path").GetString()!;
        ulong offset=a.GetProperty("stream_offset").GetUInt64();
        string payload=Path.Combine(Path.GetDirectoryName(Path.GetFullPath(approval))!,"native.raw");
        Need(id>0 && hash.Length==64 && path.Length>0 && path.Length<=512 &&
             a.GetProperty("payload_bytes").GetInt32()==1392 && File.Exists(payload) &&
             new FileInfo(payload).Length==1392,"fire34_texture_approval");
        var hits=bundle.FetchAssets().Where(x=>x.Collection.Name==owner && x.PathID==id && x.ClassID==28).ToArray();
        Need(hits.Length==1 && hits[0] is ITexture2D,"fire34_texture_source_identity");
        var t=(ITexture2D)hits[0];
        Need(t.MainAsset is SpriteInformationObject,"fire34_native_group");
        var g=(SpriteInformationObject)t.MainAsset!;
        var self=new RaftGTFire34NativeTextureExporter(t,g,File.ReadAllBytes(payload),hash,path,offset);
        self.Check();
        // Prior Fire34 has a unique custom texture destination, unlike its
        // shader. Require the actual conversion collection of exactly t + g.
        foreach(var a0 in new IUnityObjectBase[]{t,g})
        {
            var prior=existing(a0);
            Need(prior is TextureExportCollection && prior.Exportable && prior.Contains(t) && prior.Contains(g) &&
                 prior.Assets.All(x=>ReferenceEquals(x,t)||ReferenceEquals(x,g)),
                 "fire34_native_prior_conversion_collection");
        }
        project.OverrideExporter<IUnityObjectBase>(self);
        Console.WriteLine("GT_FIRE34_NATIVE_EXACT_SOURCE_RANGE_ADMITTED=true");
    }
    public bool TryCreateCollection(IUnityObjectBase asset,[NotNullWhen(true)] out IExportCollection? collection)
    {
        if(!ReferenceEquals(asset,texture) && !ReferenceEquals(asset,group)){collection=null;return false;}
        Check();
        Need(native.TryCreateCollection(texture,out var inner) && inner is YamlStreamedAssetExportCollection &&
             inner.Exportable,"fire34_native_exporter_unavailable");
        collection=new GroupedNativeCollection(inner!,this);
        return true;
    }
    public AssetType ToExportType(IUnityObjectBase asset)=>native.ToExportType(asset);
    public bool ToUnknownExportType(Type type,out AssetType assetType){assetType=default;return false;}
    private sealed class GroupedNativeCollection(IExportCollection inner,RaftGTFire34NativeTextureExporter self) : IExportCollection
    {
        public bool Export(IExportContainer c,string projectDirectory,FileSystem fs)
        {
            self.Check();
            var t=self.texture;
            byte[] previous=t.ImageData_C28;
            var stream=t.StreamData_C28!;
            stream.GetValues(out var path,out var offset,out var size);
            bool success=false;
            try
            {
                t.ImageData_C28=(byte[])self.raw.Clone();
                Need(t.CheckAssetIntegrity() && t.GetImageData().AsSpan().SequenceEqual(self.raw),
                     "fire34_native_inline_readback");
                success=inner.Export(c,projectDirectory,fs);
            }
            finally
            {
                t.ImageData_C28=previous;
                stream.SetValues(path,offset,size);
            }
            self.Check();
            if(success)Console.WriteLine("GT_FIRE34_NATIVE_EXACT_RANGE_SERIALIZED_AND_SOURCE_RESTORED=true");
            return success;
        }
        public bool Contains(IUnityObjectBase a)=>ReferenceEquals(a,self.texture)||ReferenceEquals(a,self.group);
        public long GetExportID(IExportContainer c,IUnityObjectBase a)
            =>ReferenceEquals(a,self.texture)?inner.GetExportID(c,a):throw new InvalidDataException("synthetic_group_has_no_fileid");
        public MetaPtr CreateExportPointer(IExportContainer c,IUnityObjectBase a,bool local)
            =>ReferenceEquals(a,self.texture)?inner.CreateExportPointer(c,a,local):throw new InvalidDataException("synthetic_group_has_no_pointer");
        public AssetCollection File=>inner.File;
        public TransferInstructionFlags Flags=>inner.Flags;
        public IEnumerable<IUnityObjectBase> Assets=>[self.texture,self.group];
        public IEnumerable<IUnityObjectBase> ExportableAssets=>[self.texture];
        public bool Exportable=>inner.Exportable;
        public string Name=>inner.Name;
    }
}
