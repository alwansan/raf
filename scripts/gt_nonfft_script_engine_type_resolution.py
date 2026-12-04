"""Resolve exact source-declared ComputeShader TypeRefs against ZIP2 originals.

Strict assembly identity and explicit TypeForwarder chains only. No private
identifiers in results; no execution, exporter modification or runtime claim.
"""
import hashlib,re,contextlib,io
from collections import Counter
from scripts.gt_zip2_payloads import fingerprint,safe
from scripts.gt_nonfft_original_script_declared_fields import provider_name,direct_class_typeref
from scripts.gt_nonfft_script_redirect_destination import candidate
from pathlib import PurePosixPath

ENGINE=("UnityEngine","UnityEngine.CoreModule")
TARGET=("UnityEngine","ComputeShader")

def need(ok,code):
    if not ok:raise ValueError(code)

def token(key,full):
    if not key:return b""
    if full:return hashlib.sha1(key).digest()[-8:][::-1]
    return key if len(key)==8 else None

def identity(row):
    raw=bytes(row.PublicKey.value) if row.PublicKey is not None else b""
    tok=token(raw,bool(row.struct.Flags&1))
    need(tok is not None,"assembly_token")
    return (str(row.Name),row.MajorVersion,row.MinorVersion,row.BuildNumber,row.RevisionNumber,str(row.Culture or ""),tok)

def expected_path(metadata):
    asm,ns,cls=metadata
    name=provider_name(asm)
    if name is None:return None
    asm=name[:-4]
    # Only unescaped, non-generic exact path shapes admitted. Legacy aliases
    # and sanitation cases remain unknown instead of inventing a mapping.
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*",asm):return None
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",cls):return None
    if ns and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*",ns):return None
    folder="Plugins" if asm in ("Assembly-CSharp-firstpass","Assembly-UnityScript-firstpass") else "Scripts"
    return "/".join(["Assets",folder,asm]+(ns.split(".") if ns else [])+[cls+".cs"])

def exact_path(project,before,metadata,pointer):
    rel=expected_path(metadata)
    if rel is None:return False
    files,dirs=before
    if rel not in files or rel+".meta" not in files:return False
    p=project/rel;m=project/(rel+".meta")
    need(fingerprint(p)==files[rel] and fingerprint(m)==files[rel+".meta"],"destination_drift")
    need(0<files[rel+".meta"][0]<=1024*1024,"destination_bound")
    return candidate(m.read_bytes(),rel+".meta",files,dirs,pointer)=="source_script_candidate"

def public_instance(flags):
    return flags&7==6 and not flags&(0x10|0x20|0x40|0x80)

def inspect(metadata,names,managed,records):
    import dnfile
    asm,ns,cls=metadata
    opened={};pins={}
    def load(name):
        if name in opened:return opened[name]
        filename=provider_name(name);need(filename is not None,"provider_name")
        p=managed/filename;safe(p);key="Raft_Data/Managed/"+filename
        need(key in records and p.is_file(),"provider_absent")
        _,size,sha=records[key];need(0<size<=128*1024*1024 and fingerprint(p)==(size,sha),"provider_digest")
        pins[p]=(size,sha)
        pe=dnfile.dnPE(str(p))
        try:
            t=pe.net.mdtables if pe.net is not None else None
            need(t is not None and t.Assembly is not None and len(t.Assembly.rows)==1,"assembly_table")
            need(str(t.Assembly.rows[0].Name)==filename[:-4],"assembly_name")
        except Exception:
            pe.close();raise
        opened[name]=pe
        return pe
    def resolve(ref,visited=()):
        ident=identity(ref);name=ident[0]
        if name not in ENGINE or ident in visited or len(visited)>=2:return "unsupported_scope"
        try:
            t=load(name).net.mdtables
            if identity(t.Assembly.rows[0])!=ident:return "assembly_identity_mismatch"
            td=[r for r in (t.TypeDef.rows if t.TypeDef is not None else []) if (str(r.TypeNamespace),str(r.TypeName))==TARGET]
            et=[r for r in (t.ExportedType.rows if t.ExportedType is not None else []) if (str(r.TypeNamespace),str(r.TypeName))==TARGET]
            if len(td)==1 and not et:return "resolved_direct" if not visited else "resolved_forwarded"
            if td or len(et)!=1:return "type_missing_or_ambiguous"
            f=et[0];dest=getattr(f.Implementation,"row",None)
            if not f.struct.Flags&0x00200000 or type(dest).__name__!="AssemblyRefRow":return "unsupported_scope"
            return resolve(dest,visited+(ident,))
        except ValueError as e:
            return "provider_absent_or_digest" if e.args and e.args[0] in ("provider_absent","provider_digest") else "metadata_unreadable"
        except Exception:return "metadata_unreadable"
    counts=Counter();public=0
    cats=("resolved_direct","resolved_forwarded","assembly_identity_mismatch","type_missing_or_ambiguous","unsupported_scope","provider_absent_or_digest","metadata_unreadable","field_unresolved")
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            name=provider_name(asm);need(name is not None,"provider_name")
            t=load(name[:-4]).net.mdtables
            hits=[r for r in t.TypeDef.rows if (str(r.TypeNamespace),str(r.TypeName))==(ns,cls)]
            need(len(hits)==1,"original_typedef")
            fields=[i.row for i in hits[0].FieldList]
            refs=t.TypeRef.rows if t.TypeRef is not None else []
            for n in names:
                rows=[r for r in fields if r is not None and str(r.Name)==n]
                i=direct_class_typeref(bytes(rows[0].Signature.value)) if len(rows)==1 else None
                if i is None or not 1<=i<=len(refs):
                    counts["field_unresolved"]+=1;continue
                r=refs[i-1];ref=getattr(r.ResolutionScope,"row",None)
                if (str(r.TypeNamespace),str(r.TypeName))!=TARGET or type(ref).__name__!="AssemblyRefRow":
                    counts["field_unresolved"]+=1;continue
                kind=resolve(ref);counts[kind]+=1
                if kind in cats[:2] and public_instance(rows[0].struct.Flags):public+=1
    finally:
        for pe in opened.values():pe.close()
        need(all(fingerprint(p)==pin for p,pin in pins.items()),"provider_drift")
    need(len(names)==9 and sum(counts.values())==9,"resolution_partition")
    return dict(engine_type_resolution_categories=[counts[k] for k in cats],
                exact_source_declared_compute_type_rows=sum(counts[k] for k in cats[:2]),
                public_instance_serializable_shape_rows=public,
                original_managed_providers_rehashed=len(pins),
                engine_type_resolution_only=True,original_runtime_binding_verified=False)
