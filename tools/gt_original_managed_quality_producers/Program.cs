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
    // Bounded operand provenance, not general CIL dataflow or runtime reachability.
    static readonly string[] ProducerColumns={"literal","typed_parameter","typed_local_literal","typed_local_unresolved",
        "typed_static_field","typed_instance_field","typed_call_result","conversion_or_arithmetic","other_or_type_unproven",
        "control_boundary","boolean_tail_unresolved"};
    static int LocalIndex(Instruction i,bool store)
    {
        var c=i.OpCode.Code;
        if(store)return c switch{Code.Stloc_0=>0,Code.Stloc_1=>1,Code.Stloc_2=>2,Code.Stloc_3=>3,
            Code.Stloc or Code.Stloc_S when i.Operand is VariableDefinition v=>v.Index,_=>-1};
        return c switch{Code.Ldloc_0=>0,Code.Ldloc_1=>1,Code.Ldloc_2=>2,Code.Ldloc_3=>3,
            Code.Ldloc or Code.Ldloc_S when i.Operand is VariableDefinition v=>v.Index,_=>-1};
    }
    static ParameterDefinition? Param(MethodDefinition m,Instruction i)
    {
        if(i.OpCode.Code is Code.Ldarg or Code.Ldarg_S)return i.Operand as ParameterDefinition;
        int n=i.OpCode.Code switch{Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,_=>-1};
        if(n<0)return null;
        if(m.HasThis)n--;
        return n>=0&&n<m.Parameters.Count?m.Parameters[n]:null;
    }
    static bool Typed(TypeReference t,string name)=>t.FullName=="System."+name&&t.MetadataType==
        (name=="Boolean"?MetadataType.Boolean:MetadataType.Int32);
    static bool IndependentBool(MethodDefinition m,Instruction i)
    {
        if(Lit(i) is 0 or 1)return true;
        var p=Param(m,i);if(p is not null&&Typed(p.ParameterType,"Boolean"))return true;
        int n=LocalIndex(i,false);
        if(n>=0&&n<m.Body.Variables.Count&&Typed(m.Body.Variables[n].VariableType,"Boolean"))return true;
        if(i.OpCode.Code==Code.Ldsfld&&i.Operand is FieldReference f&&Typed(f.FieldType,"Boolean"))return true;
        return i.OpCode.Code==Code.Call&&i.Operand is MethodReference r&&!r.HasThis&&NoGeneric(r)&&r.Parameters.Count==0&&Typed(r.ReturnType,"Boolean");
    }
    static int? SingleLocalLiteral(MethodDefinition m,HashSet<Instruction> targets,int load,int n)
    {
        var il=m.Body.Instructions;
        if(m.Body.HasExceptionHandlers)return null;
        int store=-1;
        for(int j=0;j<il.Count;j++){
            var i=il[j];
            if((i.OpCode.Code is Code.Ldloca or Code.Ldloca_S)&&i.Operand is VariableDefinition v&&v.Index==n)return null;
            if(LocalIndex(i,true)==n){if(store>=0)return null;store=j;}
        }
        if(store<=0||store>=load)return null;
        var val=Lit(il[store-1]);if(val is null)return null;
        for(int j=store;j<=load;j++){
            if(targets.Contains(il[j]))return null;
            if(j<load&&il[j].OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw)return null;
        }
        return val;
    }
    static (int kind,int? value) Producer(MethodDefinition m,HashSet<Instruction> targets,int call,int argc)
    {
        var il=m.Body.Instructions;
        if(m.Body.HasExceptionHandlers||call<argc||argc<1||argc>2)return (9,null);
        int pos=call-1;
        if(argc==2){
            if(targets.Contains(il[call])||targets.Contains(il[pos]))return (9,null);
            if(!IndependentBool(m,il[pos]))return (10,null);
            pos--;
        }
        for(int j=pos+1;j<=call;j++)if(targets.Contains(il[j]))return (9,null);
        var i=il[pos];var lit=Lit(i);if(lit is not null)return (0,lit);
        var p=Param(m,i);if(p is not null&&Typed(p.ParameterType,"Int32"))return (1,null);
        int n=LocalIndex(i,false);
        if(n>=0&&n<m.Body.Variables.Count&&Typed(m.Body.Variables[n].VariableType,"Int32")){
            var v=SingleLocalLiteral(m,targets,pos,n);return v is null?(3,null):(2,v);
        }
        if(i.Operand is FieldReference field&&Typed(field.FieldType,"Int32")){
            if(i.OpCode.Code==Code.Ldsfld)return (4,null);
            if(i.OpCode.Code==Code.Ldfld)return (5,null);
        }
        if(i.OpCode.Code is Code.Call or Code.Callvirt&&i.Operand is MethodReference mr&&
            NoGeneric(mr)&&Typed(mr.ReturnType,"Int32")&&(i.OpCode.Code!=Code.Callvirt||mr.HasThis))return (6,null);
        if(i.OpCode.Code is Code.Conv_I4 or Code.Conv_Ovf_I4 or Code.Conv_Ovf_I4_Un or Code.Add or Code.Sub or Code.Mul
            or Code.Div or Code.Div_Un or Code.Rem or Code.Rem_Un or Code.And or Code.Or or Code.Xor or Code.Shl or Code.Shr or Code.Shr_Un or Code.Neg or Code.Not)return (7,null);
        return (8,null);
    }
    static Dictionary<string,object> UnknownProducers(ModuleDefinition mod)
    {
        var kinds=new[]{new int[11],new int[11]};var literal=new[]{new int[8],new int[8]};
        var setterOwners=new[]{new HashSet<MethodDefinition>(),new HashSet<MethodDefinition>()};
        var all=mod.Types.SelectMany(Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        foreach(var m in all)
        {
            var il=m.Body.Instructions;var targets=Targets(m);
            for(int j=0;j<il.Count;j++){
                var i=il[j];if(i.Operand is not MethodReference mr||i.OpCode.Code is not (Code.Call or Code.Callvirt))continue;
                if(i.OpCode.Code==Code.Callvirt&&!mr.HasThis)continue;
                int k=Category(mr);int group=k==1?0:k==7?1:-1;
                if(group<0||Adjacent(m,targets,j,k==1?mr.Parameters.Count:1) is not null)continue;
                var p=Producer(m,targets,j,k==1?mr.Parameters.Count:1);
                kinds[group][p.kind]++;literal[group][Bucket(p.value)]++;setterOwners[group].Add(m);
            }
        }
        var direct=new int[2];var ftn=new int[2];var callers=new[]{new HashSet<MethodDefinition>(),new HashSet<MethodDefinition>()};
        foreach(var m in all)foreach(var i in m.Body.Instructions){
            if(i.Operand is not MethodReference mr||mr is GenericInstanceMethod)continue;
            // Only same-module exact method definitions; no external resolver.
            MethodDefinition? target=mr as MethodDefinition;
            if(target is null&&ReferenceEquals(mr.DeclaringType.Scope,mod))target=mr.Resolve();
            if(target is null||!ReferenceEquals(target.Module,mod))continue;
            for(int g=0;g<2;g++)if(setterOwners[g].Contains(target)){
                if(i.OpCode.Code is Code.Call or Code.Callvirt){direct[g]++;callers[g].Add(m);}
                else if(i.OpCode.Code is Code.Ldftn or Code.Ldvirtftn)ftn[g]++;
            }
        }
        return new(){["group_columns"]=new[]{"quality_level","texture_aniso"},["producer_columns"]=ProducerColumns,
            ["producer_counts"]=kinds,["literal_columns"]=LiteralColumns,["bounded_literal_counts"]=literal,
            ["distinct_setter_owner_methods"]=setterOwners.Select(x=>x.Count).ToArray(),
            ["direct_same_module_caller_sites"]=direct,["distinct_direct_same_module_callers"]=callers.Select(x=>x.Count).ToArray(),
            ["same_module_function_reference_sites"]=ftn,["whole_program_dataflow_verified"]=false,
            ["actual_call_order_verified"]=false,["runtime_quality_selection_verified"]=false,
            ["original_assembly_executed"]=false,["production"]=false,["device"]=false,["XAPK"]=false};
    }
    static int ProducerControls()
    {
        using var mod=ModuleDefinition.CreateModule("producer_fixture",ModuleKind.Dll);
        var td=new TypeDefinition("","Fixture",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(td);
        MethodDefinition Make(string name){
            var m=new MethodDefinition(name,MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Void);
            td.Methods.Add(m);return m;}
        var core=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));
        var qt=new TypeReference("UnityEngine","QualitySettings",mod,core);
        var set=new MethodReference("SetQualityLevel",mod.TypeSystem.Void,qt){HasThis=false};
        set.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));set.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Boolean));
        int n=0;void Check(bool ok){Need(ok);n++;}
        var m=Make("Local");var v=new VariableDefinition(mod.TypeSystem.Int32);m.Body.Variables.Add(v);
        var p=m.Body.GetILProcessor();
        p.Append(Instruction.Create(OpCodes.Ldc_I4_4));p.Append(Instruction.Create(OpCodes.Stloc,v));
        p.Append(Instruction.Create(OpCodes.Ldloc,v));p.Append(Instruction.Create(OpCodes.Ldc_I4_1));p.Append(Instruction.Create(OpCodes.Call,set));p.Append(Instruction.Create(OpCodes.Ret));
        Check(Producer(m,Targets(m),4,2)==(2,4));Check(Adjacent(m,Targets(m),4,2)==null);
        var ts=Targets(m);ts.Add(m.Body.Instructions[2]);Check(Producer(m,ts,4,2)==(3,null));
        ts.Add(m.Body.Instructions[3]);Check(Producer(m,ts,4,2)==(9,null));
        var par=Make("Parameter");par.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));par.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Boolean));
        p=par.Body.GetILProcessor();p.Append(Instruction.Create(OpCodes.Ldarg_0));p.Append(Instruction.Create(OpCodes.Ldarg_1));p.Append(Instruction.Create(OpCodes.Call,set));p.Append(Instruction.Create(OpCodes.Ret));
        Check(Producer(par,Targets(par),2,2)==(1,null));Check(IndependentBool(par,par.Body.Instructions[1]));
        par.Body.Instructions[1].OpCode=OpCodes.Ldc_I4_2;
        Check(Producer(par,Targets(par),2,2)==(10,null));par.Body.Instructions[1].OpCode=OpCodes.Ldarg_1;
        var fld=new FieldDefinition("I",FieldAttributes.Static|FieldAttributes.Public,mod.TypeSystem.Int32);td.Fields.Add(fld);
        var b=Make("Field");p=b.Body.GetILProcessor();p.Append(Instruction.Create(OpCodes.Ldsfld,fld));p.Append(Instruction.Create(OpCodes.Ldc_I4_0));p.Append(Instruction.Create(OpCodes.Call,set));p.Append(Instruction.Create(OpCodes.Ret));
        Check(Producer(b,Targets(b),2,2)==(4,null));
        var getter=new MethodDefinition("Value",MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Int32);td.Methods.Add(getter);
        p=getter.Body.GetILProcessor();p.Append(Instruction.Create(OpCodes.Ldc_I4_3));p.Append(Instruction.Create(OpCodes.Ret));
        var call=Make("Call");p=call.Body.GetILProcessor();p.Append(Instruction.Create(OpCodes.Call,getter));p.Append(Instruction.Create(OpCodes.Ldc_I4_0));p.Append(Instruction.Create(OpCodes.Call,set));p.Append(Instruction.Create(OpCodes.Ret));
        Check(Producer(call,Targets(call),2,2)==(6,null));
        var owner=Make("Caller");p=owner.Body.GetILProcessor();p.Append(Instruction.Create(OpCodes.Call,m));p.Append(Instruction.Create(OpCodes.Ret));
        var result=UnknownProducers(mod);var counts=(int[][])result["producer_counts"];
        Check(counts[0].Sum()==4&&counts[0][2]==1&&counts[0][1]==1&&counts[0][4]==1&&counts[0][6]==1);
        Check(((int[][])result["bounded_literal_counts"])[0][4]==1);
        Check(((int[])result["distinct_setter_owner_methods"])[0]==4);
        Check(((int[])result["direct_same_module_caller_sites"])[0]==1);
        Check(((int[])result["distinct_direct_same_module_callers"])[0]==1);
        Console.WriteLine("GT_ORIGINAL_MANAGED_QUALITY_PRODUCER_CONTROLS_PASS="+n);return n;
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
            if(args.Length==1&&args[0]=="--selftest"){Selftest();ProducerControls();return 0;}
            Need(args.Length==2);Pin(args[0]);Dictionary<string,object> result;
            using(var mod=ModuleDefinition.ReadModule(args[0],new ReaderParameters{ReadingMode=ReadingMode.Deferred,ReadSymbols=false})){
                var prior=Census(mod);var producers=UnknownProducers(mod);
                result=new(){["prior"]=prior,["producers"]=producers};
            }
            Pin(args[0]);result["source_rehashed"]=true;result["source_bytes"]=Size;
            var json=JsonSerializer.Serialize(result);using(var w=new StreamWriter(new FileStream(args[1],FileMode.CreateNew)))w.WriteLine(json);
            Console.WriteLine("GT_ORIGINAL_MANAGED_QUALITY_PRODUCERS "+json);return 0;
        }catch(Exception){Console.WriteLine("GT_ORIGINAL_MANAGED_QUALITY_INCONCLUSIVE");return 2;}
    }
}
