// Preserve the exact terminal IL instruction for the already bounded category census.
// No extra path admission or runtime interpretation.
using System;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static partial class ArgumentProducers
{
    private static Instruction? LocalTerminal(MethodDefinition m,Instruction load,HashSet<Instruction> leaders,ref int budget,int chain)
    {
        if(chain>=LocalLimit)return null;
        int local=LocalIndex(load,false);
        if(local<0||local>=m.Body.Variables.Count||AddressExposed(m,local))return null;
        var cursor=load;
        while(budget>0&&!leaders.Contains(cursor)&&cursor.Previous is Instruction p)
        {
            budget--;
            if(LocalIndex(p,true)==local)
            {
                var producer=Find(p,leaders,ref budget);
                if(producer is null)return null;
                int k=Kind(producer);
                return k==8?LocalTerminal(m,producer,leaders,ref budget,chain+1):k==0?null:producer;
            }
            cursor=p;
        }
        return null;
    }
    private static Instruction ExactTerminal(MethodDefinition m,Instruction producer,int k,HashSet<Instruction> leaders,ref int budget)
    {
        var p=Kind(producer)==8?LocalTerminal(m,producer,leaders,ref budget,0):producer;
        if(p is null||Kind(p)!=k||k is not (5 or 6))throw new InvalidOperationException("reference_terminal_replay");
        return p;
    }
    internal static void ObserveTerminal(MethodDefinition m,Instruction sink,Result result,Action<Instruction,int> observe)
    {
        if(result.Terminal is not (5 or 6))return;
        var leaders=Leaders(m);int budget=ScanLimit;
        var producer=Find(sink,leaders,ref budget);
        if(producer is null)throw new InvalidOperationException("reference_direct_replay");
        observe(ExactTerminal(m,producer,result.Terminal,leaders,ref budget),result.Terminal);
    }
}
