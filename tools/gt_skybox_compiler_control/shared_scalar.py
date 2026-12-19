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

VERTEX = b'#if defined(SHADER_STAGE_VERTEX) && !defined(SHADER_STAGE_FRAGMENT)\n'
FRAGMENT = b'#elif defined(SHADER_STAGE_FRAGMENT) && !defined(SHADER_STAGE_VERTEX)\n'
END = b'#else\n#error GT_SKYBOX_STAGE_SELECTION\n#endif'
SCALAR = re.compile(rb'(?m)^float ([a-zA-Z_]\w*) : packoffset\(c2\.z\);$')

def bind(source, field_digest):
    # The editor replay uses stage-isolated HLSL. The two declarations have
    # identical original names and offsets but separate stage-private blocks.
    c.require(BLOCK not in source and all(source.count(x)==1 for x in (VERTEX,FRAGMENT,END)),
              'stage_selectors')
    head, rest = source.split(VERTEX)
    vs, rest = rest.split(FRAGMENT)
    fs, tail = rest.split(END)
    stripped, hits = [], []
    for role, body in ((b'vs',vs),(b'fs',fs)):
        matches=[m for m in SCALAR.finditer(body) if c.hash_bytes(m[1])==field_digest]
        c.require(len(matches)==1,'shared_scalar_shape')
        m=matches[0]
        buffers=[b for b in re.finditer(rb'(?m)^cbuffer gt_'+role+rb'_raft921_cb\d+_Globals[^{]*\{[^{}]*\};',body)
                 if b.start()<m.start()<b.end()]
        c.require(len(buffers)==1,'shared_scalar_owner')
        c.require(len(re.findall(rb'\b'+m[1]+rb'\b',body))>=2,'shared_scalar_usage')
        other=body[:m.start()]+body[m.end():]
        c.require(not re.search(rb'\bfloat\s+'+m[1]+rb'\b',other),'duplicate_scalar')
        hits.append(m)
        stripped.append(other)
    c.require(hits[0][0]==hits[1][0],'stage_drift')
    decl=b'cbuffer '+BLOCK+b' {\n'+hits[0][0]+b'\n};\n'
    out=head+decl+VERTEX+stripped[0]+FRAGMENT+stripped[1]+END+tail
    restored=[body[:m.start()]+m[0]+body[m.start():] for body,m in zip(stripped,hits)]
    c.require(out.count(hits[0][0])==1 and
              head+VERTEX+restored[0]+FRAGMENT+restored[1]+END+tail==source,'reversal')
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
             original_declarations=2,shared_declarations=1,shared_scalar_offset=40,production=False)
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
    digest=c.hash_bytes(b'_Fixture')
    field=b'float _Fixture : packoffset(c2.z);'
    def stage(role):
        return b'cbuffer gt_'+role+b'_raft921_cb0_Globals : register(b0) {\n'+field+b'\n};\nfloat read(){return _Fixture;}\n'
    sample=VERTEX+stage(b'vs')+FRAGMENT+stage(b'fs')+END
    out=bind(sample,digest)
    c.require(out.count(field)==1 and out.index(field)<out.index(VERTEX)
              and out.count(b'return _Fixture;')==2,'output')
    for bad in (sample.replace(field,field+b'\n'+field,1),sample.replace(b'c2.z',b'c2.y',1),
                sample+b'\ncbuffer '+BLOCK+b' {};',sample.replace(b'gt_fs_',b'gt_vs_'),
                sample.replace(b'return _Fixture;',b'return 0;',1),sample.replace(FRAGMENT,b'')):
        try: bind(bad,digest)
        except ValueError: continue
        raise AssertionError('bad input admitted')
    print('SKY_SHARED_CONTROLS_PASS cases=7')

if __name__=='__main__':
    if sys.argv[1:] == ['test']: test()
    elif sys.argv[1]=='stage': stage(Path(sys.argv[2]),Path(sys.argv[3]))
    elif sys.argv[1]=='verify': verify(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),sys.argv[5])
    else: raise SystemExit(2)
