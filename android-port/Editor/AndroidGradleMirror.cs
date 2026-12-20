using System;
using System.IO;
using System.Text.RegularExpressions;

namespace RaftAndroid.Editor
{
    // Same Maven Central mirror used by the Android candle fixture (50597215867).
    // Scoped to generated Android projects on GitHub Actions.
    public sealed class AndroidGradleMirror : UnityEditor.Android.IPostGenerateGradleAndroidProject
    {
        public int callbackOrder { get { return 100; } }
        internal const string Mirror = "maven { url 'https://maven-central.storage-download.googleapis.com/maven2/' }";

        public void OnPostGenerateGradleAndroidProject(string path)
        {
            if (Environment.GetEnvironmentVariable("GITHUB_REPOSITORY") != "alwansan/raf" ||
                Environment.GetEnvironmentVariable("GITHUB_REF") != "refs/heads/feature/android-native-port")
                return;
            var library = new DirectoryInfo(path);
            if (library.Name != "unityLibrary" || library.Parent == null) return;
            int changed = 0;
            foreach (var name in new[] { "build.gradle", "settings.gradle" })
            {
                var file = Path.Combine(library.Parent.FullName, name);
                if (!File.Exists(file)) continue;
                string source = File.ReadAllText(file);
                string newline = source.Contains("\r\n") ? "\r\n" : "\n";
                // One insertion per repositories block. Match standalone calls
                // only and keep the original fallback endpoints in order.
                string updated = Regex.Replace(source, @"(?m)^([ \t]*)(?:mavenCentral|gradlePluginPortal)\([ \t]*\)[ \t]*\r?$",
                    m => {
                        int start = source.LastIndexOf("repositories", m.Index, StringComparison.Ordinal);
                        if (start < 0) return m.Value;
                        string prior = source.Substring(start, m.Index - start);
                        if (prior.Contains(Mirror) || Regex.IsMatch(prior, @"(?m)^[ \t]*(?:mavenCentral|gradlePluginPortal)\("))
                            return m.Value;
                        changed++;
                        return m.Groups[1].Value + Mirror + newline + m.Value;
                    });
                if (updated != source) File.WriteAllText(file,updated);
            }
            UnityEngine.Debug.Log("RAFT_GRADLE_MIRROR insertions=" + changed);
        }
    }
}
