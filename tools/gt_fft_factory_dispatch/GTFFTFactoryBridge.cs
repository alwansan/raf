using System;
using System.IO;
using System.Reflection;
using System.Runtime.Serialization;
using UnityEngine;

// Exact original factory with authenticated isolated nested fields, not scene lifecycle.
public sealed class GTFFTFactoryBridge {
    [Serializable] sealed class Plan {
        public int factory_token,shader_token,settings_token,resolution_token,precision_token,force_owner_token,force_candidate_token,resolution_getter_token,precision_getter_token;
        public string waves_type,dx_type,assembly_sha256;
    }
    readonly Type waves,dx;
    readonly MethodInfo factory,resolutionGetter,precisionGetter;
    readonly FieldInfo shaderField,settingsField,resolutionField,precisionField,forceOwnerField,forceField;
    static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
    static bool Plain(Type t)=>!typeof(UnityEngine.Object).IsAssignableFrom(t)&&!t.IsAbstract&&!t.IsValueType&&!t.IsInterface;
    static FieldInfo Field(Module m,Type owner,int token,Type kind){
        var f=m.ResolveField(token);Need(f!=null&&!f.IsStatic&&f.DeclaringType.IsAssignableFrom(owner)&&f.FieldType==kind);return f;
    }
    static FieldInfo Owner(Module m,Type owner,int token,Assembly asm){
        var f=m.ResolveField(token);Need(f!=null&&!f.IsStatic&&f.DeclaringType.IsAssignableFrom(owner)&&f.FieldType.Assembly==asm&&Plain(f.FieldType)&&f.IsInitOnly);return f;
    }
    static MethodInfo Getter(Module m,Type owner,int token,Type kind){
        var g=m.ResolveMethod(token) as MethodInfo;
        Need(g!=null&&g.DeclaringType==owner&&!g.IsStatic&&g.ReturnType==kind&&g.GetParameters().Length==0&&(!g.IsVirtual||g.IsFinal||owner.IsSealed)&&g.GetMethodBody()!=null);
        return g;
    }
    public GTFFTFactoryBridge(string root,Assembly asm,Type expected,string assemblySha){
        var p=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(root,"factory-plan-private.json")));
        Need(p!=null&&p.assembly_sha256==assemblySha);
        dx=asm.GetType(p.dx_type,true,false);waves=asm.GetType(p.waves_type,true,false);
        Need(dx==expected&&dx.Assembly==asm&&waves.Assembly==asm&&Plain(waves));
        var m=asm.ManifestModule;
        factory=m.ResolveMethod(p.factory_token) as MethodInfo;
        Need(factory!=null&&factory.DeclaringType==waves&&!factory.IsStatic&&factory.ReturnType==dx.BaseType&&factory.GetParameters().Length==1&&factory.GetParameters()[0].ParameterType==typeof(bool)&&factory.GetMethodBody()!=null);
        shaderField=Field(m,waves,p.shader_token,typeof(ComputeShader));
        settingsField=Owner(m,waves,p.settings_token,asm);
        forceOwnerField=Owner(m,waves,p.force_owner_token,asm);
        resolutionField=Field(m,settingsField.FieldType,p.resolution_token,typeof(int));
        precisionField=Field(m,settingsField.FieldType,p.precision_token,typeof(bool));
        forceField=Field(m,forceOwnerField.FieldType,p.force_candidate_token,typeof(bool));
        Need(!resolutionField.IsInitOnly&&!precisionField.IsInitOnly&&!forceField.IsInitOnly);
        resolutionGetter=Getter(m,settingsField.FieldType,p.resolution_getter_token,typeof(int));
        precisionGetter=Getter(m,settingsField.FieldType,p.precision_getter_token,typeof(bool));
    }
    public object Create(ComputeShader shader,int n,bool precision,bool two,out bool gettersMatched,out bool fieldsUnchanged){
        var root=FormatterServices.GetUninitializedObject(waves);
        var settings=FormatterServices.GetUninitializedObject(settingsField.FieldType);
        var options=FormatterServices.GetUninitializedObject(forceOwnerField.FieldType);
        shaderField.SetValue(root,shader);settingsField.SetValue(root,settings);forceOwnerField.SetValue(root,options);
        resolutionField.SetValue(settings,n);precisionField.SetValue(settings,precision);forceField.SetValue(options,false);
        gettersMatched=(int)resolutionGetter.Invoke(settings,null)==n&&(bool)precisionGetter.Invoke(settings,null)==precision;
        Need(gettersMatched);
        var result=factory.Invoke(root,new object[]{two});
        fieldsUnchanged=(ComputeShader)shaderField.GetValue(root)==shader&&ReferenceEquals(settingsField.GetValue(root),settings)&&
            ReferenceEquals(forceOwnerField.GetValue(root),options)&&(int)resolutionField.GetValue(settings)==n&&(bool)precisionField.GetValue(settings)==precision&&!(bool)forceField.GetValue(options);
        Need(result!=null&&result.GetType()==dx&&fieldsUnchanged);return result;
    }
}
