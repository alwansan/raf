// Source-free tests of actual transition methods and the exact owner core.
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
    public static class RaftProofSdkTransitionProbe
    {
        [Serializable] sealed class Plan
        {
            public string run_id,scene_path,scene_sha,clone_path,clone_sha,shader_path,candidate_shader_sha;
        }
        static void Need(bool ok)
        {
            if(!ok) throw new InvalidOperationException("synthetic SDK transition assertion");
        }
        static string Hash(string path)
        {
            using(var h=SHA256.Create()) return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
        }
        static void Reject(Action action,string code)
        {
            try { action(); }
            catch(BuildFailedException e)
            {
                Need(e.Message=="RAFT_PROOF_GATE "+code);
                return;
            }
            throw new InvalidOperationException("synthetic SDK negative accepted");
        }
        static KeyValuePair<string,string>[] Edit(string path,string text)
        {
            return new[]{new KeyValuePair<string,string>(path,text)};
        }
        static Plan Make(string dir,string run,string text,bool bom)
        {
            Directory.CreateDirectory(dir);
            var p=new Plan{run_id=run,scene_path=Path.Combine(dir,"scene.unity"),
                clone_path=Path.Combine(dir,"clone.mat"),shader_path=Path.Combine(dir,"shader.shader")};
            File.WriteAllText(p.scene_path,text,new UTF8Encoding(bom));
            File.WriteAllText(p.clone_path,"synthetic material",new UTF8Encoding(false));
            File.WriteAllText(p.shader_path,"synthetic shader",new UTF8Encoding(false));
            p.scene_sha=Hash(p.scene_path);p.clone_sha=Hash(p.clone_path);p.candidate_shader_sha=Hash(p.shader_path);
            var plan=Path.Combine(dir,"installed.json");
            File.WriteAllText(plan,JsonUtility.ToJson(p));
            Environment.SetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN",plan);
            return p;
        }
        public static void Run(string run)
        {
            string old=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN");
            string root=Path.Combine(Path.GetDirectoryName(old),"sdk-transition-probe");
            var source=new string('a',32);
            var targets=new Dictionary<string,ScriptBindingTarget>{{source,new ScriptBindingTarget(new string('b',32),-123456789012345L)}};
            var sources=new[]{source};
            try
            {
                // CRLF, UTF8 BOM, an oversized chunk boundary, no trailing LF,
                // and a non-script reference using the same source GUID.
                string original="%YAML 1.1\r\n  m_Name: "+new string('x',70000)+"\r\n  m_Script: {fileID: 11500000, guid: "+source+", type: 3}\r\n  m_Material: {fileID: 11500000, guid: "+source+", type: 3}";
                var p=Make(Path.Combine(root,"changed"),run,original,true);
                var changed=SdkScriptBindingCore.Rewrite(File.ReadAllText(p.scene_path),sources,targets);
                Need(changed.Changes==1 && changed.MissingTargets.Count==0 && changed.Text!=original);
                RaftProofSdkTransition.Begin();
                Reject(()=>RaftProofSdkTransition.Accept(),"sdk_transition_missing_receipt");
                Reject(()=>RaftProofSdkTransition.Record(new KeyValuePair<string,string>[0],sources,targets),"sdk_transition_non_owner_edit");
                Reject(()=>RaftProofSdkTransition.Record(Edit(p.scene_path,changed.Text.Replace("m_Material","m_Materials")),sources,targets),"sdk_transition_non_owner_edit");
                Reject(()=>RaftProofSdkTransition.Record(Edit(p.scene_path,changed.Text.Replace("\r\n","\n")),sources,targets),"sdk_transition_non_owner_edit");
                Reject(()=>RaftProofSdkTransition.Record(Edit(p.scene_path,changed.Text.Replace("-123456789012345","-123456789012346")),sources,targets),"sdk_transition_non_owner_edit");
                Reject(()=>RaftProofSdkTransition.Record(Edit(p.scene_path,changed.Text).Concat(Edit(p.scene_path,changed.Text)),sources,targets),"sdk_transition_duplicate_edit");
                RaftProofSdkTransition.Record(Edit(p.scene_path,changed.Text),sources,targets);
                Reject(()=>RaftProofSdkTransition.Accept(),"sdk_transition_output_drift");
                File.WriteAllText(p.scene_path,changed.Text,new UTF8Encoding(false));
                Need(RaftProofSdkTransition.Accept()==Hash(p.scene_path) && Hash(p.scene_path)!=p.scene_sha);
                File.AppendAllText(p.scene_path,"\n");
                Reject(()=>RaftProofSdkTransition.Accept(),"sdk_transition_output_drift");
                File.WriteAllText(p.scene_path,changed.Text,new UTF8Encoding(false));
                File.AppendAllText(p.clone_path,"tampered");
                Reject(()=>RaftProofSdkTransition.Accept(),"sdk_transition_clone_drift");
                File.WriteAllText(p.clone_path,"synthetic material",new UTF8Encoding(false));
                File.AppendAllText(p.shader_path,"tampered");
                Reject(()=>RaftProofSdkTransition.Accept(),"sdk_transition_shader_drift");
                File.WriteAllText(p.shader_path,"synthetic shader",new UTF8Encoding(false));
                string receipt=Path.Combine(Path.GetDirectoryName(p.scene_path),"sdk-scene-transition.json");
                string saved=File.ReadAllText(receipt);
                File.WriteAllText(receipt,saved.Replace("\""+run+"\"","\"0-0\""));
                Reject(()=>RaftProofSdkTransition.Accept(),"sdk_transition_receipt");
                File.WriteAllText(receipt,saved);
                Need(RaftProofSdkTransition.Accept()==Hash(p.scene_path));
                Debug.Log("RAFT_SDK_PROBE_CHANGED_PASS run="+run+" owner_core=true exact_bytes=true unauthorized_rejected=true");
                p=Make(Path.Combine(root,"unchanged"),run,"%YAML 1.1\r\n  m_Name: untouched",true);
                RaftProofSdkTransition.Begin();
                RaftProofSdkTransition.Record(new KeyValuePair<string,string>[0],sources,targets);
                Need(RaftProofSdkTransition.Accept()==p.scene_sha && Hash(p.scene_path)==p.scene_sha);
                Reject(()=>RaftProofSdkTransition.Record(new KeyValuePair<string,string>[0],sources,targets),"sdk_transition_reentrant");
                Debug.Log("RAFT_SDK_PROBE_UNCHANGED_PASS run="+run+" no_rewrite=true original_bytes=true duplicate_rejected=true");
            }
            finally
            {
                Environment.SetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN",old);
                if(Directory.Exists(root)) Directory.Delete(root,true);
            }
        }
    }
}
