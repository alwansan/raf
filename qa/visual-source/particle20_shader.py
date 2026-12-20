"""Exercise production assembly after directly pinning the one original shader owner."""
import hashlib
from pathlib import Path
import re
import sys
import tempfile
import UnityPy
from scripts.gt_particle20_source_bound_shader import recover_shader, STATUS
from tools.gt_fire34_vertex_abi.audit import fields

source = Path(sys.argv[1]).resolve()
with source.open('rb') as stream:
    assert hashlib.file_digest(stream,'sha256').hexdigest() == '0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3'
tree = UnityPy.load(str(source)).file.objects[2426].read_typetree()
expected = {'v0':('float4','POSITION',0),'v1':('float4','COLOR',0),'v2':('float4','TEXCOORD',0)}


def check(text):
    blocks = re.findall(r'\bstruct\s+SPIRV_Cross_Input\s*\{[^{}]*\}\s*;',text)
    vertex = [block for block in blocks if 'POSITION' in block and 'SV_Position' not in block]
    assert len(vertex)==1 and fields(vertex[0])==expected
    return vertex[0]


with tempfile.TemporaryDirectory() as root:
    dest = Path(root)/'bound'
    report = recover_shader(tree,source.parent,dest)
    assert report['status']==STATUS and report['named_Vulkan_stages_compiled']==8
    combined = (dest/'keyword-routed-private.shader').read_text()
    assert hashlib.sha256(combined.encode()).hexdigest()==report['candidate_shader_sha256']
    declarations = [check((dest/f'keyword-{i}-private.shader').read_text()) for i in range(4)]
    for block in set(declarations):
        assert combined.count(block)==declarations.count(block)
    for token in ('POSITION','COLOR','TEXCOORD0'):
        try:
            check(declarations[0].replace(token,'TEXCOORD9'))
        except AssertionError:
            continue
        raise AssertionError('mutated input not rejected')
    print('RAFT_PARTICLE20_ASSEMBLED pairs=4 compiled_stages=8 semantic_edits=12 mutations=3 android_rendered=false')
