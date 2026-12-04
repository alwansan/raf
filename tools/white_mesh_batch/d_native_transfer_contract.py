"""Scoped native transfer contract for WM01 D. Authored controls, NOT proof
of a Unity-saved asset or original source identity. Caller must authenticate
all 12 native assets, the five source Materials, and same-run Android shader
candidate, then supply their immutable file commitments. Never publish assets.
"""
from dataclasses import dataclass
from pathlib import Path
from hashlib import sha256
import os,re,tempfile,uuid
from collections import Counter
from tools.white_mesh_batch.additive_native import inventory,need
from tools.gt_rank2_b46_missing_guid import census
from scripts import verify_exported_material_texture_links as reg
from scripts.restore_builtin_shaders import exported_shader_identity

ROOT="Assets/WM01NativeD"
GUID=re.compile(r"[0-9a-f]{32}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
MAX_BYTES=64*1024**2
def digest(b):return sha256(b).hexdigest()

@dataclass(frozen=True)
class Native:
    original_guid:str
    guid:str
    asset:bytes
    meta:bytes
    asset_sha:str
    meta_sha:str

@dataclass(frozen=True)
class Change:
    relative:str
    original_sha:str
    installed:bytes
    installed_sha:str

def path(project,rel):
    need(type(rel) is str and rel.startswith("Assets/") and "\\" not in rel and all(x not in ("",".","..") for x in rel.split("/")),"transfer_path")
    p=project/rel;need(not any(x.is_symlink() for x in (p,*p.parents)),"transfer_path")
    return p

def meta_index(project,files,dirs):
    result={}
    for rel in files:
        if not rel.lower().endswith(".meta"):continue
        need(rel.endswith(".meta"),"transfer_meta_namespace")
        p=path(project,rel);g,f=reg.meta_identity(reg.read(p));target=rel[:-5]
        need(g not in result and g not in reg.RESERVED_META_GUIDS and ((f and target in dirs) or (not f and target in files)),"transfer_meta_namespace")
        result[g]=(target,f)
    return result

def canonical_guid(g):
    return type(g) is str and GUID.fullmatch(g) and g not in reg.RESERVED_META_GUIDS

def absence(project,files,guids):
    """Conservative raw ASCII/binary token screen, not semantic binary closure."""
    tokens=set()
    for g in guids:
        raw=bytes.fromhex(g);tokens.update((raw,uuid.UUID(hex=g).bytes_le,b"".join(raw[i:i+4][::-1] for i in range(0,16,4))))
    ar=re.compile(b"|".join(g.encode() for g in sorted(guids)),re.I)
    br=re.compile(b"|".join(re.escape(t) for t in sorted(tokens)))
    for rel in files:
        tail=b""
        with path(project,rel).open("rb") as f:
            while True:
                b=f.read(1024**2)
                if not b:break
                block=tail+b
                need(not ar.search(block) and not br.search(block),"transfer_preexisting_guid_token")
                tail=block[-31:]

def pointers(raw):
    docs,local=reg.material_docs(raw.decode("utf-8-sig").replace("\r\n","\n"))
    need(len(docs)==1 and local=={2100000:21},"transfer_material_document")
    return [(f,g or reg.ZERO,t or 0) for f,g,t in reg.texenv(docs[0])]

def exact_patch(before,mapping):
    # Compare the complete file, not just its resulting pointer histogram.
    slots=pointers(before);counts=Counter(g for f,g,t in slots if f)
    need(set(counts)<=set(mapping) and all((f==2800000 and t==3 and g in mapping) or (f==0 and g==reg.ZERO and t==0) for f,g,t in slots),"transfer_material_pointer")
    fixed=before
    for g,n in sorted(counts.items()):
        h=mapping[g]
        pattern=rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: )"+g.encode()+rb", type: 3(\}[ \t]*\r?)$"
        fixed,k=re.subn(pattern,lambda m:m[1]+h.encode()+b", type: 2"+m[2],fixed)
        need(k==n,"transfer_material_pointer")
    need(len(fixed)==len(before) and pointers(fixed)==[(2800000,mapping[g],2) if f else (f,g,t) for f,g,t in slots],"transfer_material_pointer")
    return fixed,counts,len(slots)-sum(counts.values())

def committed(c,project,files,suffix):
    need(type(c) is Change and c.relative in files and c.relative.endswith(suffix) and c.relative+".meta" in files,"transfer_change_scope")
    p=path(project,c.relative);before=p.read_bytes()
    need(HEX.fullmatch(c.original_sha) and HEX.fullmatch(c.installed_sha) and digest(before)==c.original_sha==files[c.relative][1] and type(c.installed) is bytes and before!=c.installed and digest(c.installed)==c.installed_sha,"transfer_change_commitment")
    return before

def prepare(project,expected,shader,materials,native,folder_meta,folder_sha):
    need(inventory(project)==expected,"transfer_original_snapshot")
    files,dirs=expected;idx=meta_index(project,files,dirs)
    need(len(materials)==5 and len({m.relative for m in materials})==5 and len(native)==12,"transfer_population")
    need(all(type(n) is Native and canonical_guid(n.original_guid) and canonical_guid(n.guid) and n.original_guid!=n.guid for n in native),"transfer_guid_shape")
    mapping={n.original_guid:n.guid for n in native}
    need(len(mapping)==len(set(mapping.values()))==12 and not set(mapping)&set(mapping.values()),"transfer_guid_shape")
    need(all(g not in idx for g in mapping.values()),"transfer_guid_collision")
    need(type(folder_meta) is bytes and digest(folder_meta)==folder_sha,"transfer_folder_commitment")
    fg,folder=reg.meta_identity(folder_meta.decode("utf-8-sig").replace("\r\n","\n"))
    need(folder and canonical_guid(fg) and fg not in idx and fg not in mapping.values(),"transfer_folder_commitment")
    additions={ROOT+".meta":folder_meta}
    for i,n in enumerate(native):
        need(n.original_guid in idx and not idx[n.original_guid][1],"transfer_png_target")
        p=path(project,idx[n.original_guid][0]);need(p.suffix.lower()==".png" and reg.is_texture(p,reg.read(p.with_name(p.name+".meta")),2800000),"transfer_png_target")
        need(type(n.asset) is bytes and type(n.meta) is bytes and 0<len(n.asset)<=reg.NATIVE_TEXTURE2D_LIMIT and 0<len(n.meta)<=reg.TEXT_LIMIT and digest(n.asset)==n.asset_sha and digest(n.meta)==n.meta_sha,"transfer_native_commitment")
        g,f=reg.meta_identity(n.meta.decode("utf-8-sig").replace("\r\n","\n"))
        need(g==n.guid and not f,"transfer_native_meta")
        rel=f"{ROOT}/{i}.asset";additions[rel]=n.asset;additions[rel+".meta"]=n.meta
    occupied={x.casefold() for x in (*files,*dirs)}
    need(ROOT.casefold() not in occupied and not any(n.casefold() in occupied for n in additions) and sum(map(len,additions.values()))<=MAX_BYTES,"transfer_addition_scope")
    before=committed(shader,project,files,".shader");name=exported_shader_identity(before.decode("utf-8-sig"))
    need(name is not None and name==exported_shader_identity(shader.installed.decode("utf-8-sig")) and b"DummyShaderTextExporter" in before and b"DummyShaderTextExporter" not in shader.installed,"transfer_shader_identity")
    replacements={shader.relative:(before,shader.installed)}
    counts=Counter();null=0;selected={m.relative for m in materials}
    for m in materials:
        raw=committed(m,project,files,".mat");fixed,c,z=exact_patch(raw,mapping)
        need(fixed==m.installed,"transfer_material_delta")
        counts.update(c);null+=z;replacements[m.relative]=(raw,fixed)
    need(set(counts)==set(mapping) and sum(counts.values())==29 and null==16,"transfer_slot_population")
    missing=census.census(project,selected)
    need(not any(r[0] in selected for r in missing),"transfer_selected_missing")
    need(not any(r[4] in set(mapping.values())|{fg} for r in missing),"transfer_missing_guid_collision")
    absence(project,files,set(mapping.values())|{fg})
    need(inventory(project)==expected,"transfer_original_snapshot")
    return replacements,additions,missing,selected

def atomic(p,data,mode):
    fd,name=tempfile.mkstemp(prefix=".wm01-transfer-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data)
        os.chmod(name,mode);os.replace(name,p)
    finally:
        if os.path.exists(name):os.unlink(name)

def transaction(project,expected,shader,materials,native,folder_meta,folder_sha,observe):
    """Only in a disposable private export, with caller's fresh admission.
    Observer receives no permission to mutate. Verify exact inventory before
    and after observer, B46 missing identities and full A rollback.
    """
    project=Path(project).absolute()
    replacements,additions,missing,selected=prepare(project,expected,shader,materials,native,folder_meta,folder_sha)
    files,dirs=expected;made=[];changed=[];created=False;extra={}
    def snap(changes,adds,ds):
        want=dict(files);want.update(changes);want.update(adds)
        need(inventory(project)==(want,ds),"transfer_inventory_drift")
    try:
        s=shader.relative;changed.append(s);atomic(path(project,s),shader.installed,files[s][2])
        shader_only={s:(len(shader.installed),shader.installed_sha,files[s][2])}
        snap(shader_only,{},dirs)
        need(census.census(project,selected)==missing,"transfer_missing_multiset")
        path(project,ROOT).mkdir();created=True
        for rel,data in sorted(additions.items()):
            p=path(project,rel)
            with p.open("xb") as f:made.append(p);f.write(data)
            extra[rel]=(len(data),digest(data),p.stat().st_mode&0o777)
        for i,n in enumerate(native):
            p=path(project,f"{ROOT}/{i}.asset");meta=reg.read(p.with_name(p.name+".meta"))
            need(reg.large_native_texture2d(p,meta,2800000) and reg.is_texture(p,meta,2800000),"transfer_native_type")
        delta=dict(shader_only)
        for rel,(raw,new) in replacements.items():
            if rel==s:continue
            changed.append(rel);atomic(path(project,rel),new,files[rel][2])
            delta[rel]=(len(new),digest(new),files[rel][2])
        snap(delta,extra,dirs|{ROOT})
        need(census.census(project,selected)==missing,"transfer_missing_multiset")
        observed=observe()
        snap(delta,extra,dirs|{ROOT})
        need(census.census(project,selected)==missing,"transfer_missing_multiset")
    finally:
        for rel in reversed(changed):
            atomic(path(project,rel),replacements[rel][0],files[rel][2])
        for p in reversed(made):p.unlink()
        if created:path(project,ROOT).rmdir()
        need(inventory(project)==expected and census.census(project,selected)==missing,"transfer_exact_rollback")
    return dict(selected_materials=5,native_targets=12,selected_native_slots=29,preserved_null_slots=16,changed_original_files=6,added_native_and_folder_files=25,
                original_png_files_unchanged=True,outside_selected_files_unchanged=True,missing_material_identity_multiset_unchanged=True,
                exact_rollback=True,observer_result=observed,binary_or_runtime_reference_closure_verified=False,original_game_runtime_verified=False)
