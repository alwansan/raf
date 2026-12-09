// Read-only follow-up to the actual METHOD_SIGNATURE rejection.
// Unity's persistent mode determines the expected signature; do not invoke,
// read argument values, modify the existing route gate, or log identifiers.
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
    public static class RaftProofMenuSignatureAudit
    {
        public enum Gate {
            UNAVAILABLE,LABEL,LISTENER_COUNT,TARGET,METHOD_NAME,LISTENER_STATE,
            RECEIVER_SCENE,RECEIVER_ASSEMBLY,SERIALIZED_CALL,SERIALIZED_MODE,
            OBJECT_MODE_UNSUPPORTED,SERIALIZED_ARGUMENT,NO_EXACT_SIGNATURE,
            AMBIGUOUS_SIGNATURE,UNITY_RESOLUTION,SCRIPT_IDENTITY,EXACT_MODE_SIGNATURE
        }
        public enum Mode { UNOBSERVED,EVENT_DEFINED,VOID,INT,FLOAT,STRING,BOOL,OBJECT,UNKNOWN }
        public sealed class Result {
            public Gate gate=Gate.UNAVAILABLE;
            public Mode mode=Mode.UNOBSERVED;
            public int named=-1,legacy=-1,compatible=-1;
            public bool unityExact,originalScript;
        }
        static Result Stop(Result r,Gate g) { r.gate=g;return r; }
        public static Result Inspect(Button button)
        {
            var r=new Result();
            try
            {
                if(!RaftProofMenuRoute.LabelMatches(button)) return Stop(r,Gate.LABEL);
                var click=button.onClick;
                if(click==null || click.GetPersistentEventCount()!=1) return Stop(r,Gate.LISTENER_COUNT);
                var target=click.GetPersistentTarget(0) as MonoBehaviour;
                if(!target) return Stop(r,Gate.TARGET);
                string name=click.GetPersistentMethodName(0);
                if(String.IsNullOrEmpty(name)) return Stop(r,Gate.METHOD_NAME);
                var state=click.GetPersistentListenerState(0);
                if(state!=UnityEventCallState.RuntimeOnly && state!=UnityEventCallState.EditorAndRuntime)
                    return Stop(r,Gate.LISTENER_STATE);
                if(target.gameObject.scene!=button.gameObject.scene || EditorUtility.IsPersistent(target))
                    return Stop(r,Gate.RECEIVER_SCENE);
                if(target.GetType().Assembly.GetName().Name!="Assembly-CSharp")
                    return Stop(r,Gate.RECEIVER_ASSEMBLY);
                var candidates=target.GetType().GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                    .Where(m=>m.Name==name).ToArray();
                r.named=candidates.Length;
                var originalVoid=candidates.Where(m=>!m.IsGenericMethod && m.ReturnType==typeof(void) &&
                    m.DeclaringType.Assembly.GetName().Name=="Assembly-CSharp").ToArray();
                r.legacy=originalVoid.Count(m=>m.GetParameters().Length==0);
                var calls=new SerializedObject(button).FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
                if(calls==null || !calls.isArray || calls.arraySize!=1) return Stop(r,Gate.SERIALIZED_CALL);
                var call=calls.GetArrayElementAtIndex(0);
                var mode=call.FindPropertyRelative("m_Mode");
                var obj=call.FindPropertyRelative("m_Target");
                var method=call.FindPropertyRelative("m_MethodName");
                if(mode==null || obj==null || method==null || obj.objectReferenceValue!=target ||
                   method.stringValue!=name) return Stop(r,Gate.SERIALIZED_CALL);
                Type[] types;
                string argument=null;
                SerializedPropertyType argumentType=SerializedPropertyType.Generic;
                switch((PersistentListenerMode)mode.intValue)
                {
                    case PersistentListenerMode.EventDefined:
                        r.mode=Mode.EVENT_DEFINED;
                        if(click.GetType()!=typeof(Button.ButtonClickedEvent)) return Stop(r,Gate.SERIALIZED_MODE);
                        types=Type.EmptyTypes;break;
                    case PersistentListenerMode.Void:r.mode=Mode.VOID;types=Type.EmptyTypes;break;
                    case PersistentListenerMode.Int:r.mode=Mode.INT;types=new[]{typeof(int)};argument="m_IntArgument";argumentType=SerializedPropertyType.Integer;break;
                    case PersistentListenerMode.Float:r.mode=Mode.FLOAT;types=new[]{typeof(float)};argument="m_FloatArgument";argumentType=SerializedPropertyType.Float;break;
                    case PersistentListenerMode.String:r.mode=Mode.STRING;types=new[]{typeof(string)};argument="m_StringArgument";argumentType=SerializedPropertyType.String;break;
                    case PersistentListenerMode.Bool:r.mode=Mode.BOOL;types=new[]{typeof(bool)};argument="m_BoolArgument";argumentType=SerializedPropertyType.Boolean;break;
                    case PersistentListenerMode.Object:r.mode=Mode.OBJECT;return Stop(r,Gate.OBJECT_MODE_UNSUPPORTED);
                    default:r.mode=Mode.UNKNOWN;return Stop(r,Gate.SERIALIZED_MODE);
                }
                if(argument!=null)
                {
                    var args=call.FindPropertyRelative("m_Arguments");
                    var field=args==null?null:args.FindPropertyRelative(argument);
                    if(field==null || field.propertyType!=argumentType) return Stop(r,Gate.SERIALIZED_ARGUMENT);
                }
                // Reject ambiguous or differently typed overloads instead of guessing.
                var exact=originalVoid.Where(m=>!m.IsAbstract &&
                    m.GetParameters().Select(p=>p.ParameterType).SequenceEqual(types)).ToArray();
                r.compatible=exact.Length;
                if(exact.Length==0) return Stop(r,Gate.NO_EXACT_SIGNATURE);
                if(exact.Length!=1) return Stop(r,Gate.AMBIGUOUS_SIGNATURE);
                var resolved=UnityEventBase.GetValidMethodInfo(target,name,types);
                r.unityExact=resolved!=null && resolved.Equals(exact[0]) && !resolved.IsStatic &&
                    !resolved.IsGenericMethod && resolved.ReturnType==typeof(void);
                if(!r.unityExact) return Stop(r,Gate.UNITY_RESOLUTION);
                var script=MonoScript.FromMonoBehaviour(target);
                if(!script || script.GetClass()!=target.GetType()) return Stop(r,Gate.SCRIPT_IDENTITY);
                var path=AssetDatabase.GetAssetPath(script);
                string guid;long id;
                r.originalScript=!String.IsNullOrEmpty(path) && path.StartsWith("Assets/Scripts/",StringComparison.Ordinal) &&
                    path.EndsWith(".cs",StringComparison.Ordinal) && File.Exists(path) &&
                    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id) &&
                    !String.IsNullOrEmpty(guid) && id!=0;
                return Stop(r,r.originalScript?Gate.EXACT_MODE_SIGNATURE:Gate.SCRIPT_IDENTITY);
            }
            catch(Exception) { return Stop(r,Gate.UNAVAILABLE); }
        }
    }
}
