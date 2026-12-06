"""Instrument copies of the pinned, previously successful scanner. Never edit source files."""
import argparse
from pathlib import Path

def replace(path,old,new):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=1:raise SystemExit("GT_REFERENCE_INSTRUMENTATION_ANCHOR_INCONCLUSIVE")
    path.write_text(s.replace(old,new),encoding="utf-8")

def main():
    p=argparse.ArgumentParser();p.add_argument("build",type=Path);a=p.parse_args()
    root=a.build
    prog=root/"Program.cs";cfg=root/"CfgProducers.cs";stack=root/"StackProducers.cs"
    replace(prog,"internal static class Program","internal static partial class Program")
    replace(prog,"var graph=new Dictionary<string,ScopeProvider>(StringComparer.Ordinal);","var graph=new Dictionary<string,ScopeProvider>(StringComparer.Ordinal);\n        var providerPaths=new Dictionary<string,string>(StringComparer.Ordinal);")
    replace(prog,"Need(graph.TryAdd(a.Name.FullName,IndexScopeProvider(a.MainModule)));","Need(graph.TryAdd(a.Name.FullName,IndexScopeProvider(a.MainModule)));\n            Need(providerPaths.TryAdd(a.Name.FullName,path));")
    replace(prog,"int methods=0,bodies=0;long instructions=0;","int methods=0,bodies=0;long instructions=0;\n        var provenance=new ReferenceCensus(gameReader);")
    replace(prog,"var refined=ArgumentProducers.AnalyzeStack(method,i,p);var c=refined.Prior;cfgOutcomes[row][c.Outcome]++;",
        "ArgumentProducers.ObserveTerminal(method,i,p,(origin,kind)=>provenance.Add(row,0,origin,kind));\n                                    var refined=ArgumentProducers.AnalyzeStack(method,i,p,(origin,kind)=>provenance.Add(row,1,origin,kind),(origin,kind)=>provenance.Add(row,2,origin,kind));var c=refined.Prior;cfgOutcomes[row][c.Outcome]++;")
    replace(prog,'return new {status="OBSERVED_STATIC_MANAGED_LIGHT_STACK_PRODUCER_PARTITION",providers_read=providers,game_assemblies_scanned=1,',
        'provenance.Finish(providerPaths);\n        return new {status="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION",providers_read=providers,game_assemblies_scanned=1,')
    replace(prog,"stack_unknown_store_outcome_partition=stackOutcome,stack_origin_category_counts=stackCategory,stack_visited_state_counts=stackStates,",
        "stack_unknown_store_outcome_partition=stackOutcome,stack_origin_category_counts=stackCategory,stack_visited_state_counts=stackStates,\n            reference_instruction_counts=provenance.Counts,reference_raw_token_partition=provenance.Tokens,reference_provenance_partition=provenance.Outcomes,\n            reference_distinct_raw_tokens=provenance.DistinctTokens,reference_distinct_exact_definitions=provenance.DistinctDefinitions,")
    replace(prog,"ArgumentProducers.StackSelftest();return 0;","ArgumentProducers.StackSelftest();ReferenceSelftest();return 0;")
    replace(cfg,"Action<Instruction>? unknown=null)","Action<Instruction>? unknown=null,Action<Instruction,int>? observe=null)")
    replace(cfg,"if(k==8&&producer is not null)k=TraceLocal(m,producer,leaders,ref budget,0).terminal;",
        "int referenceBudget=budget;\n            if(k==8&&producer is not null)k=TraceLocal(m,producer,leaders,ref budget,0).terminal;\n            if(observe is not null&&k is 5 or 6)\n            {\n                if(producer is null)throw new InvalidOperationException(\"reference_store_replay\");\n                observe(ExactTerminal(m,producer,k,leaders,ref referenceBudget),k);\n            }")
    replace(stack,"TraceStack(MethodDefinition m,Instruction store)","TraceStack(MethodDefinition m,Instruction store,Action<Instruction,int>? observe=null)")
    replace(stack,"// Partial categories remain diagnostic even when a path is unsupported.",
        "// Emit references only for completed structural traces, never partial paths.\n        if(observe is not null&&outcome is 2 or 3)\n            foreach(var kv in origins)\n                if(kv.Value is 5 or 6)\n                {int budget=ScanLimit;observe(ExactTerminal(m,ins[kv.Key],kv.Value,leaders,ref budget),kv.Value);}\n        // Partial categories remain diagnostic even when a path is unsupported.")
    replace(stack,"AnalyzeStack(MethodDefinition m,Instruction sink,Result prior)","AnalyzeStack(MethodDefinition m,Instruction sink,Result prior,Action<Instruction,int>? cfgObserver=null,Action<Instruction,int>? stackObserver=null)")
    replace(stack,"var cfg=CfgLocal(m,load,i=>unknown.Add(TraceStack(m,i)));","var cfg=CfgLocal(m,load,i=>unknown.Add(TraceStack(m,i,stackObserver)),cfgObserver);")
    print("GT_REFERENCE_INSTRUMENTATION_EXACT_ANCHORS_PASS")
if __name__=="__main__":main()
