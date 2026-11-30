// Private bounded expression trace for a selected original call operand.
// Only public Unity identities, opcode classes, type categories and counts
// may leave this analysis. The source-site indices stay inside the process.
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class SpectrumMemberInputTrace
{
    internal sealed record NodeRow(int Id,int Parent,int Slot,int Depth,string Kind,string Operation,string TypeKind,
        string PublicApiIdentity,string InputStatus,int InputCount);
    internal sealed record TraceReport(string Status,NodeRow[] Nodes,bool OriginalIdentifiersExported,bool OriginalNumericValuesExported);
    private static bool Observed(string s)=>s is "bounded_alternatives" or "eh_conservative_observed";
    private static string Class(Code c){
        if(c.ToString().StartsWith("Ldc_",StringComparison.Ordinal))return "literal";
        if(c is Code.Ldnull or Code.Ldstr)return "literal";
        if(c.ToString().StartsWith("Ldarg",StringComparison.Ordinal))return "argument";
        if(c.ToString().StartsWith("Ldloc",StringComparison.Ordinal))return "local";
        if(c is Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda)return "field";
        if(c is Code.Call or Code.Callvirt or Code.Newobj)return "call";
        if(c.ToString().StartsWith("Conv_",StringComparison.Ordinal))return "conversion";
        if(c.ToString().StartsWith("Ldelem",StringComparison.Ordinal)||c is Code.Ldlen or Code.Newarr)return "array";
        if(c.ToString().StartsWith("Ldind",StringComparison.Ordinal)||c==Code.Ldobj)return "indirect";
        if(c is Code.Box or Code.Unbox or Code.Unbox_Any or Code.Castclass or Code.Isinst)return "type_operation";
        return "arithmetic";
    }
    // Never publish the integer value embedded in short-form literal opcodes
    // or the local/argument ordinal embedded in a load opcode.
    private static string Operation(Code c,string kind){
        if(kind=="literal")return c switch {
            Code.Ldc_R4=>"literal_single",Code.Ldc_R8=>"literal_double",Code.Ldc_I8=>"literal_int64",
            Code.Ldstr=>"literal_string",Code.Ldnull=>"literal_null",_=>"literal_int32"};
        if(kind=="argument")return c is Code.Ldarga or Code.Ldarga_S?"argument_address":"argument_load";
        if(kind=="local")return c is Code.Ldloca or Code.Ldloca_S?"local_address":"local_load";
        return c.ToString();
    }
    internal static TraceReport Inspect(MethodDefinition m,SpectrumAllocationFinite.PrivateOperand value,AssemblyDefinition core){
        const int maxNodes=48,maxDepth=5;
        var rows=new List<NodeRow>();bool truncated=false;int missing=0;var il=m.Body.Instructions;
        void Walk(SpectrumAllocationFinite.PrivateOperand v,int parent,int slot,int depth,HashSet<int> path){
            if(depth>maxDepth||rows.Count>=maxNodes){truncated=true;return;}
            if(v.TraceSites.Length==0){
                rows.Add(new(rows.Count+1,parent,slot,depth,"unknown","none","other","none","source_unresolved",0));missing++;return;
            }
            foreach(int site in v.TraceSites){
                if(rows.Count>=maxNodes){truncated=true;return;}
                int id=rows.Count+1;
                if(site<0||site>=il.Count||!SpectrumAllocationFinite.TraceInstruction(il[site].OpCode.Code)){
                    rows.Add(new(id,parent,slot,depth,"unknown","none","other","none","source_unresolved",0));missing++;continue;
                }
                var op=il[site];var code=op.OpCode.Code;string k=Class(code),type="other",api="none";
                if(op.Operand is MethodReference mr){type=SpectrumMemberNumericCallFlow.Kind(code==Code.Newobj?mr.DeclaringType:mr.ReturnType);
                    api=SpectrumMemberNumericCallFlow.PublicIdentity(mr,core);}
                else if(op.Operand is FieldReference fr)type=SpectrumMemberNumericCallFlow.Kind(fr.FieldType);
                else if(op.Operand is TypeReference tr)type=SpectrumMemberNumericCallFlow.Kind(tr);
                else if(code==Code.Ldc_R4||code==Code.Conv_R4)type="single";
                else if(code==Code.Ldc_R8||code==Code.Conv_R8||code==Code.Conv_R_Un)type="double";
                else if(code==Code.Conv_I4||code.ToString().StartsWith("Ldc_I4",StringComparison.Ordinal))type="int32";
                else if(code==Code.Ldstr)type="string";
                string operation=Operation(code,k);
                if(!path.Add(site)){
                    rows.Add(new(id,parent,slot,depth,k,operation,type,api,"cycle",0));missing++;continue;
                }
                SpectrumAllocationFinite.PrivateResult result;
                if((code is Code.Call or Code.Callvirt or Code.Newobj)&&op.Operand is MethodReference call){
                    result=SpectrumAllocationFinite.InspectCallContext(m,site,call,core);
                    if(!Observed(result.Status))result=SpectrumAllocationFinite.InspectCallContext(m,site,call,core,true);
                }else{
                    result=SpectrumAllocationFinite.InspectInputs(m,site,op,core);
                    if(!Observed(result.Status))result=SpectrumAllocationFinite.InspectInputs(m,site,op,core,true);
                }
                var inputs=result.Receiver==null?result.Operands:new[]{result.Receiver!}.Concat(result.Operands).ToArray();
                rows.Add(new(id,parent,slot,depth,k,operation,type,api,result.Status,inputs.Length));
                if(!Observed(result.Status)||k=="local"||k=="indirect")missing++;
                if(inputs.Length>16){truncated=true;path.Remove(site);continue;}
                for(int j=0;j<inputs.Length;j++)Walk(inputs[j],id,j,depth+1,path);
                path.Remove(site);
            }
        }
        Walk(value,0,0,0,new());
        return new(truncated?"bounded_truncated":missing>0?"partial_trace":"observed_trace",rows.ToArray(),false,false);
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"AuthoredCore",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("AuthoredTrace",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        var f=new FieldDefinition("AuthoredField",FieldAttributes.Public|FieldAttributes.Static,game.TypeSystem.Int32);t.Fields.Add(f);
        var m=new MethodDefinition("Write",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);t.Methods.Add(m);
        foreach(var op in new[]{Instruction.Create(OpCodes.Ldc_R4,16f),Instruction.Create(OpCodes.Ldc_R4,2f),Instruction.Create(OpCodes.Mul),
            Instruction.Create(OpCodes.Conv_I4),Instruction.Create(OpCodes.Stsfld,f),Instruction.Create(OpCodes.Ret)})m.Body.Instructions.Add(op);
        var value=SpectrumAllocationFinite.InspectStore(m,4,f,core).Operands.Single();
        var a=Inspect(m,value,core);
        if(a.Status!="observed_trace"||a.Nodes.Length!=4||a.Nodes[0].Operation!="Conv_I4"||a.Nodes[1].Operation!="Mul"||
            a.Nodes.Count(x=>x.Operation=="literal_single")!=2)throw new InvalidOperationException("member_input_trace_control");
        var u=Inspect(m,value with {TraceSites=Array.Empty<int>()},core);
        if(u.Status!="partial_trace"||u.Nodes.Single().Kind!="unknown")throw new InvalidOperationException("member_input_trace_unknown_control");
        Console.WriteLine("GT_MEMBER_INPUT_TRACE_CONTROLS_PASS");
    }
}
