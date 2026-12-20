"""Bounded CMS encryption for the owner's signed phone test, before guest checks."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

def seal(root, out, cert, version):
    der = subprocess.check_output(['openssl','x509','-in',cert,'-outform','DER'])
    if hashlib.sha256(der).hexdigest().upper() != 'B665278AADCD686B22AE2C6445D82862CC74C10C8B194CE2C1AD948CD47FC03F':
        raise ValueError('unexpected owner certificate')
    if not re.fullmatch('[1-9][0-9]{0,9}',version):
        raise ValueError('version')
    out.mkdir(mode=0o700)
    records = {}
    for i,name in enumerate(['RaftAndroidExperimental.apk',f'main.{version}.com.alwansan.raft.androidtest.obb']):
        src = root / ('RaftAndroidExperimental.main.obb' if i else name)
        if src.is_symlink() or not src.is_file() or not src.stat().st_size:
            raise ValueError('missing phone payload')
        h = hashlib.sha256()
        count = 0
        with src.open('rb') as stream:
            while data := stream.read(96 * 1024 * 1024):
                h.update(data)
                subprocess.run(['openssl','cms','-encrypt','-binary','-aes-256-gcm',
                                '-outform','DER','-out',out/f'{i}-{count:04d}.cms',cert],
                               input=data,check=True)
                count += 1
        records[name] = [count,src.stat().st_size,h.hexdigest()]
    manifest = json.dumps(records,sort_keys=True).encode()
    (out/'index.json').write_bytes(manifest)
    print('RAFT_PHONE_SEALED version='+version+' manifest='+hashlib.sha256(manifest).hexdigest(),flush=True)

if __name__=='__main__':
    seal(*map(Path,sys.argv[1:4]),sys.argv[4])
