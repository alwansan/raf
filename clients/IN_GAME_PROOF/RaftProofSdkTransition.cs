// Private diagnostic handoff across the owner's required SDK rebinding.
// The owner resolver supplies its validated, not-yet-written edit list.
// No source paths, identifiers, serialized contents or hashes are logged.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor.Build;
using UnityEngine;
using RaftAndroid.Editor;

namespace RaftIndependentProof
{
    public static class RaftProofSdkTransition
    {
        [Serializable] sealed class Plan
        {
            public string run_id, scene_path, scene_sha, clone_path, clone_sha, shader_path, candidate_shader_sha;
        }
        [Serializable] sealed class Receipt
        {
            public string run_id, original_scene_sha, expected_scene_sha;
            public int changed_script_pointers;
        }
        static void Need(bool ok,string code)
        {
            if(!ok) throw new BuildFailedException("RAFT_PROOF_GATE "+code);
        }
        static string Hex(byte[] b) => BitConverter.ToString(b).Replace("-","").ToLowerInvariant();
        static string Hash(string path)
        {
            using(var sha=SHA256.Create())
            using(var f=File.OpenRead(path)) return Hex(sha.ComputeHash(f));
        }
        static string TextHash(string text)
        {
            // Match File.WriteAllText(path,text,new UTF8Encoding(false))
            // without allocating a second scene-sized byte array.
            using(var sha=SHA256.Create())
            using(var stream=new CryptoStream(Stream.Null,sha,CryptoStreamMode.Write))
            {
                using(var writer=new StreamWriter(stream,new UTF8Encoding(false),65536,true)) writer.Write(text);
                stream.FlushFinalBlock();
                return Hex(sha.Hash);
            }
        }
        static string PlanPath()
        {
            var p=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN");
            Need(!String.IsNullOrEmpty(p) && File.Exists(p) && new FileInfo(p).Length<=8*1024*1024,"sdk_transition_plan");
            return Path.GetFullPath(p);
        }
        static string ReceiptPath() => Path.Combine(Path.GetDirectoryName(PlanPath()),"sdk-scene-transition.json");
        static Plan ReadPlan()
        {
            var p=JsonUtility.FromJson<Plan>(File.ReadAllText(PlanPath()));
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(p!=null && !String.IsNullOrEmpty(run) && p.run_id==run &&
                !String.IsNullOrEmpty(p.scene_path) && !String.IsNullOrEmpty(p.clone_path) &&
                !String.IsNullOrEmpty(p.shader_path),"sdk_transition_plan");
            return p;
        }
        static void CheckAssets(Plan p)
        {
            Need(Hash(p.clone_path)==p.clone_sha,"sdk_transition_clone_drift");
            Need(Hash(p.shader_path)==p.candidate_shader_sha,"sdk_transition_shader_drift");
        }
        static void CheckBefore(Plan p)
        {
            Need(Hash(p.scene_path)==p.scene_sha,"sdk_transition_original_drift");
            CheckAssets(p);
        }
        public static void Begin()
        {
            var p=ReadPlan();
            CheckBefore(p);
            Need(!File.Exists(ReceiptPath()),"sdk_transition_reentrant");
            Debug.Log("RAFT_PROOF_CHECKPOINT_OWNER_INPUT_VALIDATED run="+p.run_id);
        }
        // Keep line endings exactly, including the final line without LF.
        // This uses bounded read buffers rather than another full scene copy.
        static IEnumerable<string> ExactLines(TextReader reader)
        {
            var buffer=new char[65536];
            var tail=new StringBuilder();
            int n;
            while((n=reader.Read(buffer,0,buffer.Length))>0)
            {
                int start=0;
                for(int i=0;i<n;i++)
                {
                    if(buffer[i]!='\n') continue;
                    tail.Append(buffer,start,i-start+1);
                    yield return tail.ToString();
                    tail.Length=0;
                    start=i+1;
                }
                tail.Append(buffer,start,n-start);
            }
            if(tail.Length>0) yield return tail.ToString();
        }
        // Check each exact line against the owner mapping/core, never a
        // wildcard accepting arbitrary script-pointer or non-script changes.
        static int VerifyRewrite(TextReader before,TextReader after,
            IEnumerable<string> sourceGuids,IReadOnlyDictionary<string,ScriptBindingTarget> targets)
        {
            var sources=sourceGuids.ToArray();
            int count=0;
            using(var lines=after==null ? null : ExactLines(after).GetEnumerator())
            {
                foreach(var line in ExactLines(before))
                {
                    string expected=line;
                    if(line.IndexOf("m_Script:",StringComparison.Ordinal)>=0)
                    {
                        var result=SdkScriptBindingCore.Rewrite(line,sources,targets);
                        Need(result.MissingTargets.Count==0,"sdk_transition_unresolved_script");
                        expected=result.Text;
                        count=checked(count+result.Changes);
                    }
                    string observed=line;
                    if(lines!=null)
                    {
                        Need(lines.MoveNext(),"sdk_transition_non_owner_edit");
                        observed=lines.Current;
                    }
                    Need(observed==expected,"sdk_transition_non_owner_edit");
                }
                Need(lines==null || !lines.MoveNext(),"sdk_transition_non_owner_edit");
            }
            return count;
        }
        public static void Record(IEnumerable<KeyValuePair<string,string>> edits,
            IEnumerable<string> sourceGuids,IReadOnlyDictionary<string,ScriptBindingTarget> targets)
        {
            var p=ReadPlan();
            CheckBefore(p);
            Need(!File.Exists(ReceiptPath()),"sdk_transition_reentrant");
            var path=Path.GetFullPath(p.scene_path);
            var matches=edits.Where(x=>Path.GetFullPath(x.Key)==path).ToArray();
            Need(matches.Length<=1,"sdk_transition_duplicate_edit");
            var text=matches.Length==1 ? matches[0].Value : null;
            int count;
            using(var before=new StreamReader(path,Encoding.UTF8,true,65536))
            using(var after=text==null ? null : new StringReader(text))
                count=VerifyRewrite(before,after,sourceGuids,targets);
            Need((count>0)==(matches.Length==1),"sdk_transition_change_count");
            CheckBefore(p);
            var r=new Receipt{run_id=p.run_id,original_scene_sha=p.scene_sha,
                expected_scene_sha=text==null ? p.scene_sha : TextHash(text),changed_script_pointers=count};
            using(var f=new FileStream(ReceiptPath(),FileMode.CreateNew,FileAccess.Write,FileShare.None))
            using(var w=new StreamWriter(f,new UTF8Encoding(false))) w.Write(JsonUtility.ToJson(r));
            Debug.Log("RAFT_PROOF_CHECKPOINT_SDK_REWRITE_PLANNED run="+p.run_id);
            Debug.Log("RAFT_PROOF_SDK_TRANSITION run="+p.run_id+" changed_script_pointers="+count+
                " scene_changed="+(r.original_scene_sha!=r.expected_scene_sha?"true":"false"));
        }
        public static string Accept()
        {
            var p=ReadPlan();
            var path=ReceiptPath();
            Need(File.Exists(path) && new FileInfo(path).Length<=4096,"sdk_transition_missing_receipt");
            var r=JsonUtility.FromJson<Receipt>(File.ReadAllText(path));
            Need(r!=null && r.run_id==p.run_id && r.original_scene_sha==p.scene_sha &&
                !String.IsNullOrEmpty(r.expected_scene_sha) && r.changed_script_pointers>=0 &&
                (r.changed_script_pointers>0)==(r.expected_scene_sha!=p.scene_sha),"sdk_transition_receipt");
            Need(Hash(p.scene_path)==r.expected_scene_sha,"sdk_transition_output_drift");
            CheckAssets(p);
            Debug.Log("RAFT_PROOF_CHECKPOINT_OWNER_OUTPUT_VALIDATED run="+p.run_id);
            return r.expected_scene_sha;
        }
    }
}
