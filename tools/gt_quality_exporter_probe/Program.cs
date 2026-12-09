using System.Reflection;
using System.Text.Json;
using QualityLevel = AssetRipper.SourceGenerated.Enums.QualityLevel;
using BuildTargetGroup = AssetRipper.SourceGenerated.Extensions.BuildTargetGroup;
using AssetRipper.SourceGenerated.Extensions;

static void Need(bool ok, string code) {
    if (!ok) throw new InvalidOperationException(code);
}
var method = typeof(QualitySettingsExtensions).GetMethod("SetDefaultPlatformQuality",
    BindingFlags.Static | BindingFlags.NonPublic);
Need(method != null && method.ReturnType == typeof(void) && method.GetParameters().Length == 1, "method");
var type = method!.GetParameters()[0].ParameterType;
var count = type.GetProperty("Count")!;
var getKey = type.GetMethod("GetKey", new[]{typeof(int)})!;
var getValue = type.GetMethod("GetValue", new[]{typeof(int)})!;
var setValue = type.GetMethod("SetValue", new[]{typeof(int),typeof(int)})!;
var add = type.GetMethod("Add",new[]{getKey.ReturnType,typeof(int)})!;
Need(count != null && getKey != null && getValue != null && setValue != null && add != null, "dictionary_shape");
object NewMap() => Activator.CreateInstance(type)!;
int Count(object map) => (int)count.GetValue(map)!;
void Rebuild(object map) => method.Invoke(null, new[]{map});
SortedDictionary<string,int> Read(object map) {
    var result = new SortedDictionary<string,int>(StringComparer.Ordinal);
    for(int i=0;i<Count(map);i++) {
        string key = getKey.Invoke(map,new object[]{i})!.ToString()!;
        int value = (int)getValue.Invoke(map,new object[]{i})!;
        Need(result.TryAdd(key,value), "duplicate");
    }
    return result;
}
var enums = new SortedDictionary<string,int>(StringComparer.Ordinal) {
    ["Simple"]=(int)QualityLevel.Simple,
    ["Good"]=(int)QualityLevel.Good,
    ["Fantastic"]=(int)QualityLevel.Fantastic
};
var input = new (BuildTargetGroup group,string label)[] {
    (BuildTargetGroup.Android,"Simple"),(BuildTargetGroup.N3DS,"Fantastic"),
    (BuildTargetGroup.Switch,"Fantastic"),(BuildTargetGroup.PS4,"Fantastic"),
    (BuildTargetGroup.PSM,"Fantastic"),(BuildTargetGroup.PSP2,"Simple"),
    (BuildTargetGroup.Standalone,"Fantastic"),(BuildTargetGroup.Tizen,"Simple"),
    (BuildTargetGroup.WebGL,"Good"),(BuildTargetGroup.WiiU,"Fantastic"),
    (BuildTargetGroup.Metro,"Fantastic"),(BuildTargetGroup.XboxOne,"Fantastic"),
    (BuildTargetGroup.iOS,"Simple"),(BuildTargetGroup.tvOS,"Simple")
};
var expected = new SortedDictionary<string,int>(StringComparer.Ordinal);
foreach(var (g,label) in input) Need(expected.TryAdd(g.ToExportString(),enums[label]),"key");
Need(expected.Count==14,"expected_count");
var map=NewMap();
Need(Count(map)==0,"empty");
Rebuild(map);
var first=Read(map);
Need(first.SequenceEqual(expected),"first");
setValue.Invoke(map,new object[]{0,-999});
Need((int)getValue.Invoke(map,new object[]{0})! == -999,"mutated");
Rebuild(map);
Need(Read(map).SequenceEqual(first),"replace_existing");
add.Invoke(map,new[]{getKey.Invoke(map,new object[]{0}), (object)(-998)});
Need(Count(map)==15,"seed_duplicate");
Rebuild(map);
Need(Read(map).SequenceEqual(first),"clear_duplicate");
var second=NewMap();
Rebuild(second);
Need(Read(second).SequenceEqual(first),"repeat");
int valid=first.Values.Count(v=>v>=0&&v<5);
int invalid=first.Count-valid;
Need(valid==6 && invalid==8,"actual_count_partition");
Need(first["Standalone"]<0||first["Standalone"]>=5,"standalone_invalid");
Need(first["Android"]>=0&&first["Android"]<5,"android_valid");
Console.WriteLine("GT_QUALITY_EXPORTER_EXACT_MAP "+JsonSerializer.Serialize(new {
    status="OBSERVED_PUBLIC_EXPORTER_EXACT_DEFAULT_TABLE",
    exact_enums=enums, public_map=first, public_entries=first.Count,
    valid_for_five=valid, invalid_for_five=invalid,
    clear_rebuild_controls=4, repeated_table_exact=true,
    original_private_rows_compared=false,original_runtime_verified=false,
    production=false,device=false,XAPK=false
}));
