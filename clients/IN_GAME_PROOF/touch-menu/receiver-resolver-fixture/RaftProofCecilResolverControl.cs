// Authored source-free serializer regression; never staged in the original game.
using System;
using System.IO;
using Mono.Cecil;
using UnityEditor.Build;
using UnityEngine;

namespace RaftIndependentProof
{
    public static class RaftProofCecilResolverControl
    {
        static void Need(bool condition,string code)
        {
            if(!condition)throw new BuildFailedException("RAFT_RECEIVER_RESOLVER_CONTROL_GATE "+code);
        }
        static readonly string Dependency="RaftAuthoredEnumDependency";
        static readonly string Consumer="RaftAuthoredEnumConsumer";
        static AssemblyNameDefinition Identity(string name,int major)
        {
            return new AssemblyNameDefinition(name,new Version(major,0,0,0));
        }
        static void WriteDependency(string path,int version)
        {
            using(var a=AssemblyDefinition.CreateAssembly(Identity(Dependency,version),Dependency,ModuleKind.Dll))
            {
                var m=a.MainModule;
                var enumBase=new TypeReference("System","Enum",m,m.TypeSystem.CoreLibrary);
                var t=new TypeDefinition("RaftAuthored","Kind",TypeAttributes.Public|TypeAttributes.Sealed,enumBase);
                m.Types.Add(t);
                t.Fields.Add(new FieldDefinition("value__",FieldAttributes.Public|FieldAttributes.SpecialName|
                    FieldAttributes.RTSpecialName,m.TypeSystem.Int32));
                a.Write(path);
            }
        }
        static void WriteConsumer(string path)
        {
            using(var resolver=new RaftProofCecilSiblingResolver(path))
            using(var a=AssemblyDefinition.CreateAssembly(Identity(Consumer,1),Consumer,
                new ModuleParameters{Kind=ModuleKind.Dll,AssemblyResolver=resolver}))
            {
                var m=a.MainModule;
                var reference=new AssemblyNameReference(Dependency,new Version(1,0,0,0));
                m.AssemblyReferences.Add(reference);
                var enumType=new TypeReference("RaftAuthored","Kind",m,reference,true);
                var t=new TypeDefinition("RaftAuthored","Holder",TypeAttributes.Public,m.TypeSystem.Object);
                m.Types.Add(t);
                var f=new FieldDefinition("Constant",FieldAttributes.Public|FieldAttributes.Static|
                    FieldAttributes.Literal|FieldAttributes.HasDefault,enumType);
                f.Constant=7;
                t.Fields.Add(f);
                a.Write(path);
                Need(resolver.Hits==1 && resolver.Missing==0 && resolver.IdentityMismatch==0,"seed_resolution");
            }
        }
        static void RequireConstant(AssemblyDefinition a)
        {
            var t=a.MainModule.GetType("RaftAuthored.Holder");
            Need(t!=null && t.Fields.Count==1 && t.Fields[0].HasConstant &&
                Convert.ToInt32(t.Fields[0].Constant)==7,"enum_constant_preserved");
        }
        static void Positive(string path)
        {
            using(var resolver=new RaftProofCecilSiblingResolver(path))
            using(var a=AssemblyDefinition.ReadAssembly(path,resolver.Reader()))
            using(var output=new MemoryStream())
            {
                RequireConstant(a);
                a.Write(output);
                Need(output.Length>0 && resolver.Hits==1 && resolver.Missing==0 &&
                    resolver.IdentityMismatch==0 && resolver.Rejected==0 && resolver.ReadFailures==0,
                    "positive_resolution");
                // The second lookup must reuse the exact resolved sibling.
                var name=new AssemblyNameReference(Dependency,new Version(1,0,0,0));
                var first=resolver.Resolve(name);
                var second=resolver.Resolve(name);
                Need(System.Object.ReferenceEquals(first,second) && resolver.Cached>=2,"exact_cache");
                output.Position=0;
                using(var b=AssemblyDefinition.ReadAssembly(output,resolver.Reader()))
                    RequireConstant(b);
            }
        }
        static void Negative(string path,bool mismatch)
        {
            using(var resolver=new RaftProofCecilSiblingResolver(path))
            using(var a=AssemblyDefinition.ReadAssembly(path,resolver.Reader()))
            using(var output=new MemoryStream())
            {
                bool exact=false;
                try{a.Write(output);}
                catch(AssemblyResolutionException e)
                {
                    exact=e is FileNotFoundException &&
                        unchecked((uint)e.HResult)==0x80070002u &&
                        e.AssemblyReference.Name==Dependency;
                }
                Need(exact && resolver.Hits==0 && resolver.Rejected==0 && resolver.ReadFailures==0 &&
                    resolver.Missing==(mismatch?0:1) && resolver.IdentityMismatch==(mismatch?1:0),
                    "negative_serialization");
            }
        }
        public static void Run(string run)
        {
            string root=Path.Combine(Path.GetFullPath(Path.Combine(Application.dataPath,"..")),
                "Library","RaftAuthoredResolver-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(root);
            try
            {
                string good=Path.Combine(root,"good"),missing=Path.Combine(root,"missing"),
                    wrong=Path.Combine(root,"wrong");
                Directory.CreateDirectory(good);Directory.CreateDirectory(missing);Directory.CreateDirectory(wrong);
                string consumer=Path.Combine(good,Consumer+".dll");
                WriteDependency(Path.Combine(good,Dependency+".dll"),1);
                WriteConsumer(consumer);
                Positive(consumer);
                string absent=Path.Combine(missing,Consumer+".dll");
                string wrongConsumer=Path.Combine(wrong,Consumer+".dll");
                File.Copy(consumer,absent);File.Copy(consumer,wrongConsumer);
                Negative(absent,false);
                WriteDependency(Path.Combine(wrong,Dependency+".dll"),2);
                Negative(wrongConsumer,true);
            }
            finally{Directory.Delete(root,true);}
            Debug.Log("RAFT_RECEIVER_RESOLVER_CONTROL run="+run+
                " external_enum_preserved=true missing_reproduced=true identity_mismatch_rejected=true cache_exact=true hresult=80070002");
        }
    }
}
