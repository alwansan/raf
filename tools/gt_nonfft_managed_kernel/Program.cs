// Bounded static call operands; no original code execution or receiver identity inference.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program {
    const string DllSha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    static void Need(bool b){if(!b)throw new InvalidOperationException();}
    static bool U(TypeReference t)=>t.FullName=="UnityEngine.ComputeShader" && t.Scope?.Name is "UnityEngine.CoreModule" or "UnityEngine" or "UnityEngine.dll";
    static bool Sig(MethodReference m,params string[] args)=>m.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(args);
    static int Api(Instruction i){
        if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference m||!m.HasThis||!U(m.DeclaringType))return -1;
        if(m.Name=="FindKernel"&&m.ReturnType.FullName=="System.Int32"&&Sig(m,"System.String"))return 0;
        if(m.Name=="HasKernel"&&m.ReturnType.FullName=="System.Boolean"&&Sig(m,"System.String"))return 1;
        if(m.Name=="Dispatch"&&m.ReturnType.FullName=="System.Void"&&Sig(m,"System.Int32","System.Int32","System.Int32","System.Int32"))return 2;
        if(m.Name=="GetKernelThreadGroupSizes"&&m.ReturnType.FullName=="System.Void"&&Sig(m,"System.Int32","System.UInt32&","System.UInt32&","System.UInt32&"))return 3;
        if(m.Name is "EnableKeyword" or "DisableKeyword" or "IsKeywordEnabled" or "SetKeyword")return 4;
        return 5;
    }
    static IEnumerable<TypeDefinition> Types(TypeDefinition t){yield return t;foreach(var n in t.NestedTypes)foreach(var v in Types(n))yield return v;}
    static HashSet<Instruction> Entrances(MethodDefinition m){
        var result=new HashSet<Instruction>();
        foreach(var i in m.Body.Instructions){
            if(i.Operand is Instruction x)result.Add(x);
            if(i.Operand is Instruction[] xs)foreach(var y in xs)result.Add(y);
        }return result;
    }
    static bool Chain(MethodDefinition m,HashSet<Instruction> ent,int first,int last){
        if(m.Body.HasExceptionHandlers||first<0||last>=m.Body.Instructions.Count||first>last)return false;
        for(int j=first+1;j<=last;j++)if(ent.Contains(m.Body.Instructions[j]))return false;
        return true;
    }
    static string? Literal(MethodDefinition m,HashSet<Instruction> e,int i){
        var il=m.Body.Instructions;return i>0&&Chain(m,e,i-1,i)&&il[i-1].OpCode.Code==Code.Ldstr?il[i-1].Operand as string:null;
    }
    static int? ConstInt(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,
        Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
        Code.Ldc_I4_S=>i.Operand is sbyte s?s:null,Code.Ldc_I4=>i.Operand is int v?v:null,_=>null};
    static int? DispatchIndex(MethodDefinition m,HashSet<Instruction> ent,int i){
        if(!Chain(m,ent,i-4,i))return null;
        var il=m.Body.Instructions;return Enumerable.Range(i-4,4).All(j=>ConstInt(il[j]).HasValue)?ConstInt(il[i-4]):null;
    }
    static int Cat(string? s,Dictionary<string,int[]> names){
        if(s is null)return 0;
        if(!names.TryGetValue(s,out var c))return 1;
        return c.Length!=1?5:c[0]+2;
    }
    static object Scan(AssemblyDefinition asm,JsonElement q){
        var rows=q.GetProperty("rows").EnumerateArray().Select(x=>(name:x.GetProperty("name").GetString()??"",category:x.GetProperty("category").GetInt32(),obj:x.GetProperty("object_index").GetInt32(),ord:x.GetProperty("ordinals").EnumerateArray().Select(v=>v.GetInt32()).ToArray())).ToArray();
        Need(rows.Length>=15&&rows.Length<=34&&rows.All(r=>r.name.Length>0&&r.name.Length<=256&&r.category>=0&&r.category<=2&&r.obj>=0&&r.obj<9&&r.ord.Length>0&&r.ord.Distinct().Count()==r.ord.Length));
        Need(rows.Count(r=>r.category==1)==10&&rows.Count(r=>r.category==2)==4&&rows.Where(r=>r.category==2).All(r=>r.ord.Length==3));
        var names=rows.GroupBy(r=>r.name,StringComparer.Ordinal).ToDictionary(g=>g.Key,g=>g.Select(r=>r.category).ToArray(),StringComparer.Ordinal);
        int[] api=new int[6],literals=new int[6],dispatch=new int[4],sameMethod=new int[6];
        int[][] nameCalls={new int[6],new int[6]};
        var repeatedNames=new HashSet<string>(StringComparer.Ordinal);
        int types=0,methods=0,instructions=0;
        foreach(var module in asm.Modules)foreach(var t in module.Types.SelectMany(Types)){
            Need(++types<=50000);
            foreach(var m in t.Methods.Where(x=>x.HasBody)){
                Need(++methods<=100000);var il=m.Body.Instructions;instructions+=il.Count;Need(instructions<=5000000);
                var ent=Entrances(m);var methodApi=new bool[6];bool repeatedLiteral=false;
                for(int i=0;i<il.Count;i++){
                    var ins=il[i];
                    if(ins.OpCode.Code==Code.Ldstr&&ins.Operand is string s){
                        int c=Cat(s,names);literals[c]++;
                        repeatedLiteral|=c==4;
                    }
                    int a=Api(ins);if(a<0)continue;api[a]++;methodApi[a]=true;
                    if(a<=1){string? lit=Literal(m,ent,i);int c=Cat(lit,names);nameCalls[a][c]++;if(c==4&&lit!=null)repeatedNames.Add(lit);}
                    if(a==2){var k=DispatchIndex(m,ent,i);dispatch[!k.HasValue?0:k.Value<0?1:k.Value<12?2:3]++;}
                }
                if(repeatedLiteral)for(int j=0;j<6;j++)if(methodApi[j])sameMethod[j]++;
            }
        }
        return new {status="COMPLETE_NONFFT_MANAGED_KERNEL_CALL_CENSUS",types,methods,instructions,source_nonfft_groups=14,source_repeated_groups=4,global_name_buckets=names.Count,
            literal_categories=literals,api_counts=api,find_has_literal_categories=nameCalls,dispatch_constant_suffix_categories=dispatch,methods_with_unique_repeated_literal_and_api=sameMethod,
            repeated_names_with_exact_typed_name_call=repeatedNames.Count,static_adjacency_only=true,receiver_identity_verified=false,original_runtime_indices_verified=false,original_selector_semantics_verified=false,
            original_resource_bindings_verified=false,dispatch_executed=false,production=false,unity=false,device=false,XAPK=false};
    }
    static void SelfTest(){
        using var mod=ModuleDefinition.CreateModule("fixture",ModuleKind.Dll);var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var cs=new TypeReference("UnityEngine","ComputeShader",mod,scope);
        var find=new MethodReference("FindKernel",mod.TypeSystem.Int32,cs){HasThis=true};find.Parameters.Add(new ParameterDefinition(mod.TypeSystem.String));
        var f=new MethodDefinition("Fixture",MethodAttributes.Static,mod.TypeSystem.Void);var il=f.Body.GetILProcessor();
        var lit=Instruction.Create(OpCodes.Ldstr,"fixture");var call=Instruction.Create(OpCodes.Callvirt,find);il.Append(lit);il.Append(call);
        Need(Api(call)==0);Need(Literal(f,Entrances(f),1)=="fixture");Need(Literal(f,new HashSet<Instruction>{call},1)==null);
        Need(ConstInt(Instruction.Create(OpCodes.Ldc_I4_S,(sbyte)11))==11&&ConstInt(Instruction.Create(OpCodes.Ldc_I4_M1))==-1);
        var d=new Dictionary<string,int[]>(StringComparer.Ordinal){{"a",new[]{2}},{"b",new[]{0,2}}};Need(Cat("a",d)==4&&Cat("b",d)==5&&Cat(null,d)==0&&Cat("unknown",d)==1);
        var disp=new MethodReference("Dispatch",mod.TypeSystem.Void,cs){HasThis=true};for(int i=0;i<4;i++)disp.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));
        var g=new MethodDefinition("DispatchFixture",MethodAttributes.Static,mod.TypeSystem.Void);var gl=g.Body.GetILProcessor();
        gl.Append(Instruction.Create(OpCodes.Ldc_I4_6));for(int i=0;i<3;i++)gl.Append(Instruction.Create(OpCodes.Ldc_I4_1));var dc=Instruction.Create(OpCodes.Callvirt,disp);gl.Append(dc);
        Need(Api(dc)==2&&DispatchIndex(g,Entrances(g),4)==6);Need(DispatchIndex(g,new HashSet<Instruction>{dc},4)==null);
        var fake=new TypeReference("UnityEngine","ComputeShader",mod,mod);var wrong=new MethodReference("FindKernel",mod.TypeSystem.Int32,fake){HasThis=true};wrong.Parameters.Add(new ParameterDefinition(mod.TypeSystem.String));Need(Api(Instruction.Create(OpCodes.Callvirt,wrong))==-1);
        Console.WriteLine("GT_NONFFT_MANAGED_KERNEL_SELFTEST_PASS checks=8");
    }
    static int Main(string[] args){
        try{
            if(args.Length==1&&args[0]=="--selftest"){SelfTest();return 0;}
            Need(args.Length==3&&!File.Exists(args[2]));
            using(var f=File.OpenRead(args[0]))Need(f.Length==3211776&&Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant()==DllSha);
            using var q=JsonDocument.Parse(File.ReadAllText(args[1]));using var asm=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{ReadingMode=ReadingMode.Deferred});
            var json=JsonSerializer.Serialize(Scan(asm,q.RootElement));using(var s=new FileStream(args[2],FileMode.CreateNew))using(var w=new StreamWriter(s))w.WriteLine(json);
            Console.WriteLine("GT_NONFFT_MANAGED_KERNEL_CALL_CENSUS "+json);return 0;
        }catch{Console.WriteLine("GT_NONFFT_MANAGED_KERNEL_CALL_INCONCLUSIVE");return 2;}
    }
}
