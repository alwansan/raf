// Static, count-only original game assembly direct-call candidate census.
// No managed code execution, method resolution, receiver or scene reachability claim.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const int N=10;
    private static readonly HashSet<string> EngineAssemblies=new(StringComparer.Ordinal)
        {"UnityEngine","UnityEngine.CoreModule","UnityEngine.UnityEngineModule","UnityEngine.RenderingModule","UnityEngine.GIModule"};
    private static readonly HashSet<string> Types=new(StringComparer.Ordinal)
        {"UnityEngine.RenderSettings","UnityEngine.DynamicGI","UnityEngine.Light","UnityEngine.GameObject","UnityEngine.LightProbes",
         "UnityEngine.Rendering.SphericalHarmonicsL2","UnityEngine.Shader","UnityEngine.MaterialPropertyBlock"};
    private static void Need(bool value){if(!value)throw new InvalidOperationException("census_contract");}
    private static bool Bound(TypeReference t,Dictionary<string,HashSet<string>> owners)
    {
        return t is not TypeSpecification&&t.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name)&&
            owners.TryGetValue(t.FullName,out var identities)&&identities.Count==1&&identities.Contains(a.FullName);
    }
    private static int Category(MethodReference m)
    {
        var t=m.DeclaringType.FullName;var n=m.Name;
        if(t=="UnityEngine.RenderSettings")
        {
            if(n=="set_ambientProbe")return 0;
            if(n is "set_ambientMode" or "set_ambientIntensity" or "set_ambientLight" or "set_ambientSkyColor" or "set_ambientEquatorColor" or "set_ambientGroundColor")return 1;
            if(n is "set_sun" or "set_skybox" or "set_reflectionIntensity" or "set_customReflection")return 2;
        }
        if(t=="UnityEngine.DynamicGI"&&n is "UpdateEnvironment" or "SetEmissive" or "UpdateMaterials")return 3;
        if(t=="UnityEngine.Light"&&n.StartsWith("set_",StringComparison.Ordinal))return 4;
        if(t=="UnityEngine.GameObject"&&n=="AddComponent"&&m is GenericInstanceMethod g&&g.GenericArguments.Count==1&&g.GenericArguments[0].FullName=="UnityEngine.Light")return 5;
        if(t=="UnityEngine.LightProbes"&&(n=="set_bakedProbes"||n is "Tetrahedralize" or "TetrahedralizeAsync"))return 6;
        if(t=="UnityEngine.Rendering.SphericalHarmonicsL2"&&n is "set_Item" or "AddAmbientLight" or "AddDirectionalLight" or "Clear")return 7;
        if(t=="UnityEngine.Shader"&&n.StartsWith("SetGlobal",StringComparison.Ordinal))return 8;
        if(t=="UnityEngine.MaterialPropertyBlock"&&n.StartsWith("Set",StringComparison.Ordinal))return 9;
        return -1;
    }
    private static (int category,bool exact) Classify(Instruction i,Dictionary<string,HashSet<string>> owners)
    {
        if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference m)return (-1,false);
        int c=Category(m);if(c<0)return (-1,false);
        bool exact=Bound(m.DeclaringType,owners);
        if(c==5)exact=exact&&m is GenericInstanceMethod g&&Bound(g.GenericArguments[0],owners);
        return(c,exact);
    }
    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var engine=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>{engine.FullName});
        TypeReference T(string full,AssemblyNameReference scope)
        {int i=full.LastIndexOf('.');return new TypeReference(full[..i],full[(i+1)..],m,scope);}
        MethodReference M(string t,string n,AssemblyNameReference? scope=null)=>new MethodReference(n,m.TypeSystem.Void,T(t,scope??engine));
        var rows=new (string type,string name,int index)[]{
            ("UnityEngine.RenderSettings","set_ambientProbe",0),("UnityEngine.RenderSettings","set_ambientSkyColor",1),
            ("UnityEngine.RenderSettings","set_sun",2),("UnityEngine.DynamicGI","UpdateEnvironment",3),
            ("UnityEngine.Light","set_color",4),("UnityEngine.LightProbes","Tetrahedralize",6),
            ("UnityEngine.Rendering.SphericalHarmonicsL2","AddDirectionalLight",7),
            ("UnityEngine.Shader","SetGlobalVector",8),("UnityEngine.MaterialPropertyBlock","SetVector",9)};
        foreach(var r in rows)Need(Classify(Instruction.Create(OpCodes.Call,M(r.type,r.name)),owners)==(r.index,true));
        var add=M("UnityEngine.GameObject","AddComponent");add.GenericParameters.Add(new GenericParameter("T",add));
        var gi=new GenericInstanceMethod(add);gi.GenericArguments.Add(T("UnityEngine.Light",engine));
        Need(Classify(Instruction.Create(OpCodes.Callvirt,gi),owners)==(5,true));
        var wrong=new AssemblyNameReference("UnityEngine.CoreModule",new Version(2,0));
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.RenderSettings","set_ambientProbe",wrong)),owners)==(0,false));
        gi.GenericArguments[0]=T("UnityEngine.Light",wrong);
        Need(Classify(Instruction.Create(OpCodes.Callvirt,gi),owners)==(5,false));
        Need(Classify(Instruction.Create(OpCodes.Ldftn,M("UnityEngine.RenderSettings","set_ambientProbe")),owners)==(-1,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.RenderSettings","get_ambientProbe")),owners)==(-1,false));
        owners["UnityEngine.Shader"].Add(wrong.FullName);
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.Shader","SetGlobalVector")),owners)==(8,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("Other.Light","set_color")),owners)==(-1,false));
        Console.WriteLine("GT_MANAGED_LIGHT_PROVIDER_SELFTEST_PASS=16");
    }
    private static object Census(string root)
    {
        var paths=Directory.GetFiles(root,"*.dll",SearchOption.TopDirectoryOnly);
        Need(paths.Length==151);
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>());
        int providers=0;
        foreach(var path in paths.OrderBy(x=>x,StringComparer.Ordinal))
        {
            using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});
            Need(a.Modules.Count==1);providers++;
            if(!EngineAssemblies.Contains(a.Name.Name))continue;
            foreach(var t in a.MainModule.GetTypes())
                if(owners.TryGetValue(t.FullName,out var identities))Need(identities.Add(a.Name.FullName));
        }
        using var game=AssemblyDefinition.ReadAssembly(Path.Combine(root,"Assembly-CSharp.dll"),new ReaderParameters{ReadSymbols=false,InMemory=true});
        Need(game.Name.Name=="Assembly-CSharp"&&game.Modules.Count==1);
        int methods=0,bodies=0;long instructions=0;
        var exact=new int[N];var unresolved=new int[N];var containing=new int[N];
        foreach(var t in game.MainModule.GetTypes())
            foreach(var method in t.Methods)
            {
                Need(++methods<=200000);
                if(!method.HasBody)continue;
                bodies++;var seen=new HashSet<int>();
                foreach(var i in method.Body.Instructions)
                {
                    Need(++instructions<=10000000);
                    var (category,bound)=Classify(i,owners);
                    if(category<0)continue;
                    if(bound){exact[category]++;seen.Add(category);}else unresolved[category]++;
                }
                foreach(var c in seen)containing[c]++;
            }
        return new {status="OBSERVED_STATIC_MANAGED_LIGHT_PROVIDER_CANDIDATES",providers_read=providers,game_assemblies_scanned=1,
            target_type_definition_counts=Types.OrderBy(x=>x,StringComparer.Ordinal).Select(t=>owners[t].Count).ToArray(),
            methods,bodies,instructions,exact_declaring_type_call_sites=exact,unresolved_declaring_type_call_sites=unresolved,
            methods_with_exact_declaring_type_call_sites=containing,method_signature_resolution_verified=false,
            runtime_reachability_verified=false,scene_association_verified=false,actual_sh_values_verified=false,
            production=false,device=false,XAPK=false};
    }
    public static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==2);var report=Census(args[0]);File.WriteAllText(args[1],JsonSerializer.Serialize(report));return 0;
        }
        catch{Console.Error.WriteLine("GT_MANAGED_LIGHT_PROVIDER_INCONCLUSIVE");return 2;}
    }
}
