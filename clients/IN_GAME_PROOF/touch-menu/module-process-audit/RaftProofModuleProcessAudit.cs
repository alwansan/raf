// Source-free metadata classifier. No handler invocation, input mutation or name export.
using System;
using System.Reflection;
using UnityEngine.EventSystems;

namespace RaftIndependentProof
{
    public static class RaftProofModuleProcessAudit
    {
        public sealed class Result
        {
            public string status, lineage, moduleOrigin, processOrigin, declaration;
            public bool valid;
        }
        static string Origin(Type t)
        {
            if(t==null)return "UNKNOWN";
            if(t.Assembly==typeof(BaseInputModule).Assembly)return "UGUI";
            if(t.Assembly==typeof(RaftProofModuleProcessAudit).Assembly)return "PLAYER_SCRIPT";
            return "OTHER_ASSEMBLY";
        }
        static bool Touch(Type t)
        {
            return t!=null && t.Assembly==typeof(BaseInputModule).Assembly &&
                t.FullName=="UnityEngine.EventSystems.TouchInputModule";
        }
        static string Lineage(Type t)
        {
            if(t==typeof(StandaloneInputModule))return "EXACT_STANDALONE";
            if(typeof(StandaloneInputModule).IsAssignableFrom(t))return "DERIVED_STANDALONE";
            if(Touch(t))return "EXACT_TOUCH";
            for(var q=t.BaseType;q!=null;q=q.BaseType)if(Touch(q))return "DERIVED_TOUCH";
            return typeof(PointerInputModule).IsAssignableFrom(t)?"DERIVED_POINTER":"OTHER_BASE";
        }
        public static Result Describe(Type t)
        {
            var r=new Result{status="INVALID_TYPE",lineage="UNKNOWN",moduleOrigin="UNKNOWN",
                processOrigin="UNKNOWN",declaration="UNKNOWN"};
            try
            {
                if(t==null || t.IsAbstract || !typeof(BaseInputModule).IsAssignableFrom(t))return r;
                r.lineage=Lineage(t);r.moduleOrigin=Origin(t);
                r.status="METHOD_UNAVAILABLE";
                var root=typeof(BaseInputModule).GetMethod("Process",BindingFlags.Instance|BindingFlags.Public|
                    BindingFlags.DeclaredOnly,null,Type.EmptyTypes,null);
                var visible=t.GetMethod("Process",BindingFlags.Instance|BindingFlags.Public,null,Type.EmptyTypes,null);
                if(root==null || visible==null)return r;
                r.processOrigin=Origin(visible.DeclaringType);
                r.declaration=visible.DeclaringType==t?"SELF":"INHERITED";
                if(visible.ReturnType!=typeof(void) || visible.IsAbstract || visible.ContainsGenericParameters ||
                   !visible.IsVirtual || !visible.GetBaseDefinition().Equals(root))
                { r.status="SLOT_NOT_EXACT";return r; }
                r.status="EXACT_VIRTUAL_SLOT";r.valid=true;
                return r;
            }
            catch(AmbiguousMatchException){r.status="AMBIGUOUS";return r;}
            catch(Exception){r.status="UNAVAILABLE";return r;}
        }
        // Identity comparison only: do not invoke Process or inspect arbitrary fields.
        public static bool CurrentExact(EventSystem system, BaseInputModule module)
        {
            return system && module && EventSystem.current==system &&
                system.currentInputModule==module && module.gameObject==system.gameObject &&
                system.isActiveAndEnabled && module.isActiveAndEnabled;
        }
    }
}
