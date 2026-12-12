// Only explicit player-build report paths and the exact player sibling are
// candidates. Never search editor, package, asset, GAC or network locations.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Mono.Cecil;
using UnityEditor.Build.Reporting;

namespace RaftIndependentProof
{
    public sealed class RaftProofCecilReportResolver : IAssemblyResolver
    {
        const int MaxReportRows=250000, MaxDllRows=4096, MaxCandidates=32;
        const long MaxDllBytes=256L*1024*1024;
        static readonly string[] BuildRoots={"Temp","Library/Bee","Library/PlayerScriptAssemblies",
            "Library/PlayerDataCache","Library/BuildPlayerData","Library/Il2cppBuildCache","Library/PlayerBuildCache"};
        readonly string root, directory;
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
        public RaftProofCecilReportResolver(string playerAssembly,string projectRoot,IEnumerable<string> reportPaths)
        {
            root=Path.GetFullPath(projectRoot).TrimEnd(Path.DirectorySeparatorChar);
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
        }
        public static RaftProofCecilReportResolver FromReport(string player,string projectRoot,BuildReport report)
        {
            if(report==null)throw new ArgumentNullException(nameof(report));
            var get=report.GetType().GetMethod("GetFiles",Type.EmptyTypes);
            var prop=report.GetType().GetProperty("files");
            var files=(get!=null?get.Invoke(report,null):prop==null?null:prop.GetValue(report,null)) as System.Collections.IEnumerable;
            if(files==null)throw new InvalidOperationException("RAFT_REPORT_RESOLVER_GATE report_files");
            return new RaftProofCecilReportResolver(player,projectRoot,ReportPaths(files));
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
        bool SafeExisting(string path)
        {
            if(path!=root && !path.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.Ordinal))return false;
            if((File.GetAttributes(root)&FileAttributes.ReparsePoint)!=0)return false;
            if(path==root)return true;
            string current=root;
            foreach(var part in path.Substring(root.Length+1).Split(Path.DirectorySeparatorChar))
            {
                current=Path.Combine(current,part);
                if((File.GetAttributes(current)&FileAttributes.ReparsePoint)!=0)return false;
            }
            return true;
        }
        public ReaderParameters Reader()
        {
            if(disposed)throw new ObjectDisposedException(nameof(RaftProofCecilReportResolver));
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
            if(disposed)throw new ObjectDisposedException(nameof(RaftProofCecilReportResolver));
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
            int mismatches=0;
            try
            {
                foreach(var path in paths.OrderBy(x=>x,StringComparer.Ordinal))
                {
                    bool safe;
                    try{safe=InBuildScope(path) && SafeExisting(path);}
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
                    exact=candidate;exactPath=path;
                }
                if(exact==null)
                {
                    if(mismatches>0)IdentityMismatch++;else Missing++;
                    throw new AssemblyResolutionException(name);
                }
                cache.Add(name.FullName,exact);
                found=exact;exact=null;
                Hits++;
                if(String.Equals(exactPath,sibling,StringComparison.Ordinal))SiblingHits++;else ReportHits++;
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
        public void Dispose()
        {
            if(disposed)return;
            disposed=true;
            foreach(var item in cache.Values)item.Dispose();
            cache.Clear();
        }
    }
}
