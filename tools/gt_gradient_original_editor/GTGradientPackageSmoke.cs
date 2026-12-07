// Source-free compile-only entry point. No original game code or asset.
using System;
using System.IO;
public static class GTGradientPackageSmoke {
    static string Arg(string name) {
        var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);
        if(i<0||i+1>=a.Length)throw new InvalidOperationException("GT package smoke argument");
        return a[i+1];
    }
    public static void Run() {
        int exit=1;
        try {
            string dir=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");
            if(File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()!=run||global::UnityEngine.Application.unityVersion!="2021.3.45f2")throw new InvalidOperationException("GT package smoke guard");
            // The unchanged GradientOriginalImportValidation type is compiled in the same authored assembly.
            if(typeof(GradientOriginalImportValidation).Assembly!=typeof(GTGradientPackageSmoke).Assembly)throw new InvalidOperationException("GT probe assembly");
            File.WriteAllLines(Path.Combine(dir,"package-smoke-result.txt"),new[]{run,global::UnityEngine.Application.unityVersion});exit=0;
        } finally {global::UnityEditor.EditorApplication.Exit(exit);}
    }
}
