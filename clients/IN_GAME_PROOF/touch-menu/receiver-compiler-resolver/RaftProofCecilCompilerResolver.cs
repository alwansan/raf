// First use exact player-build report paths and the player sibling. Only if
// neither contains an exact identity, inspect the declared Android player
// compiler references in bounded build/reference roots. No filesystem scan,
// editor-script, source asset, package cache, GAC or network fallback.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Mono.Cecil;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEditor.Build.Reporting;

namespace RaftIndependentProof
{
    public sealed class RaftProofCecilCompilerResolver : IAssemblyResolver
    {
        const int MaxReportRows=250000, MaxDllRows=4096, MaxCandidates=32;
        const long MaxDllBytes=256L*1024*1024;
        static readonly string[] BuildRoots={"Temp","Library/Bee","Library/PlayerScriptAssemblies",
            "Library/PlayerDataCache","Library/BuildPlayerData","Library/Il2cppBuildCache","Library/PlayerBuildCache"};
        static readonly string[] ReferenceRoots={"PlaybackEngines/AndroidPlayer",
            "UnityReferenceAssemblies","MonoBleedingEdge/lib/mono","NetStandard/ref",
            "NetStandard/compat","Managed/UnityEngine"};
        readonly string root, directory, editorRoot;
        readonly Dictionary<string,HashSet<string>> compilerCandidates =
            new Dictionary<string,HashSet<string>>(StringComparer.OrdinalIgnoreCase);
        public int CompilerRows {get;private set;}
        public int CompilerAdmitted {get;private set;}
        public int CompilerExcluded {get;private set;}
        public int CompilerDuplicates {get;private set;}
        public int CompilerAttempts {get;private set;}
        public int CompilerHits {get;private set;}
        public int CompilerOverlap {get;private set;}
        public int CompilerGraphExact {get;private set;}
        readonly Dictionary<string,HashSet<string>> candidates =
            new Dictionary<string,HashSet<string>>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string,AssemblyDefinition> cache =
            new Dictionary<string,AssemblyDefinition>(StringComparer.OrdinalIgnoreCase);
        bool disposed;
        public int Requests {get;private set;}
        public int Hits {get;private set;}
        public int Cached {get;private set;}
        public int Missing {get;private set;}
        public int IdentityMismatch {get;private set;}
        public int Rejected {get;private set;}
        public int ReadFailures {get;private set;}
        public int ReportDllRows {get;private set;}
        public int ReportAdmitted {get;private set;}
        public int ReportExcluded {get;private set;}
        public int ReportDuplicates {get;private set;}
        public int SiblingHits {get;private set;}
        public int ReportHits {get;private set;}
        public int CandidateMismatch {get;private set;}
        public int VersionMismatch {get;private set;}
        public int CultureMismatch {get;private set;}
        public int TokenMismatch {get;private set;}
        public int RetargetableMismatch {get;private set;}
        public int NameMismatch {get;private set;}
        public int OtherMismatch {get;private set;}
        public int Ambiguous {get;private set;}
        public int UnsafeCandidate {get;private set;}
        public int AbsentCandidate {get;private set;}
        public RaftProofCecilCompilerResolver(string playerAssembly,string projectRoot,IEnumerable<string> reportPaths,
            string referenceRoot,IEnumerable<string> compilerPaths)
        {
            root=Path.GetFullPath(projectRoot).TrimEnd(Path.DirectorySeparatorChar);
            editorRoot=Path.GetFullPath(referenceRoot).TrimEnd(Path.DirectorySeparatorChar);
            if(String.IsNullOrEmpty(root) || !Directory.Exists(root) || !SafeExisting(root))
                throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE project_root");
            var player=Canonical(playerAssembly);
            if(!InBuildScope(player) || !SafeExisting(player) || !File.Exists(player))
                throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE player_scope");
            directory=Path.GetDirectoryName(player);
            if(reportPaths==null)throw new ArgumentNullException(nameof(reportPaths));
            int rows=0;
            bool reportPlayer=false;
            foreach(var item in reportPaths)
            {
                if(++rows>MaxReportRows)throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE report_bound");
                if(String.IsNullOrEmpty(item) || !item.EndsWith(".dll",StringComparison.OrdinalIgnoreCase))continue;
                if(++ReportDllRows>MaxDllRows)throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE dll_bound");
                string full;
                try{full=Canonical(item);}
                catch(ArgumentException){ReportExcluded++;continue;}
                catch(NotSupportedException){ReportExcluded++;continue;}
                if(!InBuildScope(full)){ReportExcluded++;continue;}
                if(String.Equals(full,player,StringComparison.Ordinal))reportPlayer=true;
                var simple=Path.GetFileNameWithoutExtension(full);
                HashSet<string> paths;
                if(!candidates.TryGetValue(simple,out paths))
                    candidates.Add(simple,paths=new HashSet<string>(StringComparer.Ordinal));
                if(!paths.Add(full)){ReportDuplicates++;continue;}
                if(paths.Count>MaxCandidates)throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE candidate_bound");
                ReportAdmitted++;
            }
            if(!reportPlayer)throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE player_not_reported");
            if(String.IsNullOrEmpty(editorRoot) || !Directory.Exists(editorRoot) ||
                !SafeUnder(editorRoot,editorRoot))
                throw new InvalidOperationException("RAFT_COMPILER_RESOLVER_GATE reference_root");
            if(compilerPaths==null)throw new ArgumentNullException(nameof(compilerPaths));
            foreach(var item in compilerPaths)
            {
                if(++CompilerRows>MaxDllRows)throw new InvalidOperationException("RAFT_COMPILER_RESOLVER_GATE reference_bound");
                string full;
                try{full=Canonical(item);}
                catch(ArgumentException){CompilerExcluded++;continue;}
                catch(NotSupportedException){CompilerExcluded++;continue;}
                if(!full.EndsWith(".dll",StringComparison.OrdinalIgnoreCase) || !InCompilerScope(full))
                {CompilerExcluded++;continue;}
                var simple=Path.GetFileNameWithoutExtension(full);
                if(simple=="UnityEditor" || simple.StartsWith("UnityEditor.",StringComparison.OrdinalIgnoreCase) ||
                    simple.EndsWith(".Editor",StringComparison.OrdinalIgnoreCase))
                {CompilerExcluded++;continue;}
                HashSet<string> paths;
                if(!compilerCandidates.TryGetValue(simple,out paths))
                    compilerCandidates.Add(simple,paths=new HashSet<string>(StringComparer.Ordinal));
                if(!paths.Add(full)){CompilerDuplicates++;continue;}
                if(paths.Count>MaxCandidates)throw new InvalidOperationException("RAFT_COMPILER_RESOLVER_GATE candidate_bound");
                CompilerAdmitted++;
            }
        }
        public static RaftProofCecilCompilerResolver FromReport(string player,string projectRoot,BuildReport report)
        {
            if(report==null)throw new ArgumentNullException(nameof(report));
            var get=report.GetType().GetMethod("GetFiles",Type.EmptyTypes);
            var prop=report.GetType().GetProperty("files");
            var files=(get!=null?get.Invoke(report,null):prop==null?null:prop.GetValue(report,null)) as System.Collections.IEnumerable;
            if(files==null)throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE report_files");
            // Unity 2021.3 API describes player compilation inputs. This is
            // not a filesystem search or proof that the binary was linked.
            if(report.summary.platform!=BuildTarget.Android ||
                EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android ||
                Path.GetFileName(player)!="Assembly-CSharp.dll")
                throw new InvalidOperationException("RAFT_COMPILER_RESOLVER_GATE android_player");
            var graph=CompilationPipeline.GetAssemblies(AssembliesType.Player);
            if(graph==null || graph.Length>4096)
                throw new InvalidOperationException("RAFT_COMPILER_RESOLVER_GATE graph_bound");
            var owners=graph.Where(a=>a!=null && a.name=="Assembly-CSharp").ToArray();
            if(owners.Length!=1 || owners[0].compiledAssemblyReferences==null ||
                owners[0].compiledAssemblyReferences.Length==0)
                throw new InvalidOperationException("RAFT_COMPILER_RESOLVER_GATE owner");
            var result=new RaftProofCecilCompilerResolver(player,projectRoot,ReportPaths(files),
                EditorApplication.applicationContentsPath,owners[0].compiledAssemblyReferences);
            result.CompilerGraphExact=1;
            return result;
        }
        static IEnumerable<string> ReportPaths(System.Collections.IEnumerable files)
        {
            foreach(var f in files)
            {
                if(f==null){yield return null;continue;}
                var prop=f.GetType().GetProperty("path");
                var field=f.GetType().GetField("path");
                yield return (prop!=null?prop.GetValue(f,null):field==null?null:field.GetValue(f)) as string;
            }
        }
        string Canonical(string path)
        {
            if(String.IsNullOrEmpty(path) || path.Length>4096 || path.IndexOf('\0')>=0)
                throw new ArgumentException("RAFT_REPORT_RESOLVER_GATE path");
            return Path.GetFullPath(Path.IsPathRooted(path)?path:Path.Combine(root,path));
        }
        bool InBuildScope(string path)
        {
            return BuildRoots.Any(x=>path.StartsWith(Path.Combine(root,x)+Path.DirectorySeparatorChar,StringComparison.Ordinal));
        }
        // Check every component below the private project root, not merely
        // the leaf DLL. A reparse point is never a dependency candidate.
        bool InCompilerScope(string path)
        {
            return InBuildScope(path) || ReferenceRoots.Any(x=>path.StartsWith(
                Path.Combine(editorRoot,x)+Path.DirectorySeparatorChar,StringComparison.Ordinal));
        }
        bool SafeExisting(string path){return SafeUnder(path,root);}
        static bool SafeUnder(string path,string anchor)
        {
            if(path!=anchor && !path.StartsWith(anchor+Path.DirectorySeparatorChar,StringComparison.Ordinal))return false;
            if((File.GetAttributes(anchor)&FileAttributes.ReparsePoint)!=0)return false;
            if(path==anchor)return true;
            string current=anchor;
            foreach(var part in path.Substring(anchor.Length+1).Split(Path.DirectorySeparatorChar))
            {
                current=Path.Combine(current,part);
                if((File.GetAttributes(current)&FileAttributes.ReparsePoint)!=0)return false;
            }
            return true;
        }
        public ReaderParameters Reader()
        {
            if(disposed)throw new ObjectDisposedException(nameof(RaftProofCecilCompilerResolver));
            return new ReaderParameters{AssemblyResolver=this,InMemory=true,
                ReadingMode=ReadingMode.Deferred,ReadSymbols=false};
        }
        static bool Eq(string a,string b){return String.Equals(a??"",b??"",StringComparison.OrdinalIgnoreCase);}
        void RecordMismatch(AssemblyNameReference requested,AssemblyNameDefinition actual)
        {
            CandidateMismatch++;
            bool n=!Eq(requested.Name,actual.Name),v=!System.Object.Equals(requested.Version,actual.Version),
                c=!Eq(requested.Culture,actual.Culture),
                t=!(requested.PublicKeyToken??new byte[0]).SequenceEqual(actual.PublicKeyToken??new byte[0]),
                r=requested.IsRetargetable!=actual.IsRetargetable;
            if(n)NameMismatch++;
            if(v)VersionMismatch++;
            if(c)CultureMismatch++;
            if(t)TokenMismatch++;
            if(r)RetargetableMismatch++;
            if(!(n||v||c||t||r))OtherMismatch++;
        }
        public AssemblyDefinition Resolve(AssemblyNameReference name){return Resolve(name,null);}
        public AssemblyDefinition Resolve(AssemblyNameReference name,ReaderParameters ignored)
        {
            if(disposed)throw new ObjectDisposedException(nameof(RaftProofCecilCompilerResolver));
            Requests++;
            if(name==null)throw new ArgumentNullException(nameof(name));
            var simple=name.Name;
            if(String.IsNullOrEmpty(simple) || simple.Length>255 || simple=="." || simple==".." ||
                simple.IndexOfAny(new[]{'/','\\',':','\0'})>=0 || Path.GetFileName(simple)!=simple || name.IsWindowsRuntime)
            {
                Rejected++;
                throw new AssemblyResolutionException(name);
            }
            AssemblyDefinition found;
            if(cache.TryGetValue(name.FullName,out found)){Cached++;return found;}
            var sibling=Path.Combine(directory,simple+".dll");
            HashSet<string> reported;
            var paths=new HashSet<string>(StringComparer.Ordinal){sibling};
            if(candidates.TryGetValue(simple,out reported))paths.UnionWith(reported);
            if(paths.Count>MaxCandidates){Rejected++;throw new AssemblyResolutionException(name);}
            AssemblyDefinition exact=null;
            string exactPath=null;
            int exactTier=-1;
            int mismatches=0;
            try
            {
                for(int tier=0;tier<2;tier++)
                {
                    IEnumerable<string> tierPaths=paths;
                    if(tier==1)
                    {
                        // A valid report match wins. Ambiguous/unsafe report
                        // paths have already failed; never rescue those.
                        if(exact!=null)break;
                        CompilerAttempts++;
                        HashSet<string> declared;
                        if(!compilerCandidates.TryGetValue(simple,out declared))break;
                        CompilerOverlap+=declared.Count(p=>paths.Contains(p));
                        tierPaths=declared.Where(p=>!paths.Contains(p));
                    }
                    foreach(var path in tierPaths.OrderBy(x=>x,StringComparer.Ordinal))
                    {
                        bool safe;
                        try{safe=tier==0?InBuildScope(path) && SafeExisting(path):InCompilerScope(path) && SafeUnder(path,InBuildScope(path)?root:editorRoot);}
                        catch(FileNotFoundException){AbsentCandidate++;continue;}
                        catch(DirectoryNotFoundException){AbsentCandidate++;continue;}
                        catch(Exception){ReadFailures++;throw;}
                        if(!safe){UnsafeCandidate++;Rejected++;throw new AssemblyResolutionException(name);}
                        if(!File.Exists(path)){AbsentCandidate++;continue;}
                        if(new FileInfo(path).Length>MaxDllBytes){Rejected++;throw new AssemblyResolutionException(name);}
                        AssemblyDefinition candidate;
                        try{candidate=AssemblyDefinition.ReadAssembly(path,Reader());}
                        catch(Exception){ReadFailures++;throw;}
                        if(!Eq(candidate.Name.FullName,name.FullName))
                        {
                            try{RecordMismatch(name,candidate.Name);mismatches++;}
                            finally{candidate.Dispose();}
                            continue;
                        }
                        if(exact!=null)
                        {
                            candidate.Dispose();Ambiguous++;Rejected++;
                            throw new AssemblyResolutionException(name);
                        }
                        exact=candidate;exactPath=path;exactTier=tier;
                    }
                }
                if(exact==null)
                {
                    if(mismatches>0)IdentityMismatch++;else Missing++;
                    throw new AssemblyResolutionException(name);
                }
                cache.Add(name.FullName,exact);
                found=exact;exact=null;
                Hits++;
                if(exactTier==1)CompilerHits++;
                else if(String.Equals(exactPath,sibling,StringComparison.Ordinal))SiblingHits++;else ReportHits++;
                return found;
            }
            finally{if(exact!=null)exact.Dispose();}
        }
        public string SafeCounts()
        {
            return " requests="+Requests+" hits="+Hits+" cached="+Cached+
                " missing="+Missing+" identity_mismatch="+IdentityMismatch+
                " rejected="+Rejected+" read_failures="+ReadFailures;
        }
        public string SafeScopeCounts()
        {
            return " report_dll_rows="+ReportDllRows+" report_admitted="+ReportAdmitted+
                " report_excluded="+ReportExcluded+" report_duplicates="+ReportDuplicates+
                " sibling_hits="+SiblingHits+" report_hits="+ReportHits+
                " candidate_mismatch="+CandidateMismatch+" version_mismatch="+VersionMismatch+
                " culture_mismatch="+CultureMismatch+" token_mismatch="+TokenMismatch+
                " retargetable_mismatch="+RetargetableMismatch+" name_mismatch="+NameMismatch+
                " other_mismatch="+OtherMismatch+" ambiguous="+Ambiguous+
                " unsafe_candidate="+UnsafeCandidate+" absent_candidate="+AbsentCandidate;
        }
        public string SafeCompilerCounts()
        {
            return " compiler_graph_exact="+CompilerGraphExact+" compiler_rows="+CompilerRows+
                " compiler_admitted="+CompilerAdmitted+" compiler_excluded="+CompilerExcluded+
                " compiler_duplicates="+CompilerDuplicates+" compiler_attempts="+CompilerAttempts+
                " compiler_hits="+CompilerHits+" compiler_overlap="+CompilerOverlap;
        }
        public void Dispose()
        {
            if(disposed)return;
            disposed=true;
            foreach(var item in cache.Values)item.Dispose();
            cache.Clear();
        }
    }
}
