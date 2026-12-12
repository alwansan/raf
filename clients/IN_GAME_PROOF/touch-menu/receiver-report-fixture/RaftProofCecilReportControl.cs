// Authored source-free serializer regression; never staged in the original game.
using System;
using System.IO;
using Mono.Cecil;
using UnityEditor.Build;
using UnityEngine;

namespace RaftIndependentProof
{
    public static class RaftProofCecilReportControl
    {
        static void Need(bool condition,string code)
        {
            if(!condition)throw new BuildFailedException("RAFT_RECEIVER_REPORT_CONTROL_GATE "+code);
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
        static string Case(string root,string name,string seed)
        {
            string dir=Path.Combine(root,name);
            Directory.CreateDirectory(dir);
            string path=Path.Combine(dir,Consumer+".dll");
            File.Copy(seed,path);
            return path;
        }
        static string Dep(string consumer){return Path.Combine(Path.GetDirectoryName(consumer),Dependency+".dll");}
        static void Serialize(string consumer,RaftProofCecilReportResolver resolver)
        {
            using(var a=AssemblyDefinition.ReadAssembly(consumer,resolver.Reader()))
            using(var output=new MemoryStream())
            {
                RequireConstant(a);a.Write(output);
                Need(output.Length>0,"serialize");
                output.Position=0;
                using(var b=AssemblyDefinition.ReadAssembly(output,resolver.Reader()))RequireConstant(b);
            }
        }
        static void Positive(string path,string project,string[] report,bool alternate)
        {
            using(var resolver=new RaftProofCecilReportResolver(path,project,report))
            {
                Serialize(path,resolver);
                Need(resolver.Hits==1 && resolver.Missing==0 && resolver.IdentityMismatch==0 &&
                    resolver.Rejected==0 && resolver.ReadFailures==0 &&
                    resolver.SiblingHits==(alternate?0:1) && resolver.ReportHits==(alternate?1:0) &&
                    resolver.CandidateMismatch==(alternate?1:0) && resolver.VersionMismatch==(alternate?1:0),
                    "positive_scope");
                if(alternate)Need(resolver.ReportDuplicates==1 && resolver.ReportExcluded==1,"report_accounting");
                var n=new AssemblyNameReference(Dependency,new Version(1,0,0,0));
                var a=resolver.Resolve(n);var b=resolver.Resolve(n);
                Need(System.Object.ReferenceEquals(a,b) && resolver.Cached>=2,"cache");
            }
        }
        static void Negative(string path,string project,string[] report,string kind)
        {
            using(var resolver=new RaftProofCecilReportResolver(path,project,report))
            {
                bool exact=false;
                try{Serialize(path,resolver);}
                catch(AssemblyResolutionException e)
                {
                    exact=e.AssemblyReference.Name==Dependency &&
                        unchecked((uint)e.HResult)==0x80070002u;
                }
                Need(exact && resolver.Hits==0 && resolver.ReadFailures==0 &&
                    resolver.Missing==(kind=="missing"?1:0) &&
                    resolver.IdentityMismatch==(kind=="mismatch"?1:0) &&
                    resolver.Rejected==((kind=="ambiguous"||kind=="unsafe")?1:0) &&
                    resolver.Ambiguous==(kind=="ambiguous"?1:0) &&
                    resolver.UnsafeCandidate==(kind=="unsafe"?1:0),
                    "negative_"+kind);
                if(kind=="mismatch")Need(resolver.VersionMismatch==1 && resolver.CandidateMismatch==1,"version_count");
            }
        }
        static void Link(string target,string path)
        {
            Need(UnityEngine.Application.platform==RuntimePlatform.LinuxEditor && File.Exists("/bin/ln") &&
                target.IndexOfAny(new[]{'"','\\','\n','\r'})<0 &&
                path.IndexOfAny(new[]{'"','\\','\n','\r'})<0,"link_platform");
            var info=new System.Diagnostics.ProcessStartInfo("/bin/ln","-s -- \""+target+"\" \""+path+"\""){
                UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true,CreateNoWindow=true};
            using(var process=System.Diagnostics.Process.Start(info))
            {
                Need(process!=null,"link_start");
                if(!process.WaitForExit(5000)){process.Kill();Need(false,"link_timeout");}
                Need(process.ExitCode==0 && (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0,"link_create");
            }
        }
        public static void Run(string run)
        {
            string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
            string id="RaftAuthoredReport-"+Guid.NewGuid().ToString("N");
            string root=Path.Combine(project,"Temp",id),excluded=Path.Combine(project,"Library",id);
            Directory.CreateDirectory(root);Directory.CreateDirectory(excluded);
            string leafLink=null,dirLink=null;
            try
            {
                string seedDir=Path.Combine(root,"seed");
                Directory.CreateDirectory(seedDir);
                string seed=Path.Combine(seedDir,Consumer+".dll");
                WriteDependency(Dep(seed),1);WriteConsumer(seed);
                string altDir=Path.Combine(root,"alternate");
                Directory.CreateDirectory(altDir);
                string alt=Path.Combine(altDir,Dependency+".dll");
                File.Copy(Dep(seed),alt);
                string outside=Path.Combine(excluded,Dependency+".dll");
                File.Copy(Dep(seed),outside);

                Positive(seed,project,new[]{seed,Dep(seed)},false);
                string mismatch=Case(root,"mismatch",seed);
                WriteDependency(Dep(mismatch),2);
                Positive(mismatch,project,new[]{mismatch,Dep(mismatch),alt,alt,outside},true);
                Negative(mismatch,project,new[]{mismatch,Dep(mismatch)},"mismatch");
                string missing=Case(root,"missing",seed);
                Negative(missing,project,new[]{missing},"missing");
                // An exact DLL exists outside the allowlist; a report entry
                // for it cannot admit it. The unreported exact alternate is
                // also inaccessible to this resolver.
                Negative(missing,project,new[]{missing,outside},"missing");
                Negative(seed,project,new[]{seed,Dep(seed),alt},"ambiguous");
                bool rejected=false;
                try{using(var r=new RaftProofCecilReportResolver(seed,project,new[]{alt})){}}
                catch(InvalidOperationException){rejected=true;}
                Need(rejected,"player_not_reported");
                rejected=false;
                try{using(var r=new RaftProofCecilReportResolver(seed,project,
                    System.Linq.Enumerable.Repeat(seed,4097))){}}
                catch(InvalidOperationException){rejected=true;}
                Need(rejected,"report_bound");

                string linked=Case(root,"linked",seed);
                leafLink=Dep(linked);Link(alt,leafLink);
                Negative(linked,project,new[]{linked,leafLink},"unsafe");
                File.Delete(leafLink);leafLink=null;
                dirLink=Path.Combine(root,"linked_dir");Link(altDir,dirLink);
                Negative(missing,project,new[]{missing,Path.Combine(dirLink,Dependency+".dll")},"unsafe");
                Directory.Delete(dirLink);dirLink=null;
            }
            finally
            {
                if(leafLink!=null)File.Delete(leafLink);
                if(dirLink!=null)Directory.Delete(dirLink);
                Directory.Delete(root,true);Directory.Delete(excluded,true);
            }
            Debug.Log("RAFT_RECEIVER_REPORT_CONTROL run="+run+
                " sibling_exact=true alternate_exact=true mismatch_rejected=true missing_rejected=true"+
                " unreported_excluded=true out_of_scope_excluded=true duplicate_dedup=true"+
                " ambiguity_rejected=true player_report_required=true report_bound=true"+
                " leaf_link_rejected=true parent_link_rejected=true cache_exact=true hresult=80070002");
        }
    }
}
