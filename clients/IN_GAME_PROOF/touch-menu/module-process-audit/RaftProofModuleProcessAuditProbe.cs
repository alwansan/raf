// Authored types only. Editor metadata test; no Process call and no original assets.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
namespace RaftIndependentProof
{
    public class ModuleAuditDirect : BaseInputModule
    {
        public static int Calls;
        public override void Process(){Calls++;}
    }
    public class ModuleAuditInherited : ModuleAuditDirect {}
    public class ModuleAuditOverride : ModuleAuditDirect { public override void Process(){Calls++;} }
    public class ModuleAuditOverload : ModuleAuditDirect { public void Process(int unused){Calls++;} }
    public class ModuleAuditHidden : ModuleAuditDirect { public new void Process(){Calls++;} }
    public class ModuleAuditDerivedStandalone : StandaloneInputModule {}
    public abstract class ModuleAuditAbstract : BaseInputModule {}
    public static class RaftProofBuildEntry
    {
        static void Need(bool value){if(!value)throw new InvalidOperationException("module audit control");}
        static void Check(string run,string label,Type type,string status,string lineage,string module,string process,string declaration)
        {
            var q=RaftProofModuleProcessAudit.Describe(type);
            Need(q.status==status && q.lineage==lineage && q.moduleOrigin==module &&
                q.processOrigin==process && q.declaration==declaration &&
                q.valid==(status=="EXACT_VIRTUAL_SLOT"));
            Debug.Log("RAFT_MODULE_META_CONTROL run="+run+" case="+label+" status="+status+
                " lineage="+lineage+" module="+module+" process="+process+" declaration="+declaration);
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode && Application.unityVersion=="2021.3.45f2" &&
                EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            // Both fixture and classifier live in the same editor assembly for this test.
            Check(run,"STANDALONE",typeof(StandaloneInputModule),"EXACT_VIRTUAL_SLOT","EXACT_STANDALONE","UGUI","UGUI","SELF");
            Check(run,"DERIVED_STANDALONE",typeof(ModuleAuditDerivedStandalone),"EXACT_VIRTUAL_SLOT","DERIVED_STANDALONE","PLAYER_SCRIPT","UGUI","INHERITED");
            Check(run,"DIRECT",typeof(ModuleAuditDirect),"EXACT_VIRTUAL_SLOT","OTHER_BASE","PLAYER_SCRIPT","PLAYER_SCRIPT","SELF");
            Check(run,"INHERITED",typeof(ModuleAuditInherited),"EXACT_VIRTUAL_SLOT","OTHER_BASE","PLAYER_SCRIPT","PLAYER_SCRIPT","INHERITED");
            Check(run,"OVERRIDE",typeof(ModuleAuditOverride),"EXACT_VIRTUAL_SLOT","OTHER_BASE","PLAYER_SCRIPT","PLAYER_SCRIPT","SELF");
            Check(run,"OVERLOAD",typeof(ModuleAuditOverload),"EXACT_VIRTUAL_SLOT","OTHER_BASE","PLAYER_SCRIPT","PLAYER_SCRIPT","INHERITED");
            Check(run,"HIDDEN",typeof(ModuleAuditHidden),"SLOT_NOT_EXACT","OTHER_BASE","PLAYER_SCRIPT","PLAYER_SCRIPT","SELF");
            Check(run,"ABSTRACT",typeof(ModuleAuditAbstract),"INVALID_TYPE","UNKNOWN","UNKNOWN","UNKNOWN","UNKNOWN");
            Check(run,"UNRELATED",typeof(GameObject),"INVALID_TYPE","UNKNOWN","UNKNOWN","UNKNOWN","UNKNOWN");
            Check(run,"NULL",null,"INVALID_TYPE","UNKNOWN","UNKNOWN","UNKNOWN","UNKNOWN");
            Need(ModuleAuditDirect.Calls==0 && !RaftProofModuleProcessAudit.CurrentExact(null,null));
            Debug.Log("RAFT_MODULE_META_COMPLETE run="+run+" cases=10 calls=0 fixture_only=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
