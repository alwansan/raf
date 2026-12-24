"""Job-local, digest-checked SMOL-V source staging for private Android builds."""
import hashlib
import http.client
import os
from pathlib import Path
import tempfile
import time
import sys
from urllib import request, error

REV = "6303e979b59153ee7007fd14e06d3fed8687b64c"
BASE = "https://raw.githubusercontent.com/aras-p/smol-v/" + REV + "/source/"
PINS = {
    "smolv.cpp": "9943033373b9d0f8d411477010f874c1f39efc73067aa2beacc78ed186e017e2",
    "smolv.h": "a4ef18392b5fed85844dec70c8fffe23b69ade92c8bea13e2986c97ad8872ca1",
}


def checked(name, data):
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError("SMOL-V source digest mismatch: " + name)
    return data


def fetch(name):
    for attempt in range(5):
        try:
            with request.urlopen(BASE + name, timeout=25) as response:
                return checked(name, response.read(131072))
        except error.HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt == 4:
                raise
        except (error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead):
            if attempt == 4:
                raise
        time.sleep(2 ** attempt)


def prepare(cache):
    if not cache.exists():
        with tempfile.TemporaryDirectory(dir=cache.parent) as temp:
            staging = Path(temp) / "verified"
            staging.mkdir(mode=0o700)
            for name in PINS:
                (staging / name).write_bytes(fetch(name))
            staging.rename(cache)
    read_pair(cache)
    print("RAFT_SMOLV_SOURCE_READY verified=2")


def read_pair(cache):
    return {name: checked(name, (cache / name).read_bytes()) for name in PINS}


def stage(cache, dest):
    pair = read_pair(cache)
    for name, data in pair.items():
        with (dest / name).open("xb") as stream:
            stream.write(data)


if __name__ == "__main__":
    os.umask(0o077)
    cache = Path(os.environ["RUNNER_TEMP"]) / ("raft-smolv-" + REV)
    arg, = sys.argv[1:]
    if arg == "--prepare":
        prepare(cache)
    else:
        stage(cache, Path(arg))
