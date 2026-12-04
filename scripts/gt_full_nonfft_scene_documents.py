"""Bounded, structural Unity scene PPtr audit. No original identities in output."""
import re
from collections import Counter
import yaml

LIMIT = 8 * 1024 * 1024
HEADER = re.compile(rb'^--- !u!([1-9][0-9]*) &(-?[0-9]+)(?: stripped)?\r?\n?$')
GUID = re.compile(r'[0-9a-fA-F]{32}\Z')
STR = 'tag:yaml.org,2002:str'
INT = 'tag:yaml.org,2002:int'

def need(ok, code):
    if not ok:
        raise ValueError(code)

def bounded_line(f, probe, limit=LIMIT):
    b = f.readline(limit + 1)
    if len(b) <= limit:
        return b, False
    carry = b''
    while b:
        window = carry + b
        need(not probe.search(window), 'long_line_target')
        carry = window[-31:]
        if b.endswith(b'\n'):
            break
        b = f.readline(limit + 1)
    return b'', True

def document_rows(body, guids, expected_type, class_id, local_id):
    try:
        text = body.decode('utf-8')
        for tok in yaml.scan(text, Loader=yaml.SafeLoader):
            need(not isinstance(tok, (yaml.tokens.AnchorToken, yaml.tokens.AliasToken,
                                      yaml.tokens.TagToken, yaml.tokens.DirectiveToken)), 'yaml_token')
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except (UnicodeError, yaml.YAMLError):
        raise ValueError('yaml_document') from None
    need(isinstance(root, yaml.nodes.MappingNode) and len(root.value) == 1, 'root')
    count = 0
    def mapping(node):
        vals = {}
        for k, v in node.value:
            need(isinstance(k, yaml.nodes.ScalarNode) and k.tag == STR and k.value not in vals,
                 'mapping_key')
            vals[k.value] = v
        return vals
    outer = mapping(root)
    label, component = next(iter(outer.items()))
    need(isinstance(component, yaml.nodes.MappingNode), 'root_component')
    fields = mapping(component)
    script = fields.get('m_Script') if class_id == 114 else None
    script_shape = False
    if isinstance(script, yaml.nodes.MappingNode):
        q = mapping(script)
        script_shape = (set(q) == {'fileID', 'guid', 'type'} and
                        all(isinstance(v, yaml.nodes.ScalarNode) for v in q.values()) and
                        q['fileID'].tag == INT and q['type'].tag == INT and
                        q['fileID'].value not in ('0', '-0') and q['type'].value in ('2', '3') and
                        GUID.fullmatch(q['guid'].value) is not None)
    found = []
    def walk(node, path, depth):
        nonlocal count
        count += 1
        need(count <= 200000 and depth <= 48, 'node_bound')
        if isinstance(node, yaml.nodes.MappingNode):
            vals = mapping(node)
            if set(vals) == {'fileID', 'guid', 'type'} and all(isinstance(v, yaml.nodes.ScalarNode) for v in vals.values()):
                g = vals['guid'].value.lower()
                if g in guids:
                    need(vals['fileID'].tag == INT and vals['fileID'].value == '7200000' and
                         vals['type'].tag == INT and vals['type'].value == str(expected_type), 'pointer_shape')
                    found.append((class_id, local_id, path, g, script_shape))
            for k, v in vals.items():
                walk(v, path + (k,), depth + 1)
        elif isinstance(node, yaml.nodes.SequenceNode):
            for i, v in enumerate(node.value):
                walk(v, path + (i,), depth + 1)
        else:
            need(isinstance(node, yaml.nodes.ScalarNode), 'node_kind')
    walk(component, (label,), 0)
    return found

def scene_rows(path, guids, expected_type, limit=LIMIT):
    """Return private rows; callers must only publish aggregate counts."""
    need(expected_type in (2, 3) and guids and all(GUID.fullmatch(g) and g == g.lower() for g in guids), 'args')
    token = b'|'.join(g.encode() for g in sorted(guids))
    probe = re.compile(token, re.I)
    raw = re.compile(rb'\b(' + token + rb')\b', re.I)
    ptr = re.compile(rb'\{fileID:[ \t]*7200000,[ \t]*guid:[ \t]*(' + token + rb'),[ \t]*type:[ \t]*([23])[ \t]*\}', re.I)
    rows = []; seen = set(); current = None; body = bytearray(); hits = Counter(); overflow = False
    def finish():
        if not hits:
            return
        need(current is not None and not overflow, 'target_document_bound')
        parsed = document_rows(bytes(body), guids, expected_type, *current)
        need(Counter(r[3] for r in parsed) == hits, 'structural_partition')
        rows.extend(parsed)
        need(len(rows) <= 10000, 'edge_bound')
    with path.open('rb') as f:
        while True:
            line, long = bounded_line(f, probe, limit)
            if long:
                overflow = True; body.clear(); continue
            if not line:
                break
            m = HEADER.fullmatch(line)
            if m:
                finish(); current = (int(m[1]), int(m[2])); body.clear(); hits.clear(); overflow = False
                need(current[1] not in seen and len(seen) < 200000, 'document_identity')
                seen.add(current[1]); continue
            need(not line.startswith(b'---'), 'document_header')
            observed = Counter(m[1].decode().lower() for m in raw.finditer(line))
            if observed:
                canonical = Counter(m[1].decode().lower() for m in ptr.finditer(line) if int(m[2]) == expected_type)
                need(canonical == observed, 'lexical_partition')
                hits.update(observed)
            if current is not None and not overflow:
                if len(body) + len(line) > limit:
                    overflow = True; body.clear()
                else:
                    body.extend(line)
        finish()
    need(len(rows) == len(set(rows)), 'duplicate_field_path')
    return rows
