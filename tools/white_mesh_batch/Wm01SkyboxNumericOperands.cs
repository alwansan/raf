// Source-free private IL census. Never print names, instructions, values or tokens.
// Does not execute original managed assemblies.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class Wm01SkyboxNumericOperands {
    static void Need(bool ok) { if(!ok) throw new InvalidDataException("managed_setter_contract"); }
    static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots) {
        foreach(var t in roots) { yield return t; foreach(var x in Types(t.NestedTypes)) yield return x; }
    }
    static string Key(FieldReference f) {
        if(f==null)return null;
        var scope=f.DeclaringType.Scope;
        var module=scope as ModuleDefinition;
        var assembly=scope as AssemblyNameReference;
        string identity=module!=null&&module.Assembly!=null?module.Assembly.Name.FullName:assembly!=null?assembly.FullName:null;
        return identity==null?null:identity+"|"+f.FullName;
    }
    static bool Call(Instruction i) { return i.OpCode.Code==Code.Call || i.OpCode.Code==Code.Callvirt; }
    static MethodReference Ref(Instruction i) { return Call(i)?i.Operand as MethodReference:null; }
    static bool PropertyID(MethodReference m) {
        return m!=null && m.DeclaringType.FullName=="UnityEngine.Shader" && m.Name=="PropertyToID" && m.Parameters.Count==1 && m.Parameters[0].ParameterType.FullName=="System.String";
    }
    static string Kind(MethodReference m) {
        if(m==null || m.Parameters.Count<1)return null;
        string t=m.DeclaringType.FullName,n=m.Name;
        if(t=="UnityEngine.Shader" && n.StartsWith("SetGlobal",StringComparison.Ordinal))return n=="SetGlobalTexture"?"global_texture":"global_numeric_or_other";
        if(t=="UnityEngine.Material" && n.StartsWith("Set",StringComparison.Ordinal))return n=="SetTexture"?"material_texture":"material_numeric_or_other";
        if(t=="UnityEngine.MaterialPropertyBlock" && n.StartsWith("Set",StringComparison.Ordinal))return n=="SetTexture"?"block_texture":"block_numeric_or_other";
        if(t=="UnityEngine.Rendering.CommandBuffer" && n.StartsWith("SetGlobal",StringComparison.Ordinal))return n=="SetGlobalTexture"?"command_texture":"command_numeric_or_other";
        return null;
    }
    // Backward stack provenance within a single straight-line block.
    // Any unknown stack operation, branch target, dup, leave or variable
    // signature not explicitly handled terminates the proof.
    static int Count(StackBehaviour s) {
        string n=s.ToString();
        if(n=="Pop0"||n=="Push0")return 0;
        if(n=="Varpop"||n=="Varpush"||n=="PopAll")return -1;
        if(n.StartsWith("Pop",StringComparison.Ordinal)||n.StartsWith("Push",StringComparison.Ordinal))return n.Split('_').Length;
        return -1;
    }
    static bool Stack(Instruction i,out int pop,out int push) {
        pop=Count(i.OpCode.StackBehaviourPop);push=Count(i.OpCode.StackBehaviourPush);
        if(i.OpCode.Code==Code.Dup)return false;
        if(Call(i)||i.OpCode.Code==Code.Newobj) {
            var m=i.Operand as MethodReference;if(m==null)return false;
            pop=m.Parameters.Count+(i.OpCode.Code==Code.Newobj?0:(m.HasThis?1:0));
            push=i.OpCode.Code==Code.Newobj||m.ReturnType.FullName!="System.Void"?1:0;
        }
        return pop>=0&&push>=0;
    }
    static HashSet<Instruction> Boundaries(MethodDefinition m) {
        var s=new HashSet<Instruction>();
        foreach(var i in m.Body.Instructions) {
            var a=i.Operand as Instruction;if(a!=null)s.Add(a);
            var arr=i.Operand as Instruction[];if(arr!=null)foreach(var x in arr)s.Add(x);
        }
        foreach(var h in m.Body.ExceptionHandlers) {
            foreach(var i in new[]{h.TryStart,h.TryEnd,h.HandlerStart,h.HandlerEnd,h.FilterStart})if(i!=null)s.Add(i);
        }
        return s;
    }
    static Instruction Producer(Instruction at,int depth,HashSet<Instruction> boundaries) {
        if(boundaries.Contains(at))return null;
        for(var i=at.Previous; i!=null; i=i.Previous) {
            var fc=i.OpCode.FlowControl;
            if(fc==FlowControl.Branch||fc==FlowControl.Cond_Branch||fc==FlowControl.Return||fc==FlowControl.Throw||fc==FlowControl.Break)return null;
            int pop,push;if(!Stack(i,out pop,out push))return null;
            if(depth<push)return push==1?i:null;
            depth=depth-push+pop;
            if(depth>256||boundaries.Contains(i))return null;
            if(at.Offset-i.Offset>4096)return null;
        }
        return null;
    }
    static string B64(string s) { return Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(s)); }
    static string ValueKind(Instruction p) {
        if(p==null)return "unresolved";
        var c=p.OpCode.Code;
        string n=c.ToString();
        if(n.StartsWith("Ldc_",StringComparison.Ordinal)||n.StartsWith("Ldc",StringComparison.Ordinal))return "numeric_literal";
        if(c==Code.Ldfld||c==Code.Ldflda)return "instance_field";
        if(c==Code.Ldsfld||c==Code.Ldsflda)return "static_field";
        if(n.StartsWith("Ldarg",StringComparison.Ordinal))return "argument";
        if(n.StartsWith("Ldloc",StringComparison.Ordinal))return "local";
        if(c==Code.Newobj)return "constructed";
        if(Call(p))return "method_result";
        if(c==Code.Ldnull)return "null";
        return "other";
    }
    static string MethodIdentity(MethodDefinition m) {
        return m.Module.Assembly.Name.FullName+"|"+m.DeclaringType.FullName+"|"+m.FullName;
    }
    static string TypeIdentity(MethodDefinition m) {
        return m.Module.Assembly.Name.FullName+"|"+m.DeclaringType.FullName;
    }
    static string[] Detail(MethodDefinition caller,MethodReference setter,Instruction site,HashSet<Instruction> bounds,Dictionary<string,int> writes) {
        string valueType=setter.Parameters.Count==2?setter.Parameters[1].ParameterType.FullName:"";
        var p=setter.Parameters.Count==2?Producer(site,0,bounds):null;
        string kind="unresolved",name="",type="",literal="",writeCount="";
        if(p!=null){
            var f=p.Operand as FieldReference;
            if(p.OpCode.Code==Code.Ldfld&&f!=null){
                var receiver=Producer(p,0,bounds);
                if(caller.HasThis&&receiver!=null&&receiver.OpCode.Code==Code.Ldarg_0&&caller.DeclaringType.FullName==f.DeclaringType.FullName&&caller.DeclaringType.Fields.Any(x=>Key(x)==Key(f))){
                    kind="direct_this_field";name=f.Name;type=f.FieldType.FullName;
                    int n;writes.TryGetValue(Key(f),out n);writeCount=n.ToString(System.Globalization.CultureInfo.InvariantCulture);
                }else kind="other_field_receiver";
            }else if(p.OpCode.Code==Code.Ldc_R4&&p.Operand is float){
                kind="literal_f32";literal=BitConverter.ToInt32(BitConverter.GetBytes((float)p.Operand),0).ToString("x8");
            }else if(p.OpCode.Code==Code.Ldc_I4||p.OpCode.Code==Code.Ldc_I4_S||p.OpCode.Code.ToString().StartsWith("Ldc_I4_",StringComparison.Ordinal)){
                int v=0;var c=p.OpCode.Code;
                if(c==Code.Ldc_I4||c==Code.Ldc_I4_S)v=Convert.ToInt32(p.Operand);
                else if(c==Code.Ldc_I4_M1)v=-1;
                else {var n=c.ToString();Need(Int32.TryParse(n.Substring(n.Length-1),out v));}
                kind="literal_i32";literal=v.ToString("x8");
            }else if(Call(p)){
                var mr=Ref(p);Need(mr!=null);
                kind="method_result";name=mr.DeclaringType.FullName+"|"+mr.FullName;type=mr.ReturnType.FullName;
            }else kind="other";
        }
        return new[]{kind,B64(valueType),B64(name),B64(type),literal,writeCount};
    }
    static void Inc(Dictionary<string,int> d,string key) { int n;d.TryGetValue(key,out n);d[key]=n+1; }
    static void Emit(Dictionary<string,int> d) {
        foreach(var p in d.OrderBy(x=>x.Key,StringComparer.Ordinal))Console.WriteLine(p.Key+"="+p.Value);
    }
    public static int Main(string[] args) {
        try {
            Need(args.Length>=3);
            var lines=File.ReadAllLines(args[0]);var targets=new HashSet<string>(lines,StringComparer.Ordinal);
            Need(targets.Count==lines.Length && targets.Count>=5 && targets.Count<=128 && targets.All(x=>x.Length>0&&x.Length<=256));
            var assemblies=new List<AssemblyDefinition>();var methods=new List<MethodDefinition>();
            foreach(var path in args.Skip(2)) {
                var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadingMode=ReadingMode.Deferred,ReadSymbols=false});
                assemblies.Add(a);
                foreach(var t in Types(a.MainModule.Types))foreach(var m in t.Methods)if(m.HasBody)methods.Add(m);
            }
            Need(methods.Count>0&&methods.Count<=500000);
            var counters=new Dictionary<string,int>();
            var exactLiteralTargets=new HashSet<string>();var exactIdTargets=new HashSet<string>();
            var setterTargets=new HashSet<string>();var candidateTargets=new HashSet<string>();
            var fieldWrites=new Dictionary<string,int>();
            var idFields=new Dictionary<string,HashSet<string>>();
            var fieldInitializers=new HashSet<string>();
            var events=new List<string>();
            foreach(var m in methods) {
                var boundaries=Boundaries(m);
                foreach(var i in m.Body.Instructions) {
                    var s=i.OpCode.Code==Code.Ldstr?i.Operand as string:null;
                    if(s!=null&&targets.Contains(s)) { exactLiteralTargets.Add(s);Inc(counters,"exact_literal_sites");events.Add(String.Join("\t",new[]{B64(s),"literal"})); }
                    if(i.OpCode.Code==Code.Stsfld||i.OpCode.Code==Code.Stfld) {
                        string field=Key(i.Operand as FieldReference);if(field==null)continue;
                        int n;fieldWrites.TryGetValue(field,out n);fieldWrites[field]=n+1;
                    }
                    if(!PropertyID(Ref(i)))continue;
                    var p=Producer(i,0,boundaries);var value=p!=null&&p.OpCode.Code==Code.Ldstr?p.Operand as string:null;
                    if(value==null||!targets.Contains(value))continue;
                    exactIdTargets.Add(value);Inc(counters,"exact_property_id_sites");events.Add(String.Join("\t",new[]{B64(value),"property_id"}));
                    var next=i.Next;
                    while(next!=null&&next.OpCode.Code==Code.Nop&&!boundaries.Contains(next))next=next.Next;
                    if(next==null||boundaries.Contains(next)||next.OpCode.Code!=Code.Stsfld)continue;
                    var f=next.Operand as FieldReference;var key=Key(f);if(key==null)continue;
                    if(f.FieldType.FullName!="System.Int32")continue;
                    HashSet<string> v;if(!idFields.TryGetValue(key,out v))idFields[key]=v=new HashSet<string>();
                    v.Add(value);
                    // Require type initializer in same declaring type and sole observed field write.
                    if(m.Name==".cctor" && m.IsStatic && m.DeclaringType.FullName==f.DeclaringType.FullName && m.DeclaringType.Fields.Any(x=>Key(x)==key && x.IsStatic && x.IsInitOnly))fieldInitializers.Add(key);
                }
            }
            foreach(var m in methods) {
                var boundaries=Boundaries(m);
                var methodTargets=new HashSet<string>(m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ldstr&&targets.Contains(i.Operand as string)).Select(i=>(string)i.Operand));
                foreach(var i in m.Body.Instructions) {
                    var mr=Ref(i);string k=Kind(mr);if(k==null)continue;
                    Inc(counters,"setter_sites_"+k);
                    foreach(var t in methodTargets)candidateTargets.Add(t);
                    if(methodTargets.Count>0)Inc(counters,"same_method_literal_candidate_"+k);
                    string pt=mr.Parameters[0].ParameterType.FullName;
                    if(pt!="System.String"&&pt!="System.Int32")continue;
                    var src=Producer(i,mr.Parameters.Count-1,boundaries);if(src==null)continue;
                    string val=null,mode=null;
                    if(pt=="System.String"&&src.OpCode.Code==Code.Ldstr) { val=src.Operand as string;mode="literal"; }
                    else if(pt=="System.Int32"&&PropertyID(Ref(src))) {
                        var producer=Producer(src,0,boundaries);
                        if(producer!=null&&producer.OpCode.Code==Code.Ldstr) { val=producer.Operand as string;mode="direct_property_id"; }
                    } else if(pt=="System.Int32"&&src.OpCode.Code==Code.Ldsfld) {
                        var field=Key(src.Operand as FieldReference);HashSet<string> v;int writes;
                        if(field!=null&&idFields.TryGetValue(field,out v)&&v.Count==1&&fieldInitializers.Contains(field)&&fieldWrites.TryGetValue(field,out writes)&&writes==1) { val=v.Single();mode="single_cctor_field"; }
                    }
                    if(val==null||!targets.Contains(val))continue;
                    setterTargets.Add(val);Inc(counters,"exact_static_argument_"+k+"_"+mode);
                    var vk=mr.Parameters.Count==2?ValueKind(Producer(i,0,boundaries)):"unsupported_signature";
                    events.Add(String.Join("\t",new[]{B64(val),"setter",k,mode,vk,B64(TypeIdentity(m)),B64(MethodIdentity(m))}.Concat(Detail(m,mr,i,boundaries,fieldWrites))));
                    Need(events.Count<=50000);
                }
            }
            counters["assemblies"]=assemblies.Count;counters["methods_with_body"]=methods.Count;
            counters["inputs_with_exact_literal"]=exactLiteralTargets.Count;counters["inputs_with_exact_property_id"]=exactIdTargets.Count;
            counters["inputs_with_exact_static_setter_argument"]=setterTargets.Count;counters["inputs_with_same_method_setter_literal_clue"]=candidateTargets.Count;
            counters["candidate_static_id_fields"]=idFields.Count;
            counters["single_initializer_static_id_fields"]=idFields.Count(x=>x.Value.Count==1&&fieldInitializers.Contains(x.Key)&&fieldWrites[x.Key]==1);
            Need(events.Count<=50000);
            File.WriteAllLines(args[1],events);
            counters["complete"]=1;
            Emit(counters);
            foreach(var a in assemblies)a.Dispose();
            return 0;
        } catch { Console.WriteLine("complete=0");return 2; }
    }
}
