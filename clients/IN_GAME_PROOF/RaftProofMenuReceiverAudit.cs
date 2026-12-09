// Source-free validation first. Read-only mirror of existing strict receiver gate.
// Never call a UnityEvent or emit class names, methods, paths, GUIDs or object IDs.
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
    public static class RaftProofMenuReceiverAudit
    {
        public enum Gate
        {
            PASS,LABEL,CLICK_MISSING,LISTENER_COUNT,TARGET_MONOBEHAVIOUR,METHOD_NAME,
            RECEIVER_ASSEMBLY,LISTENER_IDENTITY,LISTENER_OFF,METHOD_SIGNATURE,
            RECEIVER_SCENE,PERSISTENT_ASSET,SERIALIZED_CALL_ARRAY,SERIALIZED_FIELDS,
            SERIALIZED_TARGET,SERIALIZED_METHOD,SERIALIZED_MODE,MONOSCRIPT_CLASS,
            SCRIPT_PATH,SCRIPT_FILE,SCRIPT_IDENTITY,UNAVAILABLE,PARITY_MISMATCH
        }

        static Gate FirstFailure(Button button,out int count)
        {
            count=-1;
            if(!RaftProofMenuRoute.LabelMatches(button)) return Gate.LABEL;
            var click=button.onClick;
            if(click==null) return Gate.CLICK_MISSING;
            count=click.GetPersistentEventCount();
            if(count!=1) return Gate.LISTENER_COUNT;
            var candidate=click.GetPersistentTarget(0) as MonoBehaviour;
            if(!candidate) return Gate.TARGET_MONOBEHAVIOUR;
            string name=click.GetPersistentMethodName(0);
            if(String.IsNullOrEmpty(name)) return Gate.METHOD_NAME;
            if(candidate.GetType().Assembly.GetName().Name!="Assembly-CSharp") return Gate.RECEIVER_ASSEMBLY;
            if(click.GetPersistentEventCount()!=1 || click.GetPersistentTarget(0)!=candidate ||
               click.GetPersistentMethodName(0)!=name) return Gate.LISTENER_IDENTITY;
            if(click.GetPersistentListenerState(0)==UnityEventCallState.Off) return Gate.LISTENER_OFF;
            var methods=candidate.GetType().GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                .Where(m=>m.Name==name && !m.IsGenericMethod && m.ReturnType==typeof(void) &&
                    m.GetParameters().Length==0 && m.DeclaringType.Assembly.GetName().Name=="Assembly-CSharp").ToArray();
            if(methods.Length!=1) return Gate.METHOD_SIGNATURE;
            if(candidate.gameObject.scene!=button.gameObject.scene) return Gate.RECEIVER_SCENE;
            if(EditorUtility.IsPersistent(candidate)) return Gate.PERSISTENT_ASSET;
            var calls=new SerializedObject(button).FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
            if(calls==null || !calls.isArray || calls.arraySize!=1) return Gate.SERIALIZED_CALL_ARRAY;
            var call=calls.GetArrayElementAtIndex(0);
            var mode=call.FindPropertyRelative("m_Mode");
            var target=call.FindPropertyRelative("m_Target");
            var method=call.FindPropertyRelative("m_MethodName");
            if(mode==null || target==null || method==null) return Gate.SERIALIZED_FIELDS;
            if(target.objectReferenceValue!=candidate) return Gate.SERIALIZED_TARGET;
            if(method.stringValue!=name) return Gate.SERIALIZED_METHOD;
            if(mode.intValue!=(int)PersistentListenerMode.Void && mode.intValue!=(int)PersistentListenerMode.EventDefined)
                return Gate.SERIALIZED_MODE;
            var script=MonoScript.FromMonoBehaviour(candidate);
            if(!script || script.GetClass()!=candidate.GetType()) return Gate.MONOSCRIPT_CLASS;
            var path=AssetDatabase.GetAssetPath(script);
            if(String.IsNullOrEmpty(path) || !path.StartsWith("Assets/Scripts/",StringComparison.Ordinal) ||
                !path.EndsWith(".cs",StringComparison.Ordinal)) return Gate.SCRIPT_PATH;
            if(!File.Exists(path)) return Gate.SCRIPT_FILE;
            string guid;long id;
            if(!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id) ||
                String.IsNullOrEmpty(guid) || id==0) return Gate.SCRIPT_IDENTITY;
            return Gate.PASS;
        }

        public static Gate Inspect(Button button,out int count)
        {
            count=-1;
            try
            {
                var gate=FirstFailure(button,out count);
                MonoBehaviour receiver;string method;
                bool legacy=RaftProofMenuRouteEditor.TryReceiver(button,out receiver,out method);
                // Diagnostic cannot relax admission. A mismatch is an explicit rejection.
                return legacy==(gate==Gate.PASS)?gate:Gate.PARITY_MISMATCH;
            }
            catch(Exception) { return Gate.UNAVAILABLE; }
        }
    }
}
