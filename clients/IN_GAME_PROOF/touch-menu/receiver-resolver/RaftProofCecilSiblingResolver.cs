// Only resolve dependencies from the actual disposable player assembly directory.
// No editor, GAC, current-directory, network, or source-asset fallback.
using System;
using System.Collections.Generic;
using System.IO;
using Mono.Cecil;

namespace RaftIndependentProof
{
    public sealed class RaftProofCecilSiblingResolver : IAssemblyResolver
    {
        readonly string directory;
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
        public RaftProofCecilSiblingResolver(string playerAssembly)
        {
            directory=Path.GetDirectoryName(Path.GetFullPath(playerAssembly));
            if(String.IsNullOrEmpty(directory) || !Directory.Exists(directory))
                throw new DirectoryNotFoundException();
        }
        public ReaderParameters Reader()
        {
            if(disposed)throw new ObjectDisposedException(nameof(RaftProofCecilSiblingResolver));
            return new ReaderParameters{AssemblyResolver=this,InMemory=true,
                ReadingMode=ReadingMode.Deferred,ReadSymbols=false};
        }
        public AssemblyDefinition Resolve(AssemblyNameReference name){return Resolve(name,null);}
        public AssemblyDefinition Resolve(AssemblyNameReference name,ReaderParameters ignored)
        {
            if(disposed)throw new ObjectDisposedException(nameof(RaftProofCecilSiblingResolver));
            Requests++;
            if(name==null)throw new ArgumentNullException(nameof(name));
            var simple=name.Name;
            if(String.IsNullOrEmpty(simple) || simple.Length>255 || simple=="." || simple==".." ||
                simple.IndexOfAny(new[]{'/','\\',':','\0'})>=0 || Path.GetFileName(simple)!=simple ||
                name.IsWindowsRuntime)
            {
                Rejected++;
                throw new AssemblyResolutionException(name);
            }
            AssemblyDefinition found;
            if(cache.TryGetValue(name.FullName,out found))
            {
                Cached++;
                return found;
            }
            var path=Path.Combine(directory,simple+".dll");
            if(!File.Exists(path))
            {
                Missing++;
                throw new AssemblyResolutionException(name);
            }
            if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)
            {
                Rejected++;
                throw new AssemblyResolutionException(name);
            }
            try{found=AssemblyDefinition.ReadAssembly(path,Reader());}
            catch(Exception){ReadFailures++;throw;}
            if(!String.Equals(found.Name.FullName,name.FullName,StringComparison.OrdinalIgnoreCase))
            {
                found.Dispose();
                IdentityMismatch++;
                throw new AssemblyResolutionException(name);
            }
            cache.Add(name.FullName,found);
            Hits++;
            return found;
        }
        public string SafeCounts()
        {
            return " requests="+Requests+" hits="+Hits+" cached="+Cached+
                " missing="+Missing+" identity_mismatch="+IdentityMismatch+
                " rejected="+Rejected+" read_failures="+ReadFailures;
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
