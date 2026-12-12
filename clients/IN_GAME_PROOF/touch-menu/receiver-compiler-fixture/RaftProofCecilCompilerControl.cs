// Authored source-free serializer regression; never staged in the original game.
using System;
using System.IO;
using Mono.Cecil;
using UnityEditor.Build;
using UnityEngine;

namespace RaftIndependentProof
{
    public static class RaftProofCecilCompilerControl
    {
        static void Need(bool condition,string code)
        {
            if(!condition)throw new BuildFailedException("RAFT_RECEIVER_COMPILER_CONTROL_GATE "+code);
        }
        static readonly string Dependency="RaftAuthoredEnumDependency";
        static readonly string Consumer="RaftAuthoredEnumConsumer";
        static AssemblyNameDefinition Identity(string name,int major)
        {
            return new AssemblyNameDefinition(name,new Version(major,0,0,0));
        }
        static void WriteDependency(string path,bool withKey)
        {
            using(var a=AssemblyDefinition.CreateAssembly(Identity(Dependency,1),Dependency,ModuleKind.Dll))
            {
                // Public-key metadata only; no private key or signed-binary claim.
                if(withKey)a.Name.PublicKey=new byte[]{0,0,0,0,0,0,0,0,4,0,0,0,0,0,0,0};
                var m=a.MainModule;
                var enumBase=new TypeReference("System","Enum",m,m.TypeSystem.CoreLibrary);
                var t=new TypeDefinition("RaftAuthored","Kind",TypeAttributes.Public|TypeAttributes.Sealed,enumBase);
                m.Types.Add(t);
                t.Fields.Add(new FieldDefinition("value__",FieldAttributes.Public|FieldAttributes.SpecialName|
                    FieldAttributes.RTSpecialName,m.TypeSystem.Int32));
                a.Write(path);
            }
        }
        static void WriteConsumer(string path,byte[] token)
        {
            using(var resolver=new RaftProofCecilSiblingResolver(path))
            using(var a=AssemblyDefinition.CreateAssembly(Identity(Consumer,1),Consumer,
                new ModuleParameters{Kind=ModuleKind.Dll,AssemblyResolver=resolver}))
            {
                var m=a.MainModule;
                var reference=new AssemblyNameReference(Dependency,new Version(1,0,0,0));
                reference.PublicKeyToken=token;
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
        static string Case(string root,string name,string seed)
        {
            string dir=Path.Combine(root,name);
            Directory.CreateDirectory(dir);
            string path=Path.Combine(dir,Consumer+".dll");
            File.Copy(seed,path);
            return path;
        }
        static string Dep(string consumer){return Path.Combine(Path.GetDirectoryName(consumer),Dependency+".dll");}
        static void Serialize(string consumer,RaftProofCecilCompilerResolver resolver)
        {
            using(var a=AssemblyDefinition.ReadAssembly(consumer,resolver.Reader()))
            using(var output=new MemoryStream())
            {
                RequireConstant(a);
                var reference=System.Linq.Enumerable.Single(a.MainModule.AssemblyReferences,x=>x.Name==Dependency);
                string originalIdentity=reference.FullName;
                byte[] originalToken=(byte[])reference.PublicKeyToken.Clone();
                a.Write(output);
                Need(output.Length>0,"serialize");
                output.Position=0;
                using(var b=AssemblyDefinition.ReadAssembly(output,resolver.Reader()))
                {
                    RequireConstant(b);
                    var roundtrip=System.Linq.Enumerable.Single(b.MainModule.AssemblyReferences,x=>x.Name==Dependency);
                    Need(roundtrip.FullName==originalIdentity &&
                        System.Linq.Enumerable.SequenceEqual(roundtrip.PublicKeyToken,originalToken),
                        "roundtrip_reference_identity");
                }
            }
        }
        static byte[] Token(string path)
        {
            using(var a=AssemblyDefinition.ReadAssembly(path))
                return a.Name.PublicKeyToken??new byte[0];
        }
        static void Positive(string player,string project,string[] report,string editor,string[] compiler,
            byte[] token,bool alternate)
        {
            using(var resolver=new RaftProofCecilCompilerResolver(player,project,report,editor,compiler))
            {
                Serialize(player,resolver);
                Need(resolver.Hits==1 && resolver.Missing==0 && resolver.IdentityMismatch==0 &&
                    resolver.Rejected==0 && resolver.ReadFailures==0 &&
                    resolver.CompilerHits==(alternate?1:0) && resolver.SiblingHits==(alternate?0:1) &&
                    resolver.CompilerAttempts==(alternate?1:0) &&
                    resolver.TokenMismatch==(alternate?1:0) && resolver.VersionMismatch==0,
                    "positive_token");
                if(alternate)Need(resolver.CompilerDuplicates==1 && resolver.CompilerExcluded==1 &&
                    resolver.CompilerOverlap==1,"compiler_accounting");
                var name=new AssemblyNameReference(Dependency,new Version(1,0,0,0));
                name.PublicKeyToken=token;
                var a=resolver.Resolve(name);var b=resolver.Resolve(name);
                Need(System.Object.ReferenceEquals(a,b) && resolver.Cached>=2,"cache");
                using(var consumer=AssemblyDefinition.ReadAssembly(player,resolver.Reader()))
                {
                    var reference=System.Linq.Enumerable.Single(consumer.MainModule.AssemblyReferences,x=>x.Name==Dependency);
                    Need(System.Linq.Enumerable.SequenceEqual(reference.PublicKeyToken,token),"reference_identity_preserved");
                }
            }
        }
        static void Negative(string player,string project,string[] report,string editor,string[] compiler,
            string kind)
        {
            using(var resolver=new RaftProofCecilCompilerResolver(player,project,report,editor,compiler))
            {
                bool failed=false;
                try{Serialize(player,resolver);}
                catch(AssemblyResolutionException e)
                {
                    failed=e.AssemblyReference.Name==Dependency && unchecked((uint)e.HResult)==0x80070002u;
                }
                Need(failed && resolver.Hits==0 && resolver.ReadFailures==0 &&
                    resolver.IdentityMismatch==(kind=="token"?1:0) &&
                    resolver.Missing==0 && resolver.Rejected==(kind=="ambiguous"?1:0) &&
                    resolver.Ambiguous==(kind=="ambiguous"?1:0) &&
                    resolver.TokenMismatch>0 && resolver.VersionMismatch==0,"negative_"+kind);
            }
        }
        public static void Run(string run)
        {
            string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
            string id="RaftAuthoredCompiler-"+Guid.NewGuid().ToString("N");
            string root=Path.Combine(project,"Temp",id),editor=Path.Combine(project,"Library",id);
            Directory.CreateDirectory(root);Directory.CreateDirectory(editor);
            try
            {
                string seedDir=Path.Combine(root,"seed");
                Directory.CreateDirectory(seedDir);
                string seed=Path.Combine(seedDir,Consumer+".dll");
                WriteDependency(Dep(seed),true);
                byte[] token=Token(Dep(seed));
                Need(token.Length==8,"token_metadata");
                WriteConsumer(seed,token);
                string mismatch=Case(root,"mismatch",seed);
                WriteDependency(Dep(mismatch),false);
                Need(Token(Dep(mismatch)).Length==0,"unsigned_metadata");

                string refs=Path.Combine(editor,"NetStandard","ref","one");
                Directory.CreateDirectory(refs);
                string exact=Path.Combine(refs,Dependency+".dll");
                File.Copy(Dep(seed),exact);
                string refs2=Path.Combine(editor,"NetStandard","ref","two");
                Directory.CreateDirectory(refs2);
                string duplicate=Path.Combine(refs2,Dependency+".dll");
                File.Copy(exact,duplicate);
                string outsideDir=Path.Combine(editor,"Managed");
                Directory.CreateDirectory(outsideDir);
                string outside=Path.Combine(outsideDir,Dependency+".dll");
                File.Copy(exact,outside);

                // A unique report match wins, even if the compiler list
                // contains two other same-identity paths.
                Positive(seed,project,new[]{seed,Dep(seed)},editor,new[]{exact,duplicate},token,false);
                Positive(mismatch,project,new[]{mismatch,Dep(mismatch)},editor,
                    new[]{Dep(mismatch),exact,exact,outside},token,true);
                Negative(mismatch,project,new[]{mismatch,Dep(mismatch)},editor,new string[0],"token");
                Negative(mismatch,project,new[]{mismatch,Dep(mismatch)},editor,new[]{outside},"token");
                Negative(mismatch,project,new[]{mismatch,Dep(mismatch)},editor,new[]{exact,duplicate},"ambiguous");
                bool rejected=false;
                try{using(var r=new RaftProofCecilCompilerResolver(mismatch,project,new[]{mismatch},
                    editor,System.Linq.Enumerable.Repeat(exact,4097))){}}
                catch(InvalidOperationException){rejected=true;}
                Need(rejected,"reference_bound");
            }
            finally{Directory.Delete(root,true);Directory.Delete(editor,true);}
            Debug.Log("RAFT_RECEIVER_COMPILER_CONTROL run="+run+
                " token_mismatch_rejected=true exact_compiler_alternate=true report_priority=true"+
                " unlisted_excluded=true out_of_scope_excluded=true duplicate_dedup=true"+
                " ambiguity_rejected=true overlap_dedup=true reference_bound=true"+
                " original_reference_preserved=true cache_exact=true hresult=80070002");
        }
    }
}
