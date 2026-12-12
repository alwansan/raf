// Editor-only, disposable player assembly instrumentation. Never patch the
// editor assembly, saved scene, source files, original DLL or another method.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public sealed class RaftProofReceiverEntryWeaver : IPostBuildPlayerScriptDLLs
    {
        sealed class Plan
        {
            public string run,source,guid,digest,type,method,parameter;
            public long localId;
            public string scenePath,buttonAnchor,receiverAnchor,argumentAnchor;
            public bool copyVerified;
        }
        static Plan plan;
        static bool applied;
        public int callbackOrder => 2000;
        static void Need(bool b,string code)
        {
            if(!b)throw new BuildFailedException("RAFT_RECEIVER_WEAVE_GATE "+code);
        }
        static string Hash(string path)
        {
            using(var sha=SHA256.Create())
            using(var f=File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant();
        }
        static string CecilName(Type t) {return t.FullName.Replace('+','/');}
        public static void Prepare(Button b,string run)
        {
            Need(plan==null && !applied && b && !String.IsNullOrEmpty(run),"plan");
            MonoBehaviour receiver;string method,stored;Component argument;
            Need(RaftProofMenuRouteEditor.TryBinding(b,true,out receiver,out method,out argument,out stored)
                && receiver && argument && receiver.gameObject.scene==b.gameObject.scene &&
                argument.gameObject.scene==b.gameObject.scene,"identity");
            var t=receiver.GetType();
            var parameter=Type.GetType(stored,false);
            Need(parameter!=null && typeof(Component).IsAssignableFrom(parameter) &&
                !parameter.ContainsGenericParameters && t.Assembly.GetName().Name=="Assembly-CSharp" &&
                !t.ContainsGenericParameters,"signature");
            var exact=t.GetMethods(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic)
                .Where(m=>m.Name==method && m.DeclaringType==t && !m.IsGenericMethod &&
                    !m.IsAbstract && !m.IsStatic && m.ReturnType==typeof(void) &&
                    m.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{parameter})).ToArray();
            Need(exact.Length==1 && exact[0].GetMethodBody()!=null &&
                exact[0].Equals(UnityEventBase.GetValidMethodInfo(receiver,method,new[]{parameter})),"method");
            var script=MonoScript.FromMonoBehaviour(receiver);
            Need(script && script.GetClass()==t,"script_class");
            var source=AssetDatabase.GetAssetPath(script);
            string guid;long local;
            Need(!String.IsNullOrEmpty(source) && source.StartsWith("Assets/Scripts/",StringComparison.Ordinal) &&
                source.EndsWith(".cs",StringComparison.Ordinal) && File.Exists(source),"source_path");
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out local) &&
                !String.IsNullOrEmpty(guid) && local!=0,"source_guid");
            plan=new Plan{run=run,source=source,guid=guid,localId=local,digest=Hash(source),
                type=CecilName(t),method=method,parameter=CecilName(parameter),
                scenePath=b.gameObject.scene.path,buttonAnchor=Anchor(b),receiverAnchor=Anchor(receiver),argumentAnchor=Anchor(argument)};
            Debug.Log("RAFT_RECEIVER_WEAVE_PLAN run="+run+" exact_binding=true exact_source=true");
        }
        // Private stable hierarchy/component ordinal anchor, never emitted.
        static string Anchor(Component c)
        {
            Need(c && c.gameObject.scene.IsValid(),"anchor");
            var chain=new List<int>();
            for(var t=c.transform;t!=null;t=t.parent)
            {
                Need(chain.Count<1024,"anchor_depth");
                chain.Add(t.GetSiblingIndex());
            }
            chain.Reverse();
            var same=c.GetComponents(c.GetType());
            int index=Array.IndexOf(same,c);
            Need(index>=0,"anchor_component");
            return String.Join("/",chain.Select(x=>x.ToString()))+":"+CecilName(c.GetType())+":"+index;
        }
        public static void VerifyBuildCopy(RaftProofMenuRoute r,string run)
        {
            Need(plan!=null && !plan.copyVerified && r && r.runId==run && plan.run==run &&
                r.componentMode && r.expectedButton && r.expectedReceiver && r.expectedArgument,"copy_plan");
            MonoBehaviour receiver;string method,stored;Component argument;
            Need(RaftProofMenuRouteEditor.TryBinding(r.expectedButton,true,out receiver,out method,out argument,out stored)
                && receiver==r.expectedReceiver && argument==r.expectedArgument &&
                method==r.expectedMethod && stored==r.expectedStoredType,"copy_binding");
            var parameter=Type.GetType(stored,false);
            Need(parameter!=null && CecilName(receiver.GetType())==plan.type &&
                method==plan.method && CecilName(parameter)==plan.parameter &&
                r.gameObject.scene.path==plan.scenePath &&
                Anchor(r.expectedButton)==plan.buttonAnchor && Anchor(receiver)==plan.receiverAnchor &&
                Anchor(argument)==plan.argumentAnchor,"copy_anchor");
            plan.copyVerified=true;
        }
        static IEnumerable<TypeDefinition> AllTypes(IEnumerable<TypeDefinition> roots)
        {
            foreach(var t in roots)
            {
                yield return t;
                foreach(var n in AllTypes(t.NestedTypes))yield return n;
            }
        }
        static MethodDefinition Target(ModuleDefinition m)
        {
            var types=AllTypes(m.Types).Where(t=>t.FullName==plan.type).ToArray();
            Need(types.Length==1,"player_type");
            var methods=types[0].Methods.Where(x=>x.Name==plan.method && x.HasBody &&
                !x.IsStatic && !x.HasGenericParameters && !x.IsAbstract &&
                x.ReturnType.FullName=="System.Void" && x.Parameters.Count==1 &&
                x.Parameters[0].ParameterType.FullName==plan.parameter).ToArray();
            Need(methods.Length==1 && methods[0].Body.Instructions.Count>0,"player_method");
            return methods[0];
        }
        static MethodDefinition Witness(ModuleDefinition m)
        {
            var types=AllTypes(m.Types).Where(t=>t.FullName=="RaftIndependentProof.RaftProofReceiverEntry").ToArray();
            Need(types.Length==1,"witness_type");
            var methods=types[0].Methods.Where(x=>x.Name=="Observe" && x.IsPublic && x.IsStatic &&
                x.HasBody && !x.HasGenericParameters && x.ReturnType.FullName=="System.Void" &&
                x.Parameters.Count==2 && x.Parameters[0].ParameterType.FullName=="UnityEngine.MonoBehaviour" &&
                x.Parameters[1].ParameterType.FullName=="UnityEngine.Component").ToArray();
            Need(methods.Length==1,"witness_method");
            return methods[0];
        }
        static string Operand(object o,Dictionary<Instruction,int> index)
        {
            if(o==null)return "";
            var ins=o as Instruction;
            if(ins!=null)return "i:"+index[ins];
            var many=o as Instruction[];
            if(many!=null)return "s:"+String.Join(",",many.Select(x=>index[x].ToString()));
            var member=o as MemberReference;
            if(member!=null)return "m:"+member.FullName;
            var v=o as VariableDefinition;
            if(v!=null)return "v:"+v.Index;
            var p=o as ParameterDefinition;
            if(p!=null)return "p:"+p.Index;
            return Convert.ToString(o,System.Globalization.CultureInfo.InvariantCulture);
        }
        static string Fingerprint(MethodDefinition method,int skip)
        {
            var body=method.Body;
            var list=body.Instructions.Skip(skip).ToArray();
            var index=list.Select((x,i)=>new{x,i}).ToDictionary(x=>x.x,x=>x.i);
            Func<Instruction,int> idx=x=>x==null?-1:index[x];
            var rows=list.Select(x=>x.OpCode.Code.ToString()+":"+Operand(x.Operand,index)).ToList();
            rows.AddRange(body.Variables.Select(x=>"V:"+x.VariableType.FullName));
            rows.AddRange(body.ExceptionHandlers.Select(x=>"EH:"+x.HandlerType+":"+idx(x.TryStart)+":"+idx(x.TryEnd)+":"+
                idx(x.HandlerStart)+":"+idx(x.HandlerEnd)+":"+idx(x.FilterStart)+":"+(x.CatchType==null?"":x.CatchType.FullName)));
            rows.Add("INIT:"+body.InitLocals);
            // Do not emit source or IL; fingerprint used only within private process.
            using(var sha=SHA256.Create())
                return Convert.ToBase64String(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(String.Join("\n",rows))));
        }
        static bool StartsWithWitness(MethodDefinition method,MethodDefinition witness)
        {
            var i=method.Body.Instructions;
            return i.Count>=4 && i[0].OpCode==OpCodes.Ldarg_0 && i[1].OpCode==OpCodes.Ldarg_1 &&
                i[2].OpCode==OpCodes.Call && i[2].Operand is MethodReference &&
                ((MethodReference)i[2].Operand).FullName==witness.FullName;
        }
        static string GetPlayerAssembly(BuildReport report)
        {
            // Unity 2021.3 exposes BuildReport.files; newer editors use GetFiles.
            // Reflection deliberately supports only those two report accessors.
            var get=report.GetType().GetMethod("GetFiles",Type.EmptyTypes);
            var prop=report.GetType().GetProperty("files");
            var files=(get!=null?get.Invoke(report,null):prop==null?null:prop.GetValue(report,null)) as System.Collections.IEnumerable;
            Need(files!=null,"report_files");
            var root=Path.GetFullPath(Path.Combine(Application.dataPath,".."))+Path.DirectorySeparatorChar;
            var paths=new HashSet<string>(StringComparer.Ordinal);
            foreach(var f in files)
            {
                var fp=f.GetType().GetProperty("path");
                var ff=f.GetType().GetField("path");
                var value=(fp!=null?fp.GetValue(f,null):ff==null?null:ff.GetValue(f)) as string;
                if(String.IsNullOrEmpty(value) || Path.GetFileName(value)!="Assembly-CSharp.dll")continue;
                var full=Path.GetFullPath(value);
                if(File.Exists(full))paths.Add(full);
            }
            Need(paths.Count==1,"player_assembly_count");
            var path=paths.Single();
            Need(path.StartsWith(root,StringComparison.Ordinal) &&
                !path.StartsWith(Path.Combine(root,"Library/ScriptAssemblies")+"/",StringComparison.Ordinal) &&
                !path.StartsWith(Path.Combine(root,"Assets")+"/",StringComparison.Ordinal),"player_assembly_scope");
            return path;
        }
        // Preserve every method slot in traversal order, including generic
        // arity, signature, body presence and the target's position. Cecil
        // FullName alone is not a unique key (e.g. M<T>() vs M<T,U>()).
        // No method is omitted or merged when names collide.
        static string[] SnapshotOtherMethods(ModuleDefinition module,MethodDefinition target)
        {
            var rows=new List<string>();
            foreach(var type in AllTypes(module.Types))
            {
                rows.Add("TYPE"); rows.Add(type.FullName);
                rows.Add(type.GenericParameters.Count.ToString());
                rows.Add(type.Methods.Count.ToString());
                foreach(var method in type.Methods)
                {
                    rows.Add("METHOD"); rows.Add(method.FullName);
                    rows.Add(method.GenericParameters.Count.ToString());
                    rows.Add(method.HasBody?"BODY":"NO_BODY");
                    rows.Add(method==target?"TARGET":method.HasBody?Fingerprint(method,0):"NONE");
                }
            }
            return rows.ToArray();
        }
        static string ExceptionKind(Exception e)
        {
            if(e is BuildFailedException)return "BuildFailedException";
            if(e is ArgumentException)return "ArgumentException";
            if(e is InvalidOperationException)return "InvalidOperationException";
            if(e is KeyNotFoundException)return "KeyNotFoundException";
            if(e is AssemblyResolutionException)return "AssemblyResolutionException";
            if(e is UnauthorizedAccessException)return "UnauthorizedAccessException";
            if(e is IOException)return "IOException";
            if(e is NotSupportedException)return "NotSupportedException";
            if(e is NullReferenceException)return "NullReferenceException";
            return "OtherException";
        }
        // Bound the serialized output, including seek/length changes. No
        // original assembly bytes or exception messages leave the private build.
        sealed class BoundedAssemblyStream : MemoryStream
        {
            public const long Limit=256L*1024*1024;
            void Check(long n)
            {
                if(n<0 || n>Limit)throw new BuildFailedException("RAFT_RECEIVER_WEAVE_GATE serialization_bound");
            }
            public override long Position
            {
                get { return base.Position; }
                set { Check(value);base.Position=value; }
            }
            public override long Seek(long offset,SeekOrigin origin)
            {
                long start=origin==SeekOrigin.Begin?0:origin==SeekOrigin.Current?Position:Length;
                if(offset< -start || offset>Limit-start)
                    throw new BuildFailedException("RAFT_RECEIVER_WEAVE_GATE serialization_bound");
                return base.Seek(offset,origin);
            }
            public override void SetLength(long n){Check(n);base.SetLength(n);}
            public override void Write(byte[] buffer,int offset,int count)
            {
                Check(Position+(long)count);base.Write(buffer,offset,count);
            }
            public override void WriteByte(byte value){Check(Position+1);base.WriteByte(value);}
        }
        static string ioPhase="none";
        static void Io(string phase)
        {
            ioPhase=phase;
            Debug.Log("RAFT_RECEIVER_WEAVE_IO run="+plan.run+" phase="+phase);
        }
        static string IoKind(Exception e)
        {
            if(e is AssemblyResolutionException)return "assembly_resolution";
            if(e is UnauthorizedAccessException)return "access";
            if(!(e is IOException))return "non_io";
            // Only bounded classifications; never emit the original message.
            string s=(e.Message??"").ToLowerInvariant();
            if(s.Contains("no space left") || s.Contains("disk full") ||
               (e.HResult&65535)==112 || (e.HResult&65535)==28)return "space";
            if(s.Contains("quota"))return "quota";
            if(s.Contains("read-only file system") || s.Contains("read-only filesystem"))return "read_only";
            if(s.Contains("sharing violation") || s.Contains("used by another process") ||
               (e.HResult&65535)==32)return "sharing";
            if(e is FileNotFoundException || e is DirectoryNotFoundException)return "missing";
            if(s.Contains("permission denied") || (e.HResult&65535)==5)return "access";
            return "other_io";
        }
        static long FreeBytes(string directory)
        {
            // DriveInfo may report the container overlay rather than a bind
            // mount. Ask df about the actual destination, not the root.
            try
            {
                if(Application.platform!=RuntimePlatform.LinuxEditor ||
                   directory.IndexOfAny(new[]{'"','\\','\n','\r'})>=0 ||
                   !File.Exists("/bin/df"))return -1;
                var info=new System.Diagnostics.ProcessStartInfo("/bin/df","-Pk -- \""+directory+"\""){
                    UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true,
                    CreateNoWindow=true};
                using(var p=System.Diagnostics.Process.Start(info))
                {
                    if(p==null)return -1;
                    if(!p.WaitForExit(5000)){p.Kill();return -1;}
                    var output=p.StandardOutput.ReadToEnd();
                    var ignored=p.StandardError.ReadToEnd();
                    if(p.ExitCode!=0 || output.Length>8192)return -1;
                    var lines=output.Split(new[]{'\n'},StringSplitOptions.RemoveEmptyEntries);
                    if(lines.Length!=2)return -1;
                    var fields=lines[1].Split((char[])null,StringSplitOptions.RemoveEmptyEntries);
                    long free;
                    if(fields.Length<6 || !Int64.TryParse(fields[3],out free) ||
                        free<0 || free>Int64.MaxValue/1024)return -1;
                    return free*1024;
                }
            }
            catch(Exception){return -1;}
        }
        static void Storage(string path,long bytes)
        {
            var free=FreeBytes(Path.GetDirectoryName(path));
            Debug.Log("RAFT_RECEIVER_WEAVE_STORAGE run="+plan.run+" output_bytes="+bytes+
                " free_bytes="+free);
            // Unknown measurement is diagnosed separately; it does not turn
            // a failed write into a successful one. Fail before touching disk
            // if known free space cannot hold the verified temporary output.
            Need(free<0 || free>=bytes+16L*1024*1024,"write_space");
        }
        static void Persist(BoundedAssemblyStream buffer,string path)
        {
            Io("space");
            Storage(path,buffer.Length);
            Io("create");
            using(var output=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))
            {
                Io("persist");
                buffer.Position=0;
                buffer.CopyTo(output);
                Io("flush");
                output.Flush(true);
                Need(output.Length==buffer.Length,"write_length");
            }
            Io("closed");
        }
        static string stage;
        static int callbackCount;
        static void Stage(string name)
        {
            stage=name;
            Debug.Log("RAFT_RECEIVER_WEAVE_STAGE run="+plan.run+" phase="+name);
        }
        public void OnPostBuildPlayerScriptDLLs(BuildReport report)
        {
            if(plan==null)return;
            callbackCount++;
            stage="callback";
            ioPhase="none";
            try
            {
                Stage("callback");
                Weave(report);
            }
            catch(Exception e)
            {
                // Unity can log a callback exception and still report a player
                // build as Succeeded. Keep a bounded phase/type receipt and
                // require the final applied flag; never print original names/IL.
                Debug.LogError("RAFT_RECEIVER_WEAVE_FAILURE run="+plan.run+
                    " phase="+stage+" kind="+ExceptionKind(e));
                Debug.LogError("RAFT_RECEIVER_WEAVE_IO_FAILURE run="+plan.run+" phase="+ioPhase+
                    " category="+IoKind(e)+" hresult="+unchecked((uint)e.HResult).ToString("x8"));
                throw new BuildFailedException("RAFT_RECEIVER_WEAVE_GATE callback_failed");
            }
        }
        void Weave(BuildReport report)
        {
            Need(callbackCount==1 && !applied && report!=null && report.summary.platform==BuildTarget.Android,"callback");
            Stage("source");
            var script=AssetDatabase.LoadAssetAtPath<MonoScript>(plan.source);
            string guid;long local;
            Need(script && script.GetClass()!=null && CecilName(script.GetClass())==plan.type,"source_class_drift");
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out local) &&
                guid==plan.guid && local==plan.localId && File.Exists(plan.source) &&
                Hash(plan.source)==plan.digest,"source_drift");
            Stage("assembly_path");
            string path=GetPlayerAssembly(report);
            string temp=path+".raft-entry.tmp";
            Need(!File.Exists(temp),"temporary_exists");
            RaftProofCecilCompilerResolver resolver=null;
            try
            {
                resolver=RaftProofCecilCompilerResolver.FromReport(path,Path.GetFullPath(Path.Combine(Application.dataPath,"..")),report);
                var read=resolver.Reader();
                string prior;
                string[] other;
                Stage("read_assembly");
                using(var asm=AssemblyDefinition.ReadAssembly(path,read))
                {
                    Need(asm.Name.Name=="Assembly-CSharp","assembly_identity");
                    var m=asm.MainModule;var target=Target(m);var witness=Witness(m);
                    Need(target!=witness && !StartsWithWitness(target,witness),"already_instrumented");
                    Stage("target_fingerprint");
                    prior=Fingerprint(target,0);
                    Stage("other_snapshot");
                    other=SnapshotOtherMethods(m,target);
                    Stage("insert");
                    var first=target.Body.Instructions[0];var il=target.Body.GetILProcessor();
                    il.InsertBefore(first,il.Create(OpCodes.Ldarg_0));
                    il.InsertBefore(first,il.Create(OpCodes.Ldarg_1));
                    il.InsertBefore(first,il.Create(OpCodes.Call,witness));
                    target.Body.MaxStackSize=Math.Max(target.Body.MaxStackSize,2);
                    Need(StartsWithWitness(target,witness) && Fingerprint(target,3)==prior,"in_memory_verify");
                    Stage("write");
                    Need(new FileInfo(path).Length<=BoundedAssemblyStream.Limit,"input_assembly_bound");
                    Io("serialize");
                    using(var buffer=new BoundedAssemblyStream())
                    {
                        asm.Write(buffer);
                        Need(buffer.Length>0 && buffer.Length<=BoundedAssemblyStream.Limit,"serialized_length");
                        Persist(buffer,temp);
                    }
                }
                Stage("roundtrip");
                using(var asm=AssemblyDefinition.ReadAssembly(temp,read))
                {
                    var m=asm.MainModule;var target=Target(m);var witness=Witness(m);
                    Need(StartsWithWitness(target,witness) && Fingerprint(target,3)==prior,"roundtrip_target");
                    Stage("roundtrip_other_snapshot");
                    var after=SnapshotOtherMethods(m,target);
                    Need(after.SequenceEqual(other,StringComparer.Ordinal),"roundtrip_others");
                }
                Stage("install");
                // Same-directory atomic replacement only after full roundtrip.
                // Never copy/truncate the original assembly on a write failure.
                Io("hash");
                var verifiedHash=Hash(temp);
                Io("replace");
                File.Replace(temp,path,null);
                Io("verify");
                Need(Hash(path)==verifiedHash,"installed_hash");
                applied=true;
                Stage("applied");
                Debug.Log("RAFT_RECEIVER_WEAVE_PASS run="+plan.run+
                    " exact_target=true original_body_preserved=true other_bodies_preserved=true inserted_calls=1");
            }
            finally
            {
                if(resolver!=null)
                {
                    Debug.Log("RAFT_RECEIVER_RESOLVER_STATS run="+plan.run+resolver.SafeCounts());
                    Debug.Log("RAFT_RECEIVER_REPORT_SCOPE run="+plan.run+resolver.SafeScopeCounts());
                    Debug.Log("RAFT_RECEIVER_COMPILER_SCOPE run="+plan.run+resolver.SafeCompilerCounts());
                    try{resolver.Dispose();}
                    catch(Exception){Debug.LogError("RAFT_RECEIVER_WEAVE_CLEANUP_FAILURE run="+plan.run);}
                }
                if(File.Exists(temp))
                {
                    try{File.Delete(temp);}
                    catch(Exception){Debug.LogError("RAFT_RECEIVER_WEAVE_CLEANUP_FAILURE run="+plan.run);}
                }
            }
        }
        public static void RequireApplied(string run)
        {
            Debug.Log("RAFT_RECEIVER_WEAVE_FINAL run="+run+" callbacks="+callbackCount+
                " applied="+(applied?"true":"false")+" copy_verified="+(plan!=null && plan.copyVerified?"true":"false"));
            Need(callbackCount==1,"callback_count");
            Need(plan!=null && plan.run==run && applied && plan.copyVerified,"not_applied_or_copy_unverified");
        }
    }
}
