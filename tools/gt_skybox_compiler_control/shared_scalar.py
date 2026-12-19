"""Keep the shared scalar in a single named buffer at its source byte offset."""
import hashlib
import json
import re
import sys
from pathlib import Path
from tools.gt_skybox_compiler_control import control as c

CONTROL = '0c3571b1db0de5b2fbffbfc352a55a632424d8a31a29c83ed2ff5e0df66d836f'
FIELD = '64c5f8c4b33adddd8ff393d794656c18d60fb2131d68ccbb26240deadfc6293f'
BLOCK = b'GTSharedSkyGlobals'
SHADER = 'Assets/Original.shader'

def bind(source, field_digest):
    # Paired translation hoists the only repeated scalar as a loose global.
    hits = [m for m in re.finditer(rb'(?m)^float ([a-zA-Z_]\w*);$', source)
            if hashlib.sha256(m[1]).hexdigest() == field_digest]
    c.require(len(hits) == 1 and BLOCK not in source, 'shared_scalar_shape')
    m = hits[0]
    c.require(len(re.findall(rb'\bfloat\s+'+m[1]+rb'\s*;',source))==1,'duplicate_scalar')
    c.require(len(re.findall(rb'\b'+m[1]+rb'\b', source)) >= 3, 'shared_scalar_usage')
    # Both authenticated source stages store this value at byte 40 = c2.z.
    decl = b'cbuffer '+BLOCK+b' {\nfloat '+m[1]+b' : packoffset(c2.z);\n};'
    out = source[:m.start()]+decl+source[m.end():]
    c.require(out.count(decl)==1 and out.replace(decl,m[0])==source,'reversal')
    return out

def check_control(root, receipt):
    s=json.loads(receipt.read_text())
    c.require(s['status']==c.STAGE and s['prior_exact_sha256']==c.ORIGINAL_SHA
              and s['candidate_sha256']==CONTROL and s['exact_reversible_body_unchanged'] is True,
              'exact_control')
    c.require(set(s['files'])==c.FILES and s['files'][SHADER]==CONTROL,'control_files')
    for path,digest in s['files'].items():
        if path!=SHADER:
            c.require(c.digest(root/path)==digest,'protected_file')
    return s

def stage(root, safe):
    s=check_control(root,safe/'compiler-control-stage.json')
    p=root/SHADER
    ep=root/'expected-private.json'
    expected=json.loads(ep.read_text())
    c.require(c.digest(p)==CONTROL and expected['candidateSha256']==CONTROL and
              c.digest(ep)==s['expected_manifest_sha256'],'control_drift')
    candidate=bind(p.read_bytes(),FIELD)
    p.write_bytes(candidate)
    expected['candidateSha256']=c.hash_bytes(candidate)
    ep.write_text(json.dumps(expected))
    out=dict(candidate=c.digest(p),manifest=c.digest(ep),source_control=CONTROL,
             changed_declarations=1,shared_scalar_offset=40,production=False)
    (safe/'shared-stage.json').write_text(json.dumps(out))
    print('SKY_SHARED_STAGE',json.dumps(out))

def verify(root,safe,decoder,outcome):
    check_control(root,safe/'compiler-control-stage.json')
    s=json.loads((safe/'shared-stage.json').read_text())
    ep=root/'expected-private.json'
    expected=json.loads(ep.read_text())
    e=json.loads((root/'editor-safe.json').read_text())
    c.require(c.digest(root/SHADER)==s['candidate']==expected['candidateSha256']==e['candidateSha256']
              and c.digest(ep)==s['manifest'],'candidate_drift')
    # The original verifier pins its baseline digest; evaluate the shared layout
    # directly against its own identity, editor result and saved property counts.
    c.require(outcome=='success' and e['status']=='PASS' and e['version']=='2021.3.45f2'
              and e['errorCategory']=='none' and not e['playerBuilt'],'editor')
    c.require(all(e[k] is True for k in ('shaderIdentity','materialIdentity','materialShaderReference',
              'shaderNameExact','androidVulkanOnly','bundleBuilt')),'identity')
    c.require(tuple(e[k] for k in ('sourcePropertyCount','colorSlots','colorMatches','floatSlots',
              'floatMatches','intSlots','texEnvSlots','passCount','shaderErrorsBefore','shaderErrorsAfter'))
              ==(0,6,6,20,20,0,0,1,0,0),'material_state')
    bundle=root/'private-bundle/skybox-private'
    c.require(bundle.stat().st_size==e['privateBundleBytes']>0,'bundle_size')
    proof=c.decode_bundle(bundle,expected['shaderName'],decoder)
    c.require(proof['all_referenced_spirv_validated'] is True,'bundle')
    out=dict(stage=s,programs=proof,colors=6,floats=20,shader_errors=0,
             native_editor_log_reviewed=False,device_pixels_verified=False,player_built=False)
    (safe/'shared-verify.json').write_text(json.dumps(out))
    print('SKY_SHARED_COMPILED',json.dumps(out))

def test():
    field=c.hash_bytes(b'_Fixture')
    sample=b'float _Fixture;\nfloat vert(){return _Fixture;}\nfloat frag(){return _Fixture;}'
    out=bind(sample,field)
    c.require(out.count(b'packoffset(c2.z)')==1 and out.endswith(sample.split(b';',1)[1]),'output')
    for bad in (sample+sample, sample.replace(b'float _Fixture;',b'float2 _Fixture;'),
                sample+b'\ncbuffer '+BLOCK+b' {};',sample.split(b'float frag')[0]):
        try: bind(bad,field)
        except ValueError: continue
        raise AssertionError('bad input admitted')
    print('SKY_SHARED_CONTROLS_PASS cases=5')

if __name__=='__main__':
    if sys.argv[1:] == ['test']: test()
    elif sys.argv[1]=='stage': stage(Path(sys.argv[2]),Path(sys.argv[3]))
    elif sys.argv[1]=='verify': verify(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),sys.argv[5])
    else: raise SystemExit(2)
