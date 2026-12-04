"""Guarded private A/B export of the original script cohort.

Only the public AssetRipper checkout is patched. The production export and
original script pointers are not modified. Alternate files are private scratch.
"""
import argparse
from pathlib import Path
from scripts.gt_zip2_payloads import safe

ANCHOR="\t\tDecompileWholeProject(decompiler, assembly, outputFolder);"
EXTRA="""\t\t// GT private A/B trial: the regular export remains the baseline.
\t\tstring? trialRoot = System.Environment.GetEnvironmentVariable("GT_QUALIFIED_TRIAL_ROOT");
\t\tstring trialAssembly = assembly.Name!;
\t\tif (!FullyQualifiedTypeNames && !string.IsNullOrEmpty(trialRoot) &&
\t\t\t(trialAssembly == "Assembly-CSharp" || trialAssembly == "Assembly-CSharp-firstpass"))
\t\t{
\t\t\tstring trialOutput = System.IO.Path.Combine(trialRoot, trialAssembly);
\t\t\ttry
\t\t\t{
\t\t\t\tif (System.IO.Directory.Exists(trialOutput)) throw new System.InvalidOperationException();
\t\t\t\tSystem.IO.Directory.CreateDirectory(trialOutput);
\t\t\t\tDecompilerSettings trialSettings = new();
\t\t\t\ttrialSettings.SetLanguageVersion(LanguageVersion);
\t\t\t\ttrialSettings.AlwaysShowEnumMemberValues = true;
\t\t\t\ttrialSettings.ShowXmlDocumentation = true;
\t\t\t\ttrialSettings.UseSdkStyleProjectFormat = false;
\t\t\t\ttrialSettings.UseNestedDirectoriesForNamespaces = true;
\t\t\t\ttrialSettings.AlwaysUseGlobal = true;
\t\t\t\ttrialSettings.UsingDeclarations = false;
\t\t\t\tCustomWholeProjectDecompiler trial = new(trialSettings, assemblyResolver, fileSystem);
\t\t\t\ttrial.DecompileProject(assemblyResolver.Resolve(assembly), trialOutput, TextWriter.Null);
\t\t\t\tSystem.IO.File.WriteAllText(System.IO.Path.Combine(trialOutput, ".gt-trial-complete"), "complete");
\t\t\t}
\t\t\tcatch (System.Exception)
\t\t\t{
\t\t\t\t// No private exception text or alternate output is published.
\t\t\t}
\t\t}
"""
def patch(text):
    if text.count(ANCHOR)!=1 or "GT_QUALIFIED_TRIAL_ROOT" in text:
        raise ValueError("qualified_trial_anchor")
    return text.replace(ANCHOR,ANCHOR+"\n"+EXTRA)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tool-source",type=Path,required=True)
    a=p.parse_args()
    target=a.tool_source/"Source/AssetRipper.Export.UnityProjects/Scripts/ScriptDecompiler.cs"
    safe(target)
    raw=target.read_bytes()
    bom=raw.startswith(b"\xef\xbb\xbf")
    updated=patch(raw.decode("utf-8-sig"))
    target.write_bytes(updated.encode("utf-8-sig" if bom else "utf-8"))
    print("GT_QUALIFIED_TRIAL_PUBLIC_EXPORTER_PATCHED")
if __name__=="__main__":main()
