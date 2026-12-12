// Static bounded count-only source candidate census. No game assembly execution.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const int N=8;
    private static readonly string[] Types={"UnityEngine.RenderSettings","UnityEngine.Shader","UnityEngine.Material","UnityEngine.MaterialPropertyBlock","UnityEngine.Rendering.CommandBuffer"};
    private static readonly HashSet<string> FogMembers=new(StringComparer.Ordinal){"fog","fogColor","fogDensity","fogStartDistance","fogEndDistance","fogMode"};
    private static void Need(bool b){if(!b)throw new InvalidOperationException("fog_contract");}
    private static int Category(MethodReference m)
    {
        var t=m.DeclaringType.FullName;var n=m.Name;
        if(t==Types[0]&&n.Length>4&&FogMembers.Contains(n[4..]))
            return n.StartsWith("set_",StringComparison.Ordinal)?0:n.StartsWith("get_",StringComparison.Ordinal)?1:-1;
        if(t==Types[1]&&n=="PropertyToID")return 2;
        if(t==Types[1]&&n.StartsWith("SetGlobal",StringComparison.Ordinal))return 3;
        if(t==Types[2]&&n.StartsWith("Set",StringComparison.Ordinal))return 4;
        if(t==Types[3]&&n.StartsWith("Set",StringComparison.Ordinal))return 5;
        if(t==Types[4]&&n.StartsWith("SetGlobal",StringComparison.Ordinal))return 6;
        if(t==Types[1]&&n=="Find")return 7;
        return -1;
    }
    private static (int,bool) Classify(Instruction i,Dictionary<string,HashSet<string>> owners)
    {
        if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference m)return (-1,false);
        int c=Category(m);if(c<0)return (-1,false);
        var t=m.DeclaringType;
        return(c,t is not TypeSpecification&&t.Scope is AssemblyNameReference a&&owners.TryGetValue(t.FullName,out var ids)&&ids.Count==1&&ids.Contains(a.FullName));
    }
    private static int Literal(Instruction i,string[] names)
    {
        if(i.OpCode.Code!=Code.Ldstr||i.Operand is not string s)return -1;
        return Array.IndexOf(names,s);
    }
    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Fixture",new Version(1,0)),"Fixture",ModuleKind.Dll);
        var m=a.MainModule;var engine=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var wrong=new AssemblyNameReference("UnityEngine.CoreModule",new Version(2,0));
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>{engine.FullName});
        MethodReference M(string t,string n,AssemblyNameReference scope){int j=t.LastIndexOf('.');return new MethodReference(n,m.TypeSystem.Void,new TypeReference(t[..j],t[(j+1)..],m,scope));}
        var tests=new (int,string,string)[]{(0,Types[0],"set_fogDensity"),(1,Types[0],"get_fogColor"),(2,Types[1],"PropertyToID"),(3,Types[1],"SetGlobalColor"),(4,Types[2],"SetFloat"),(5,Types[3],"SetVector"),(6,Types[4],"SetGlobalFloat"),(7,Types[1],"Find")};
        foreach(var (c,t,n) in tests)Need(Classify(Instruction.Create(OpCodes.Call,M(t,n,engine)),owners)==(c,true));
        Need(Classify(Instruction.Create(OpCodes.Call,M(Types[0],"set_fogDensity",wrong)),owners)==(0,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M(Types[0],"set_ambientIntensity",engine)),owners)==(-1,false));
        Need(Classify(Instruction.Create(OpCodes.Ldftn,M(Types[0],"set_fogDensity",engine)),owners)==(-1,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("Other.RenderSettings","set_fogDensity",engine)),owners)==(-1,false));
        var names=new[]{"_FogA","_FogB","_FogC","_FogD"};
        Need(Literal(Instruction.Create(OpCodes.Ldstr,"_FogB"),names)==1);
        Need(Literal(Instruction.Create(OpCodes.Ldstr,"_FogB_extra"),names)==-1);
        Need(Literal(Instruction.Create(OpCodes.Ldstr,"_fogb"),names)==-1);
        Need(Literal(Instruction.Create(OpCodes.Nop),names)==-1);
        owners[Types[0]].Add(wrong.FullName);
        Need(Classify(Instruction.Create(OpCodes.Call,M(Types[0],"set_fogDensity",engine)),owners)==(0,false));
        Console.WriteLine("GT_FOG_MANAGED_AUTHORED_CONTROLS_PASS=17");
    }
    private static object Census(string root,string privateNames)
    {
        var names=JsonSerializer.Deserialize<string[]>(File.ReadAllText(privateNames))!;
        Need(names.Length==4&&names.Distinct(StringComparer.Ordinal).Count()==4&&names.All(n=>n.Length is >0 and <=256));
        var paths=Directory.GetFiles(root,"*.dll",SearchOption.TopDirectoryOnly);Need(paths.Length==151);
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>());
        foreach(var path in paths.OrderBy(x=>x,StringComparer.Ordinal))
        {
            using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});
            Need(a.Modules.Count==1);
            if(a.Name.Name!="UnityEngine"&&!a.Name.Name.StartsWith("UnityEngine.",StringComparison.Ordinal))continue;
            foreach(var t in a.MainModule.GetTypes())if(owners.TryGetValue(t.FullName,out var ids))Need(ids.Add(a.Name.FullName));
        }
        using var game=AssemblyDefinition.ReadAssembly(Path.Combine(root,"Assembly-CSharp.dll"),new ReaderParameters{ReadSymbols=false,InMemory=true});
        Need(game.Name.Name=="Assembly-CSharp"&&game.Modules.Count==1);
        int methods=0,bodies=0,instructions=0,literalMethods=0,shaderFindLiterals=0,shaderFindCooccurrence=0;
        var literal=new int[4];var containing=new int[4];
        var exact=new int[N];var unresolved=new int[N];var methodCalls=new int[N];var sameMethod=new int[N];var sameShaderFindMethod=new int[N];
        foreach(var t in game.MainModule.GetTypes())
        foreach(var method in t.Methods)
        {
            Need(++methods<=200000);if(!method.HasBody)continue;bodies++;
            var seen=new HashSet<int>();var hits=new HashSet<int>();bool shader=false;
            foreach(var i in method.Body.Instructions)
            {
                Need(++instructions<=10000000);
                int l=Literal(i,names);if(l>=0){literal[l]++;hits.Add(l);}
                if(i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&s=="Hidden/BilateralBlur"){shader=true;shaderFindLiterals++;}
                var (cat,bound)=Classify(i,owners);if(cat<0)continue;
                if(bound){exact[cat]++;seen.Add(cat);}else unresolved[cat]++;
            }
            if(hits.Count>0)literalMethods++;
            foreach(var l in hits)containing[l]++;
            if(shader&&seen.Contains(7))shaderFindCooccurrence++;
            foreach(var cat in seen){methodCalls[cat]++;if(hits.Count>0)sameMethod[cat]++;if(shader)sameShaderFindMethod[cat]++;}
        }
        // Sort counts so even the private ordering of names is not exported.
        return new {status="OBSERVED_FOG_MANAGED_SOURCE_CANDIDATES",providers_read=paths.Length,game_assemblies_scanned=1,
            methods,bodies,instructions,private_names=names.Length,distinct_names_with_exact_literal=literal.Count(x=>x>0),
            exact_literal_sites=literal.Sum(),exact_literal_methods=literalMethods,sorted_per_name_literal_sites=literal.OrderBy(x=>x).ToArray(),
            sorted_per_name_containing_methods=containing.OrderBy(x=>x).ToArray(),shader_name_literal_sites=shaderFindLiterals,shader_find_same_method_count=shaderFindCooccurrence,
            target_type_definition_counts=Types.Select(t=>owners[t].Count).ToArray(),
            category_order=new[]{"fog_set","fog_get","property_to_id","shader_global_set","material_set","property_block_set","command_buffer_global_set","shader_find"},
            exact_declaring_type_call_sites=exact,unresolved_declaring_type_call_sites=unresolved,methods_with_exact_declaring_type_calls=methodCalls,
            exact_name_literal_same_method_counts=sameMethod,shader_name_literal_same_method_counts=sameShaderFindMethod,
            method_signature_resolution_verified=false,operand_dataflow_verified=false,engine_global_sources_verified=false,
            runtime_reachability_verified=false,scene_association_verified=false,private_names_or_IL_exported=false,production=false,game=false,device=false,XAPK=false};
    }
    public static int Main(string[] args)
    {
        try{if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}Need(args.Length==3);File.WriteAllText(args[2],JsonSerializer.Serialize(Census(args[0],args[1])));return 0;}
        catch{Console.Error.WriteLine("GT_FOG_MANAGED_CENSUS_INCONCLUSIVE");return 2;}
    }
}
