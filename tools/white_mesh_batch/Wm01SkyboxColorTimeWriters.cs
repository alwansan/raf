// Source-free private IL census. Never print names, instructions, values or tokens.
// Does not execute original managed assemblies.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class Wm01SkyboxColorTimeWriters {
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
    static string MethodKey(MethodReference m) {
        if(m==null)return null;
        var scope=m.DeclaringType.Scope;
        var module=scope as ModuleDefinition;
        var assembly=scope as AssemblyNameReference;
        string identity=module!=null&&module.Assembly!=null?module.Assembly.Name.FullName:assembly!=null?assembly.FullName:null;
        return identity==null?null:identity+"|"+m.FullName;
    }
    static string Api(MethodReference m) {
        if(m==null)return "unresolved";
        var t=m.DeclaringType.FullName;
        if(t=="UnityEngine.Mathf"||t=="System.Math"||t=="System.MathF")return "math";
        if(t=="UnityEngine.Color"||t=="UnityEngine.Color32"||t=="UnityEngine.Gradient")return "color";
        if(t=="UnityEngine.Vector2"||t=="UnityEngine.Vector3"||t=="UnityEngine.Vector4"||t=="UnityEngine.Matrix4x4"||t=="UnityEngine.Quaternion")return "vector_matrix";
        if(t=="UnityEngine.Time")return "time";
        if(t=="UnityEngine.Transform"||t=="UnityEngine.Camera"||t=="UnityEngine.RenderSettings"||t=="UnityEngine.Light"||t=="UnityEngine.QualitySettings")return "scene_engine_state";
        if(t=="UnityEngine.AnimationCurve")return "curve";
        if(t=="UnityEngine.Random"||t=="System.Random")return "random";
        if(t.StartsWith("UnityEngine.",StringComparison.Ordinal))return "other_unity";
        if(t.StartsWith("System.",StringComparison.Ordinal))return "other_system";
        return "other_managed";
    }
    static Dictionary<string,List<MethodDefinition>> AllDefinitions;
    static int LocalIndex(Instruction i) {
        if(i==null)return -1;
        var v=i.Operand as VariableDefinition;if(v!=null)return v.Index;
        switch(i.OpCode.Code){
            case Code.Ldloc_0:case Code.Stloc_0:return 0;
            case Code.Ldloc_1:case Code.Stloc_1:return 1;
            case Code.Ldloc_2:case Code.Stloc_2:return 2;
            case Code.Ldloc_3:case Code.Stloc_3:return 3;
            default:return -1;
        }
    }
    static bool StoreLocal(Instruction i){return i.OpCode.Code.ToString().StartsWith("Stloc",StringComparison.Ordinal);}
    static bool AddressLocal(Instruction i){return i.OpCode.Code==Code.Ldloca||i.OpCode.Code==Code.Ldloca_S;}
    static bool SameBlock(Instruction before,Instruction after,HashSet<Instruction> bounds){
        if(before==null||after==null||before.Offset>=after.Offset||after.Offset-before.Offset>4096)return false;
        for(var i=before.Next;i!=null;i=i.Next){
            if(bounds.Contains(i))return false;
            if(i==after)return true;
            var f=i.OpCode.FlowControl;
            if(f==FlowControl.Branch||f==FlowControl.Cond_Branch||f==FlowControl.Return||f==FlowControl.Throw||f==FlowControl.Break)return false;
        }
        return false;
    }
    static MethodDefinition ExactDefinition(MethodReference m){
        var k=MethodKey(m);List<MethodDefinition> rows;
        return k!=null&&AllDefinitions.TryGetValue(k,out rows)&&rows.Count==1?rows[0]:null;
    }
    static bool TraceLocal(MethodDefinition caller,Instruction p,HashSet<Instruction> bounds,Dictionary<string,int> d,string prefix,int depth,ref int budget){
        int index=LocalIndex(p);
        if(index<0||AddressLocal(p)){Inc(d,prefix+"local_address_or_index_unproved");return false;}
        var all=caller.Body.Instructions;
        var stores=all.Where(x=>StoreLocal(x)&&LocalIndex(x)==index).ToArray();
        var addresses=all.Where(x=>AddressLocal(x)&&LocalIndex(x)==index).ToArray();
        // Unique direct store, no address escape, and same straight-line block.
        if(stores.Length==1&&addresses.Length==0&&SameBlock(stores[0],p,bounds)){
            Inc(d,prefix+"local_unique_store");
            return Trace(caller,Producer(stores[0],0,bounds),bounds,d,prefix,depth+1,ref budget);
        }
        // Unity injected getters may write a return local through an out
        // parameter. Admit the exact declaration edge, not its native value.
        if(stores.Length==0&&addresses.Length==1){
            var a=addresses[0];var call=a.Next;var mr=Ref(call??a);
            var callee=ExactDefinition(mr);
            if(call!=null&&callee!=null&&callee.Parameters.Count>0&&callee.Parameters.Last().IsOut&&callee.Parameters.Last().ParameterType.IsByReference&&
               callee.ReturnType.FullName=="System.Void"&&Producer(call,0,bounds)==a&&SameBlock(a,call,bounds)&&SameBlock(call,p,bounds)){
                Inc(d,prefix+"local_exact_out_declaration");
                Inc(d,prefix+"out_api_"+Api(mr));
                if(!callee.HasBody)Inc(d,prefix+"out_declaration_without_body");
                if(callee.IsInternalCall)Inc(d,prefix+"out_declaration_internal_call");
                if(call.OpCode.Code==Code.Callvirt)Inc(d,prefix+"out_virtual_dispatch_unproved");
                // The call edge is known, but the written value is not.
                return false;
            }
        }
        Inc(d,prefix+"local_unexpanded");return false;
    }
    static bool Trace(MethodDefinition caller,Instruction p,HashSet<Instruction> bounds,Dictionary<string,int> d,string prefix,int depth,ref int budget) {
        if(depth>16||budget--<=0){Inc(d,prefix+"budget");return false;}
        if(p==null){Inc(d,prefix+"unresolved");return false;}
        var code=p.OpCode.Code;string n=code.ToString(),kind=ValueKind(p);
        if(kind=="numeric_literal"||kind=="null"){Inc(d,prefix+kind);return true;}
        if(kind=="argument"){Inc(d,prefix+(caller.HasThis&&code==Code.Ldarg_0?"this":"argument"));return true;}
        if(kind=="local")return TraceLocal(caller,p,bounds,d,prefix,depth,ref budget);
        if(code==Code.Ldsfld||code==Code.Ldsflda){Inc(d,prefix+"static_field");return Key(p.Operand as FieldReference)!=null;}
        if(code==Code.Ldfld||code==Code.Ldflda){
            Inc(d,prefix+(code==Code.Ldfld?"instance_field":"field_address"));
            return Key(p.Operand as FieldReference)!=null&&Trace(caller,Producer(p,0,bounds),bounds,d,prefix,depth+1,ref budget);
        }
        if(Call(p)||code==Code.Newobj){
            var mr=p.Operand as MethodReference;if(mr==null){Inc(d,prefix+"unresolved");return false;}
            Inc(d,prefix+(code==Code.Newobj?"constructor":"call"));
            Inc(d,prefix+"api_"+Api(mr));
            if(code==Code.Callvirt)Inc(d,prefix+"virtual_dispatch_unproved");
            int pop,push;if(!Stack(p,out pop,out push)||pop>32){Inc(d,prefix+"unsupported");return false;}
            bool ok=MethodKey(mr)!=null;
            for(int j=0;j<pop;j++)if(!Trace(caller,Producer(p,j,bounds),bounds,d,prefix,depth+1,ref budget))ok=false;
            return ok;
        }
        bool arithmetic=new[]{"Add","Sub","Mul","Div","Div_Un","Rem","Rem_Un","Neg","And","Or","Xor","Not","Shl","Shr","Shr_Un","Ceq","Cgt","Cgt_Un","Clt","Clt_Un"}.Contains(n)||n.StartsWith("Add_Ovf",StringComparison.Ordinal)||n.StartsWith("Sub_Ovf",StringComparison.Ordinal)||n.StartsWith("Mul_Ovf",StringComparison.Ordinal);
        if(arithmetic||n.StartsWith("Conv_",StringComparison.Ordinal)){
            Inc(d,prefix+(arithmetic?"arithmetic":"conversion"));
            int pop,push;if(!Stack(p,out pop,out push)||pop>4||push!=1){Inc(d,prefix+"unsupported");return false;}
            bool ok=true;for(int j=0;j<pop;j++)if(!Trace(caller,Producer(p,j,bounds),bounds,d,prefix,depth+1,ref budget))ok=false;
            return ok;
        }
        Inc(d,prefix+"unsupported");return false;
    }
    static void RootTrace(MethodDefinition m,Instruction p,HashSet<Instruction> b,Dictionary<string,int> d,string prefix) {
        Inc(d,prefix+"roots");
        int budget=128;
        if(Trace(m,p,b,d,prefix,0,ref budget))Inc(d,prefix+"bounded_stack_graph_complete");
    }
    static bool Lifecycle(MethodDefinition m) {
        return m.HasThis&&m.Parameters.Count==0&&m.ReturnType.FullName=="System.Void"&&new[]{"Awake","OnEnable","Start","Update","LateUpdate","FixedUpdate","OnDisable","OnDestroy","OnPreCull","OnPreRender","OnPostRender"}.Contains(m.Name);
    }
    static void CallPaths(List<MethodDefinition> methods,HashSet<string> writerKeys,HashSet<string> setterKeys,HashSet<string> ownerTypes,Dictionary<string,int> d){
        var byKey=methods.GroupBy(m=>MethodKey(m)).Where(g=>g.Key!=null&&g.Count()==1).ToDictionary(g=>g.Key,g=>g.Single());
        var roots=byKey.Values.Where(m=>ownerTypes.Contains(TypeIdentity(m))&&Lifecycle(m)).Select(m=>MethodKey(m)).ToArray();
        d["owner_lifecycle_named_roots"]=roots.Length;
        var reverse=new Dictionary<string,HashSet<string>>();
        var forward=new Dictionary<string,HashSet<string>>();
        foreach(var m in byKey.Values.Where(m=>ownerTypes.Contains(TypeIdentity(m)))){
            var k=MethodKey(m);
            foreach(var i in m.Body.Instructions){
                var mr=Ref(i);var target=MethodKey(mr);MethodDefinition to;
                if(target==null||!byKey.TryGetValue(target,out to)||!ownerTypes.Contains(TypeIdentity(to)))continue;
                Inc(d,"owner_intra_type_declared_call_sites");
                // Exact direct call, or a nonvirtual/final target; declaration
                // only, no runtime branch/receiver reachability claim.
                if(i.OpCode.Code==Code.Callvirt&&to.IsVirtual&&!to.IsFinal){Inc(d,"owner_virtual_call_sites_unproved");continue;}
                Inc(d,"owner_intra_type_admitted_call_sites");
                HashSet<string> row;
                if(!forward.TryGetValue(k,out row))forward[k]=row=new HashSet<string>();row.Add(target);
                if(!reverse.TryGetValue(target,out row))reverse[target]=row=new HashSet<string>();row.Add(k);
            }
        }
        var distance=new Dictionary<string,int>();var queue=new Queue<string>();
        foreach(var k in roots){distance[k]=0;queue.Enqueue(k);}
        while(queue.Count>0){
            var k=queue.Dequeue();if(distance[k]>=8)continue;
            HashSet<string> next;if(!forward.TryGetValue(k,out next))continue;
            foreach(var n in next)if(!distance.ContainsKey(n)){distance[n]=distance[k]+1;queue.Enqueue(n);}
        }
        d["owner_methods_with_declared_lifecycle_path"]=distance.Count;
        d["writer_methods_with_declared_lifecycle_path"]=writerKeys.Count(distance.ContainsKey);
        d["setter_methods_with_declared_lifecycle_path"]=setterKeys.Count(distance.ContainsKey);
        d["writer_methods_lifecycle_roots"]=writerKeys.Count(k=>distance.ContainsKey(k)&&distance[k]==0);
        d["setter_methods_lifecycle_roots"]=setterKeys.Count(k=>distance.ContainsKey(k)&&distance[k]==0);
        d["numeric_setter_methods_distinct"]=setterKeys.Count;
        d["writer_and_setter_methods_overlap"]=writerKeys.Count(setterKeys.Contains);
        d["writer_methods_called_from_owner"]=writerKeys.Count(reverse.ContainsKey);
        d["setter_methods_called_from_owner"]=setterKeys.Count(reverse.ContainsKey);
    }
    static void Dependencies(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> fields,HashSet<string> callees,Dictionary<string,int> fieldWrites,HashSet<string> setterKeys,HashSet<string> ownerTypes,Dictionary<string,int> d) {
        d["direct_fields_distinct"]=fields.Count;d["method_result_declarations_distinct"]=callees.Count;
        var definitions=new Dictionary<string,int>();var resolved=new Dictionary<string,List<MethodDefinition>>();
        foreach(var a in assemblies)foreach(var t in Types(a.MainModule.Types)){
            foreach(var f in t.Fields){
                var k=Key(f);if(k!=null&&fields.Contains(k))Inc(definitions,k);
            }
            foreach(var m in t.Methods){
                var k=MethodKey(m);if(k==null||!callees.Contains(k))continue;
                List<MethodDefinition> rows;if(!resolved.TryGetValue(k,out rows))resolved[k]=rows=new List<MethodDefinition>();
                rows.Add(m);
            }
        }
        d["direct_fields_unique_definitions"]=fields.Count(k=>definitions.ContainsKey(k)&&definitions[k]==1);
        d["direct_fields_with_observed_stores"]=fields.Count(k=>fieldWrites.ContainsKey(k)&&fieldWrites[k]>0);
        d["direct_fields_total_store_sites"]=fields.Sum(k=>fieldWrites.ContainsKey(k)?fieldWrites[k]:0);
        var observed=new Dictionary<string,int>();var addresses=new HashSet<string>();var writers=new HashSet<string>();var writerKeys=new HashSet<string>();var lifecycleWriters=new HashSet<string>();var sameTypeWriters=new HashSet<string>();
        foreach(var m in methods){
            HashSet<Instruction> b=null;
            foreach(var i in m.Body.Instructions){
                var c=i.OpCode.Code;
                if(c!=Code.Stfld&&c!=Code.Stsfld&&c!=Code.Ldflda&&c!=Code.Ldsflda)continue;
                var f=i.Operand as FieldReference;var k=Key(f);if(k==null||!fields.Contains(k))continue;
                if(c==Code.Ldflda||c==Code.Ldsflda){Inc(d,"field_address_sites");addresses.Add(k);continue;}
                Inc(observed,k);Inc(d,"writer_store_sites");writers.Add(MethodIdentity(m));writerKeys.Add(MethodKey(m));
                if(Lifecycle(m))lifecycleWriters.Add(MethodIdentity(m));
                if(m.DeclaringType.FullName==f.DeclaringType.FullName&&m.DeclaringType.Fields.Any(x=>Key(x)==k))sameTypeWriters.Add(MethodIdentity(m));
                if(m.IsConstructor)Inc(d,"writer_constructor_store_sites");
                if(b==null)b=Boundaries(m);
                var receiver=c==Code.Stfld?Producer(i,1,b):null;
                if(c==Code.Stfld&&m.HasThis&&receiver!=null&&receiver.OpCode.Code==Code.Ldarg_0&&m.DeclaringType.FullName==f.DeclaringType.FullName&&m.DeclaringType.Fields.Any(x=>Key(x)==k))Inc(d,"writer_this_receiver_exact");
                RootTrace(m,Producer(i,0,b),b,d,"writer_expr_");
            }
        }
        Need(fields.All(k=>(observed.ContainsKey(k)?observed[k]:0)==(fieldWrites.ContainsKey(k)?fieldWrites[k]:0)));
        d["direct_fields_with_address_sites"]=addresses.Count;d["distinct_writer_methods"]=writers.Count;
        d["distinct_writer_lifecycle_named_methods"]=lifecycleWriters.Count;d["distinct_writer_same_declaring_type_methods"]=sameTypeWriters.Count;
        CallPaths(methods,writerKeys,setterKeys,ownerTypes,d);
        foreach(var k in callees){
            List<MethodDefinition> rows;
            if(!resolved.TryGetValue(k,out rows)){Inc(d,"callee_declaration_not_found");continue;}
            if(rows.Count!=1){Inc(d,"callee_declaration_ambiguous");continue;}
            Inc(d,"callee_declaration_exact");
            var m=rows[0];
            if(!m.HasBody){Inc(d,"callee_no_managed_body");continue;}
            Inc(d,"callee_managed_body");
            var b=Boundaries(m);
            int returns=0;
            foreach(var i in m.Body.Instructions){
                if(i.OpCode.Code!=Code.Ret)continue;
                returns++;Need(m.ReturnType.FullName!="System.Void");
                RootTrace(m,Producer(i,0,b),b,d,"return_expr_");
            }
            if(returns==0)Inc(d,"callee_no_return_sites");
            if(returns==1)Inc(d,"callee_single_return_site");
            if(returns>1)Inc(d,"callee_multiple_return_sites");
        }
    }
    // All source identities and literal bits are confined to a private sidecar.
    static string FieldRoot(Instruction p) {
        if(p==null)return "";
        var c=p.OpCode.Code;
        if(c!=Code.Ldfld&&c!=Code.Ldflda&&c!=Code.Ldsfld&&c!=Code.Ldsflda)return "";
        return Key(p.Operand as FieldReference)??"";
    }
    static string TraceCounts(MethodDefinition m,Instruction p,HashSet<Instruction> bounds) {
        var d=new Dictionary<string,int>();RootTrace(m,p,bounds,d,"");
        return String.Join(",",d.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>x.Key+"="+x.Value));
    }
    static string LiteralBits(Instruction p) {
        return p!=null&&p.OpCode.Code==Code.Ldc_R4&&p.Operand is float
          ?BitConverter.ToInt32(BitConverter.GetBytes((float)p.Operand),0).ToString("x8"):"";
    }
    static string ReceiverKind(MethodDefinition m,Instruction p) {
        return p==null?"unresolved":m.HasThis&&p.OpCode.Code==Code.Ldarg_0?"this":ValueKind(p);
    }
    static void ProviderRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> providerFields,List<string> rows) {
        var definitions=new Dictionary<string,int>();
        foreach(var a in assemblies)foreach(var t in Types(a.MainModule.Types))foreach(var f in t.Fields){
            var k=Key(f);if(k==null||!providerFields.Contains(k))continue;
            Inc(definitions,k);
            rows.Add(String.Join("\t",new[]{"definition",B64(k),B64(f.FieldType.FullName),f.IsStatic?"1":"0",f.IsInitOnly?"1":"0",f.IsNotSerialized?"1":"0",f.IsPublic?"1":"0",
                f.CustomAttributes.Any(x=>x.AttributeType.FullName=="UnityEngine.SerializeField")?"1":"0"}));
        }
        foreach(var m in methods){
            HashSet<Instruction> b=null;
            foreach(var i in m.Body.Instructions){
                var c=i.OpCode.Code;
                if(c!=Code.Stfld&&c!=Code.Stsfld&&c!=Code.Ldflda&&c!=Code.Ldsflda)continue;
                var k=Key(i.Operand as FieldReference);if(k==null||!providerFields.Contains(k))continue;
                if(c==Code.Ldflda||c==Code.Ldsflda){
                    rows.Add(String.Join("\t",new[]{"address",B64(k),B64(MethodIdentity(m))}));continue;
                }
                if(b==null)b=Boundaries(m);
                var v=Producer(i,0,b);var receiver=c==Code.Stfld?Producer(i,1,b):null;
                rows.Add(String.Join("\t",new[]{"store",B64(k),B64(MethodIdentity(m)),m.IsConstructor?"1":"0",
                    Lifecycle(m)?"1":"0",c==Code.Stsfld?"static":ReceiverKind(m,receiver),
                    LiteralBits(v),TraceCounts(m,v,b),B64(FieldRoot(v))}));
            }
        }
        Need(rows.Count<=50000);
    }
    // Private exact method-call sidecar; no source names or IL printed.
    static string MethodArgumentRoot(Instruction p){
        if(p==null)return "unresolved";
        if(Call(p))return "call";
        if(p.OpCode.Code==Code.Newobj)return "constructor";
        return ValueKind(p);
    }
    static void MethodSite(string prop,MethodDefinition caller,Instruction value,HashSet<Instruction> bounds,HashSet<string> keys,List<string> rows){
        var mr=Ref(value);var key=MethodKey(mr);Need(mr!=null&&key!=null);
        keys.Add(key);int pop,push;Need(Stack(value,out pop,out push)&&push==1&&pop<=32);
        var identity=MethodIdentity(caller);
        var op=value.OpCode.Code==Code.Callvirt?"virtual":"direct";
        rows.Add(String.Join("\t",new[]{"site",B64(prop),B64(key),B64(identity),value.Offset.ToString(),op,
             mr.HasThis?"1":"0",mr.Parameters.Count.ToString(),B64(mr.ReturnType.FullName)}));
        for(int j=0;j<pop;j++){
            var p=Producer(value,j,bounds);
            rows.Add(String.Join("\t",new[]{"argument",B64(prop),B64(identity),value.Offset.ToString(),j.ToString(),MethodArgumentRoot(p),
                 TraceCounts(caller,p,bounds),B64(FieldRoot(p)),LiteralBits(p)}));
        }
    }
    static void MethodProviders(HashSet<string> keys,List<string> rows){
        foreach(var k in keys.OrderBy(x=>x,StringComparer.Ordinal)){
            List<MethodDefinition> ds;AllDefinitions.TryGetValue(k,out ds);
            int n=ds==null?0:ds.Count;
            if(n!=1){rows.Add(String.Join("\t",new[]{"definition",B64(k),n.ToString(),"0","0","0","0","0"}));continue;}
            var m=ds[0];
            rows.Add(String.Join("\t",new[]{"definition",B64(k),"1",m.HasBody?"1":"0",m.IsVirtual?"1":"0",m.IsFinal?"1":"0",
                m.IsInternalCall?"1":"0",m.IsStatic?"1":"0"}));
            if(!m.HasBody)continue;
            var b=Boundaries(m);
            foreach(var i in m.Body.Instructions){
                if(i.OpCode.Code==Code.Ret){
                    Need(m.ReturnType.FullName!="System.Void");
                    var p=Producer(i,0,b);
                    rows.Add(String.Join("\t",new[]{"return",B64(k),MethodArgumentRoot(p),TraceCounts(m,p,b),B64(FieldRoot(p)),LiteralBits(p)}));
                }
                var f=FieldRoot(i);
                if(f.Length!=0)rows.Add(String.Join("\t",new[]{"field_read",B64(k),B64(f),i.OpCode.Code==Code.Ldflda||i.OpCode.Code==Code.Ldsflda?"address":"value"}));
                if(Call(i)||i.OpCode.Code==Code.Newobj){
                    var mr=i.Operand as MethodReference;var ck=MethodKey(mr);
                    if(ck!=null){
                        var d=ExactDefinition(mr);
                        rows.Add(String.Join("\t",new[]{"call",B64(k),B64(ck),Api(mr),i.OpCode.Code==Code.Callvirt?"virtual":i.OpCode.Code==Code.Newobj?"constructor":"direct",
                            d!=null?"1":"0",d!=null&&d.HasBody?"1":"0",d!=null&&d.IsInternalCall?"1":"0"}));
                    }else rows.Add(String.Join("\t",new[]{"unresolved_call",B64(k)}));
                }
                if(i.OpCode.FlowControl==FlowControl.Cond_Branch)rows.Add(String.Join("\t",new[]{"conditional",B64(k)}));
            }
        }
        Need(rows.Count<=50000);
    }
    // Bounded private symbolic expression, never evaluate or print source code.
    static string Node(string op,params string[] a){return "("+op+(a.Length==0?"":" "+String.Join(" ",a))+")";}
    static string BinaryOp(Code c){
        switch(c){case Code.Add:return "add";case Code.Sub:return "sub";case Code.Mul:return "mul";case Code.Div:return "div";default:return null;}
    }
    static int ArgumentIndex(MethodDefinition m,Instruction p){
        switch(p.OpCode.Code){
            case Code.Ldarg_0:return 0;case Code.Ldarg_1:return 1;case Code.Ldarg_2:return 2;case Code.Ldarg_3:return 3;
            case Code.Ldarg:case Code.Ldarg_S:case Code.Ldarga:case Code.Ldarga_S:
                var a=p.Operand as ParameterDefinition;return a==null?-1:a.Index+(m.HasThis?1:0);
            default:return -1;
        }
    }
    static string PrivateField(FieldReference f,string receiver,HashSet<string> fields){
        var k=Key(f);Need(k!=null&&receiver!=null);fields.Add(k);
        return Node("field",B64(k),B64(f.FieldType.FullName),receiver);
    }
    static string CallerExpr(MethodDefinition m,Instruction p,HashSet<Instruction> b,HashSet<string> fields,int depth,ref int budget){
        Need(p!=null&&depth<=16&&budget-- >0);
        var c=p.OpCode.Code;var f=p.Operand as FieldReference;
        if(c==Code.Ldfld||c==Code.Ldflda){
            Need(f!=null);return PrivateField(f,CallerExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget),fields);
        }
        if(c==Code.Ldsfld||c==Code.Ldsflda){Need(f!=null);return PrivateField(f,Node("static"),fields);}
        int arg=ArgumentIndex(m,p);
        if(arg>=0)return m.HasThis&&arg==0?Node("this"):Node("arg",arg.ToString());
        string lit=LiteralBits(p);
        if(lit.Length!=0)return Node("f32",lit);
        if(c==Code.Ldc_I4||c==Code.Ldc_I4_S||c.ToString().StartsWith("Ldc_I4_",StringComparison.Ordinal)){
            int v;if(c==Code.Ldc_I4||c==Code.Ldc_I4_S)v=Convert.ToInt32(p.Operand);
            else if(c==Code.Ldc_I4_M1)v=-1;else v=Int32.Parse(c.ToString().Substring(c.ToString().Length-1));
            return Node("i32",v.ToString(System.Globalization.CultureInfo.InvariantCulture));
        }
        var op=BinaryOp(c);
        if(op!=null){
            var right=CallerExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget);
            var left=CallerExpr(m,Producer(p,1,b),b,fields,depth+1,ref budget);
            return Node(op,left,right);
        }
        if(c==Code.Neg||c==Code.Conv_R4)return Node(c==Code.Neg?"neg":"f32cast",CallerExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget));
        throw new InvalidDataException("unsupported_caller_expr");
    }
    static string ColorChannel(FieldReference f){
        Need(f!=null&&f.DeclaringType.FullName=="UnityEngine.Color"&&f.FieldType.FullName=="System.Single");
        Need(new[]{"r","g","b","a"}.Contains(f.Name));return f.Name;
    }
    static string ColorFormula(MethodDefinition m){
        Need(m!=null&&m.HasBody&&m.IsStatic&&m.ReturnType.FullName=="UnityEngine.Color"&&m.Parameters.Count==2
            &&m.Parameters.Count(x=>x.ParameterType.FullName=="UnityEngine.Color")==1&&m.Parameters.Count(x=>x.ParameterType.FullName=="System.Single")==1
            &&m.Body.ExceptionHandlers.Count==0&&m.Body.Instructions.Count<=128);
        var stack=new Stack<string>();var locals=new Dictionary<int,string>();var seen=new HashSet<Instruction>();
        int ctorCount=0;
        for(var i=m.Body.Instructions[0];i!=null;){
            Need(seen.Add(i)&&seen.Count<=128);
            var c=i.OpCode.Code;int arg=ArgumentIndex(m,i);int loc=LocalIndex(i);string op=BinaryOp(c);
            if(c==Code.Nop){}
            else if(arg>=0){Need(arg<m.Parameters.Count);stack.Push(Node("arg",arg.ToString()));}
            else if(StoreLocal(i)){Need(loc>=0&&stack.Count>0);locals[loc]=stack.Pop();}
            else if(c.ToString().StartsWith("Ldloc",StringComparison.Ordinal)){Need(loc>=0&&!AddressLocal(i)&&locals.ContainsKey(loc));stack.Push(locals[loc]);}
            else if(c==Code.Ldfld){
                Need(stack.Count>0);
                var f=i.Operand as FieldReference;var ch=ColorChannel(f);
                stack.Push(Node("channel",ch,stack.Pop()));
            }
            else if(op!=null){Need(stack.Count>=2);string right=stack.Pop(),left=stack.Pop();stack.Push(Node(op,left,right));}
            else if(c==Code.Neg||c==Code.Conv_R4){Need(stack.Count>0);stack.Push(Node(c==Code.Neg?"neg":"f32cast",stack.Pop()));}
            else if(c==Code.Ldc_R4){stack.Push(Node("f32",LiteralBits(i)));}
            else if(c==Code.Newobj){
                var mr=i.Operand as MethodReference;Need(mr!=null&&mr.Name==".ctor"&&mr.DeclaringType.FullName=="UnityEngine.Color"&&mr.Parameters.Count==4
                    &&mr.Parameters.All(p=>p.ParameterType.FullName=="System.Single")&&ExactDefinition(mr)!=null&&stack.Count>=4);
                var x=new string[4];for(int j=3;j>=0;j--)x[j]=stack.Pop();
                stack.Push(Node("color",x));ctorCount++;
            }
            else if(c==Code.Br||c==Code.Br_S){
                var target=i.Operand as Instruction;Need(target!=null&&target.Offset>i.Offset);
                for(var skipped=i.Next;skipped!=target;skipped=skipped.Next)Need(skipped!=null&&skipped.OpCode.Code==Code.Nop);
                i=target;continue;
            }
            else if(c==Code.Ret){
                Need(stack.Count==1&&ctorCount==1&&m.Body.Instructions.All(x=>seen.Contains(x)||x.OpCode.Code==Code.Nop));
                var e=stack.Pop();Need(e.StartsWith("(color ",StringComparison.Ordinal));return e;
            }
            else throw new InvalidDataException("unsupported_color_formula");
            i=i.Next;
        }
        throw new InvalidDataException("missing_return");
    }
    static void FormulaSite(string prop,MethodDefinition caller,Instruction value,HashSet<Instruction> b,HashSet<string> fields,List<string> rows){
        var mr=Ref(value);if(mr==null||mr.ReturnType.FullName!="UnityEngine.Color")return;
        var key=MethodKey(mr);Need(key!=null);
        string formula="",arg0="",arg1="",status="exact";
        try{
            Need(value.OpCode.Code==Code.Call&&!mr.HasThis&&mr.Parameters.Count==2);
            formula=ColorFormula(ExactDefinition(mr));
            int budget=128;arg0=CallerExpr(caller,Producer(value,1,b),b,fields,0,ref budget);
            arg1=CallerExpr(caller,Producer(value,0,b),b,fields,0,ref budget);
        }catch(InvalidDataException){status="unsupported";}
        rows.Add(String.Join("\t",new[]{B64(prop),B64(key),B64(MethodIdentity(caller)),status,B64(formula),B64(arg0),B64(arg1)}));
    }
    // Recover ordered writer operand DAGs without executing source methods.
    // Method identities and literal bits remain in private temporary sidecars.
    static HashSet<string> CaptureWriterCalls=null;
    // Scoped to a separate return-only sidecar. Preserve every prior receipt.
    static bool IndexedReturnMode=false;
    static string ArrayRead(Code c){
        switch(c){
            case Code.Ldelem_Ref:return "array_ref";
            case Code.Ldelem_I1:return "array_i1";case Code.Ldelem_U1:return "array_u1";
            case Code.Ldelem_I2:return "array_i2";case Code.Ldelem_U2:return "array_u2";
            case Code.Ldelem_I4:return "array_i4";case Code.Ldelem_U4:return "array_u4";
            case Code.Ldelem_I8:return "array_i8";case Code.Ldelem_I:return "array_i";
            case Code.Ldelem_R4:return "array_r4";case Code.Ldelem_R8:return "array_r8";
            default:return null;
        }
    }
    static string WriterExpr(MethodDefinition m,Instruction p,HashSet<Instruction> b,HashSet<string> fields,int depth,ref int budget){
        Need(p!=null&&depth<=24&&budget-- >0);
        var c=p.OpCode.Code;var f=p.Operand as FieldReference;
        string array=IndexedReturnMode?ArrayRead(c):null;
        if(array!=null){
            int pop,push;Need(Stack(p,out pop,out push)&&pop==2&&push==1);
            var receiver=WriterExpr(m,Producer(p,1,b),b,fields,depth+1,ref budget);
            var index=WriterExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget);
            return Node(array,receiver,index);
        }
        if(c==Code.Ldfld||c==Code.Ldflda){
            Need(f!=null);return PrivateField(f,WriterExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget),fields);
        }
        if(c==Code.Ldsfld||c==Code.Ldsflda){Need(f!=null);return PrivateField(f,Node("static"),fields);}
        int arg=ArgumentIndex(m,p);
        if(arg>=0)return m.HasThis&&arg==0?Node("this"):Node("arg",arg.ToString());
        string lit=LiteralBits(p);if(lit.Length!=0)return Node("f32",lit);
        if(c==Code.Ldc_R8&&p.Operand is double)return Node("f64",BitConverter.DoubleToInt64Bits((double)p.Operand).ToString("x16"));
        if(c==Code.Ldc_I4||c==Code.Ldc_I4_S||c.ToString().StartsWith("Ldc_I4_",StringComparison.Ordinal)){
            int v;if(c==Code.Ldc_I4||c==Code.Ldc_I4_S)v=Convert.ToInt32(p.Operand);
            else if(c==Code.Ldc_I4_M1)v=-1;else v=Int32.Parse(c.ToString().Substring(c.ToString().Length-1));
            return Node("i32",v.ToString(System.Globalization.CultureInfo.InvariantCulture));
        }
        var op=BinaryOp(c);
        if(op!=null){
            var right=WriterExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget);
            var left=WriterExpr(m,Producer(p,1,b),b,fields,depth+1,ref budget);
            return Node(op,left,right);
        }
        if(c==Code.Neg||c==Code.Conv_R4||c==Code.Conv_R8||c==Code.Conv_I4){
            string tag=c==Code.Neg?"neg":c==Code.Conv_R4?"f32cast":c==Code.Conv_R8?"f64cast":"i32cast";
            return Node(tag,WriterExpr(m,Producer(p,0,b),b,fields,depth+1,ref budget));
        }
        if(Call(p)||c==Code.Newobj){
            var mr=p.Operand as MethodReference;var k=MethodKey(mr);Need(k!=null);
            if(CaptureWriterCalls!=null){CaptureWriterCalls.Add(k);Need(CaptureWriterCalls.Count<=128);}
            int pop,push;Need(Stack(p,out pop,out push)&&push==1&&pop<=16);
            var d=ExactDefinition(mr);
            var x=new List<string>{B64(k),Api(mr),c==Code.Newobj?"constructor":c==Code.Callvirt?"virtual":"direct",
                d!=null?"1":"0",d!=null&&d.HasBody?"1":"0",d!=null&&d.IsInternalCall?"1":"0",pop.ToString()};
            for(int j=pop-1;j>=0;j--)x.Add(WriterExpr(m,Producer(p,j,b),b,fields,depth+1,ref budget));
            return Node("call",x.ToArray());
        }
        if(c.ToString().StartsWith("Ldloc",StringComparison.Ordinal)&&!AddressLocal(p)){
            int index=LocalIndex(p);Need(index>=0);
            var all=m.Body.Instructions;
            var stores=all.Where(x=>StoreLocal(x)&&LocalIndex(x)==index).ToArray();
            Need(stores.Length==1&&!all.Any(x=>AddressLocal(x)&&LocalIndex(x)==index)&&SameBlock(stores[0],p,b));
            return Node("local",WriterExpr(m,Producer(stores[0],0,b),b,fields,depth+1,ref budget));
        }
        throw new InvalidDataException("unsupported_writer_expr");
    }
    static void WriterRows(List<MethodDefinition> methods,HashSet<string> targets,HashSet<string> dependencies,List<string> rows){
        foreach(var m in methods){
            HashSet<Instruction> b=null;
            foreach(var i in m.Body.Instructions){
                if(i.OpCode.Code!=Code.Stfld&&i.OpCode.Code!=Code.Stsfld)continue;
                var key=Key(i.Operand as FieldReference);if(key==null||!targets.Contains(key))continue;
                if(b==null)b=Boundaries(m);
                string expr="",status="exact";var local=new HashSet<string>();
                try{
                    int budget=256;expr=WriterExpr(m,Producer(i,0,b),b,local,0,ref budget);
                    dependencies.UnionWith(local);
                }catch(InvalidDataException){status="unsupported";}
                rows.Add(String.Join("\t",new[]{B64(key),B64(MethodIdentity(m)),i.Offset.ToString(),m.IsConstructor?"1":"0",
                    Lifecycle(m)?"1":"0",status,B64(expr)}));
            }
        }
        Need(rows.Count<=50000&&dependencies.Count<=256);
    }
    // Only a single conditional switch and forward, acyclic return tails
    // are admitted. Record private offsets to join to the exact return rows.
    static Instruction ReturnTail(Instruction start){
        var seen=new HashSet<Instruction>();
        for(var i=start;i!=null;){
            if(!seen.Add(i)||seen.Count>256)return null;
            var f=i.OpCode.FlowControl;
            if(i.OpCode.Code==Code.Ret)return i;
            if(f==FlowControl.Branch){
                if(i.OpCode.Code!=Code.Br&&i.OpCode.Code!=Code.Br_S)return null;
                var next=i.Operand as Instruction;if(next==null||next.Offset<=i.Offset)return null;
                i=next;continue;
            }
            if(f==FlowControl.Cond_Branch||f==FlowControl.Return||f==FlowControl.Throw||f==FlowControl.Break)return null;
            i=i.Next;
        }
        return null;
    }
    static void SelectorRows(HashSet<string> keys,List<string> rows){
        foreach(var k in keys.OrderBy(x=>x,StringComparer.Ordinal)){
            var m=AllDefinitions[k][0];
            var branches=m.Body.Instructions.Where(x=>x.OpCode.FlowControl==FlowControl.Cond_Branch).ToArray();
            var b=Boundaries(m);string status="unsupported",expr="",mapping="";
            if(branches.Length==1&&branches[0].OpCode.Code==Code.Switch&&m.Body.ExceptionHandlers.Count==0){
                var i=branches[0];var targets=i.Operand as Instruction[];
                if(targets!=null&&targets.Length>0&&targets.Length<=16&&targets.All(t=>t.Offset>i.Offset)&&i.Next!=null){
                    try{
                        int budget=256;var fields=new HashSet<string>();
                        string e=WriterExpr(m,Producer(i,0,b),b,fields,0,ref budget);
                        var all=targets.Concat(new[]{i.Next}).Select(ReturnTail).ToArray();
                        Need(all.All(t=>t!=null));
                        expr=e;mapping=String.Join(",",all.Select(t=>t.Offset.ToString()));status="exact_switch";
                    }catch(InvalidDataException){}
                }
            }
            rows.Add(String.Join("\t",new[]{B64(k),branches.Length.ToString(),status,B64(expr),mapping}));
        }
        Need(rows.Count<=32);
    }
    static void Inc(Dictionary<string,int> d,string key) { int n;d.TryGetValue(key,out n);d[key]=n+1; }
    static void Emit(Dictionary<string,int> d) {
        foreach(var p in d.OrderBy(x=>x.Key,StringComparer.Ordinal))Console.WriteLine(p.Key+"="+p.Value);
    }
    static void IndexedControl(string path){
        using(var a=AssemblyDefinition.ReadAssembly(path)){
            var t=a.MainModule.Types.Single(x=>x.FullName=="ArrayControl");
            foreach(var pair in new[]{new[]{"ReadReference","array_ref"},new[]{"ReadFloat","array_r4"}}){
                var m=t.Methods.Single(x=>x.Name==pair[0]);var b=Boundaries(m);
                var ret=m.Body.Instructions.Single(x=>x.OpCode.Code==Code.Ret);
                var p=Producer(ret,0,b);Need(p!=null&&ArrayRead(p.OpCode.Code)==pair[1]);
                bool rejected=false;int budget=256;
                try{WriterExpr(m,p,b,new HashSet<string>(),0,ref budget);}catch(InvalidDataException){rejected=true;}
                Need(rejected);
                var fields=new HashSet<string>();budget=256;IndexedReturnMode=true;
                try{
                    var e=WriterExpr(m,p,b,fields,0,ref budget);
                    Need(e.StartsWith("("+pair[1]+" (field ",StringComparison.Ordinal)
                        &&e.EndsWith("(arg 1))",StringComparison.Ordinal)&&fields.Count==1);
                }finally{IndexedReturnMode=false;}
            }
        }
        Console.WriteLine("WM01_INDEXED_RETURN_AUTHORED_IL=PASS");
    }
    public static int Main(string[] args) {
        try {
            if(args.Length==2&&args[0]=="--wm01-indexed-control"){IndexedControl(args[1]);return 0;}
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
            AllDefinitions=new Dictionary<string,List<MethodDefinition>>();
            foreach(var a in assemblies)foreach(var t in Types(a.MainModule.Types))foreach(var m in t.Methods){var k=MethodKey(m);if(k==null)continue;List<MethodDefinition> rows;if(!AllDefinitions.TryGetValue(k,out rows))AllDefinitions[k]=rows=new List<MethodDefinition>();rows.Add(m);}
            Need(AllDefinitions.Count<=750000);
            var counters=new Dictionary<string,int>();
            var exactLiteralTargets=new HashSet<string>();var exactIdTargets=new HashSet<string>();
            var setterTargets=new HashSet<string>();var candidateTargets=new HashSet<string>();
            var fieldWrites=new Dictionary<string,int>();
            var idFields=new Dictionary<string,HashSet<string>>();
            var fieldInitializers=new HashSet<string>();
            var formulaFields=new HashSet<string>();var formulaProviders=new List<string>();var methodProviders=new List<string>();var providerMethods=new HashSet<string>();var providers=new List<string>();var providerFields=new HashSet<string>();var events=new List<string>();var directFields=new HashSet<string>();var resultMethods=new HashSet<string>();var deps=new Dictionary<string,int>();var setterKeys=new HashSet<string>();var ownerTypes=new HashSet<string>();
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
                    var detail=Detail(m,mr,i,boundaries,fieldWrites);
                    events.Add(String.Join("\t",new[]{B64(val),"setter",k,mode,vk,B64(TypeIdentity(m)),B64(MethodIdentity(m))}.Concat(detail)));
                    if(k=="global_numeric_or_other"){
                        setterKeys.Add(MethodKey(m));ownerTypes.Add(TypeIdentity(m));
                        var value=mr.Parameters.Count==2?Producer(i,0,boundaries):null;
                        if(detail[0]=="direct_this_field"){
                            var fk=Key(value.Operand as FieldReference);Need(fk!=null);directFields.Add(fk);Inc(deps,"direct_field_setter_sites");
                        }
                        if(detail[0]=="method_result"){
                            var callee=Ref(value);var mk=MethodKey(callee);
                            Inc(deps,"method_result_setter_sites");Inc(deps,"method_result_api_"+Api(callee));
                            if(mk!=null)resultMethods.Add(mk);else Inc(deps,"method_result_identity_unproved");
                            if(value.OpCode.Code==Code.Callvirt)Inc(deps,"method_result_virtual_dispatch_unproved");
                        }
                        RootTrace(m,value,boundaries,deps,"setter_expr_");
                        if(detail[0]=="method_result"){
                            MethodSite(val,m,value,boundaries,providerMethods,methodProviders);
                            FormulaSite(val,m,value,boundaries,formulaFields,formulaProviders);
                        }
                        var field=FieldRoot(value);
                        if(field.Length!=0){
                            providerFields.Add(field);
                            var rec=value.OpCode.Code==Code.Ldfld||value.OpCode.Code==Code.Ldflda?Producer(value,0,boundaries):null;
                            var root=FieldRoot(rec);if(root.Length!=0)providerFields.Add(root);
                            providers.Add(String.Join("\t",new[]{"setter",B64(val),B64(field),B64(root),ReceiverKind(m,rec),TraceCounts(m,value,boundaries)}));
                        }
                    }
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
            Dependencies(assemblies,methods,directFields,resultMethods,fieldWrites,setterKeys,ownerTypes,deps);
            providerFields.UnionWith(formulaFields);
            ProviderRows(assemblies,methods,providerFields,providers);
            var writerRows=new List<string>();var writerFields=new HashSet<string>();
            var primaryWriterCalls=new HashSet<string>();CaptureWriterCalls=primaryWriterCalls;
            try{WriterRows(methods,formulaFields,writerFields,writerRows);}
            finally{CaptureWriterCalls=null;}
            var writerFieldRows=new List<string>();ProviderRows(assemblies,methods,writerFields,writerFieldRows);
            File.WriteAllLines(args[1]+".color-writers.tsv",writerRows);
            File.WriteAllLines(args[1]+".color-writer-fields.tsv",writerFieldRows);
            // Second-hop writers only: the exact same private field identities from
            // the primary expressions. Do not change any inherited sidecars.
            var upstreamRows=new List<string>();var upstreamFields=new HashSet<string>();
            Need(writerFields.Count<=64);
            WriterRows(methods,writerFields,upstreamFields,upstreamRows);
            Need(upstreamFields.Count<=128&&upstreamRows.Count<=4096);
            var upstreamFieldRows=new List<string>();ProviderRows(assemblies,methods,upstreamFields,upstreamFieldRows);
            File.WriteAllLines(args[1]+".color-upstream-writers.tsv",upstreamRows);
            File.WriteAllLines(args[1]+".color-upstream-fields.tsv",upstreamFieldRows);
            // Only exact, unique declared non-void bodies reached by the primary
            // writer expression census; no original managed code is executed.
            var returnKeys=new HashSet<string>(primaryWriterCalls.Where(k=>AllDefinitions.ContainsKey(k)
                &&AllDefinitions[k].Count==1&&AllDefinitions[k][0].HasBody
                &&AllDefinitions[k][0].ReturnType.FullName!="System.Void"));
            Need(returnKeys.Count<=32);
            var bodyRows=new List<string>();MethodProviders(returnKeys,bodyRows);
            var returnRows=new List<string>();var returnFields=new HashSet<string>();
            foreach(var k in returnKeys.OrderBy(x=>x,StringComparer.Ordinal)){
                var m=AllDefinitions[k][0];var b=Boundaries(m);
                int n=m.Body.Instructions.Count;
                Need(n>0&&n<=10000);
                foreach(var i in m.Body.Instructions.Where(x=>x.OpCode.Code==Code.Ret)){
                    var local=new HashSet<string>();string expr="",status="exact";
                    try{int budget=256;expr=WriterExpr(m,Producer(i,0,b),b,local,0,ref budget);returnFields.UnionWith(local);}
                    catch(InvalidDataException){status="unsupported";}
                    returnRows.Add(String.Join("\t",new[]{B64(k),i.Offset.ToString(),status,B64(expr)}));
                }
            }
            Need(returnRows.Count<=4096&&returnFields.Count<=128);
            var returnFieldRows=new List<string>();ProviderRows(assemblies,methods,returnFields,returnFieldRows);
            File.WriteAllLines(args[1]+".color-lifecycle-bodies.tsv",bodyRows);
            File.WriteAllLines(args[1]+".color-lifecycle-returns.tsv",returnRows);
            File.WriteAllLines(args[1]+".color-lifecycle-fields.tsv",returnFieldRows);
            var indexedRows=new List<string>();var indexedFields=new HashSet<string>();
            IndexedReturnMode=true;
            try{
                foreach(var k in returnKeys.OrderBy(x=>x,StringComparer.Ordinal)){
                    var m=AllDefinitions[k][0];var b=Boundaries(m);
                    foreach(var i in m.Body.Instructions.Where(x=>x.OpCode.Code==Code.Ret)){
                        var local=new HashSet<string>();string expr="",status="exact";
                        try{int budget=256;expr=WriterExpr(m,Producer(i,0,b),b,local,0,ref budget);indexedFields.UnionWith(local);}
                        catch(InvalidDataException){status="unsupported";}
                        indexedRows.Add(String.Join("\t",new[]{B64(k),i.Offset.ToString(),status,B64(expr)}));
                    }
                }
            }finally{IndexedReturnMode=false;}
            Need(indexedRows.Count==returnRows.Count&&indexedFields.Count<=128);
            var indexedFieldRows=new List<string>();ProviderRows(assemblies,methods,indexedFields,indexedFieldRows);
            File.WriteAllLines(args[1]+".color-indexed-returns.tsv",indexedRows);
            File.WriteAllLines(args[1]+".color-indexed-fields.tsv",indexedFieldRows);
            var timeRows=new List<string>();var timeDependencies=new HashSet<string>();
            WriterRows(methods,indexedFields,timeDependencies,timeRows);
            var timeFieldRows=new List<string>();ProviderRows(assemblies,methods,timeDependencies,timeFieldRows);
            var selectorRows=new List<string>();SelectorRows(returnKeys,selectorRows);
            File.WriteAllLines(args[1]+".color-time-writers.tsv",timeRows);
            File.WriteAllLines(args[1]+".color-time-fields.tsv",timeFieldRows);
            File.WriteAllLines(args[1]+".color-selectors.tsv",selectorRows);
            File.WriteAllLines(args[1]+".providers.tsv",providers);
            MethodProviders(providerMethods,methodProviders);
            File.WriteAllLines(args[1]+".method-providers.tsv",methodProviders);
            File.WriteAllLines(args[1]+".color-formula.tsv",formulaProviders);
            deps["complete"]=1;
            File.WriteAllLines(args[1]+".deps.tsv",deps.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>x.Key+"="+x.Value.ToString(System.Globalization.CultureInfo.InvariantCulture)).ToArray());
            counters["complete"]=1;
            Emit(counters);
            foreach(var a in assemblies)a.Dispose();
            return 0;
        } catch { Console.WriteLine("complete=0");return 2; }
    }
}
