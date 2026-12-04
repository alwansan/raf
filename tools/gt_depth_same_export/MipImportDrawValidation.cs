// No original input enters Assets before the unchanged private-editor guard.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class MipImportValidation
{
    const string ExpectedHash = "0a7e11f750cac17ecc25cb7179c0a29850d6fb91fa983618f12e6bd8782ed1ea";
    const string ExpectedName = "UltimateWater/Depth/Depth Copy";
    const string Relative = "Assets/GTDepth.shader";
    [Serializable] sealed class Result
    {
        public string runId, unityVersion, phase;
        public bool guardVerified, sourcePairAdmitted, sourcePairUnchanged, importedGuidMatches,
            importedShaderIdentityMatches, existingTopologyGatePassed, importedBytesUnchanged,
            privateTargetRemoved, gamePlayerBuilt, deviceTested, allPassesRendered;
        public int serializedSubshaderCount, firstPassCount, secondPassCount, compilerErrors;
    }
    static void Need(bool ok) { if (!ok) throw new InvalidOperationException("GT_Depth_gate"); }
    static string Hash(string file)
    {
        var info = new FileInfo(file);
        Need(info.Exists && info.Length > 0 && info.Length <= 16 * 1024 * 1024);
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(file))).Replace("-", "").ToLowerInvariant();
    }
    static string Argument(string key)
    {
        string[] args = Environment.GetCommandLineArgs();
        int[] matches = Enumerable.Range(0,args.Length).Where(i => args[i] == key).ToArray();
        Need(matches.Length == 1 && matches[0] + 1 < args.Length);
        return args[matches[0]+1];
    }
    public static void Run()
    {
        const string priv = "/github/workspace/gt-mip-import-private";
        var r = new Result { unityVersion = Application.unityVersion, phase = "guard" };
        string input = Path.Combine(priv,"input.shader"), inputMeta = input+".meta";
        string target = Path.Combine(Application.dataPath,"GTDepth.shader"), meta = target+".meta";
        string inputSha = null, metaSha = null;
        bool created = false, completed = false;
        try
        {
            r.runId = Argument("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$"));
            Need(Argument("-gtMipPrivate") == priv && r.unityVersion == "2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified = true;
            r.phase = "admission";
            Need(!File.Exists(target) && !File.Exists(meta) &&
                 !Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Any());
            inputSha = Hash(input); metaSha = Hash(inputMeta);
            Need(inputSha == ExpectedHash);
            string[] fields = File.ReadAllLines(inputMeta).Where(s => s.StartsWith("guid:",StringComparison.Ordinal)).ToArray();
            Need(fields.Length==1);
            string guid = fields[0].Substring(5).Trim().ToLowerInvariant();
            Need(Regex.IsMatch(guid,@"^[0-9a-f]{32}$") && guid != new string('0',32) &&
                 string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid)));
            r.sourcePairAdmitted = true;
            r.phase = "import";
            AssetDatabase.DisallowAutoRefresh();
            try
            {
                File.Copy(input,target,false); created=true;
                File.Copy(inputMeta,meta,false);
            }
            finally { AssetDatabase.AllowAutoRefresh(); }
            AssetDatabase.ImportAsset(Relative,ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            Shader shader = AssetDatabase.LoadAssetAtPath<Shader>(Relative);
            Need(shader != null);
            r.importedGuidMatches = AssetDatabase.AssetPathToGUID(Relative)==guid &&
                AssetDatabase.GUIDToAssetPath(guid)==Relative;
            r.importedShaderIdentityMatches = shader.name==ExpectedName;
            Need(r.importedGuidMatches && r.importedShaderIdentityMatches);
            r.phase = "topology";
            ShaderData data = ShaderUtil.GetShaderData(shader);
            Need(data != null);
            r.serializedSubshaderCount = data.SerializedSubshaderCount;
            Need(r.serializedSubshaderCount==2);
            r.firstPassCount = data.GetSerializedSubshader(0).PassCount;
            r.secondPassCount = data.GetSerializedSubshader(1).PassCount;
            r.compilerErrors = ShaderUtil.GetShaderMessages(shader).Count(m => m.severity.ToString()=="Error");
            RaftAndroid.Editor.GTOriginalWaterPassImportProbe.RequireOriginalDepthTopology();
            r.existingTopologyGatePassed = true;
            Need(r.firstPassCount==6 && r.secondPassCount==3 && r.compilerErrors==0 && !ShaderUtil.ShaderHasError(shader));
            r.phase = "explicit_draw";
            GTDepthDrawProbe.Run(shader,priv,r.runId);
            r.importedBytesUnchanged = Hash(target)==inputSha && Hash(meta)==metaSha;
            Need(r.importedBytesUnchanged);
            completed = true;
        }
        catch (Exception) { /* Fixed phase only; never log asset data or exception. */ }
        finally
        {
            try
            {
                if (created)
                {
                    AssetDatabase.DisallowAutoRefresh();
                    try { File.Delete(target); File.Delete(meta); }
                    finally { AssetDatabase.AllowAutoRefresh(); }
                    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.privateTargetRemoved = !File.Exists(target) && !File.Exists(meta) &&
                    !Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Any();
                r.sourcePairUnchanged = inputSha != null && Hash(input)==inputSha && Hash(inputMeta)==metaSha;
                if (completed && r.privateTargetRemoved && r.sourcePairUnchanged) r.phase="complete";
                else if (completed) r.phase="cleanup";
            }
            catch (Exception) { r.phase="cleanup"; }
            try { File.WriteAllText(Path.Combine(priv,"result.json"),JsonUtility.ToJson(r,true)); }
            finally { EditorApplication.Exit(r.phase=="complete"?0:1); }
        }
    }
}
