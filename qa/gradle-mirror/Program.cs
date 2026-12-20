using System;
using System.IO;
using RaftAndroid.Editor;

namespace UnityEditor.Android {
    public interface IPostGenerateGradleAndroidProject {
        int callbackOrder { get; }
        void OnPostGenerateGradleAndroidProject(string path);
    }
}
namespace UnityEngine {
    public static class Debug { public static void Log(string text) { Console.WriteLine(text); } }
}

class Program
{
    static void Check(bool ok) { if (!ok) throw new Exception("Gradle policy mismatch"); }
    static void Main() {
        var root = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString())).FullName;
        try {
            string lib = Directory.CreateDirectory(Path.Combine(root,"unityLibrary")).FullName;
            string file = Path.Combine(root,"build.gradle");
            string settings = Path.Combine(root,"settings.gradle");
            var policy = new AndroidGradleMirror();
            string original = "buildscript {\n    repositories {\n        google()\n        mavenCentral()\n    }\n}\n";
            string block = "pluginManagement {\r\n  repositories {\r\n    gradlePluginPortal()\r\n    mavenCentral()\r\n  }\r\n}\r\n";
            string comment = "// mavenCentral()\r\n";
            File.WriteAllText(file,original+original);
            File.WriteAllText(settings,comment+block);
            Environment.SetEnvironmentVariable("GITHUB_REPOSITORY",null);
            Environment.SetEnvironmentVariable("GITHUB_REF",null);
            policy.OnPostGenerateGradleAndroidProject(lib);
            Check(File.ReadAllText(file)==original+original);
            Environment.SetEnvironmentVariable("GITHUB_REPOSITORY","alwansan/raf");
            Environment.SetEnvironmentVariable("GITHUB_REF","refs/heads/other");
            policy.OnPostGenerateGradleAndroidProject(lib);
            Check(File.ReadAllText(file)==original+original);
            Environment.SetEnvironmentVariable("GITHUB_REF","refs/heads/feature/android-native-port");
            policy.OnPostGenerateGradleAndroidProject(root);
            Check(File.ReadAllText(settings)==comment+block);
            for (int n=0;n<2;n++) {
                policy.OnPostGenerateGradleAndroidProject(lib);
                Check(File.ReadAllText(file)==(original+original).Replace("mavenCentral()",AndroidGradleMirror.Mirror+"\n        mavenCentral()"));
                Check(File.ReadAllText(settings)==comment+block.Replace("gradlePluginPortal()",AndroidGradleMirror.Mirror+"\r\n    gradlePluginPortal()"));
            }
            Console.WriteLine("RAFT_GRADLE_POLICY_PASS blocks=3 idempotent=true local_unchanged=true");
        } finally { Directory.Delete(root,true); }
    }
}
