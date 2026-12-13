// Diagnostic-only exact variant filter. Never installed outside the isolated probe.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
 public sealed class P05EleventhExactStrip : IPreprocessShaders {
  [Serializable] sealed class Config {
   public string shaderName,shaderSha256,requestSha256;
   public string[] universe;
   public int[] expected,excluded;
  }
  [Serializable] sealed class Event {
   public string configSha256,stage;
   public int before,after,removed9,removed11,unknownKept,expectedKept,otherKept;
  }
  public int callbackOrder {get{return int.MaxValue;}}
  static void Need(bool ok){if(!ok)throw new InvalidOperationException("GT_RANK11_EXACT_STRIP_SCOPE");}
  static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
  static int Mask(string[] enabled,string[] universe) {
   int m=0;var seen=new HashSet<string>(StringComparer.Ordinal);
   foreach(var k in enabled){int i=Array.IndexOf(universe,k);if(i<0||!seen.Add(k))return -1;m|=1<<i;}
   return m;
  }
  public void OnProcessShader(Shader shader,ShaderSnippetData snippet,IList<ShaderCompilerData> data) {
   string root=Directory.GetParent(Application.dataPath).FullName;
   string configPath=Path.Combine(root,"GTRank11ExactStrip.json");
   if(!File.Exists(configPath))return;
   byte[] raw=File.ReadAllBytes(configPath);Need(raw.Length>0&&raw.Length<8192);
   var c=JsonUtility.FromJson<Config>(System.Text.Encoding.UTF8.GetString(raw));
   Need(c!=null&&!string.IsNullOrEmpty(c.shaderName));
   if(shader.name!=c.shaderName||snippet.passType!=PassType.ForwardBase)return;
   string path=AssetDatabase.GetAssetPath(shader);
   Need(string.IsNullOrEmpty(path)||path=="Assets/GTNative0.shader");
   Need(c.universe!=null&&c.universe.Length==4&&c.universe.SequenceEqual(c.universe.Distinct().OrderBy(k=>k,StringComparer.Ordinal))&&c.expected.SequenceEqual(new[]{1,3,5,7,13,15})&&c.excluded.SequenceEqual(new[]{9,11}));
   Need(Hash(File.ReadAllBytes(Path.Combine(root,"Assets/GTNative0.shader")))==c.shaderSha256&&Hash(File.ReadAllBytes(Path.Combine(root,"GTNativeRequests.json")))==c.requestSha256);
   Need(Mask(new[]{c.universe[0],c.universe[3]},c.universe)==9&&Mask(new[]{c.universe[0],c.universe[1],c.universe[3]},c.universe)==11&&Mask(new[]{"GT_UNKNOWN"},c.universe)==-1);
   string stage=snippet.shaderType.ToString();if(stage!="Vertex"&&stage!="Fragment")return;
   var e=new Event{configSha256=Hash(raw),stage=stage};
   Need(data.Count<=4096);
   for(int i=data.Count-1;i>=0;i--){
    if(data[i].shaderCompilerPlatform!=ShaderCompilerPlatform.Vulkan)continue;
    e.before++;
    int m=Mask(data[i].shaderKeywordSet.GetShaderKeywords().Select(k=>k.name).ToArray(),c.universe);
    if(m==9||m==11){if(m==9)e.removed9++;else e.removed11++;data.RemoveAt(i);continue;}
    if(m<0)e.unknownKept++;else if(Array.IndexOf(c.expected,m)>=0)e.expectedKept++;else e.otherKept++;
    e.after++;
   }
   Need(e.before==e.after+e.removed9+e.removed11&&e.after==e.unknownKept+e.expectedKept+e.otherKept);
   if(e.before>0){string output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);File.AppendAllText(Path.Combine(output,"gt-rank11-exact-strip-events.jsonl"),JsonUtility.ToJson(e)+"\n");}
  }
 }
}
