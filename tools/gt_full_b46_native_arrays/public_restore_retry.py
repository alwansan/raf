"""Classify only the observed transient public NuGet service-index outage.

Do not change package sources, versions, authentication or verification.
Return retry eligibility for one bounded repeat of the original public build.
Never print log contents or admit unrelated compile or restore failures.
"""
import argparse
import re
import unittest
from pathlib import Path

FEED="https://nuget.samboy.dev/v3/index.json"
LIMIT=8*1024*1024
ERROR=re.compile(r"\berror\s+([A-Z]+[0-9]+):\s*([^\r\n]*)")

def retryable(text,exit_code):
    if type(text) is not str or len(text)>LIMIT or type(exit_code) is not int or exit_code!=1:
        return False
    errors=ERROR.findall(text)
    if not errors:return False
    index=gateway=0
    for code,message in errors:
        if code!="NU1301":return False
        if "Unable to load the service index for source "+FEED+"." in message:
            index+=1
        elif "Response status code does not indicate success: 502 (Bad Gateway)." in message:
            gateway+=1
        else:return False
    return index>0 and gateway>0

class Controls(unittest.TestCase):
    index=f"project.csproj : error NU1301: Unable to load the service index for source {FEED}."
    gateway="project.csproj : error NU1301: Response status code does not indicate success: 502 (Bad Gateway)."
    def test_observed(self):
        self.assertTrue(retryable(self.index+"\n"+self.gateway,1))
    def test_other_source(self):
        self.assertFalse(retryable(self.index.replace(FEED,"https://example.invalid/index.json")+"\n"+self.gateway,1))
    def test_compiler_failure(self):
        self.assertFalse(retryable(self.index+"\n"+self.gateway+"\nerror CS0246: unknown type",1))
    def test_other_status(self):
        self.assertFalse(retryable(self.index+"\n"+self.gateway.replace("502 (Bad Gateway)","401 (Unauthorized)"),1))
    def test_no_status(self):
        self.assertFalse(retryable(self.index,1))
    def test_timeout(self):
        self.assertFalse(retryable(self.index+"\n"+self.gateway,124))
    def test_success(self):
        self.assertFalse(retryable(self.index+"\n"+self.gateway,0))
    def test_unknown_error(self):
        self.assertFalse(retryable(self.index+"\n"+self.gateway+"\nerror NU1101: missing package",1))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",type=Path,required=True)
    p.add_argument("--exit-code",type=int,required=True)
    a=p.parse_args()
    try:
        ok=(a.log.is_file() and not a.log.is_symlink() and a.log.stat().st_size<=LIMIT
            and retryable(a.log.read_text(encoding="utf8",errors="replace"),a.exit_code))
    except OSError:ok=False
    print("GT_PUBLIC_RESTORE_RETRY_ELIGIBLE="+str(bool(ok)).lower())
    return 0 if ok else 2

if __name__=="__main__":raise SystemExit(main())
