"""Original particle vertex input tokens, scoped to four exact ISGN-bearing DXBC blobs."""
import hashlib
import re

# Original sharedassets0.assets Shader48 2440, 2442 and 2417 share two
# vertex programs. Only 2440 also has the two instanced programs.
PLAIN = frozenset({
    'e941708a0c90bab9fe06bd8cb2d9d034da29b0b02efe55d1e26ed2ff1b431cb3',
    '8b7dc5fb4ec7ab15541a55f765c25e024da1be729e3175d61c1bdd74fbd2fc94',
})
INSTANCED = frozenset({
    'd4d2d0d9b6bafe599ec58b3b14bc185c8185efdabec4ea22f70d0d9e8af0cb96',
    '989c52f66e2dbfec9ca464a42d5aeb67275abff5fd01ba87a6f37b579a13d0c5',
})
LAYOUT = {'v0':'POSITION', 'v1':'COLOR', 'v2':'TEXCOORD0'}


def restore_vertex_inputs(text, dxbc):
    digest = hashlib.sha256(dxbc).hexdigest()
    if digest not in PLAIN and digest not in INSTANCED:
        return text
    body, = re.finditer(r'\bstruct\s+SPIRV_Cross_Input\s*\{([^{}]*)\}\s*;',text,re.S)
    content = body.group(1)
    field = re.compile(r'\s*(?:nointerpolation\s+)?(float4|uint)\s+(\w+)\s*:\s*(\w+)\s*;')
    seen = set()
    system = 0
    edits = []
    pos = 0
    for match in field.finditer(content):
        kind,name,semantic = match.groups()
        if content[pos:match.start()].strip() or name in seen:
            raise ValueError('particle_vertex_ambiguous_field')
        pos = match.end()
        seen.add(name)
        if semantic.upper() == 'SV_INSTANCEID' and kind == 'uint' and name not in LAYOUT:
            system += 1
            continue
        if kind != 'float4' or name not in LAYOUT or not re.fullmatch(r'TEXCOORD[0-9]+',semantic):
            raise ValueError('particle_vertex_unexpected_input')
        edits.append((body.start(1)+match.start(3),body.start(1)+match.end(3),LAYOUT[name]))
    if content[pos:].strip() or len(edits)!=3 or system!=int(digest in INSTANCED):
        raise ValueError('particle_vertex_incomplete_layout')
    for start,end,token in reversed(edits):
        text = text[:start]+token+text[end:]
    return text
