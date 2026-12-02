// Public generated-schema experiment only. No original asset reads, exporter or Unity.
using AssetRipper.Assets;
using AssetRipper.Assets.Metadata;
using AssetRipper.Assets.Traversal;
using AssetRipper.Primitives;
using AssetRipper.SourceGenerated;
using AssetRipper.SourceGenerated.Extensions;
using System.Text.Json;

try
{
    if (args.Length != 0) throw new InvalidOperationException();
    var versions = new (ushort Major, ushort Minor, ushort Patch)[]
    {
        (2017, 4, 0), (2018, 4, 0), (2019, 4, 0), (2020, 3, 0),
        (2021, 3, 0), (2022, 3, 0)
    };
    var results = new List<object>();
    foreach (var v in versions)
    {
        var version = new UnityVersion(v.Major, v.Minor, v.Patch);
        var collection = AssetCreator.CreateCollection(version);
        var probe = AssetFactory.CreateSerialized(new AssetInfo(collection, 1, 215), version);
        if (probe is null || probe.ClassID != 215)
        {
            results.Add(new { version = $"{v.Major}.{v.Minor}.{v.Patch}", status = "class_unavailable" });
            continue;
        }
        var editor = new SelectedWalker(probe);
        var release = new SelectedWalker(probe);
        probe.WalkEditor(editor);
        probe.WalkRelease(release);
        // Calibrate the traversal on a real known pointer and a deliberately absent field.
        if (!editor.ControlsPassed || !release.ControlsPassed)
            throw new InvalidOperationException();
        results.Add(new
        {
            version = $"{v.Major}.{v.Minor}.{v.Patch}",
            status = "observed",
            editor = editor.Summary(),
            release = release.Summary()
        });
    }
    if (results.Count != versions.Length) throw new InvalidOperationException();
    Console.WriteLine("GT_REFLECTION_PUBLIC_SCHEMA " + JsonSerializer.Serialize(new
    {
        status = "PUBLIC_SCHEMA_MATRIX_OBSERVED",
        public_synthetic_only = true,
        sampled_versions = versions.Length,
        results,
        original_source_read = false,
        actual_export = false,
        same_export_mapping_proven = false,
        Unity_import_verified = false,
        production_integration = false,
        XAPK = false
    }));
    return 0;
}
catch (Exception)
{
    Console.WriteLine("GT_REFLECTION_PUBLIC_SCHEMA {\"status\":\"INCONCLUSIVE_PUBLIC_SCHEMA\"}");
    return 2;
}

sealed class SelectedWalker(IUnityObjectBase root) : AssetWalker
{
    private static readonly string[] Names =
        ["m_BakedTexture", "m_CustomBakedTexture", "m_RealtimeTexture", "m_GameObject", "gt_control_absent"];
    private readonly Dictionary<string, int[]> observations =
        Names.ToDictionary(name => name, _ => new int[4], StringComparer.Ordinal);
    private string? active;

    public override bool EnterField(IUnityAssetBase asset, string name)
    {
        if (!ReferenceEquals(asset, root))
            return false;
        if (!observations.TryGetValue(name, out var counts))
            return false;
        if (active is not null)
            throw new InvalidOperationException();
        counts[0]++;
        active = name;
        return true;
    }

    public override void ExitField(IUnityAssetBase asset, string name)
    {
        if (!ReferenceEquals(asset, root) || active != name)
            throw new InvalidOperationException();
        active = null;
    }

    public override void VisitPPtr<TAsset>(PPtr<TAsset> pptr)
    {
        if (active is null)
            return;
        var counts = observations[active];
        counts[1]++;
        counts[pptr.FileID == 0 && pptr.PathID == 0 ? 2 : 3]++;
    }

    private string State(string name)
    {
        var c = observations[name];
        if (c[0] == 0 && c[1] == 0) return "absent";
        if (c[0] != 1 || c[1] != 1 || c[2] + c[3] != 1) return "unproven_shape";
        return c[2] == 1 ? "exact_default_null_pointer" : "nonnull_or_noncanonical_pointer";
    }

    public bool ControlsPassed =>
        active is null && State("m_GameObject") == "exact_default_null_pointer"
        && State("gt_control_absent") == "absent";

    public Dictionary<string, string> Summary() =>
        Names.Where(n => n != "gt_control_absent").ToDictionary(n => n, State, StringComparer.Ordinal);
}
