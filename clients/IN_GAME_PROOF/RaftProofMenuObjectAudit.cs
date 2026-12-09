// Read-only Object-mode diagnostic after the measured original rejection.
// Never invoke the event, modify a serialized field, or emit private names/values/IDs.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofMenuObjectAudit
    {
        public enum Gate {
            UNAVAILABLE,PRIOR_GATE,OBJECT_FIELDS,TYPE_EMPTY,TYPE_UNRESOLVED,TYPE_NOT_OBJECT,
            NO_EXACT_SIGNATURE,AMBIGUOUS_SIGNATURE,UNITY_RESOLUTION,SCRIPT_IDENTITY,
            ARGUMENT_MISSING,ARGUMENT_NULL,ARGUMENT_TYPE,ARGUMENT_SCOPE,EXACT_OBJECT_SIGNATURE
        }
        public enum Kind { UNOBSERVED,UNRESOLVED,NON_OBJECT,UNITY_OBJECT,GAME_OBJECT,COMPONENT,SCRIPTABLE_OBJECT,OTHER_OBJECT }
        public enum Scope { UNOBSERVED,NULL,MISSING,SAME_SCENE,OTHER_SCENE,ASSET,OTHER }
        public sealed class Result {
            public Gate gate=Gate.UNAVAILABLE;
            public Kind type=Kind.UNOBSERVED;
            public Scope scope=Scope.UNOBSERVED;
            public int named=-1,compatible=-1;
            public bool unityExact,originalScript,assignable;
        }
        static Result Stop(Result r,Gate g) { r.gate=g;return r; }
        static Kind Classify(Type t) {
            if(t==typeof(UnityEngine.Object)) return Kind.UNITY_OBJECT;
            if(!typeof(UnityEngine.Object).IsAssignableFrom(t)) return Kind.NON_OBJECT;
            if(t==typeof(GameObject)) return Kind.GAME_OBJECT;
            if(typeof(Component).IsAssignableFrom(t)) return Kind.COMPONENT;
            if(typeof(ScriptableObject).IsAssignableFrom(t)) return Kind.SCRIPTABLE_OBJECT;
            return Kind.OTHER_OBJECT;
        }
        public static Result Inspect(Button b)
        {
            var r=new Result();
            try {
                // Reuse the tested primitive auditor's complete common-prefix validation.
                var prior=RaftProofMenuSignatureAudit.Inspect(b);
                r.named=prior.named;
                if(prior.gate!=RaftProofMenuSignatureAudit.Gate.OBJECT_MODE_UNSUPPORTED ||
                   prior.mode!=RaftProofMenuSignatureAudit.Mode.OBJECT) return Stop(r,Gate.PRIOR_GATE);
                var click=b.onClick;
                var receiver=click.GetPersistentTarget(0) as MonoBehaviour;
                var name=click.GetPersistentMethodName(0);
                var calls=new SerializedObject(b).FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
                if(calls==null || !calls.isArray || calls.arraySize!=1) return Stop(r,Gate.OBJECT_FIELDS);
                var call=calls.GetArrayElementAtIndex(0);
                var mode=call.FindPropertyRelative("m_Mode");
                var target=call.FindPropertyRelative("m_Target");
                var method=call.FindPropertyRelative("m_MethodName");
                var args=call.FindPropertyRelative("m_Arguments");
                if(!receiver || mode==null || mode.intValue!=(int)PersistentListenerMode.Object ||
                   target==null || target.objectReferenceValue!=receiver ||
                   method==null || method.stringValue!=name || args==null)
                    return Stop(r,Gate.OBJECT_FIELDS);
                var field=args.FindPropertyRelative("m_ObjectArgument");
                var typeField=args.FindPropertyRelative("m_ObjectArgumentAssemblyTypeName");
                if(field==null || field.propertyType!=SerializedPropertyType.ObjectReference ||
                   typeField==null || typeField.propertyType!=SerializedPropertyType.String)
                    return Stop(r,Gate.OBJECT_FIELDS);
                // Unity may fall back to Object for empty/unresolved names. Do not admit fallback.
                var stored=typeField.stringValue;
                if(String.IsNullOrEmpty(stored)) return Stop(r,Gate.TYPE_EMPTY);
                Type t=null;
                try { t=Type.GetType(stored,false); } catch(ArgumentException) {}
                if(t==null) { r.type=Kind.UNRESOLVED;return Stop(r,Gate.TYPE_UNRESOLVED); }
                r.type=Classify(t);
                if(r.type==Kind.NON_OBJECT || t.ContainsGenericParameters) return Stop(r,Gate.TYPE_NOT_OBJECT);
                var exact=receiver.GetType().GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                    .Where(m=>m.Name==name && !m.IsGenericMethod && !m.IsAbstract && m.ReturnType==typeof(void) &&
                        m.DeclaringType.Assembly.GetName().Name=="Assembly-CSharp" &&
                        m.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{t})).ToArray();
                r.compatible=exact.Length;
                if(exact.Length==0) return Stop(r,Gate.NO_EXACT_SIGNATURE);
                if(exact.Length!=1) return Stop(r,Gate.AMBIGUOUS_SIGNATURE);
                var resolved=UnityEventBase.GetValidMethodInfo(receiver,name,new[]{t});
                r.unityExact=resolved!=null && resolved.Equals(exact[0]) && !resolved.IsStatic &&
                    !resolved.IsGenericMethod && resolved.ReturnType==typeof(void);
                if(!r.unityExact) return Stop(r,Gate.UNITY_RESOLUTION);
                var script=MonoScript.FromMonoBehaviour(receiver);
                if(!script || script.GetClass()!=receiver.GetType()) return Stop(r,Gate.SCRIPT_IDENTITY);
                var path=AssetDatabase.GetAssetPath(script);
                string guid;long id;
                r.originalScript=!String.IsNullOrEmpty(path) && path.StartsWith("Assets/Scripts/",StringComparison.Ordinal) &&
                    path.EndsWith(".cs",StringComparison.Ordinal) && File.Exists(path) &&
                    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id) &&
                    !String.IsNullOrEmpty(guid) && id!=0;
                if(!r.originalScript) return Stop(r,Gate.SCRIPT_IDENTITY);
                var value=field.objectReferenceValue;
                if(!value) {
                    bool missing=field.objectReferenceInstanceIDValue!=0;
                    r.scope=missing?Scope.MISSING:Scope.NULL;
                    return Stop(r,missing?Gate.ARGUMENT_MISSING:Gate.ARGUMENT_NULL);
                }
                var go=value as GameObject;
                var component=value as Component;
                if(component) go=component.gameObject;
                if(EditorUtility.IsPersistent(value)) r.scope=Scope.ASSET;
                else if(go && go.scene.IsValid())
                    r.scope=go.scene==b.gameObject.scene?Scope.SAME_SCENE:Scope.OTHER_SCENE;
                else r.scope=Scope.OTHER;
                r.assignable=t.IsInstanceOfType(value);
                // Never treat Unity's fallback null conversion as exact argument identity.
                if(!r.assignable) return Stop(r,Gate.ARGUMENT_TYPE);
                if(r.scope!=Scope.SAME_SCENE && r.scope!=Scope.ASSET) return Stop(r,Gate.ARGUMENT_SCOPE);
                return Stop(r,Gate.EXACT_OBJECT_SIGNATURE);
            }
            catch(Exception) { return Stop(r,Gate.UNAVAILABLE); }
        }
    }
}
