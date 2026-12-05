"""Bounded allowlisted Gradle dependency failure census; never emit raw logs."""
import argparse
import json
import re
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from tools.white_mesh_batch.wm01_runtime_preflight_diagnostics import readlog

HOSTS={
    "dl.google.com":"google_maven", "maven.google.com":"google_maven",
    "repo.maven.apache.org":"maven_central","repo1.maven.org":"maven_central",
    "plugins.gradle.org":"gradle_plugin_portal","plugins-artifacts.gradle.org":"gradle_plugin_artifacts",
    "services.gradle.org":"gradle_distribution","downloads.gradle.org":"gradle_distribution",
    "jcenter.bintray.com":"jcenter",
}
ERRORS={
    "read_timeout":r"\bRead timed out\b",
    "connect_timeout":r"\b(?:Connect|Connection) timed out\b|\bconnect timed out\b",
    "dns_failure":r"\bUnknownHostException\b|Name or service not known|Temporary failure in name resolution",
    "tls_failure":r"SSLHandshakeException|PKIX path building failed|certificate verify failed|unable to find valid certification path",
    "connection_reset":r"Connection reset|Remote host terminated the handshake",
    "connection_refused":r"Connection refused",
    "http_request_failed":r"Could not (?:GET|HEAD|PUT|POST|download|get resource)",
    "dependency_resolution":r"Could not resolve all (?:files|dependencies|artifacts)|Could not resolve [A-Za-z0-9_.-]+:",
    "repository_auth":r"(?:status code|HTTP(?:/[0-9.]+)?)\s+(?:401|403)\b",
    "not_found":r"(?:status code|HTTP(?:/[0-9.]+)?)\s+404\b",
    "rate_limit":r"(?:status code|HTTP(?:/[0-9.]+)?)\s+429\b",
    "remote_5xx":r"(?:status code|HTTP(?:/[0-9.]+)?)\s+5\d\d\b",
}
URL=re.compile(r"https?://[^\s<>'\"()]+",re.I)
GROUPS={
    "android_gradle_plugin":r"\bcom\.android\.tools\.build:",
    "android_tools":r"\bcom\.android\.tools(?:\.[A-Za-z0-9_.-]+)?:",
    "androidx":r"\bandroidx\.[A-Za-z0-9_.-]+:",
    "kotlin":r"\borg\.jetbrains\.kotlin(?:\.[A-Za-z0-9_.-]+)?:",
    "google_services":r"\bcom\.google\.(?:android\.gms|firebase|gms)(?:\.[A-Za-z0-9_.-]+)?:",
    "gradle":r"\borg\.gradle(?:\.[A-Za-z0-9_.-]+)?:",
}
CONTEXT=re.compile("|".join("(?:"+v+")" for v in ERRORS.values()),re.I)

def classify(logs):
    # Retain only classes, never URLs, userinfo, coordinates, or free text.
    counts=Counter();hosts=Counter();groups=Counter();pairs=Counter()
    for log in logs:
        lines=log.splitlines()
        for i,line in enumerate(lines):
            classes={k for k,v in ERRORS.items() if re.search(v,line,re.I)}
            if not classes:continue
            counts.update(classes)
            # Nearby dependency messages can associate an error with a repository;
            # this is a context association, not proof of the causal request.
            context="\n".join(lines[max(0,i-3):min(len(lines),i+4)])
            labels=set()
            for m in URL.finditer(context):
                try:
                    host=urlsplit(m.group(0)).hostname
                except ValueError:
                    host=None
                if host:labels.add(HOSTS.get(host.lower(),"other"))
            hosts.update(labels)
            groups.update(k for k,v in GROUPS.items() if re.search(v,context,re.I))
            pairs.update((h,e) for h in labels for e in classes)
    return dict(error_context_lines=dict(sorted(counts.items())),repository_context_lines=dict(sorted(hosts.items())),
                dependency_group_context_lines=dict(sorted(groups.items())),
                repository_error_context_lines=[dict(repository=h,error=e,lines=n) for (h,e),n in sorted(pairs.items())],
                causal_attribution=False)

class Controls(unittest.TestCase):
    def test_google_timeout(self):
        q=classify(["Could not resolve com.android.tools.build:gradle:7.1.2\nCould not GET 'https://dl.google.com/dl/android/maven2/x?secret=abc'\nRead timed out"])
        self.assertIn("google_maven",q["repository_context_lines"])
        self.assertIn("read_timeout",q["error_context_lines"])
        self.assertIn("android_gradle_plugin",q["dependency_group_context_lines"])
        self.assertNotIn("secret",json.dumps(q))
        self.assertNotIn("7.1.2",json.dumps(q))
    def test_unknown_no_leak(self):
        q=classify(["Could not HEAD https://user:password@private.example/a\nUnknownHostException"])
        self.assertIn("other",q["repository_context_lines"])
        self.assertIn("dns_failure",q["error_context_lines"])
        self.assertNotIn("private.example",json.dumps(q))
        self.assertNotIn("password",json.dumps(q))
    def test_non_error(self):
        self.assertEqual(classify(["repository https://repo.maven.apache.org/maven2/"])["repository_context_lines"],{})
    def test_status(self):
        q=classify(["Could not GET https://plugins.gradle.org/m2/x\nReceived status code 429"])
        self.assertIn("rate_limit",q["error_context_lines"])
        self.assertIn("gradle_plugin_portal",q["repository_context_lines"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--private",type=Path,required=True)
    p.add_argument("--run-id",required=True)
    a=p.parse_args()
    q=dict(run_id=a.run_id,**classify([readlog(a.private/"editor.log"),readlog(a.private/"editor-stdout.log")]))
    (a.private/"gradle-network-safe.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    print("WM01_GRADLE_NETWORK_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
