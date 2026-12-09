// Authenticated static CIL only. Never execute original code, emit names or IL.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    const long Size=3211776;
    const string Sha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    static readonly string[] Columns={"get_quality_level","set_quality_level","increase_quality_level","decrease_quality_level",
        "get_global_anisotropy","set_global_anisotropy","get_texture_aniso_level","set_texture_aniso_level","set_texture_global_aniso_limits","unadmitted_quality_member_shape"};
    static readonly string[] LiteralColumns={"0","1","2","3","4","5_to_16","outside_0_to_16","not_exact_adjacent"};
    static void Need(bool x){if(!x)throw new InvalidOperationException("contract");}
    static bool U(TypeReference t,string name)=>t.FullName=="UnityEngine."+name &&
        t.Scope is AssemblyNameReference a && (a.Name=="UnityEngine.CoreModule"||a.Name=="UnityEngine");
    static bool Sig(MethodReference m,params string[] p)=>m.Parameters.Select(x=>x.ParameterType.FullName).SequenceEqual(p);
    static bool Ret(MethodReference m,string name)=>m.ReturnType.FullName=="System."+name;
    static bool Qname(string n)=>n is "GetQualityLevel" or "SetQualityLevel" or "IncreaseLevel" or "DecreaseLevel" or "get_anisotropicFiltering" or "set_anisotropicFiltering";
    static bool Tname(string n)=>n is "get_anisoLevel" or "set_anisoLevel" or "SetGlobalAnisotropicFilteringLimits";
    static bool NoGeneric(MethodReference m)=>!m.HasGenericParameters&&m is not GenericInstanceMethod&&
        m.CallingConvention==MethodCallingConvention.Default&&!m.ExplicitThis;
    static int Category(MethodReference m)
    {
        bool q=U(m.DeclaringType,"QualitySettings"),t=U(m.DeclaringType,"Texture");
        bool candidate=(m.DeclaringType.FullName=="UnityEngine.QualitySettings"&&Qname(m.Name))||
            ((m.DeclaringType.FullName is "UnityEngine.Texture" or "UnityEngine.Texture2D" or "UnityEngine.Texture3D" or "UnityEngine.Cubemap" or "UnityEngine.RenderTexture")&&Tname(m.Name));
        if(!candidate)return -1;
        if(!NoGeneric(m))return 9;
        if(q&&!m.HasThis)
        {
            if(m.Name=="GetQualityLevel"&&Ret(m,"Int32")&&Sig(m))return 0;
            if(m.Name=="SetQualityLevel"&&Ret(m,"Void")&&(Sig(m,"System.Int32")||Sig(m,"System.Int32","System.Boolean")))return 1;
            if(m.Name=="IncreaseLevel"&&Ret(m,"Void")&&(Sig(m)||Sig(m,"System.Boolean")))return 2;
            if(m.Name=="DecreaseLevel"&&Ret(m,"Void")&&(Sig(m)||Sig(m,"System.Boolean")))return 3;
            if(m.Name=="get_anisotropicFiltering"&&U(m.ReturnType,"AnisotropicFiltering")&&Sig(m))return 4;
            if(m.Name=="set_anisotropicFiltering"&&Ret(m,"Void")&&m.Parameters.Count==1&&U(m.Parameters[0].ParameterType,"AnisotropicFiltering"))return 5;
        }
        if(t)
        {
            if(m.HasThis&&m.Name=="get_anisoLevel"&&Ret(m,"Int32")&&Sig(m))return 6;
            if(m.HasThis&&m.Name=="set_anisoLevel"&&Ret(m,"Void")&&Sig(m,"System.Int32"))return 7;
            if(!m.HasThis&&m.Name=="SetGlobalAnisotropicFilteringLimits"&&Ret(m,"Void")&&Sig(m,"System.Int32","System.Int32"))return 8;
        }
        return 9;
    }
    static int? Lit(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,
        Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
        Code.Ldc_I4_S when i.Operand is sbyte s=>s,Code.Ldc_I4 when i.Operand is int v=>v,_=>null};
    static int Bucket(int? v)=>v is null?7:v.Value>=0&&v.Value<=4?v.Value:v.Value>=5&&v.Value<=16?5:6;
    static HashSet<Instruction> Targets(MethodDefinition m)
    {
        var s=new HashSet<Instruction>();
        foreach(var i in m.Body.Instructions){
            if(i.Operand is Instruction t)s.Add(t);
            if(i.Operand is Instruction[] ts)foreach(var x in ts)s.Add(x);
        }return s;
    }
    static int? Adjacent(MethodDefinition owner,HashSet<Instruction> targets,int pos,int count)
    {
        var il=owner.Body.Instructions;
        if(owner.Body.HasExceptionHandlers||pos<count||count<1||count>2)return null;
        // A branch directly to the first constant is safe; entry after it is not.
        for(int j=pos-count+1;j<=pos;j++)if(targets.Contains(il[j]))return null;
        if(count==2&&Lit(il[pos-1]) is not (0 or 1))return null;
        return Lit(il[pos-count]);
    }
    static IEnumerable<TypeDefinition> Types(TypeDefinition t)
    {
        yield return t;
        foreach(var n in t.NestedTypes)foreach(var x in Types(n))yield return x;
    }
    static Dictionary<string,object> Census(ModuleDefinition mod)
    {
        var calls=new int[10];var refs=new int[10];var others=new int[10];
        var levels=new int[8];var aniso=new int[8];var texture=new int[8];
        int methods=0,insns=0,sites=0;
        foreach(var m in mod.Types.SelectMany(Types).SelectMany(t=>t.Methods))
        {
            if(!m.HasBody)continue;
            Need(++methods<=200000);
            var il=m.Body.Instructions;var targets=Targets(m);
            for(int j=0;j<il.Count;j++)
            {
                Need(++insns<=10000000);
                var i=il[j];if(i.Operand is not MethodReference mr)continue;
                int k=Category(mr);if(k<0)continue;sites++;
                if(i.OpCode.Code is Code.Call or Code.Callvirt)
                {
                    if(i.OpCode.Code==Code.Callvirt&&!mr.HasThis)k=9;
                    calls[k]++;
                    if(k==1)levels[Bucket(Adjacent(m,targets,j,mr.Parameters.Count))]++;
                    if(k==5)aniso[Bucket(Adjacent(m,targets,j,1))]++;
                    if(k==7)texture[Bucket(Adjacent(m,targets,j,1))]++;
                }
                else if(i.OpCode.Code is Code.Ldftn or Code.Ldvirtftn)refs[k]++;
                else others[k]++;
            }
        }
        Need(methods>0&&insns>0&&sites==calls.Sum()+refs.Sum()+others.Sum());
        Need(levels.Sum()==calls[1]&&aniso.Sum()==calls[5]&&texture.Sum()==calls[7]);
        return new(){
            ["status"]="OBSERVED_ORIGINAL_MANAGED_QUALITY_CALL_BOUNDARY",["method_bodies"]=methods,["instruction_count"]=insns,
            ["candidate_reference_sites"]=sites,["category_columns"]=Columns,["call_counts"]=calls,["function_reference_counts"]=refs,
            ["other_reference_counts"]=others,["literal_columns"]=LiteralColumns,["quality_level_argument_counts"]=levels,
            ["global_aniso_argument_counts"]=aniso,["texture_aniso_argument_counts"]=texture,
            ["runtime_quality_selection_verified"]=false,["control_flow_reachability_verified"]=false,
            ["reflection_native_other_assemblies_excluded"]=false,["original_assembly_executed"]=false,
            ["original_identifiers_exported"]=false,["original_payload_exported"]=false,["production"]=false,["device"]=false,["XAPK"]=false};
    }
    static void Pin(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length==Size&&f.LinkTarget==null);
        using var s=File.OpenRead(p);Need(Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant()==Sha);}
    static int Selftest()
    {
        using var m=ModuleDefinition.CreateModule("fixture",ModuleKind.Dll);
        var core=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));
        var fake=new AssemblyNameReference("Foreign",new Version(0,0));
        var q=new TypeReference("UnityEngine","QualitySettings",m,core);
        var a=new TypeReference("UnityEngine","AnisotropicFiltering",m,core,true);
        var t=new TypeReference("UnityEngine","Texture",m,core);
        MethodReference R(string n,TypeReference owner,TypeReference ret,bool instance,params TypeReference[] ps){
            var r=new MethodReference(n,ret,owner){HasThis=instance};foreach(var p in ps)r.Parameters.Add(new ParameterDefinition(p));return r;}
        var v=m.TypeSystem.Void;var i=m.TypeSystem.Int32;var b=m.TypeSystem.Boolean;
        var set=R("SetQualityLevel",q,v,false,i,b);var sa=R("set_anisotropicFiltering",q,v,false,a);var st=R("set_anisoLevel",t,v,true,i);
        int count=0;void Check(bool ok){Need(ok);count++;}
        Check(Category(set)==1);Check(Category(sa)==5);Check(Category(st)==7);
        Check(Category(R("GetQualityLevel",q,i,false))==0);
        Check(Category(R("IncreaseLevel",q,v,false,b))==2);Check(Category(R("DecreaseLevel",q,v,false))==3);
        Check(Category(R("get_anisotropicFiltering",q,a,false))==4);
        Check(Category(R("get_anisoLevel",t,i,true))==6);
        Check(Category(R("SetGlobalAnisotropicFilteringLimits",t,v,false,i,i))==8);
        Check(Category(R("SetQualityLevel",new TypeReference("UnityEngine","QualitySettings",m,fake),v,false,i))==9);
        Check(Category(R("set_anisotropicFiltering",q,v,false,i))==9);
        Check(Category(R("SetQualityLevel",q,v,true,i))==9);
        Check(Category(R("Unknown",q,v,false))==-1);
        Check(Bucket(-1)==6&&Bucket(16)==5&&Bucket(null)==7&&Bucket(4)==4);
        var td=new TypeDefinition("","Authored",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(td);
        var md=new MethodDefinition("Test",MethodAttributes.Static|MethodAttributes.Public,v);td.Methods.Add(md);
        var il=md.Body.GetILProcessor();
        il.Append(Instruction.Create(OpCodes.Ldc_I4_4));il.Append(Instruction.Create(OpCodes.Ldc_I4_1));il.Append(Instruction.Create(OpCodes.Call,set));
        il.Append(Instruction.Create(OpCodes.Ldc_I4_2));il.Append(Instruction.Create(OpCodes.Call,sa));
        il.Append(Instruction.Create(OpCodes.Ldftn,sa));il.Append(Instruction.Create(OpCodes.Pop));
        il.Append(Instruction.Create(OpCodes.Ldnull));il.Append(Instruction.Create(OpCodes.Ldc_I4_S,(sbyte)16));il.Append(Instruction.Create(OpCodes.Callvirt,st));
        il.Append(Instruction.Create(OpCodes.Ret));
        var targets=Targets(md);
        Check(Adjacent(md,targets,2,2)==4);Check(Adjacent(md,targets,4,1)==2);
        Check(Adjacent(md,targets,9,1)==16);
        targets.Add(md.Body.Instructions[1]);Check(Adjacent(md,targets,2,2)==null);
        var result=Census(m);
        Check(((int[])result["call_counts"])[1]==1&&((int[])result["call_counts"])[5]==1&&((int[])result["call_counts"])[7]==1);
        Check(((int[])result["function_reference_counts"])[5]==1);
        Check(((int[])result["quality_level_argument_counts"])[4]==1&&((int[])result["global_aniso_argument_counts"])[2]==1&&((int[])result["texture_aniso_argument_counts"])[5]==1);
        Check((int)result["candidate_reference_sites"]==4);
        Console.WriteLine("GT_ORIGINAL_MANAGED_QUALITY_CONTROLS_PASS="+count);return 0;
    }
    static int Main(string[] args)
    {
        try{
            if(args.Length==1&&args[0]=="--selftest")return Selftest();
            Need(args.Length==2);Pin(args[0]);Dictionary<string,object> result;
            using(var mod=ModuleDefinition.ReadModule(args[0],new ReaderParameters{ReadingMode=ReadingMode.Deferred,ReadSymbols=false}))result=Census(mod);
            Pin(args[0]);result["source_rehashed"]=true;result["source_bytes"]=Size;
            var json=JsonSerializer.Serialize(result);using(var w=new StreamWriter(new FileStream(args[1],FileMode.CreateNew)))w.WriteLine(json);
            Console.WriteLine("GT_ORIGINAL_MANAGED_QUALITY_CALLS "+json);return 0;
        }catch(Exception){Console.WriteLine("GT_ORIGINAL_MANAGED_QUALITY_INCONCLUSIVE");return 2;}
    }
}
