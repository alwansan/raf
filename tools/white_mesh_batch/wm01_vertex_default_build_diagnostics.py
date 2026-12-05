"""Source-free WM01 retry: precise allowlisted Gradle evidence; no raw log publication."""
import argparse,json,re,unittest
from pathlib import Path
from tools.white_mesh_batch.wm01_runtime_preflight_diagnostics import verify,readlog

HOSTS={"dl.google.com":"google_maven","maven.google.com":"google_maven",
       "repo.maven.apache.org":"maven_central","repo1.maven.org":"maven_central",
       "plugins.gradle.org":"gradle_plugins","services.gradle.org":"gradle_distributions",
       "downloads.gradle.org":"gradle_distributions"}
URL=re.compile(r"https?://([a-zA-Z0-9.-]+)(?=[:/\s'\"])")
NETWORK={"read_timeout":r"Read timed out|SocketTimeoutException:\s*Read timed out",
         "connect_timeout":r"Connect timed out|Connection timed out|ConnectTimeoutException",
         "dns":r"UnknownHostException|Temporary failure in name resolution|Name or service not known",
         "tls":r"SSLHandshakeException|PKIX path building failed|certificate verify failed",
         "connection_reset":r"Connection reset|Broken pipe",
         "connection_refused":r"Connection refused",
         "http_403":r"(?:status code|HTTP(?:/\d(?:\.\d)?)?)\s*[:=]?\s*403\b",
         "http_429":r"(?:status code|HTTP(?:/\d(?:\.\d)?)?)\s*[:=]?\s*429\b",
         "http_5xx":r"(?:status code|HTTP(?:/\d(?:\.\d)?)?)\s*[:=]?\s*5\d\d\b",
         "request_failed_unspecified":r"Could not (?:GET|HEAD|POST)\b"}
REQUEST=re.compile(r"Could not (?:GET|HEAD|POST)|Could not resolve|Could not download|Could not find|Could not transfer",re.I)
COMPILER=re.compile(r"\bWm01VertexDefault\.cs\((\d{1,5}),(\d{1,5})\):\s*error\s+(CS\d{4})\b")
def precise(logs):
    known=set();unknown=False;signals=set();compiler=set();shader_error=False
    for s in logs:
        rows=s.splitlines()
        for i,line in enumerate(rows):
            if REQUEST.search(line):
                # Only classify the fixed hostname from request-failure lines;
                # never output URLs, package coordinates, or arbitrary domains.
                for m in URL.finditer(line):
                    label=HOSTS.get(m.group(1).lower())
                    if label:known.add(label)
                    else:unknown=True
                block="\n".join(rows[i:min(i+8,len(rows))])
                signals.update(k for k,v in NETWORK.items() if re.search(v,block,re.I))
            for m in COMPILER.finditer(line):
                compiler.add((int(m.group(1)),int(m.group(2)),m.group(3)))
            if re.search(r"Shader error in ['\"]WM01/VertexDefault['\"]",line,re.I):shader_error=True
    return dict(gradle_failure_repository_families=sorted(known),gradle_other_repository_seen=unknown,
                gradle_request_failure_signals=sorted(signals),vertex_default_shader_error_seen=shader_error,
                vertex_default_csharp_errors=[dict(line=l,column=c,code=k) for l,c,k in sorted(compiler)])
class Controls(unittest.TestCase):
    def test_get_not_timeout(self):
        r=precise(["Could not GET 'https://dl.google.com/dl/android/maven2/a'."])
        self.assertEqual(r["gradle_failure_repository_families"],["google_maven"])
        self.assertEqual(r["gradle_request_failure_signals"],["request_failed_unspecified"])
    def test_timeout(self):
        r=precise(["Could not GET 'https://repo.maven.apache.org/maven2/a'.\nRead timed out"])
        self.assertEqual(r["gradle_request_failure_signals"],["read_timeout","request_failed_unspecified"])
    def test_no_raw_domain(self):
        r=precise(["Could not HEAD 'https://example.invalid/secret'.\nUnknownHostException"])
        self.assertTrue(r["gradle_other_repository_seen"])
        self.assertNotIn("example.invalid",json.dumps(r));self.assertNotIn("secret",json.dumps(r))
    def test_unrelated_url(self):
        self.assertEqual(precise(["Visit https://dl.google.com/help"])["gradle_failure_repository_families"],[])
    def test_http_tls(self):
        r=precise(["Could not GET 'https://plugins.gradle.org/a'. Received status code 503\nSSLHandshakeException"])
        self.assertEqual(r["gradle_request_failure_signals"],["http_5xx","request_failed_unspecified","tls"])
    def test_authored_compiler(self):
        r=precise(["Assets/Wm01VertexDefault.cs(12,4): error CS1234: text\nShader error in 'WM01/VertexDefault': raw details"])
        self.assertEqual(r["vertex_default_csharp_errors"],[dict(line=12,column=4,code="CS1234")])
        self.assertTrue(r["vertex_default_shader_error_seen"]);self.assertNotIn("raw details",json.dumps(r))
def main():
    p=argparse.ArgumentParser();p.add_argument("--project",type=Path,required=True);p.add_argument("--private",type=Path,required=True);p.add_argument("--run-id",required=True);p.add_argument("--graphics-api",choices=("Vulkan",),default="Vulkan");p.add_argument("--probe-mode",choices=("bundle",),default="bundle");a=p.parse_args()
    out=verify(a.project,a.private,a.run_id,a.graphics_api,a.probe_mode)
    out.update(precise([readlog(a.private/"editor.log"),readlog(a.private/"editor-stdout.log")]))
    (a.private/"build-diagnostic-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_VERTEX_DEFAULT_BUILD_DIAGNOSTIC "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" else 2
if __name__=="__main__":raise SystemExit(main())
