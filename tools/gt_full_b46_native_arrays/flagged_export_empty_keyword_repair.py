"""Restore the independently proved empty saved keyword set in private export only.
All other serialized bytes and semantic fields are preserved. No IDs or values published.
"""
import re,unittest
from collections import Counter
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate

FIELDS=("m_ShaderKeywords","m_ValidKeywords","m_InvalidKeywords")
TOKEN=re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
HEADER=re.compile(r"--- !u!(\d+) &(-?(?:0|[1-9][0-9]{0,18}))(?: (stripped))?\r?\Z")

def need(ok,code):gate.need(ok,code)

def fields(tree):
    present={k:tree[k] for k in FIELDS if k in tree}
    need(bool(present),"keyword_repair_schema")
    counts=Counter()
    for k,v in present.items():
        if k=="m_ShaderKeywords":
            need(type(v) is str,"keyword_repair_schema");words=v.split()
        else:
            need(type(v) is list,"keyword_repair_schema");words=v
        need(all(type(x) is str and TOKEN.fullmatch(x) for x in words) and len(words)==len(set(words)),"keyword_repair_schema")
        counts[k]=len(words)
    return present,counts

def patch_body(body,parse):
    before=parse(body)
    need(set(before)=={"Material"} and type(before["Material"]) is dict,"keyword_repair_material_root")
    mat=before["Material"];present,counts=fields(mat)
    if not sum(counts.values()):return body,counts
    # A mixed legacy/modern representation has no proved single encoding.
    need("m_ShaderKeywords" not in present or len(present)==1,"keyword_repair_schema")
    changed=body
    for field,n in counts.items():
        if not n:continue
        # Exact top-level field plus only contiguous list-item lines.
        pattern=r"(?m)^  "+field+r":[^\r\n]*(?:\r?\n|$)(?:(?: {2}| {4})-[^\r\n]*(?:\r?\n|$))*"
        hits=list(re.finditer(pattern,changed))
        need(len(hits)==1,"keyword_repair_lexical_scope")
        hit=hits[0];old=hit.group()
        ending="\r\n" if old.endswith("\r\n") else "\n" if old.endswith("\n") else ""
        value='""' if field=="m_ShaderKeywords" else "[]"
        changed=changed[:hit.start()]+"  "+field+": "+value+ending+changed[hit.end():]
    after=parse(changed)
    need(set(after)=={"Material"} and type(after["Material"]) is dict,"keyword_repair_material_root")
    new=after["Material"];new_fields,new_counts=fields(new)
    need(set(new_fields)==set(present) and not sum(new_counts.values()),"keyword_repair_readback")
    need({k:v for k,v in mat.items() if k not in FIELDS}=={k:v for k,v in new.items() if k not in FIELDS},"keyword_repair_nonkeyword_drift")
    return changed,counts

def patch_document(raw,fid,parse):
    text=raw.decode("utf-8")
    need(text.lstrip("\ufeff").startswith("%YAML"),"keyword_repair_yaml")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text));seen=set();target=[]
    for i,h in enumerate(heads):
        match=HEADER.fullmatch(h.group())
        need(match is not None,"keyword_repair_yaml_header")
        cls,anchor=int(match[1]),int(match[2])
        need(anchor and -(1<<63)<=anchor<(1<<63) and anchor not in seen,"keyword_repair_yaml_header");seen.add(anchor)
        if anchor==fid:
            need(cls==21 and not match[3],"keyword_repair_material_class")
            target.append((h.end(),heads[i+1].start() if i+1<len(heads) else len(text)))
    need(len(target)==1,"keyword_repair_material_class")
    start,end=target[0];body=text[start:end]
    changed,counts=patch_body(body,parse)
    return (text[:start]+changed+text[end:]).encode("utf-8"),counts

def repair(root,plan,w1,project):
    import UnityPy
    from tools.gt_top_resource_closure import probe
    from tools.gt_shader_fanout import audit
    from scripts.gt_particle108_local_texture_document import strict_mapping
    from tools.gt_top_original_renderer.probe import keywords
    mats={tuple(row["material"]) for row in plan["rows"]}
    need(len(mats)==16,"keyword_repair_scope")
    trace,bad,_=gate.trace_index(w1,{21},{(21,*k) for k in mats})
    need(not bad and len(trace)==16 and len(set(trace.values()))==16,"keyword_repair_scope")
    paths=probe.file_index(project,{v[0] for v in trace.values()})
    need(set(paths)=={v[0] for v in trace.values()},"keyword_repair_scope")
    files={};counts=Counter();cached={}
    for key in sorted(mats):
        owner,pid=key
        if owner not in cached:cached[owner]=UnityPy.load(str(root/"Raft_Data"/owner)).file
        obj=cached[owner].objects.get(pid)
        need(obj is not None and obj.type.name=="Material","keyword_repair_source")
        src=obj.read_typetree(check_read=False)
        _,original=fields(src)
        need(not sum(original.values()) and keywords(src)==frozenset(),"keyword_repair_source")
        guid,fid=trace[(21,*key)];path=paths[guid][0]
        need(path.suffix in (".mat",".asset") and not path.is_symlink(),"keyword_repair_file")
        if path not in files:
            raw=audit.snapshot(path,128*1024*1024);files[path]=(raw,raw)
        raw,current=files[path]
        updated,found=patch_document(current,fid,strict_mapping)
        files[path]=(raw,updated)
        counts["source_empty_keyword_materials"]+=1
        counts["legacy_keyword_occurrences"]+=found["m_ShaderKeywords"]
        counts["valid_keyword_occurrences"]+=found["m_ValidKeywords"]
        counts["invalid_keyword_occurrences"]+=found["m_InvalidKeywords"]
        counts["materials_changed" if updated!=current else "materials_already_exact"]+=1
    need(counts["materials_changed"]+counts["materials_already_exact"]==16,"keyword_repair_scope")
    # Complete all parse and identity checks before any private file write.
    for path,(raw,updated) in files.items():
        need(audit.snapshot(path,128*1024*1024)==raw,"keyword_repair_file_drift")
    for path,(raw,updated) in files.items():
        if raw!=updated:
            path.write_bytes(updated)
            need(audit.snapshot(path,128*1024*1024)==updated,"keyword_repair_file_drift")
            counts["private_files_changed"]+=1
    return dict(counts)

class Controls(unittest.TestCase):
    def parse(self,text):
        import yaml
        return yaml.safe_load(text)
    def test_modern_exact_other_bytes(self):
        before='Material:\n  m_ValidKeywords:\n  - FIRST\n  - SECOND\n  m_InvalidKeywords: [THIRD]\n  m_SavedProperties:\n    m_Floats: {x: 2}\n'
        after,counts=patch_body(before,self.parse)
        self.assertEqual(after,'Material:\n  m_ValidKeywords: []\n  m_InvalidKeywords: []\n  m_SavedProperties:\n    m_Floats: {x: 2}\n')
        self.assertEqual(sum(counts.values()),3)
    def test_legacy_and_empty(self):
        a='Material:\n  m_ShaderKeywords: FIRST SECOND\n  m_Name: Example\n'
        b,n=patch_body(a,self.parse)
        self.assertEqual(b,'Material:\n  m_ShaderKeywords: ""\n  m_Name: Example\n')
        self.assertEqual(patch_body(b,self.parse)[0],b)
    def test_exact_document_only(self):
        a=b'%YAML 1.1\n--- !u!21 &1\nMaterial:\n  m_ValidKeywords: [FIRST]\n--- !u!21 &2\nMaterial:\n  m_ValidKeywords: [SECOND]\n'
        b,_=patch_document(a,1,self.parse)
        self.assertEqual(b,a.replace(b"[FIRST]",b"[]"))
    def test_reject_mixed_and_nested(self):
        for a in ('Material:\n  m_ShaderKeywords: FIRST\n  m_ValidKeywords: []\n','Material:\n  m_ValidKeywords: [{bad: FIRST}]\n','Material:\n  m_ValidKeywords: [FIRST]\n  m_ValidKeywords: [SECOND]\n'):
            with self.assertRaises(ValueError):patch_body(a,self.parse)
