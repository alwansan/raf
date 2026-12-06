// Source-free private IL census. Never print names, instructions, values or tokens.
// Does not execute original managed assemblies.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class Wm01SkyboxTextureWriters {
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
    // Trace only instance field chains rooted at the current method's this.
    // Local alias proof stops at control-flow boundaries and requires a
    // straight-line prior write. Do not infer unknown object identity.
    static int LocalIndex(Instruction i,bool store) {
        if(i==null)return -1;
        string code=i.OpCode.Code.ToString();
        string prefix=store?"Stloc":"Ldloc";
        if(code==prefix||code==prefix+"_S") {
            var v=i.Operand as VariableDefinition;return v==null?-1:v.Index;
        }
        for(int j=0;j<4;j++)if(code==prefix+"_"+j)return j;
        return -1;
    }
    static Instruction ResolveLocal(Instruction i,HashSet<Instruction> bounds) {
        for(int n=0;n<8;n++) {
            int slot=LocalIndex(i,false);if(slot<0)return i;
            if(bounds.Contains(i))return null;
            Instruction write=null;
            for(var p=i.Previous;p!=null;p=p.Previous) {
                if(i.Offset-p.Offset>4096)return null;
                var flow=p.OpCode.FlowControl;
                if(flow==FlowControl.Branch||flow==FlowControl.Cond_Branch||flow==FlowControl.Return||flow==FlowControl.Throw||flow==FlowControl.Break)return null;
                if(LocalIndex(p,true)==slot) { write=p;break; }
                if(bounds.Contains(p))return null;
                if(p.OpCode.Code==Code.Ldloca||p.OpCode.Code==Code.Ldloca_S)return null;
            }
            if(write==null)return null;
            i=Producer(write,0,bounds);if(i==null)return null;
        }
        return null;
    }
    static string B64(string s) { return Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(s??"")); }
    static string Operand(MethodDefinition method,Instruction call,MethodReference mr,HashSet<Instruction> bounds,List<FieldReference> chain) {
        if(mr.Parameters.Count!=2 || mr.Parameters[1].ParameterType.FullName!="UnityEngine.Texture")return "unsupported_signature";
        var p=ResolveLocal(Producer(call,0,bounds),bounds);
        if(p==null)return "unresolved_stack";
        if(p.OpCode.Code==Code.Ldnull)return "null_literal";
        if(p.OpCode.Code==Code.Ldsfld)return "static_field";
        if(Call(p))return "method_result";
        if(p.OpCode.Code==Code.Newobj)return "constructed";
        for(int n=0;n<8 && p!=null && p.OpCode.Code==Code.Ldfld;n++) {
            var f=p.Operand as FieldReference;if(f==null)return "unresolved_field";
            chain.Insert(0,f);
            p=ResolveLocal(Producer(p,0,bounds),bounds);
        }
        if(chain.Count==0)return "other_operand";
        if(p==null||p.OpCode.Code!=Code.Ldarg_0||!method.HasThis)return "unresolved_field_receiver";
        if(method.DeclaringType.IsNested || chain[0].DeclaringType.FullName!=method.DeclaringType.FullName)return "unresolved_field_declaring_type";
        return "this_field_chain";
    }
    static string ProducerKind(Instruction p) {
        if(p==null)return "unresolved";
        if(p.OpCode.Code==Code.Ldnull)return "null";
        if(p.OpCode.Code==Code.Ldfld)return "instance_field";
        if(p.OpCode.Code==Code.Ldsfld)return "static_field";
        if(p.OpCode.Code.ToString().StartsWith("Ldarg",StringComparison.Ordinal))return "argument";
        if(p.OpCode.Code==Code.Newobj) {
            var m=p.Operand as MethodReference;
            if(m==null)return "other_constructor";
            string t=m.DeclaringType.FullName;
            if(t=="UnityEngine.Texture2D")return "new_texture2d";
            if(t=="UnityEngine.Cubemap")return "new_cubemap";
            if(t=="UnityEngine.RenderTexture")return "new_rendertexture";
            if(t=="UnityEngine.Texture3D"||t=="UnityEngine.Texture2DArray"||t=="UnityEngine.CubemapArray")return "new_other_texture";
            return "other_constructor";
        }
        var mr=Ref(p);
        if(mr!=null) {
            string t=mr.DeclaringType.FullName,n=mr.Name;
            if(t=="UnityEngine.RenderTexture" && n=="GetTemporary")return "temporary_rendertexture";
            if(t=="UnityEngine.Resources" && (n=="Load"||n=="LoadAsync"||n=="GetBuiltinResource"))return "resources_load";
            if(t=="UnityEngine.AssetBundle" && n.StartsWith("LoadAsset",StringComparison.Ordinal))return "assetbundle_load";
            if(t=="UnityEngine.Texture2D" && n=="CreateExternalTexture")return "external_texture2d";
            if(t=="UnityEngine.Material" && n=="GetTexture")return "material_gettexture";
            if(t=="UnityEngine.Shader" && n=="GetGlobalTexture")return "global_gettexture";
            return "method_result";
        }
        if(p.OpCode.Code==Code.Castclass||p.OpCode.Code==Code.Isinst)return "cast";
        return "other";
    }
    static string RenderOperation(MethodReference m) {
        if(m==null)return null;
        string t=m.DeclaringType.FullName,n=m.Name;
        if(t=="UnityEngine.Graphics" && n=="Blit")return "blit";
        if(t=="UnityEngine.Graphics" && n=="CopyTexture")return "copy_texture";
        if(t=="UnityEngine.ComputeShader" && (n=="Dispatch"||n=="DispatchIndirect"))return "compute_dispatch";
        if(t=="UnityEngine.Camera" && n=="RenderToCubemap")return "render_to_cubemap";
        if(t=="UnityEngine.Texture2D" && n=="Apply")return "texture_apply";
        if(t=="UnityEngine.Cubemap" && n=="Apply")return "cube_apply";
        if(t=="UnityEngine.RenderTexture" && n=="Create")return "rendertexture_create";
        return null;
    }
    static string Serialization(FieldDefinition f) {
        if(f.IsStatic||f.IsLiteral||f.IsInitOnly||f.IsNotSerialized)return "excluded_flag";
        bool attr=f.CustomAttributes.Any(a=>a.AttributeType.FullName=="UnityEngine.SerializeField"||a.AttributeType.FullName=="UnityEngine.SerializeReference");
        if(f.IsPublic||attr)return "public_or_serialize_attribute";
        return "nonpublic_without_serialize_attribute";
    }
    static void WriterCensus(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,Dictionary<string,List<FieldReference>> paths,Dictionary<string,int> counts) {
        Need(paths.Count==5);
        var leaf=new HashSet<string>();var prefix=new HashSet<string>();var definitions=new Dictionary<string,FieldDefinition>();
        foreach(var row in paths.Values) {
            Need(row.Count>0&&row.All(f=>Key(f)!=null));
            leaf.Add(Key(row.Last()));
            foreach(var f in row.Take(row.Count-1))prefix.Add(Key(f));
            Inc(counts,"writer_chain_depth_"+row.Count);
        }
        counts["writer_distinct_leaf_fields"]=leaf.Count;counts["writer_distinct_prefix_fields"]=prefix.Count;
        foreach(var a in assemblies)foreach(var t in Types(a.MainModule.Types))foreach(var f in t.Fields) {
            string key=Key(f);
            if(key!=null&&(leaf.Contains(key)||prefix.Contains(key))) {
                Need(!definitions.ContainsKey(key));definitions[key]=f;
                if(leaf.Contains(key))Inc(counts,"writer_leaf_serialization_"+Serialization(f));
                if(prefix.Contains(key))Inc(counts,"writer_prefix_serialization_"+Serialization(f));
            }
        }
        counts["writer_leaf_definitions_found"]=leaf.Count(k=>definitions.ContainsKey(k));
        counts["writer_prefix_definitions_found"]=prefix.Count(k=>definitions.ContainsKey(k));
        var writes=new HashSet<string>();var prefixWrites=new HashSet<string>();var writerMethods=new HashSet<MethodDefinition>();
        var fieldProducers=new Dictionary<string,HashSet<string>>();
        foreach(var m in methods) {
            HashSet<Instruction> bounds=null;
            foreach(var i in m.Body.Instructions) {
                if(i.OpCode.Code!=Code.Stfld&&i.OpCode.Code!=Code.Stsfld&&i.OpCode.Code!=Code.Ldflda&&i.OpCode.Code!=Code.Ldsflda)continue;
                var f=i.Operand as FieldReference;string key=Key(f);
                if(key==null||(!leaf.Contains(key)&&!prefix.Contains(key)))continue;
                if(i.OpCode.Code==Code.Ldflda||i.OpCode.Code==Code.Ldsflda) {
                    if(leaf.Contains(key))Inc(counts,"writer_leaf_address_load");
                    if(prefix.Contains(key))Inc(counts,"writer_prefix_address_load");
                    continue;
                }
                if(bounds==null)bounds=Boundaries(m);
                var p=ResolveLocal(Producer(i,0,bounds),bounds);
                string kind=ProducerKind(p);
                if(leaf.Contains(key)) {
                    writes.Add(key);writerMethods.Add(m);
                    Inc(counts,"writer_leaf_store");Inc(counts,"writer_leaf_producer_"+kind);
                    HashSet<string> kinds;if(!fieldProducers.TryGetValue(key,out kinds))fieldProducers[key]=kinds=new HashSet<string>();
                    kinds.Add(kind);
                    var receiver=i.OpCode.Code==Code.Stfld?ResolveLocal(Producer(i,1,bounds),bounds):null;
                    bool sameThis=receiver!=null&&receiver.OpCode.Code==Code.Ldarg_0&&m.HasThis&&m.DeclaringType.FullName==f.DeclaringType.FullName;
                    Inc(counts,sameThis?"writer_leaf_same_this_receiver":"writer_leaf_other_or_unresolved_receiver");
                }
                if(prefix.Contains(key)) {
                    prefixWrites.Add(key);Inc(counts,"writer_prefix_store");Inc(counts,"writer_prefix_producer_"+kind);
                }
            }
        }
        counts["writer_leaf_fields_with_store"]=writes.Count;counts["writer_prefix_fields_with_store"]=prefixWrites.Count;
        counts["writer_distinct_leaf_writer_methods"]=writerMethods.Count;
        counts["writer_leaf_fields_with_multiple_producer_classes"]=fieldProducers.Count(x=>x.Value.Count>1);
        foreach(var m in writerMethods) {
            var ops=new HashSet<string>();
            foreach(var i in m.Body.Instructions) {
                var op=RenderOperation(Ref(i));if(op!=null)ops.Add(op);
            }
            foreach(var op in ops)Inc(counts,"writer_method_cooccurrence_"+op);
        }
        foreach(var row in paths.Values) {
            string key=Key(row.Last());
            if(writes.Contains(key))Inc(counts,"writer_inputs_with_leaf_store");
            HashSet<string> kinds;if(!fieldProducers.TryGetValue(key,out kinds))continue;
            foreach(var kind in kinds)Inc(counts,"writer_inputs_with_producer_"+kind);
        }
        counts["writer_measurement_complete"]=1;
    }
    static void Inc(Dictionary<string,int> d,string key) { int n;d.TryGetValue(key,out n);d[key]=n+1; }
    static void Emit(Dictionary<string,int> d) {
        foreach(var p in d.OrderBy(x=>x.Key,StringComparer.Ordinal))Console.WriteLine(p.Key+"="+p.Value);
    }
    public static int Main(string[] args) {
        try {
            Need(args.Length>=3);
            var lines=File.ReadAllLines(args[0]);var targets=new HashSet<string>(lines,StringComparer.Ordinal);
            Need(targets.Count==5 && lines.Length==5 && targets.All(x=>x.Length>0&&x.Length<=256));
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
            var operandRows=new List<string>();
            var texturePaths=new Dictionary<string,List<FieldReference>>();
            foreach(var m in methods) {
                var boundaries=Boundaries(m);
                foreach(var i in m.Body.Instructions) {
                    var s=i.OpCode.Code==Code.Ldstr?i.Operand as string:null;
                    if(s!=null&&targets.Contains(s)) { exactLiteralTargets.Add(s);Inc(counters,"exact_literal_sites"); }
                    if(i.OpCode.Code==Code.Stsfld||i.OpCode.Code==Code.Stfld) {
                        string field=Key(i.Operand as FieldReference);if(field==null)continue;
                        int n;fieldWrites.TryGetValue(field,out n);fieldWrites[field]=n+1;
                    }
                    if(!PropertyID(Ref(i)))continue;
                    var p=Producer(i,0,boundaries);var value=p!=null&&p.OpCode.Code==Code.Ldstr?p.Operand as string:null;
                    if(value==null||!targets.Contains(value))continue;
                    exactIdTargets.Add(value);Inc(counters,"exact_property_id_sites");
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
                    if(k!="global_texture")continue;
                    var chain=new List<FieldReference>();
                    string operand=Operand(m,i,mr,boundaries,chain);
                    Inc(counters,"operand_"+operand);
                    var row=new List<string>{val,m.Module.Assembly.Name.Name,m.DeclaringType.Namespace,m.DeclaringType.Name,operand};
                    if(operand=="this_field_chain") {
                        Need(!texturePaths.ContainsKey(val));texturePaths.Add(val,chain);
                        foreach(var f in chain) { row.Add(f.Name);row.Add(f.FieldType.FullName); }
                    }
                    operandRows.Add(String.Join("\t",row.Select(B64)));
                    Need(operandRows.Count<=32);
                }
            }
            counters["assemblies"]=assemblies.Count;counters["methods_with_body"]=methods.Count;
            counters["inputs_with_exact_literal"]=exactLiteralTargets.Count;counters["inputs_with_exact_property_id"]=exactIdTargets.Count;
            counters["inputs_with_exact_static_setter_argument"]=setterTargets.Count;counters["inputs_with_same_method_setter_literal_clue"]=candidateTargets.Count;
            counters["candidate_static_id_fields"]=idFields.Count;
            counters["single_initializer_static_id_fields"]=idFields.Count(x=>x.Value.Count==1&&fieldInitializers.Contains(x.Key)&&fieldWrites[x.Key]==1);
            Need(operandRows.Count==5);
            WriterCensus(assemblies,methods,texturePaths,counters);
            File.WriteAllLines(args[1],operandRows);
            counters["complete"]=1;
            Emit(counters);
            foreach(var a in assemblies)a.Dispose();
            return 0;
        } catch { Console.WriteLine("complete=0");return 2; }
    }
}
