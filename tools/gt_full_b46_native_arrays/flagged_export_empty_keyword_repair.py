"""Restore independently proved valid and invalid saved keyword sets in private export only.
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

def keyword_state(tree):
    present,counts=fields(tree)
    from tools.gt_full_b46_native_arrays.original_array_draw_input_census import material_keywords
    mode,valid,invalid=material_keywords(tree)
    need(mode in ("serialized_valid","serialized_legacy") and valid is not None,"keyword_repair_schema")
    return present,counts,valid,invalid

def desired_fields(present,valid,invalid):
    # Legacy-only YAML cannot prove an inactive keyword partition.
    if "m_ValidKeywords" not in present:
        need("m_ShaderKeywords" in present and not invalid,"keyword_repair_inactive_schema")
    if invalid:need("m_InvalidKeywords" in present,"keyword_repair_inactive_schema")
    desired={}
    if "m_ValidKeywords" in present:desired["m_ValidKeywords"]=sorted(valid)
    if "m_InvalidKeywords" in present:desired["m_InvalidKeywords"]=sorted(invalid)
    if "m_ShaderKeywords" in present:
        # Do not invent a mixed legacy serialization when a patch is needed.
        need(len(present)==1,"keyword_repair_schema")
        desired["m_ShaderKeywords"]=" ".join(sorted(valid))
    return desired

def patch_body(body,parse,valid=frozenset(),invalid=frozenset()):
    before=parse(body)
    need(set(before)=={"Material"} and type(before["Material"]) is dict,"keyword_repair_material_root")
    mat=before["Material"];present,counts,old_valid,old_invalid=keyword_state(mat)
    # Even when an already-exact mixed representation exists, preserve its bytes.
    if (old_valid,old_invalid)==(valid,invalid):return body,counts
    desired=desired_fields(present,valid,invalid)
    changed=body
    for field,value in desired.items():
        if present[field]==value:continue
        # Exact top-level field plus only contiguous list-item lines.
        pattern=r"(?m)^  "+field+r":[^\r\n]*(?:\r?\n|$)(?:(?: {2}| {4})-[^\r\n]*(?:\r?\n|$))*"
        hits=list(re.finditer(pattern,changed))
        need(len(hits)==1,"keyword_repair_lexical_scope")
        hit=hits[0];old=hit.group()
        ending="\r\n" if old.endswith("\r\n") else "\n" if old.endswith("\n") else ""
        # Identifiers were validated by keyword_state. Quote every scalar to
        # prevent YAML boolean/numeric interpretation; never emit source values to logs.
        literal='"'+value+'"' if field=="m_ShaderKeywords" else "["+", ".join('"'+x+'"' for x in value)+"]"
        changed=changed[:hit.start()]+"  "+field+": "+literal+ending+changed[hit.end():]
    after=parse(changed)
    need(set(after)=={"Material"} and type(after["Material"]) is dict,"keyword_repair_material_root")
    new=after["Material"];new_fields,_,new_valid,new_invalid=keyword_state(new)
    need(set(new_fields)==set(present) and (new_valid,new_invalid)==(valid,invalid),"keyword_repair_readback")
    need({k:v for k,v in mat.items() if k not in FIELDS}=={k:v for k,v in new.items() if k not in FIELDS},"keyword_repair_nonkeyword_drift")
    return changed,counts

def patch_document(raw,fid,parse,valid=frozenset(),invalid=frozenset()):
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
    changed,counts=patch_body(body,parse,valid,invalid)
    return (text[:start]+changed+text[end:]).encode("utf-8"),counts

def repair(root,plan,w1,project):
    import UnityPy
    from tools.gt_top_resource_closure import probe
    from tools.gt_shader_fanout import audit
    from scripts.gt_particle108_local_texture_document import strict_mapping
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
        _,_,valid,invalid=keyword_state(src)
        need(not valid,"keyword_repair_source")
        counts["source_empty_valid_keyword_materials"]+=1
        counts["source_invalid_keyword_occurrences"]+=len(invalid)
        counts["source_materials_with_invalid_keywords"]+=int(bool(invalid))
        guid,fid=trace[(21,*key)];path=paths[guid][0]
        need(path.suffix in (".mat",".asset") and not path.is_symlink(),"keyword_repair_file")
        if path not in files:
            raw=audit.snapshot(path,128*1024*1024);files[path]=(raw,raw)
        raw,current=files[path]
        updated,found=patch_document(current,fid,strict_mapping,valid,invalid)
        files[path]=(raw,updated)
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
        from scripts.gt_particle108_local_texture_document import strict_mapping
        return strict_mapping(text)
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
    def test_preserve_source_invalid(self):
        before='Material:\n  m_ValidKeywords: [EXTRA]\n  m_InvalidKeywords: [OLD]\n  m_Name: Example\n'
        after,_=patch_body(before,self.parse,frozenset(),frozenset(("ORIGINAL",)))
        self.assertEqual(after,'Material:\n  m_ValidKeywords: []\n  m_InvalidKeywords: ["ORIGINAL"]\n  m_Name: Example\n')
        self.assertEqual(patch_body(after,self.parse,frozenset(),frozenset(("ORIGINAL",)))[0],after)
    def test_inactive_partition_not_representable(self):
        for a in ('Material:\n  m_ShaderKeywords: EXTRA\n','Material:\n  m_ValidKeywords: [EXTRA]\n'):
            with self.assertRaisesRegex(ValueError,"keyword_repair_inactive_schema"):patch_body(a,self.parse,frozenset(),frozenset(("ORIGINAL",)))
    def test_reject_mixed_and_nested(self):
        for a in ('Material:\n  m_ShaderKeywords: FIRST\n  m_ValidKeywords: []\n','Material:\n  m_ValidKeywords: [{bad: FIRST}]\n','Material:\n  m_ValidKeywords: [FIRST]\n  m_ValidKeywords: [SECOND]\n'):
            with self.assertRaises(ValueError):patch_body(a,self.parse)
