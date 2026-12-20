"""Follow the original managed property-ID and global texture stores. Never execute the DLL."""
import hashlib
from pathlib import Path
import re
import sys
import tempfile
import dnfile
from dncil.cil.body.reader import read_method_body_from_bytes
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
from scripts.gt_install_water_sky import sky_candidate, PINS

root=Path(sys.argv[1])
dll=root/'Managed/Assembly-CSharp.dll'
owner=root/'globalgamemanagers.assets'
assert hashlib.sha256(dll.read_bytes()).hexdigest()=='0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e'
assert hashlib.sha256(owner.read_bytes()).hexdigest()=='b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28'
pe=dnfile.dnPE(str(dll),fast_load=True,clr_lazy_load=True)
pe.parse_data_directories(directories=[14])
types=pe.net.mdtables.TypeDef
ctrl,=[t for t in types if str(t.TypeName)=='AzureSkyController' and str(t.TypeNamespace)=='UnityEngine.AzureSky']
uniform,=[t for t in types if str(t.TypeName)=='Uniforms' and any(str(f.row.Name)=='_CloudNoise' for f in t.FieldList)]


def body(t,name):
    method,=[m.row for m in t.MethodList if str(m.row.Name)==name]
    return read_method_body_from_bytes(pe.get_data(method.Rva,32768)).instructions


def row(op):
    return pe.net.mdtables.tables[op.operand.table].rows[op.operand.rid-1]


def api(op,name):
    if op.mnemonic!='call' or op.operand.table!=10:
        return False
    m=row(op)
    return (str(m.Class.row.TypeNamespace),str(m.Class.row.TypeName),str(m.Name))==('UnityEngine','Shader',name)


ids={}
ops=body(uniform,'.cctor')
for i,x in enumerate(ops):
    if x.mnemonic=='ldstr' and api(ops[i+1],'PropertyToID') and ops[i+2].mnemonic=='stsfld':
        ref=ops[i+2].operand.value
        assert ref not in ids
        ids[ref]=pe.net.user_strings.get(x.operand.rid).value
links={}
reads=set()
for m in ctrl.MethodList:
    if not m.row.Rva:continue
    ops=read_method_body_from_bytes(pe.get_data(m.row.Rva,32768)).instructions
    for i,x in enumerate(ops):
        if x.mnemonic=='ldsfld' and x.operand.value in ids:
            reads.add(ids[x.operand.value])
        if str(m.row.Name)=='InitializeShaderUniforms' and api(x,'SetGlobalTexture'):
            assert [v.mnemonic for v in ops[i-3:i]]==['ldsfld','ldarg.0','ldfld']
            key=str(row(ops[i-1]).Name)
            assert key not in links
            links[key]=ids[ops[i-3].operand.value]
expected={n:'_Azure_'+n[0].upper()+n[1:] for n in ('sunTexture','moonTexture','cloudNoise','starfieldTexture','starNoiseTexture')}
assert links==expected
with owner.open('rb') as f:
    shader=SerializedFile(EndianBinaryReader(f)).objects[15].read_typetree()['m_ParsedForm']
    names={n for n,k in shader['m_SubShaders'][0]['m_Passes'][0]['m_NameIndices'] if n.startswith('_Azure_')}
print('RAFT_AZURE_IL texture_setters',len(links),'uniform_ids',len(ids),'shader_inputs',len(names),'controller_reads',len(names&reads),flush=True)
with tempfile.TemporaryDirectory() as tmp:
    data=sky_candidate(owner,Path(tmp))
    assert hashlib.sha256(data).hexdigest()==PINS[15]
    tokens=set(re.findall(r'\b_Azure_\w+\b',data.decode()))
    print('RAFT_AZURE_JOIN shader_names',len(names&tokens),'texture_names',len(set(links.values())&tokens),flush=True)
    assert len(names)==45 and names<=tokens and names<=reads
print('RAFT_AZURE_JOIN_PASS static_only=true runtime_upload=false')
