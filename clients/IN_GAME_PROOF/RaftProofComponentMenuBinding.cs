// Passive exact Object-mode binding check for the measured same-scene Component case.
// Unity 2021.3.45f2 private serialized layout is checked fail-closed; no event invocation.
// No original names, argument values or identifiers are emitted.
using System;
using System.Collections;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofComponentMenuBinding
    {
        public enum Gate {
            EXACT,UNAVAILABLE,BUTTON,SCENE,RECEIVER,LISTENER,STATE,TYPE,
            PERSISTENT_LAYOUT,MODE,ARGUMENT,STORED_TYPE,METHOD,UNITY_RESOLUTION
        }
        static object Field(Type owner,object value,string name)
        {
            if(owner==null || value==null || !owner.IsInstanceOfType(value))
                throw new InvalidOperationException("persistent layout unavailable");
            var field=owner.GetField(name,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly);
            if(field==null || field.IsStatic) throw new InvalidOperationException("persistent layout unavailable");
            return field.GetValue(value);
        }
        public static Gate Inspect(Button button,MonoBehaviour receiver,string method,
                                   Component argument,string storedType)
        {
            try {
                if(!button || !RaftProofMenuRoute.LabelMatches(button)) return Gate.BUTTON;
                if(!receiver || String.IsNullOrEmpty(method) ||
                   receiver.GetType().Assembly.GetName().Name!="Assembly-CSharp") return Gate.RECEIVER;
                if(!argument || !button.gameObject.scene.IsValid() ||
                   !button.gameObject.scene.isLoaded ||
                   receiver.gameObject.scene!=button.gameObject.scene ||
                   argument.gameObject.scene!=button.gameObject.scene) return Gate.SCENE;
                var click=button.onClick;
                if(click==null || click.GetType()!=typeof(Button.ButtonClickedEvent) ||
                   click.GetPersistentEventCount()!=1 || click.GetPersistentTarget(0)!=receiver ||
                   click.GetPersistentMethodName(0)!=method) return Gate.LISTENER;
                var state=click.GetPersistentListenerState(0);
                if(state!=UnityEventCallState.RuntimeOnly && state!=UnityEventCallState.EditorAndRuntime) return Gate.STATE;
                var declared=String.IsNullOrEmpty(storedType)?null:Type.GetType(storedType,false);
                if(declared==null || declared.ContainsGenericParameters ||
                   !typeof(Component).IsAssignableFrom(declared) || !declared.IsInstanceOfType(argument)) return Gate.TYPE;
                var group=Field(typeof(UnityEventBase),click,"m_PersistentCalls");
                if(group==null || group.GetType().FullName!="UnityEngine.Events.PersistentCallGroup" ||
                   group.GetType().Assembly!=typeof(UnityEventBase).Assembly) return Gate.PERSISTENT_LAYOUT;
                var calls=Field(group.GetType(),group,"m_Calls") as IList;
                if(calls==null || calls.Count!=1) return Gate.PERSISTENT_LAYOUT;
                var call=calls[0];
                if(call==null || call.GetType().FullName!="UnityEngine.Events.PersistentCall" ||
                   call.GetType().Assembly!=typeof(UnityEventBase).Assembly) return Gate.PERSISTENT_LAYOUT;
                if(!ReferenceEquals(Field(call.GetType(),call,"m_Target"),receiver) ||
                   !String.Equals(Field(call.GetType(),call,"m_MethodName") as string,method,StringComparison.Ordinal) ||
                   !Equals(Field(call.GetType(),call,"m_CallState"),state)) return Gate.LISTENER;
                if(!Equals(Field(call.GetType(),call,"m_Mode"),PersistentListenerMode.Object)) return Gate.MODE;
                var args=Field(call.GetType(),call,"m_Arguments");
                if(args==null || args.GetType().FullName!="UnityEngine.Events.ArgumentCache" ||
                   args.GetType().Assembly!=typeof(UnityEventBase).Assembly) return Gate.PERSISTENT_LAYOUT;
                if(!ReferenceEquals(Field(args.GetType(),args,"m_ObjectArgument"),argument)) return Gate.ARGUMENT;
                if(!String.Equals(Field(args.GetType(),args,"m_ObjectArgumentAssemblyTypeName") as string,storedType,
                                  StringComparison.Ordinal)) return Gate.STORED_TYPE;
                var named=receiver.GetType().GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                    .Where(m=>m.Name==method).ToArray();
                if(named.Length!=1) return Gate.METHOD;
                var exact=named[0];
                if(exact.IsAbstract || exact.IsGenericMethod || exact.IsStatic ||
                   exact.ReturnType!=typeof(void) || exact.DeclaringType.Assembly.GetName().Name!="Assembly-CSharp" ||
                   !exact.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{declared})) return Gate.METHOD;
                var resolved=UnityEventBase.GetValidMethodInfo(receiver,method,new[]{declared});
                if(resolved==null || !resolved.Equals(exact)) return Gate.UNITY_RESOLUTION;
                return Gate.EXACT;
            }
            catch(Exception) { return Gate.UNAVAILABLE; }
        }
    }
}
