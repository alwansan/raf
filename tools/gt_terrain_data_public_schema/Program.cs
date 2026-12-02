// Public generated-schema experiment only. No game input, actual exporter or Unity.
using AssetRipper.Assets;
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
    var terrain = AssetFactory.CreateSerialized(new AssetInfo(collection, 1, 156), version);
    var probe = AssetFactory.CreateSerialized(new AssetInfo(collection, 2, 215), version);
    if (terrain is null || terrain.ClassID != 156 || probe is null || probe.ClassID != 215)
        throw new InvalidOperationException();

    // Synthetic manual path, primitive, list, parent and duplicate-field controls.
    SchemaWalker.ManualControls(terrain);
    var editor = new SchemaWalker(terrain);
    var release = new SchemaWalker(terrain);
    terrain.WalkEditor(editor);
    terrain.WalkRelease(release);

    // Independent known-pointer control for the same traversal API and version.
    var ep = new SchemaWalker(probe);
    var rp = new SchemaWalker(probe);
    probe.WalkEditor(ep);
    probe.WalkRelease(rp);
    foreach (var control in new[] { ep, rp })
        if (!control.Balanced || control.State("m_GameObject") != "default_null_pointer"
            || control.State("gt_control_absent") != "absent")
            throw new InvalidOperationException();
    foreach (var control in new[] { editor, release })
        if (!control.Balanced || control.State("m_Name") is "absent" or "ambiguous"
            || control.State("gt_control_absent") != "absent")
            throw new InvalidOperationException();

    Console.WriteLine("GT_TERRAINDATA_PUBLIC_SCHEMA " + JsonSerializer.Serialize(new
    {
        status = "EXACT_VERSION_PUBLIC_TERRAINDATA_SCHEMA_OBSERVED",
        version = args[0],
        native_class = 156,
        public_synthetic_only = true,
        manual_controls_passed = true,
        known_pointer_and_absence_controls_passed = true,
        editor = editor.Selected(),
        release = release.Selected(),
        public_editor_fields = editor.Summary(),
        public_release_fields = release.Summary(),
        original_source_read_by_schema_program = false,
        independent_original_reader_schema_equivalence_proven = false,
        terrain_data_payload_verified = false,
        actual_export = false,
        Unity_import_verified = false,
        production_integration = false,
        XAPK = false
    }));
    return 0;
}
catch (Exception)
{
    Console.WriteLine("GT_TERRAINDATA_PUBLIC_SCHEMA {\"status\":\"INCONCLUSIVE_PUBLIC_SCHEMA\"}");
    return 2;
}

sealed class SchemaWalker(IUnityObjectBase root) : AssetWalker
{
    private static readonly HashSet<string> Groups = new(StringComparer.Ordinal)
    {
        "m_Heightmap", "m_SplatDatabase", "m_DetailDatabase", "m_TreeDatabase"
    };
    private static readonly string[] SelectedPaths =
    [
        "m_Heightmap", "m_Heightmap.m_Heights", "m_Heightmap.m_Resolution",
        "m_Heightmap.m_Scale", "m_Heightmap.m_Holes", "m_Heightmap.m_HolesTexture",
        "m_SplatDatabase", "m_SplatDatabase.m_AlphamapTextures",
        "m_SplatDatabase.m_TerrainLayers", "m_DetailDatabase", "m_TreeDatabase"
    ];
    private sealed class Observation
    {
        public int Visits;
        public readonly HashSet<string> Kinds = new(StringComparer.Ordinal);
    }
    private readonly Dictionary<string, Observation> observations = new(StringComparer.Ordinal);
    private readonly List<(IUnityAssetBase Asset, string Name, string Path)> frames = new();
    public bool Balanced => frames.Count == 0;
    private void Mark(string kind)
    {
        if (frames.Count != 0)
            observations[frames[^1].Path].Kinds.Add(kind);
    }

    public override bool EnterAsset(IUnityAssetBase asset)
    {
        if (frames.Count != 0) Mark("mapping");
        return true;
    }
    public override bool EnterField(IUnityAssetBase asset, string name)
    {
        if (frames.Count == 0 && !ReferenceEquals(asset, root))
            throw new InvalidOperationException();
        if (frames.Count >= 2 || (frames.Count == 1 && !Groups.Contains(frames[0].Path)))
            return false;
        if (frames.Count == 1) Mark("mapping");
        string path = frames.Count == 0 ? name : frames[0].Path + "." + name;
        if (!observations.TryGetValue(path, out var row))
        {
            if (observations.Count >= 256) throw new InvalidOperationException();
            observations.Add(path, row = new Observation());
        }
        row.Visits++;
        frames.Add((asset, name, path));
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
        Mark("list");
        return false;
    }
    public override bool EnterDictionary<TKey, TValue>(IReadOnlyCollection<KeyValuePair<TKey, TValue>> dictionary)
    {
        Mark("dictionary");
        return false;
    }
    public override void VisitPrimitive<T>(T value)
    {
        var t = typeof(T);
        Mark(t == typeof(byte[]) ? "byte_array" :
             t == typeof(bool) ? "boolean" :
             t == typeof(float) || t == typeof(double) ? "float_primitive" :
             t == typeof(byte) || t == typeof(sbyte) || t == typeof(short) || t == typeof(ushort)
                 || t == typeof(int) || t == typeof(uint) || t == typeof(long) || t == typeof(ulong)
                 ? "integer_primitive" : "other_primitive");
    }
    public override void VisitPPtr<TAsset>(PPtr<TAsset> pptr)
    {
        Mark(pptr.FileID == 0 && pptr.PathID == 0 ? "default_null_pointer" : "noncanonical_pointer");
    }
    public string State(string path)
    {
        if (!observations.TryGetValue(path, out var row))
        {
            int dot = path.IndexOf('.');
            if (dot < 0) return "absent";
            string parent = State(path[..dot]);
            return parent == "absent" ? "parent_absent" :
                   parent == "mapping" ? "absent" : "parent_shape_unknown";
        }
        if (row.Visits != 1 || row.Kinds.Count > 1) return "ambiguous";
        return row.Kinds.Count == 0 ? "unobserved_shape" : row.Kinds.Single();
    }
    public Dictionary<string,string> Selected() =>
        SelectedPaths.ToDictionary(p => p, State, StringComparer.Ordinal);
    public Dictionary<string,string> Summary() =>
        observations.Keys.OrderBy(k => k, StringComparer.Ordinal)
            .ToDictionary(k => k, State, StringComparer.Ordinal);

    public static void ManualControls(IUnityObjectBase root)
    {
        var w = new SchemaWalker(root);
        if (!w.EnterField(root, "m_Heightmap")) throw new InvalidOperationException();
        if (!w.EnterField(root, "m_Resolution")) throw new InvalidOperationException();
        w.VisitPrimitive(7);
        w.ExitField(root, "m_Resolution");
        if (!w.EnterField(root, "m_Heights")) throw new InvalidOperationException();
        if (w.EnterList(Array.Empty<int>())) throw new InvalidOperationException();
        w.ExitField(root, "m_Heights");
        w.ExitField(root, "m_Heightmap");
        if (!w.Balanced || w.State("m_Heightmap") != "mapping"
            || w.State("m_Heightmap.m_Resolution") != "integer_primitive"
            || w.State("m_Heightmap.m_Heights") != "list"
            || w.State("m_Heightmap.m_Holes") != "absent"
            || w.State("m_SplatDatabase.m_TerrainLayers") != "parent_absent")
            throw new InvalidOperationException();
        if (!w.EnterField(root, "m_Heightmap")) throw new InvalidOperationException();
        w.ExitField(root, "m_Heightmap");
        if (!w.Balanced || w.State("m_Heightmap") != "ambiguous")
            throw new InvalidOperationException();
    }
}
