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
    var terrain = AssetFactory.CreateSerialized(new AssetInfo(collection, 1, 1953259897), version);
    var probe = AssetFactory.CreateSerialized(new AssetInfo(collection, 2, 215), version);
    if (terrain is null || terrain.ClassID != 1953259897 || probe is null || probe.ClassID != 215)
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

    // Admit original field reads only when the same public version exposes
    // all three exact serialized fields as Texture2D pointers in release.
    if (release.Selected().Values.Any(s => s != "texture2d_default_null_pointer"))
        throw new InvalidOperationException();

    Console.WriteLine("GT_TERRAINLAYER_PUBLIC_SCHEMA " + JsonSerializer.Serialize(new
    {
        status = "EXACT_VERSION_PUBLIC_TERRAINLAYER_SCHEMA_OBSERVED",
        version = args[0],
        native_class = 1953259897,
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
    Console.WriteLine("GT_TERRAINLAYER_PUBLIC_SCHEMA {\"status\":\"INCONCLUSIVE_PUBLIC_SCHEMA\"}");
    return 2;
}

sealed class SchemaWalker(IUnityObjectBase root) : AssetWalker
{
    private static readonly string[] Fields = ["m_DiffuseTexture", "m_NormalMapTexture", "m_MaskMapTexture"];
    private sealed class Observation
    {
        public int Visits;
        public readonly List<string> Kinds = new();
    }
    private readonly Dictionary<string, Observation> observations = new(StringComparer.Ordinal);
    private string? active;
    public bool Balanced => active is null;
    private void Mark(string kind)
    {
        if (active is not null) observations[active].Kinds.Add(kind);
    }
    public override bool EnterField(IUnityAssetBase asset, string name)
    {
        if (!ReferenceEquals(asset, root)) return false;
        if (active is not null || observations.Count > 128) throw new InvalidOperationException();
        if (!observations.TryGetValue(name, out var row)) observations.Add(name,row=new Observation());
        row.Visits++;
        active=name;
        return true;
    }
    public override void ExitField(IUnityAssetBase asset,string name)
    {
        if (!ReferenceEquals(asset,root) || active != name) throw new InvalidOperationException();
        active=null;
    }
    public override bool EnterAsset(IUnityAssetBase asset)
    {
        if (ReferenceEquals(asset,root)) return true;
        Mark("mapping");
        return false;
    }
    public override bool EnterList<T>(IReadOnlyList<T> list)
    {
        Mark("list");
        return false;
    }
    public override void VisitPrimitive<T>(T value)
    {
        Mark("primitive");
    }
    public override void VisitPPtr<TAsset>(PPtr<TAsset> pptr)
    {
        bool texture=typeof(TAsset).Name=="ITexture2D";
        Mark(pptr.FileID==0 && pptr.PathID==0
             ? texture ? "texture2d_default_null_pointer" : "default_null_pointer"
             : "noncanonical_pointer");
    }
    public string State(string field)
    {
        if (!observations.TryGetValue(field,out var row)) return "absent";
        if (row.Visits!=1 || row.Kinds.Count!=1) return "unproven_shape";
        return row.Kinds[0];
    }
    public Dictionary<string,string> Selected() => Fields.ToDictionary(k=>k,State,StringComparer.Ordinal);
    public Dictionary<string,string> Summary() => observations.Keys.OrderBy(k=>k,StringComparer.Ordinal).ToDictionary(k=>k,State,StringComparer.Ordinal);
    public static void ManualControls(IUnityObjectBase root)
    {
        var w=new SchemaWalker(root);
        if (!w.EnterField(root,"m_DiffuseTexture")) throw new InvalidOperationException();
        w.VisitPrimitive(3);
        w.ExitField(root,"m_DiffuseTexture");
        if (!w.Balanced || w.State("m_DiffuseTexture")!="primitive" || w.State("m_NormalMapTexture")!="absent")
            throw new InvalidOperationException();
        if (!w.EnterField(root,"m_DiffuseTexture")) throw new InvalidOperationException();
        w.VisitPrimitive(4);
        w.ExitField(root,"m_DiffuseTexture");
        if (!w.Balanced || w.State("m_DiffuseTexture")!="unproven_shape")
            throw new InvalidOperationException();
    }
}
