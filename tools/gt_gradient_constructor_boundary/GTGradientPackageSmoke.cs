using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using UnityEditor;
using UnityEngine;

public static class GTGradientPackageSmoke
{
    [Serializable] public sealed class Row {
        public int owner, members, matchingFamily, unresolvedCalls;
        public int[] candidates = new int[5], direct = new int[5];
    }
    [Serializable] public sealed class Result {
        public string runId, unityVersion;
        public Row[] rows;
        public bool guard, distinctInstances, initialFields, gradientEndpoints, curveLinear,
            mutationIsolated, persistenceKeys, persistenceSamples, persistenceIdentity,
            wrongValuesRejected, missingAssetRejected, assetDeleted, completed;
        public bool originalBindingVerified, originalCodeExecuted, originalNativeExecutionVerified,
            callbackSafetyVerified, production, device, XAPK;
    }
    static void Need(bool b) { if (!b) throw new InvalidOperationException("GT_BOUNDARY_PREDICATE"); }
    static string Arg(string name) {
        var a=Environment.GetCommandLineArgs(); int i=Array.IndexOf(a,name);
        Need(i>=0 && i+1<a.Length); return a[i+1];
    }
    static bool Native(MethodBase m) {
        return m.IsStatic && !m.IsPublic && !m.IsConstructor &&
            (m.GetMethodImplementationFlags() & MethodImplAttributes.InternalCall)!=0 &&
            !m.GetParameters().Any(p=>p.ParameterType.IsByRef);
    }
    static bool Family(MethodBase m,int owner) {
        return Native(m) && (owner==0 ? m.Name=="Init" :
            owner==1 ? m.Name!="Init" && m.Name!="Cleanup" :
            m.Name=="CreateScriptableObject" || m.Name=="CreateScriptableObjectInstanceFromType" ||
            m.Name=="CreateScriptableObjectInstanceFromName");
    }
    // Same four joint shape buckets and a separate other bucket. Never invoke internalcalls.
    static int Shape(MethodInfo m) {
        int n=m.GetParameters().Length;
        if(n>1) return 4;
        if(m.ReturnType==typeof(IntPtr)) return n;
        if(m.ReturnType==typeof(void)) return 2+n;
        return 4;
    }
    static readonly System.Collections.Generic.Dictionary<short,OpCode> Ops =
        typeof(OpCodes).GetFields(BindingFlags.Public|BindingFlags.Static)
        .Where(f=>f.FieldType==typeof(OpCode)).Select(f=>(OpCode)f.GetValue(null))
        .GroupBy(x=>x.Value).ToDictionary(g=>g.Key,g=>g.First());
    static int OperandBytes(OperandType t,byte[] il,int p) {
        switch(t) {
            case OperandType.InlineNone: return 0;
            case OperandType.ShortInlineBrTarget: case OperandType.ShortInlineI: case OperandType.ShortInlineVar: return 1;
            case OperandType.InlineVar: return 2;
            case OperandType.InlineI8: case OperandType.InlineR: return 8;
            case OperandType.InlineSwitch:
                Need(p+4<=il.Length); int n=BitConverter.ToInt32(il,p);
                Need(n>=0 && n<=(il.Length-p-4)/4); return 4+4*n;
            case OperandType.InlineBrTarget: case OperandType.InlineField: case OperandType.InlineI:
            case OperandType.InlineMethod: case OperandType.InlineSig: case OperandType.InlineString:
            case OperandType.InlineTok: case OperandType.InlineType: case OperandType.ShortInlineR: return 4;
            default: throw new InvalidOperationException("GT_BOUNDARY_IL_OPERAND");
        }
    }
    static Row Census(Type t,int owner) {
        var methods=t.GetMethods(BindingFlags.DeclaredOnly|BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public);
        var row=new Row{owner=owner,members=methods.Count(Native)};
        var matches=methods.Where(m=>Family(m,owner)).ToArray();
        row.matchingFamily=matches.Length;
        foreach(var m in matches) row.candidates[Shape(m)]++;
        var seen=new System.Collections.Generic.HashSet<int>();
        foreach(var ctor in t.GetConstructors(BindingFlags.DeclaredOnly|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic)) {
            var body=ctor.GetMethodBody(); if(body==null){row.unresolvedCalls++; continue;}
            byte[] il=body.GetILAsByteArray(); Need(il!=null && il.Length<=65536);
            for(int p=0;p<il.Length;) {
                short key=il[p++]; if(key==0xfe){Need(p<il.Length);key=unchecked((short)(0xfe00|il[p++]));}
                Need(Ops.ContainsKey(key)); var op=Ops[key]; int size=OperandBytes(op.OperandType,il,p);
                Need(p+size<=il.Length);
                if(op==OpCodes.Call || op==OpCodes.Callvirt || op==OpCodes.Newobj) {
                    MethodBase target=null;
                    try {target=ctor.Module.ResolveMethod(BitConverter.ToInt32(il,p));}
                    catch(ArgumentException){row.unresolvedCalls++;}
                    catch(BadImageFormatException){row.unresolvedCalls++;}
                    var m=target as MethodInfo;
                    if(m!=null && m.DeclaringType==t && Family(m,owner) && seen.Add(m.MetadataToken)) row.direct[Shape(m)]++;
                }
                p+=size;
            }
        }
        return row;
    }
    static int Bits(float f) {return BitConverter.ToInt32(BitConverter.GetBytes(f),0);}
    static int[] ColorBits(Color c) {return new[]{Bits(c.r),Bits(c.g),Bits(c.b),Bits(c.a)};}
    static int[] Keys(GTConstructorBoundaryWitness w) {
        var result=new System.Collections.Generic.List<int>();
        result.Add((int)w.gradient.mode);
        var g=w.gradient.colorKeys; var a=w.gradient.alphaKeys; var c=w.curve.keys;
        result.Add(g.Length); result.Add(a.Length); result.Add(c.Length);
        foreach(var k in g){result.Add(Bits(k.time));result.AddRange(ColorBits(k.color));}
        foreach(var k in a){result.Add(Bits(k.time));result.Add(Bits(k.alpha));}
        foreach(var k in c){result.AddRange(new[]{Bits(k.time),Bits(k.value),Bits(k.inTangent),Bits(k.outTangent),Bits(k.inWeight),Bits(k.outWeight),(int)k.weightedMode});}
        result.Add((int)w.curve.preWrapMode);result.Add((int)w.curve.postWrapMode);
        return result.ToArray();
    }
    static int[] Samples(GTConstructorBoundaryWitness w) {
        var result=new System.Collections.Generic.List<int>();
        for(int i=0;i<=8;i++){float t=i/8f;result.AddRange(ColorBits(w.gradient.Evaluate(t)));result.Add(Bits(w.curve.Evaluate(t)));}
        return result.ToArray();
    }
    static void Set(GTConstructorBoundaryWitness w,bool alternate) {
        w.gradient.mode=GradientMode.Blend;
        w.gradient.SetKeys(new[]{new GradientColorKey(Color.red,0),new GradientColorKey(alternate?Color.green:Color.blue,1)},
            new[]{new GradientAlphaKey(1,0),new GradientAlphaKey(0,1)});
        float slope=alternate?4f:2f;
        w.curve.keys=new[]{new Keyframe(0,0,slope,slope),new Keyframe(1,slope,slope,slope)};
        w.curve.preWrapMode=WrapMode.ClampForever;w.curve.postWrapMode=WrapMode.ClampForever;
    }
    public static void Run() {
        var r=new Result(); string dest=null;
        try {
            r.runId=Arg("-gtMipRunId"); r.unityVersion=Application.unityVersion;
            string d=Arg("-gtMipPrivate"); dest=Path.Combine(d,"result.json");
            Need(!File.Exists(dest)); r.guard=File.ReadAllText(Path.Combine(d,"editor-output-private")).Trim()==r.runId; Need(r.guard);
            Need(r.unityVersion=="2021.3.45f2");
            r.rows=new[]{Census(typeof(Gradient),0),Census(typeof(AnimationCurve),1),Census(typeof(ScriptableObject),2)};
            var a=ScriptableObject.CreateInstance<GTConstructorBoundaryWitness>();
            var b=ScriptableObject.CreateInstance<GTConstructorBoundaryWitness>();
            r.distinctInstances=a!=null && b!=null && a!=b;
            r.initialFields=a.gradient!=null && b.gradient!=null && a.curve!=null && b.curve!=null;
            Need(r.distinctInstances && r.initialFields);
            Set(a,false);Set(b,false);
            var k=Keys(a);var s=Samples(a);
            var g0=a.gradient.Evaluate(0);var g1=a.gradient.Evaluate(1);
            r.gradientEndpoints=g0==Color.red && g1==new Color(0,0,1,0);
            r.curveLinear=Enumerable.Range(0,9).All(i=>Mathf.Abs(a.curve.Evaluate(i/8f)-i/4f)<1e-6f);
            Need(r.gradientEndpoints && r.curveLinear && k.SequenceEqual(Keys(b)) && s.SequenceEqual(Samples(b)));
            Set(b,true);
            r.mutationIsolated=k.SequenceEqual(Keys(a)) && s.SequenceEqual(Samples(a));
            r.wrongValuesRejected=!k.SequenceEqual(Keys(b)) && !s.SequenceEqual(Samples(b));
            Need(r.mutationIsolated && r.wrongValuesRejected);
            UnityEngine.Object.DestroyImmediate(b);
            const string path="Assets/GTConstructorBoundary.asset";
            Need(AssetDatabase.LoadMainAssetAtPath(path)==null);
            AssetDatabase.CreateAsset(a,path);AssetDatabase.SaveAssets();
            string guid;long local;
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(a,out guid,out local) && local!=0 && guid.Length==32);
            Resources.UnloadAsset(a);a=null;
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var fresh=AssetDatabase.LoadAssetAtPath<GTConstructorBoundaryWitness>(path);
            Need(fresh!=null);string freshGuid;long freshLocal;
            r.persistenceIdentity=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(fresh,out freshGuid,out freshLocal)&&freshGuid==guid&&freshLocal==local;
            r.persistenceKeys=k.SequenceEqual(Keys(fresh));r.persistenceSamples=s.SequenceEqual(Samples(fresh));
            r.missingAssetRejected=AssetDatabase.LoadAssetAtPath<GTConstructorBoundaryWitness>("Assets/GTAbsentBoundary.asset")==null;
            r.assetDeleted=AssetDatabase.DeleteAsset(path)&&AssetDatabase.LoadMainAssetAtPath(path)==null;
            r.completed=r.persistenceIdentity&&r.persistenceKeys&&r.persistenceSamples&&r.missingAssetRejected&&r.assetDeleted;
            Need(r.completed);
            File.WriteAllText(dest,JsonUtility.ToJson(r));EditorApplication.Exit(0);
        } catch(Exception) {
            if(dest!=null&&!File.Exists(dest))File.WriteAllText(dest,JsonUtility.ToJson(r));
            Debug.LogError("GT_CONSTRUCTOR_BOUNDARY_FAILED");EditorApplication.Exit(2);
        }
    }
}
