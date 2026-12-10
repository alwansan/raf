// Read-only build-copy admission for the measured Component listener shape.
// No fallback to a guessed argument or method. Require serialized + runtime parity.
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofComponentMenuBindingEditor
    {
        public static bool TryReceiver(Button button,out MonoBehaviour receiver,out string method,
                                       out Component argument,out string storedType)
        {
            receiver=null;method=null;argument=null;storedType=null;
            try {
                var audit=RaftProofMenuObjectAudit.Inspect(button);
                if(audit.gate!=RaftProofMenuObjectAudit.Gate.EXACT_OBJECT_SIGNATURE ||
                   audit.type!=RaftProofMenuObjectAudit.Kind.COMPONENT ||
                   audit.scope!=RaftProofMenuObjectAudit.Scope.SAME_SCENE ||
                   audit.named!=1 || audit.compatible!=1 || !audit.unityExact ||
                   !audit.originalScript || !audit.assignable) return false;
                var click=button.onClick;
                var candidate=click.GetPersistentTarget(0) as MonoBehaviour;
                var name=click.GetPersistentMethodName(0);
                var calls=new SerializedObject(button).FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
                if(calls==null || !calls.isArray || calls.arraySize!=1) return false;
                var args=calls.GetArrayElementAtIndex(0).FindPropertyRelative("m_Arguments");
                if(args==null) return false;
                var value=args.FindPropertyRelative("m_ObjectArgument");
                var type=args.FindPropertyRelative("m_ObjectArgumentAssemblyTypeName");
                if(value==null || type==null || value.propertyType!=SerializedPropertyType.ObjectReference ||
                   type.propertyType!=SerializedPropertyType.String) return false;
                var component=value.objectReferenceValue as Component;
                var stored=type.stringValue;
                if(!component || EditorUtility.IsPersistent(component) ||
                   RaftProofComponentMenuBinding.Inspect(button,candidate,name,component,stored)!=
                       RaftProofComponentMenuBinding.Gate.EXACT) return false;
                receiver=candidate;method=name;argument=component;storedType=stored;
                return true;
            } catch(System.Exception) { return false; }
        }
    }
}
