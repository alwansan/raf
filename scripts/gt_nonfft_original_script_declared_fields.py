"""Private exact source MonoScript -> SHA-authenticated CLR provider/TypeDef/field census.

No inherited-field inference, type forwarding, serialized offset or runtime proof.
No original class, field, signature bytes, paths or assembly names in output.
"""
from collections import Counter
from pathlib import PurePosixPath
from scripts.gt_zip2_payloads import fingerprint,safe

def need(ok,code):
    if not ok:raise ValueError(code)

def provider_name(assembly):
    if not isinstance(assembly,str) or not 0<len(assembly)<=128:return None
    if any(c in assembly for c in "\0\r\n/\\:") or assembly in (".",".."):return None
    return assembly if assembly.endswith(".dll") else assembly+".dll"

def compressed_uint(data):
    """Canonical ECMA-335 compressed unsigned integer, whole suffix only."""
    if len(data)==1 and data[0]<128:return data[0]
    if len(data)==2 and data[0]&0xc0==0x80:
        v=((data[0]&0x3f)<<8)|data[1]
        return v if v>=128 else None
    if len(data)==4 and data[0]&0xe0==0xc0:
        v=((data[0]&0x1f)<<24)|(data[1]<<16)|(data[2]<<8)|data[3]
        return v if v>=16384 else None
    return None

def direct_class_typeref(signature):
    # FIELD 0x06; ELEMENT_TYPE_CLASS 0x12; TypeDefOrRefEncoded tag1=TypeRef.
    if not isinstance(signature,bytes) or signature[:2]!=b"\x06\x12":return None
    v=compressed_uint(signature[2:])
    return v>>2 if v is not None and v&3==1 and v>>2 else None

def classify_field_names(names,fields):
    """Partition exact name only; do not assume name equality implies type."""
    need(0<len(names)<=9 and all(type(n) is str and 0<len(n)<=256 for n in names),"field_input")
    counts=Counter(fields)
    return [sum(counts[n]==0 for n in names),sum(counts[n]>1 for n in names),sum(counts[n]==1 for n in names)]

def report(metadata,names,managed,records):
    import dnfile,contextlib,io
    asm,ns,cls=metadata
    filename=provider_name(asm)
    result=dict(managed_provider_manifest_authenticated=False,managed_assembly_identity_matches=False,
                original_exact_typedef_count=0,declared_field_name_counts=[0,0,0],
                declared_direct_compute_typeref_candidates=0,declared_field_type_verified=False,
                original_assembly_rehash_verified=False,managed_join_category="provider_absent")
    if filename is None:return result
    key="Raft_Data/Managed/"+filename
    p=managed/filename
    safe(p)
    if key not in records or not p.is_file():return result
    _,size,sha=records[key]
    if not 0<size<=128*1024*1024 or fingerprint(p)!=(size,sha):
        result["managed_join_category"]="provider_digest_or_bound";return result
    result["managed_provider_manifest_authenticated"]=True
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            pe=dnfile.dnPE(str(p))
            try:
                tables=pe.net.mdtables if pe.net is not None else None
                if tables is None or tables.Assembly is None or len(tables.Assembly.rows)!=1 or str(tables.Assembly.rows[0].Name)!=filename[:-4]:
                    result["managed_join_category"]="assembly_identity";return result
                result["managed_assembly_identity_matches"]=True
                if tables.TypeDef is None or not 0<len(tables.TypeDef.rows)<=50000:
                    result["managed_join_category"]="typedef_population";return result
                hits=[r for r in tables.TypeDef.rows if (str(r.TypeNamespace),str(r.TypeName))==(ns,cls)]
                result["original_exact_typedef_count"]=len(hits)
                if len(hits)!=1:
                    result["managed_join_category"]="typedef_not_unique";return result
                rows=[i.row for i in hits[0].FieldList]
                if len(rows)>10000 or any(r is None for r in rows):
                    result["managed_join_category"]="field_population";return result
                result["declared_field_name_counts"]=classify_field_names(names,[str(r.Name) for r in rows])
                refs=tables.TypeRef.rows if tables.TypeRef is not None else []
                for name in names:
                    fs=[r for r in rows if str(r.Name)==name]
                    if len(fs)!=1:continue
                    i=direct_class_typeref(bytes(fs[0].Signature.value))
                    if i is None or not 1<=i<=len(refs):continue
                    ref=refs[i-1]
                    scope=getattr(ref.ResolutionScope,"row",None)
                    if (str(ref.TypeNamespace),str(ref.TypeName))==("UnityEngine","ComputeShader") and type(scope).__name__=="AssemblyRefRow" and str(scope.Name) in ("UnityEngine","UnityEngine.CoreModule"):
                        result["declared_direct_compute_typeref_candidates"]+=1
                result["managed_join_category"]="unique_typedef_census"
            finally:pe.close()
    except Exception:
        result["managed_join_category"]="metadata_unreadable"
    finally:
        need(fingerprint(p)==(size,sha),"managed_provider_drift")
        result["original_assembly_rehash_verified"]=True
    return result
