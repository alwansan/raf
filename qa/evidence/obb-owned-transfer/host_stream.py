#!/usr/bin/env python3
"""One local authored stream, never reads a host file or serves an external interface."""
import hashlib
import http.server
import json
import re
import sys
import time
from pathlib import Path

SIZE=2328136268
HASH="0fcde8eade9de4ce291e7b40951f3b79724fa5fe3b9413b49c34118776f9b150"
BLOCK=bytes(range(256))*4096

def chunks(size):
    for _ in range(size//len(BLOCK)):
        yield BLOCK
    if size%len(BLOCK):
        yield BLOCK[:size%len(BLOCK)]

def serve(run, ready, receipt, size=SIZE, port=38301):
    assert re.fullmatch(r"[0-9]+-[0-9]+",run)
    sent=False
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def setup(self):
            self.request.settimeout(15)
            super().setup()
        def do_GET(self):
            nonlocal sent
            if self.path!="/fixture/"+run or sent:
                self.send_error(404);return
            self.send_response(200)
            self.send_header("Content-Type","application/octet-stream")
            self.send_header("Content-Length",str(size))
            self.end_headers()
            count=0;digest=hashlib.sha256()
            for block in chunks(size):
                self.wfile.write(block);count+=len(block);digest.update(block)
            self.wfile.flush()
            h=digest.hexdigest()
            assert count==size and (size!=SIZE or h==HASH)
            receipt.write_text(json.dumps(dict(run_id=run,bytes_sent=count,sha256=h,complete=True),sort_keys=True)+"\n")
            sent=True
    with http.server.HTTPServer(("127.0.0.1",port),Handler) as httpd:
        httpd.timeout=1
        ready.write_text("READY\n")
        deadline=time.monotonic()+300
        while not sent and time.monotonic()<deadline:
            httpd.handle_request()
    return 0 if sent else 1

if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("run ready receipt")
    raise SystemExit(serve(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])))
