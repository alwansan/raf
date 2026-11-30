// Authored guarded staging and separate world-space verification.
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UObject=UnityEngine.Object;

public static partial class GTPrivateLightImport {
    [Serializable] public class FreshCommit {public string run_id,scene,meta,expected,world,same_export,raw_stage;}
    [Serializable] public class WorldRow {public string id;public float[] matrix,position,direction;public bool active;}
    [Serializable] public class WorldManifest {public WorldRow[] rows;public LightRow[] lights;}
    [Serializable] public class LightRow {public string id,transform_id,owner_id;public bool enabled,self_active,hierarchy_active,effective_active,nonuniform_chain;}
    [Serializable] public class WorldReceipt {
        public string run_id,commitment_sha256,status="INCONCLUSIVE";
        public bool private_guard;
        public int world_rows,world_checks,world_mismatches,light_rows,light_checks,light_mismatches;
        public int disabled_active_hierarchy,enabled_active_hierarchy,nonuniform_light_chains,other_activation,effective_active;
    }
    static string FreshPrivate="/github/workspace/gt-light-fresh-private";
    static FreshCommit FreshExpected;static string FreshDigest;
    static string FreshSha(string file){
        using(var hash=SHA256.Create())using(var stream=File.OpenRead(file))
            return BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","").ToLowerInvariant();
    }
    static void FreshNeed(bool pass){if(!pass)throw new InvalidOperationException();}
    static string FreshArg(string name){
        var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,name);
        FreshNeed(i>=0&&i+1<args.Length);return args[i+1];
    }
    static void FreshCopy(string name,string dest,string digest){
        string src=Path.Combine(FreshPrivate,name);
        FreshNeed(FreshSha(src)==digest&&!File.Exists(dest));
        File.Copy(src,dest,false);FreshNeed(FreshSha(dest)==digest);
    }
    static void PrepareFresh(string root){
        string id=FreshArg("-gtLightRunId");
        FreshNeed(Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&
                  File.Exists(Path.Combine(FreshPrivate,"editor-output-private"))&&
                  File.ReadAllText(Path.Combine(FreshPrivate,"editor-output-private")).Trim()==id);
        string manifest=Path.Combine(FreshPrivate,"commitment.json");
        FreshDigest=FreshSha(manifest);FreshExpected=JsonUtility.FromJson<FreshCommit>(File.ReadAllText(manifest));
        FreshNeed(FreshExpected!=null&&FreshExpected.run_id==id&&
                  FreshSha(Path.Combine(FreshPrivate,"expected-world.json"))==FreshExpected.world);
        FreshCopy("expected-private.json",Path.Combine(root,"expected-private.json"),FreshExpected.expected);
        FreshCopy("PrivateScene.unity",Path.Combine(Application.dataPath,"PrivateScene.unity"),FreshExpected.scene);
        FreshCopy("PrivateScene.unity.meta",Path.Combine(Application.dataPath,"PrivateScene.unity.meta"),FreshExpected.meta);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
    }
    static void WorldCheck(WorldReceipt r,bool pass){r.world_checks++;if(!pass)r.world_mismatches++;}
    static void LightCheck(WorldReceipt r,bool pass){r.light_checks++;if(!pass)r.light_mismatches++;}
    static void ObserveWorld(string root,string guid,Dictionary<string,UObject> found){
        var r=new WorldReceipt{run_id=FreshExpected.run_id,commitment_sha256=FreshDigest,private_guard=true};
        try{
            string file=Path.Combine(FreshPrivate,"expected-world.json");FreshNeed(FreshSha(file)==FreshExpected.world);
            var expected=JsonUtility.FromJson<WorldManifest>(File.ReadAllText(file));
            FreshNeed(expected!=null&&expected.rows.Length>=1&&expected.rows.Length<=1092&&expected.lights.Length==107);
            foreach(var n in expected.rows){
                FreshNeed(found.TryGetValue(n.id,out UObject obj)&&obj is Transform);
                var t=(Transform)obj;var matrix=t.localToWorldMatrix;var values=new float[16];
                for(int y=0;y<4;y++)for(int x=0;x<4;x++)values[y*4+x]=matrix[y,x];
                WorldCheck(r,Vec(n.matrix,values));
                var p=t.position;var d=t.forward;
                WorldCheck(r,Vec(n.position,p.x,p.y,p.z));
                WorldCheck(r,Vec(n.direction,d.x,d.y,d.z));
                WorldCheck(r,t.gameObject.activeInHierarchy==n.active);
                r.world_rows++;
            }
            foreach(var n in expected.lights){
                FreshNeed(found.TryGetValue(n.id,out UObject objLight)&&objLight is Light);
                var light=(Light)objLight;
                LightCheck(r,Id(light.transform,guid)==n.transform_id);
                LightCheck(r,Id(light.gameObject,guid)==n.owner_id);
                LightCheck(r,light.enabled==n.enabled);
                LightCheck(r,light.gameObject.activeSelf==n.self_active);
                LightCheck(r,light.gameObject.activeInHierarchy==n.hierarchy_active);
                LightCheck(r,light.isActiveAndEnabled==n.effective_active);
                bool nonuniform=false;
                for(Transform cur=light.transform;cur!=null;cur=cur.parent){
                    var v=cur.localScale;nonuniform|=(double)Mathf.Max(v.x,Mathf.Max(v.y,v.z))-(double)Mathf.Min(v.x,Mathf.Min(v.y,v.z))>1e-6;
                }
                LightCheck(r,nonuniform==n.nonuniform_chain);if(nonuniform)r.nonuniform_light_chains++;
                if(light.isActiveAndEnabled)r.effective_active++;
                if(!light.enabled&&light.gameObject.activeInHierarchy)r.disabled_active_hierarchy++;
                else if(light.enabled&&light.gameObject.activeInHierarchy)r.enabled_active_hierarchy++;
                else r.other_activation++;
                r.light_rows++;
            }
            r.status=r.world_rows==expected.rows.Length&&r.world_checks==4*r.world_rows&&r.world_mismatches==0
                &&r.light_rows==107&&r.light_checks==749&&r.light_mismatches==0&&r.disabled_active_hierarchy==1
                &&r.enabled_active_hierarchy==106&&r.nonuniform_light_chains==10&&r.other_activation==0&&r.effective_active==106?"PASS":"FAIL";
        }finally{
            File.WriteAllText(Path.Combine(FreshPrivate,"world-safe.json"),JsonUtility.ToJson(r));
        }
    }
}
