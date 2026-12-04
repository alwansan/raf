using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Exact authenticated owner family only. Do not resolve external assemblies,
// emit identifiers, method bodies, private file paths, or infer decompiler fixes.
internal static class Program
{
    private sealed class Counts
    {
        public int Types,Methods,Bodies,Instructions;
        public int[] Categories=new int[10]; // inheritance, field, return, parameter, property, event, constraint, local/catch, IL type/member, IL callsite
        public int[] Exact=new int[10],Arity=new int[10],Generated=new int[10],Nested=new int[10];
        public int[] OperandKinds=new int[6]; // type, field, method, callsite, other, none
        public int MissingBodies;
        public void Type(TypeReference? t,int cat,int depth=0)
        {
            if(t==null)return;
            if(depth>32||++Categories[cat]>200000)throw new InvalidOperationException();
            if(t.IsNested)Nested[cat]++;
            if(t.Name.StartsWith("<",StringComparison.Ordinal)||t.Name.Contains(">",StringComparison.Ordinal))Generated[cat]++;
            if(t.Name==Token)Exact[cat]++;
            else if(Regex.IsMatch(t.Name,"^"+Regex.Escape(Token)+"`[0-9]+$"))Arity[cat]++;
            if(t is GenericInstanceType g)
            {
                Type(g.ElementType,cat,depth+1);
                foreach(var a in g.GenericArguments)Type(a,cat,depth+1);
            }
            else if(t is FunctionPointerType fp)
            {
                Type(fp.ReturnType,cat,depth+1);
                foreach(var p in fp.Parameters)Type(p.ParameterType,cat,depth+1);
            }
            else if(t is IModifierType modifier)
            {
                Type(modifier.ModifierType,cat,depth+1);
                if(t is TypeSpecification spec)Type(spec.ElementType,cat,depth+1);
            }
            else if(t is TypeSpecification ts)Type(ts.ElementType,cat,depth+1);
            else if(t.DeclaringType!=null)Type(t.DeclaringType,cat,depth+1);
        }
        public string Token="";
        public void Generics(IGenericParameterProvider p)
        {
            foreach(var a in p.GenericParameters)
                foreach(var c in a.Constraints)Type(c.ConstraintType,6);
        }
        public void MethodRef(MethodReference m,int cat)
        {
            Type(m.DeclaringType,cat);Type(m.ReturnType,cat);
            foreach(var p in m.Parameters)Type(p.ParameterType,cat);
            if(m is GenericInstanceMethod g)foreach(var a in g.GenericArguments)Type(a,cat);
        }
        public void Owner(TypeDefinition t)
        {
            if(++Types>512)throw new InvalidOperationException();
            Type(t.BaseType,0);foreach(var i in t.Interfaces)Type(i.InterfaceType,0);
            Generics(t);
            foreach(var f in t.Fields)Type(f.FieldType,1);
            foreach(var p in t.Properties){Type(p.PropertyType,4);foreach(var a in p.Parameters)Type(a.ParameterType,4);}
            foreach(var e in t.Events)Type(e.EventType,5);
            foreach(var m in t.Methods)
            {
                if(++Methods>8192)throw new InvalidOperationException();
                Type(m.ReturnType,2);foreach(var p in m.Parameters)Type(p.ParameterType,3);Generics(m);
                if(!m.HasBody){MissingBodies++;continue;}
                Bodies++;
                foreach(var v in m.Body.Variables)Type(v.VariableType,7);
                foreach(var e in m.Body.ExceptionHandlers)Type(e.CatchType,7);
                foreach(var i in m.Body.Instructions)
                {
                    if(++Instructions>500000)throw new InvalidOperationException();
                    switch(i.Operand)
                    {
                        case TypeReference tr: OperandKinds[0]++;Type(tr,8);break;
                        case FieldReference fr: OperandKinds[1]++;Type(fr.DeclaringType,8);Type(fr.FieldType,8);break;
                        case MethodReference mr: OperandKinds[2]++;MethodRef(mr,8);break;
                        case CallSite cs: OperandKinds[3]++;Type(cs.ReturnType,9);foreach(var p in cs.Parameters)Type(p.ParameterType,9);break;
                        case null: OperandKinds[5]++;break;
                        default: OperandKinds[4]++;break;
                    }
                }
            }
        }
        public object Report()=>new {types=Types,methods=Methods,bodies=Bodies,instructions=Instructions,
            no_body_methods=MissingBodies,type_reference_occurrences=Categories,exact_name_occurrences=Exact,
            arity_name_occurrences=Arity,generated_name_occurrences=Generated,nested_reference_occurrences=Nested,
            il_operand_categories=OperandKinds};
    }
    private static void Need(bool x){if(!x)throw new InvalidOperationException();}
    private static IEnumerable<TypeDefinition> Family(TypeDefinition t)
    {
        yield return t;
        foreach(var child in t.NestedTypes)foreach(var n in Family(child))yield return n;
    }
    private static Counts Scan(ModuleDefinition module,int[] ids,string token)
    {
        Need(ids.Length>0&&ids.Length<=512&&ids.Distinct().Count()==ids.Length&&token.Length>0&&token.Length<=256);
        var types=ids.Select(id=>module.LookupToken(new MetadataToken(TokenType.TypeDef,id)) as TypeDefinition??throw new InvalidOperationException()).ToArray();
        Need(types.All(t=>t.Module==module));
        var roots=types.Where(t=>!t.IsNested).ToArray();
        Need(roots.Length==1&&Family(roots[0]).ToHashSet().SetEquals(types));
        var c=new Counts{Token=token};
        foreach(var t in types)c.Owner(t);
        Need(c.Types==ids.Length&&c.Methods==c.Bodies+c.MissingBodies&&c.OperandKinds.Sum()==c.Instructions);
        return c;
    }
    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(t);
        var missing=new TypeReference("Synthetic","Missing",m,m.TypeSystem.CoreLibrary);
        var generic=new TypeReference("Synthetic","Missing`1",m,m.TypeSystem.CoreLibrary);
        var generated=new TypeReference("Synthetic","<Generated>",m,m.TypeSystem.CoreLibrary);
        t.Fields.Add(new FieldDefinition("F",FieldAttributes.Public,missing));
        t.Fields.Add(new FieldDefinition("G",FieldAttributes.Public,generic));
        var method=new MethodDefinition("M",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(method);
        method.Body.Variables.Add(new VariableDefinition(generated));
        var il=method.Body.GetILProcessor();il.Emit(OpCodes.Ldtoken,missing);il.Emit(OpCodes.Pop);il.Emit(OpCodes.Ret);
        var c=new Counts{Token="Missing"};c.Owner(t);
        Need(c.Exact[1]==1&&c.Arity[1]==1&&c.Generated[7]==1);
        Need(c.Exact[8]==1&&c.OperandKinds[0]==1&&c.OperandKinds.Sum()==3);
        Need(c.Methods==1&&c.Bodies==1&&c.MissingBodies==0);
        Need(c.Exact.Zip(c.Categories).All(x=>x.First<=x.Second));
        using var stream=new MemoryStream();a.Write(stream);stream.Position=0;
        using var reopened=AssemblyDefinition.ReadAssembly(stream);
        var own=reopened.MainModule.Types.Single(x=>x.Name=="Owner");
        var res=Scan(reopened.MainModule,new[]{(int)own.MetadataToken.RID},"Missing");
        Need(res.Types==1&&res.Exact[1]==1&&res.Exact[8]==1);
        bool rejected=false;try{Scan(reopened.MainModule,new[]{(int)own.MetadataToken.RID,(int)own.MetadataToken.RID},"Missing");}catch{rejected=true;}
        Need(rejected);
        Console.WriteLine("GT_ORIGINAL_SCRIPT_OWNER_IL_SELFTEST_PASS=6");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==1);
            var raw=Console.In.ReadToEnd();Need(raw.Length<=65536);
            using var request=JsonDocument.Parse(raw);var r=request.RootElement;
            var expected=r.GetProperty("sha256").GetString();
            var name=r.GetProperty("assembly").GetString();
            var token=r.GetProperty("token").GetString()??throw new InvalidOperationException();
            var ids=r.GetProperty("type_rids").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
            var f=new FileInfo(args[0]);Need(f.Exists&&f.Length>0&&f.Length<=128*1024*1024);
            Need(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(f.FullName))).ToLowerInvariant()==expected);
            using var a=AssemblyDefinition.ReadAssembly(f.FullName,new ReaderParameters{InMemory=true,ReadSymbols=false});
            Need(a.Name.Name==name&&a.Modules.Count==1);
            var result=JsonSerializer.Serialize(Scan(a.MainModule,ids,token).Report());Need(result.Length<8192);
            Need(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(f.FullName))).ToLowerInvariant()==expected);
            Console.WriteLine(result);return 0;
        }
        catch{Console.WriteLine("GT_ORIGINAL_SCRIPT_OWNER_IL_INCONCLUSIVE");return 2;}
    }
}
