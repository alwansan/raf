// Draft: exact-version public synthetic TerrainData detail-element schema only.
// Never load original game files. Capture the list, add a single synthetic element
// after traversal, and walk its public generated editor/release fields separately.
using AssetRipper.Assets;
using AssetRipper.Assets.Generics;
using AssetRipper.Assets.Metadata;
using AssetRipper.Assets.Traversal;
using AssetRipper.Primitives;
using AssetRipper.SourceGenerated;
using AssetRipper.SourceGenerated.Extensions;
using System.Text.Json;

try
{
    if (args.Length != 1 || args[0] != "2021.3.45f2")
        throw new InvalidOperationException();
    var version = UnityVersion.Parse(args[0]);
    var collection = AssetCreator.CreateCollection(version);
    var editorRoot = AssetFactory.CreateSerialized(new AssetInfo(collection, 1, 156), version);
    var releaseRoot = AssetFactory.CreateSerialized(new AssetInfo(collection, 2, 156), version);
    if (editorRoot is null || releaseRoot is null || editorRoot.ClassID != 156 || releaseRoot.ClassID != 156
        || ReferenceEquals(editorRoot, releaseRoot))
        throw new InvalidOperationException();

    var e = new DetailCapture(editorRoot);
    var r = new DetailCapture(releaseRoot);
    editorRoot.WalkEditor(e);
    releaseRoot.WalkRelease(r);
    var editorElement = e.CreateSample();
    var releaseElement = r.CreateSample();
    if (ReferenceEquals(editorElement, releaseElement)) throw new InvalidOperationException();
    var ew = new ElementWalker(editorElement);
    var rw = new ElementWalker(releaseElement);
    editorElement.WalkEditor(ew);
    releaseElement.WalkRelease(rw);
    var result = new
    {
        status = "OBSERVED_PUBLIC_DETAIL_PROTOTYPE_SCHEMA",
        version = args[0], native_class = 156,
        editor_sample_count = 1, release_sample_count = 1,
        public_synthetic_only = true, original_source_read = false,
        editor = ew.Finish(), release = rw.Finish(),
        terrain_data_payload_verified = false, production_integration = false,
        Unity_import_verified = false, XAPK = false
    };
    Console.WriteLine("GT_PUBLIC_DETAIL_SCHEMA " + JsonSerializer.Serialize(result));
    return 0;
}
catch (Exception)
{
    Console.WriteLine("GT_PUBLIC_DETAIL_SCHEMA {\"status\":\"INCONCLUSIVE_PUBLIC_DETAIL_SCHEMA\"}");
    return 2;
}

sealed class DetailCapture(IUnityObjectBase root) : AssetWalker
{
    private readonly List<(IUnityAssetBase Asset, string Name)> frames = new();
    private Func<IUnityAssetBase>? create;
    private int parents, fields, lists;

    public override bool EnterField(IUnityAssetBase asset, string name)
    {
        if (frames.Count == 0)
        {
            if (!ReferenceEquals(asset, root)) throw new InvalidOperationException();
            if (name != "m_DetailDatabase") return false;
            if (++parents != 1) throw new InvalidOperationException();
        }
        else if (frames.Count == 1)
        {
            if (name != "m_DetailPrototypes") return false;
            if (++fields != 1) throw new InvalidOperationException();
        }
        else return false;
        frames.Add((asset, name));
        return true;
    }
    public override void ExitField(IUnityAssetBase asset, string name)
    {
        if (frames.Count == 0 || !ReferenceEquals(frames[^1].Asset, asset) || frames[^1].Name != name)
            throw new InvalidOperationException();
        frames.RemoveAt(frames.Count - 1);
    }
    public override bool EnterList<T>(IReadOnlyList<T> list)
    {
        if (frames.Count != 2 || frames[0].Name != "m_DetailDatabase"
            || frames[1].Name != "m_DetailPrototypes")
            return false;
        if (++lists != 1 || list.Count != 0 || list is not AccessListBase<T> mutable
            || !typeof(IUnityAssetBase).IsAssignableFrom(typeof(T)))
            throw new InvalidOperationException();
        // Avoid modifying a list during its traversal.
        create = () =>
        {
            if (list.Count != 0) throw new InvalidOperationException();
            if (mutable.AddNew() is not IUnityAssetBase value || list.Count != 1
                || !ReferenceEquals(list[0], value))
                throw new InvalidOperationException();
            return value;
        };
        return false;
    }
    public IUnityAssetBase CreateSample()
    {
        if (frames.Count != 0 || parents != 1 || fields != 1 || lists != 1 || create is null)
            throw new InvalidOperationException();
        var factory = create;
        create = null;
        return factory();
    }
}

sealed class ElementWalker(IUnityAssetBase root) : AssetWalker
{
    private readonly List<(IUnityAssetBase Asset, string Name, string Path)> frames = new();
    private readonly Dictionary<string, string> rows = new(StringComparer.Ordinal);

    private void Mark(string kind)
    {
        if (frames.Count == 0) throw new InvalidOperationException();
        string path = frames[^1].Path;
        if (rows.TryGetValue(path, out var prior) && prior != "unobserved" && prior != kind)
            throw new InvalidOperationException();
        rows[path] = kind;
    }
    public override bool EnterAsset(IUnityAssetBase asset)
    {
        if (frames.Count > 0) Mark("mapping");
        else if (!ReferenceEquals(asset, root)) throw new InvalidOperationException();
        return true;
    }
    public override bool EnterField(IUnityAssetBase asset, string name)
    {
        if (frames.Count == 0 && !ReferenceEquals(asset, root))
            throw new InvalidOperationException();
        if (frames.Count >= 6 || name.Length == 0 || name.Length > 128 || name.Contains('.')
            || rows.Count >= 256) throw new InvalidOperationException();
        if (frames.Count != 0) Mark("mapping");
        string path = frames.Count == 0 ? name : frames[^1].Path + "." + name;
        if (!rows.TryAdd(path, "unobserved")) throw new InvalidOperationException();
        frames.Add((asset, name, path));
        return true;
    }
    private void Observe(string kind)
    {
        if (frames.Count == 0) throw new InvalidOperationException();
        if (rows[frames[^1].Path] == "unobserved") rows[frames[^1].Path] = kind;
        else Mark(kind);
    }
    public override void ExitField(IUnityAssetBase asset, string name)
    {
        if (frames.Count == 0 || !ReferenceEquals(frames[^1].Asset, asset) || frames[^1].Name != name
            || rows[frames[^1].Path] == "unobserved")
            throw new InvalidOperationException();
        frames.RemoveAt(frames.Count - 1);
    }
    public override bool EnterList<T>(IReadOnlyList<T> list) { Observe("list"); return false; }
    public override bool EnterDictionary<TKey,TValue>(IReadOnlyCollection<KeyValuePair<TKey,TValue>> dictionary)
    { Observe("dictionary"); return false; }
    public override void VisitPrimitive<T>(T value)
    {
        var t = typeof(T);
        Observe(t == typeof(byte[]) ? "byte_array" :
            t == typeof(bool) ? "boolean" :
            t == typeof(float) || t == typeof(double) ? "float_primitive" :
            t == typeof(byte) || t == typeof(sbyte) || t == typeof(short) || t == typeof(ushort)
            || t == typeof(int) || t == typeof(uint) || t == typeof(long) || t == typeof(ulong)
            ? "integer_primitive" : "other_primitive");
    }
    public override void VisitPPtr<TAsset>(PPtr<TAsset> pptr)
    {
        if (pptr.FileID != 0 || pptr.PathID != 0) throw new InvalidOperationException();
        Observe("pointer:" + (typeof(TAsset).FullName ?? throw new InvalidOperationException()));
    }
    public Dictionary<string,string> Finish()
    {
        if (frames.Count != 0 || rows.Count < 2 || rows.Values.Contains("unobserved")
            || !rows.Values.Any(v => v.StartsWith("pointer:", StringComparison.Ordinal))
            || !rows.Values.Any(v => v is "integer_primitive" or "float_primitive" or "boolean"))
            throw new InvalidOperationException();
        return rows.OrderBy(k => k.Key, StringComparer.Ordinal)
            .ToDictionary(k => k.Key, k => k.Value, StringComparer.Ordinal);
    }
}
