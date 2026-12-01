using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT {
    // Isolated experiment only. No shader edit, private selector, or fallback.
    public sealed class Rank2BundleCompilerFilter : IPreprocessShaders {
        [Serializable] public sealed class FilterVariant { public string[] sourceKeywords, engineKeywords; }
        [Serializable] public sealed class FilterPass { public string passType; public FilterVariant[] variants; }
        [Serializable] public sealed class SafeRow {
            public int passIndex,inputCount,keptCount,rejectedCount,distinctRoutes;
            public string stage;
        }
        sealed class Tally {
            public int input,kept,rejected;
            public HashSet<int> routes = new HashSet<int>();
        }
        static readonly PassType[] Modes = { PassType.ForwardBase, PassType.ForwardAdd, PassType.Deferred, PassType.ShadowCaster };
        static readonly int[] Counts = {8,13,8,4};
        static readonly object Gate = new object();
        static Shader target;
        static Dictionary<string,int>[] allowed;
        static Dictionary<string,Tally> tallies = new Dictionary<string,Tally>();
        public int callbackOrder { get { return Int32.MaxValue; } }
        static void Need(bool ok,string label) { if(!ok) throw new InvalidOperationException(label); }
        static string Key(IEnumerable<string> names) {
            Need(names != null,"FilterKeywordArray");
            var a=names.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
            Need(a.All(x=>!String.IsNullOrEmpty(x) && x.All(c=>Char.IsLetterOrDigit(c)||c=='_'))
                && a.Distinct(StringComparer.Ordinal).Count()==a.Length,"FilterKeywordShape");
            return String.Join(" ",a);
        }
        public static void Begin(Shader shader,FilterPass[] passes) {
            lock(Gate) {
                Need(target==null && shader!=null && passes!=null && passes.Length==4,"FilterPassPopulation");
                var map=new Dictionary<string,int>[4];
                for(int i=0;i<4;i++) {
                    var p=passes[i];
                    Need(p!=null && p.passType==Modes[i].ToString() && p.variants!=null &&
                        p.variants.Length==Counts[i],"FilterPassIdentity");
                    map[i]=new Dictionary<string,int>(StringComparer.Ordinal);
                    for(int j=0;j<p.variants.Length;j++) {
                        var v=p.variants[j];
                        Need(v!=null && v.sourceKeywords!=null && v.engineKeywords!=null &&
                            v.engineKeywords.All(k=>v.sourceKeywords.Contains(k)),"FilterSourceMapping");
                        foreach(var key in new[]{Key(v.sourceKeywords),Key(v.engineKeywords)}) {
                            int old;
                            Need(!map[i].TryGetValue(key,out old)||old==j,"FilterAliasCollision");
                            map[i][key]=j;
                        }
                    }
                }
                allowed=map;tallies.Clear();target=shader;
            }
        }
        public void OnProcessShader(Shader shader, ShaderSnippetData snippet, IList<ShaderCompilerData> data) {
            lock(Gate) {
                if(target==null || shader!=target) return;
                int p=Array.IndexOf(Modes,snippet.passType);
                string s=snippet.shaderType.ToString();
                Need(p>=0 && (s=="Vertex"||s=="Fragment"),"FilterUnexpectedSnippet");
                string label=p.ToString()+":"+s;
                Tally t;
                if(!tallies.TryGetValue(label,out t)){t=new Tally();tallies[label]=t;}
                for(int j=data.Count-1;j>=0;j--) {
                    var d=data[j];
                    Need(d.shaderCompilerPlatform.ToString()=="Vulkan","FilterUnexpectedPlatform");
                    string key=Key(d.shaderKeywordSet.GetShaderKeywords().Select(k=>k.name));
                    t.input++;
                    int index;
                    if(allowed[p].TryGetValue(key,out index)){t.kept++;t.routes.Add(index);}
                    else {t.rejected++;data.RemoveAt(j);}
                }
            }
        }
        public static SafeRow[] End() {
            lock(Gate) {
                target=null;allowed=null;
                var rows=tallies.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>{
                    var k=x.Key.Split(':');var t=x.Value;
                    return new SafeRow {passIndex=Int32.Parse(k[0]),stage=k[1],inputCount=t.input,
                        keptCount=t.kept,rejectedCount=t.rejected,distinctRoutes=t.routes.Count};
                }).ToArray();
                tallies.Clear();return rows;
            }
        }
    }
}
